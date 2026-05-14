from rest_framework import viewsets, generics, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView
from django.contrib.auth.models import User
from django.utils import timezone
from django.db.models import Sum, Count, Avg
from datetime import datetime, timedelta
import json

from .models import UserProfile, Budget, Transaction, RecurringTransaction, FinancialAlert, FinancialHealthScore
from .serializers import (
    UserSerializer, RegisterSerializer, BudgetSerializer,
    TransactionSerializer, RecurringTransactionSerializer,
    FinancialAlertSerializer, FinancialHealthScoreSerializer
)
from backend.utils.fx_service import get_exchange_rate
from ml_models.anomaly_detector import AnomalyDetector
from ml_models.health_scorer import HealthScorer
from ml_models.expense_predictor import ExpensePredictor


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    permission_classes = [AllowAny]
    serializer_class = RegisterSerializer


class UserProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class TransactionViewSet(viewsets.ModelViewSet):
    serializer_class = TransactionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = Transaction.objects.filter(user=self.request.user)
        category = self.request.query_params.get('category')
        currency = self.request.query_params.get('currency')
        start_date = self.request.query_params.get('start_date')
        end_date = self.request.query_params.get('end_date')
        txn_type = self.request.query_params.get('type')
        if category:
            qs = qs.filter(category=category)
        if currency:
            qs = qs.filter(currency=currency)
        if start_date:
            qs = qs.filter(date__gte=start_date)
        if end_date:
            qs = qs.filter(date__lte=end_date)
        if txn_type:
            qs = qs.filter(transaction_type=txn_type)
        return qs

    def perform_create(self, serializer):
        user = self.request.user
        profile = user.profile
        amount = serializer.validated_data['amount']
        currency = serializer.validated_data['currency']
        base_currency = profile.base_currency

        # FX conversion
        if currency == base_currency:
            rate = 1.0
            base_amount = amount
        else:
            rate = get_exchange_rate(currency, base_currency)
            base_amount = float(amount) * rate

        txn = serializer.save(user=user, exchange_rate=rate, base_amount=base_amount)

        # Anomaly detection
        detector = AnomalyDetector(user)
        is_anomaly = detector.is_anomaly(txn)
        if is_anomaly:
            txn.is_anomaly = True
            txn.save(update_fields=['is_anomaly'])
            FinancialAlert.objects.create(
                user=user,
                alert_type='anomaly',
                message=f"Unusual transaction detected: {txn.amount} {txn.currency} at {txn.merchant or txn.category}."
            )

        # Budget alert check
        self._check_budget_alert(user, txn)

        # Update health score
        scorer = HealthScorer(user)
        scorer.calculate_and_save()

    def _check_budget_alert(self, user, txn):
        if txn.transaction_type != 'expense':
            return
        budgets = Budget.objects.filter(user=user, category=txn.category)
        for budget in budgets:
            spent = Transaction.objects.filter(
                user=user, category=budget.category,
                transaction_type='expense', date__gte=budget.start_date
            ).aggregate(total=Sum('base_amount'))['total'] or 0
            if float(spent) >= float(budget.amount) * 0.9:
                FinancialAlert.objects.create(
                    user=user,
                    alert_type='budget_limit',
                    message=f"You've used {(float(spent)/float(budget.amount)*100):.1f}% of your {budget.category} budget."
                )

    @action(detail=False, methods=['get'])
    def summary(self, request):
        user = request.user
        now = timezone.now()
        start = now.replace(day=1, hour=0, minute=0, second=0)
        txns = Transaction.objects.filter(user=user, date__gte=start)
        total_income = txns.filter(transaction_type='income').aggregate(t=Sum('base_amount'))['t'] or 0
        total_expense = txns.filter(transaction_type='expense').aggregate(t=Sum('base_amount'))['t'] or 0
        by_category = (
            txns.filter(transaction_type='expense')
            .values('category')
            .annotate(total=Sum('base_amount'))
            .order_by('-total')
        )
        return Response({
            'period': f"{start.strftime('%B %Y')}",
            'total_income': float(total_income),
            'total_expense': float(total_expense),
            'savings': float(total_income) - float(total_expense),
            'by_category': list(by_category),
            'transaction_count': txns.count(),
        })

    @action(detail=False, methods=['get'])
    def predict(self, request):
        predictor = ExpensePredictor(request.user)
        predictions = predictor.predict_next_month()
        return Response(predictions)


class BudgetViewSet(viewsets.ModelViewSet):
    serializer_class = BudgetSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Budget.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class RecurringTransactionViewSet(viewsets.ModelViewSet):
    serializer_class = RecurringTransactionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return RecurringTransaction.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class AlertViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = FinancialAlertSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return FinancialAlert.objects.filter(user=self.request.user)

    @action(detail=True, methods=['patch'])
    def mark_read(self, request, pk=None):
        alert = self.get_object()
        alert.is_read = True
        alert.save()
        return Response({'status': 'marked as read'})

    @action(detail=False, methods=['patch'])
    def mark_all_read(self, request):
        self.get_queryset().update(is_read=True)
        return Response({'status': 'all marked as read'})


class HealthScoreView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        scores = FinancialHealthScore.objects.filter(user=request.user)[:6]
        serializer = FinancialHealthScoreSerializer(scores, many=True)
        return Response(serializer.data)


class FXRateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from_cur = request.query_params.get('from', 'USD')
        to_cur = request.query_params.get('to', 'INR')
        rate = get_exchange_rate(from_cur, to_cur)
        return Response({'from': from_cur, 'to': to_cur, 'rate': rate})


class ReportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        qs = Transaction.objects.filter(user=user)
        if start_date:
            qs = qs.filter(date__gte=start_date)
        if end_date:
            qs = qs.filter(date__lte=end_date)

        total_income = qs.filter(transaction_type='income').aggregate(t=Sum('base_amount'))['t'] or 0
        total_expense = qs.filter(transaction_type='expense').aggregate(t=Sum('base_amount'))['t'] or 0
        by_category = list(qs.filter(transaction_type='expense').values('category').annotate(total=Sum('base_amount')).order_by('-total'))
        by_payment = list(qs.filter(transaction_type='expense').values('payment_method').annotate(total=Sum('base_amount')))
        anomalies = qs.filter(is_anomaly=True).count()

        return Response({
            'total_income': float(total_income),
            'total_expense': float(total_expense),
            'savings': float(total_income) - float(total_expense),
            'savings_rate': (float(total_income) - float(total_expense)) / float(total_income) * 100 if total_income else 0,
            'by_category': by_category,
            'by_payment_method': by_payment,
            'anomaly_count': anomalies,
            'transaction_count': qs.count(),
        })
