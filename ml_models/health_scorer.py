import numpy as np
from django.utils import timezone
from django.db.models import Sum
from datetime import timedelta


class HealthScorer:
    """
    Calculates a financial health score (0-100) based on:
    - Savings rate (40%)
    - Budget adherence (30%)
    - Spending consistency (20%)
    - Anomaly rate (10%)
    """

    def __init__(self, user):
        self.user = user

    def calculate(self) -> dict:
        from backend.api.models import Transaction, Budget
        from django.contrib.auth.models import User

        now = timezone.now()
        start = now - timedelta(days=30)
        txns = Transaction.objects.filter(user=self.user, date__gte=start)

        total_income = float(txns.filter(transaction_type='income').aggregate(t=Sum('base_amount'))['t'] or 0)
        total_expense = float(txns.filter(transaction_type='expense').aggregate(t=Sum('base_amount'))['t'] or 0)

        # Savings rate score (0-40)
        if total_income > 0:
            savings_rate = (total_income - total_expense) / total_income
        else:
            savings_rate = 0
        savings_score = min(40, max(0, savings_rate * 100 * 0.4))

        # Budget adherence score (0-30)
        budgets = Budget.objects.filter(user=self.user)
        if budgets.exists():
            adherence_scores = []
            for b in budgets:
                spent = float(txns.filter(category=b.category, transaction_type='expense').aggregate(t=Sum('base_amount'))['t'] or 0)
                ratio = spent / float(b.amount) if float(b.amount) > 0 else 1
                adherence_scores.append(max(0, 1 - max(0, ratio - 1)))
            budget_adherence = np.mean(adherence_scores)
        else:
            budget_adherence = 0.7  # default if no budgets set
        budget_score = budget_adherence * 30

        # Spending consistency score (0-20) - lower std dev = better
        expense_txns = list(txns.filter(transaction_type='expense').values_list('base_amount', flat=True))
        if len(expense_txns) > 2:
            cv = np.std([float(x) for x in expense_txns]) / (np.mean([float(x) for x in expense_txns]) + 1)
            consistency = max(0, 1 - min(1, cv / 2))
        else:
            consistency = 0.5
        consistency_score = consistency * 20

        # Anomaly rate score (0-10)
        total_txns = txns.count()
        anomaly_count = txns.filter(is_anomaly=True).count()
        anomaly_rate = anomaly_count / total_txns if total_txns > 0 else 0
        anomaly_score = max(0, (1 - anomaly_rate * 5)) * 10

        total_score = savings_score + budget_score + consistency_score + anomaly_score

        return {
            'score': round(total_score, 1),
            'savings_rate': round(savings_rate * 100, 1),
            'budget_adherence': round(budget_adherence * 100, 1),
            'spending_consistency': round(consistency * 100, 1),
            'anomaly_rate': round(anomaly_rate * 100, 1),
        }

    def calculate_and_save(self):
        from backend.api.models import FinancialHealthScore
        result = self.calculate()
        score = FinancialHealthScore.objects.create(
            user=self.user,
            score=result['score'],
            savings_rate=result['savings_rate'],
            budget_adherence=result['budget_adherence'],
            spending_consistency=result['spending_consistency'],
            anomaly_rate=result['anomaly_rate'],
        )
        return score

    def get_recommendation(self, score: float) -> str:
        if score >= 80:
            return "Excellent financial health! Keep maintaining your savings and budget discipline."
        elif score >= 60:
            return "Good financial health. Consider increasing your savings rate and reducing anomalous spending."
        elif score >= 40:
            return "Fair financial health. Review your budgets and try to cut down on overspending categories."
        else:
            return "Poor financial health. Urgent action needed — create budgets, track income, and reduce unnecessary expenses."
