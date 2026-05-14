from rest_framework import serializers
from django.contrib.auth.models import User
from .models import UserProfile, Budget, Transaction, RecurringTransaction, FinancialAlert, FinancialHealthScore


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = ['base_currency', 'monthly_income', 'created_at']


class UserSerializer(serializers.ModelSerializer):
    profile = UserProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'profile']


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    base_currency = serializers.CharField(write_only=True, default='INR')
    monthly_income = serializers.DecimalField(write_only=True, max_digits=15, decimal_places=2, default=0)

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'first_name', 'last_name', 'base_currency', 'monthly_income']

    def create(self, validated_data):
        base_currency = validated_data.pop('base_currency', 'INR')
        monthly_income = validated_data.pop('monthly_income', 0)
        user = User.objects.create_user(**validated_data)
        UserProfile.objects.create(user=user, base_currency=base_currency, monthly_income=monthly_income)
        return user


class BudgetSerializer(serializers.ModelSerializer):
    spent = serializers.SerializerMethodField()
    remaining = serializers.SerializerMethodField()

    class Meta:
        model = Budget
        fields = ['id', 'category', 'amount', 'currency', 'period', 'start_date', 'end_date', 'spent', 'remaining', 'created_at']

    def get_spent(self, obj):
        from django.utils import timezone
        from decimal import Decimal
        now = timezone.now()
        txns = Transaction.objects.filter(
            user=obj.user, category=obj.category,
            transaction_type='expense', date__gte=obj.start_date
        )
        if obj.end_date:
            txns = txns.filter(date__lte=obj.end_date)
        total = sum(t.base_amount for t in txns)
        return float(total)

    def get_remaining(self, obj):
        spent = self.get_spent(obj)
        return float(obj.amount) - spent


class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = [
            'id', 'amount', 'currency', 'base_amount', 'exchange_rate',
            'category', 'transaction_type', 'merchant', 'description',
            'payment_method', 'date', 'is_recurring', 'is_anomaly', 'created_at'
        ]
        read_only_fields = ['base_amount', 'exchange_rate', 'is_anomaly']


class RecurringTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = RecurringTransaction
        fields = ['id', 'amount', 'currency', 'category', 'merchant', 'description', 'frequency', 'next_due_date', 'is_active', 'created_at']


class FinancialAlertSerializer(serializers.ModelSerializer):
    class Meta:
        model = FinancialAlert
        fields = ['id', 'alert_type', 'message', 'is_read', 'created_at']


class FinancialHealthScoreSerializer(serializers.ModelSerializer):
    class Meta:
        model = FinancialHealthScore
        fields = ['id', 'score', 'savings_rate', 'budget_adherence', 'spending_consistency', 'anomaly_rate', 'calculated_at']
