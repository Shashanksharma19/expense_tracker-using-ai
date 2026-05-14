import numpy as np
from django.utils import timezone
from django.db.models import Sum
from datetime import timedelta, date
from collections import defaultdict


class ExpensePredictor:
    """
    Predicts next month's expenses per category using weighted moving average
    of the last 3 months' spending patterns.
    """

    def __init__(self, user):
        self.user = user

    def get_monthly_spending(self, months: int = 3) -> dict:
        from backend.api.models import Transaction
        now = timezone.now()
        monthly_data = []
        for i in range(months):
            start = (now - timedelta(days=30 * (i + 1))).replace(hour=0, minute=0, second=0)
            end = (now - timedelta(days=30 * i)).replace(hour=23, minute=59, second=59)
            by_category = (
                Transaction.objects.filter(
                    user=self.user, transaction_type='expense',
                    date__gte=start, date__lte=end
                )
                .values('category')
                .annotate(total=Sum('base_amount'))
            )
            month_dict = {item['category']: float(item['total']) for item in by_category}
            monthly_data.append(month_dict)
        return monthly_data

    def predict_next_month(self) -> dict:
        monthly_data = self.get_monthly_spending(3)
        if not monthly_data or all(not m for m in monthly_data):
            return {'predictions': {}, 'total_predicted': 0, 'method': 'insufficient_data'}

        # Weighted average: recent months get higher weight
        weights = [0.5, 0.3, 0.2]
        all_categories = set()
        for m in monthly_data:
            all_categories.update(m.keys())

        predictions = {}
        for cat in all_categories:
            weighted_sum = 0
            weight_total = 0
            for i, month in enumerate(monthly_data):
                if cat in month:
                    w = weights[i] if i < len(weights) else 0.1
                    weighted_sum += month[cat] * w
                    weight_total += w
            if weight_total > 0:
                predictions[cat] = round(weighted_sum / weight_total, 2)

        total = sum(predictions.values())
        return {
            'predictions': predictions,
            'total_predicted': round(total, 2),
            'method': 'weighted_moving_average',
            'based_on_months': len([m for m in monthly_data if m]),
        }

    def predict_savings(self) -> dict:
        from backend.api.models import Transaction
        now = timezone.now()
        # Get average monthly income from last 3 months
        since = now - timedelta(days=90)
        total_income = Transaction.objects.filter(
            user=self.user, transaction_type='income', date__gte=since
        ).aggregate(t=Sum('base_amount'))['t'] or 0
        avg_monthly_income = float(total_income) / 3

        next_month = self.predict_next_month()
        predicted_savings = avg_monthly_income - next_month['total_predicted']

        return {
            'predicted_income': round(avg_monthly_income, 2),
            'predicted_expenses': next_month['total_predicted'],
            'predicted_savings': round(predicted_savings, 2),
            'savings_rate': round(predicted_savings / avg_monthly_income * 100, 1) if avg_monthly_income > 0 else 0,
        }
