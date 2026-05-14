import numpy as np
from django.db.models import Avg, StdDev
from django.utils import timezone
from datetime import timedelta


class AnomalyDetector:
    """
    Detects anomalous transactions using statistical Z-score method.
    Flags transactions where amount deviates > 2.5 std devs from category mean.
    """

    def __init__(self, user):
        self.user = user

    def get_category_stats(self, category: str) -> dict:
        from backend.api.models import Transaction
        txns = Transaction.objects.filter(
            user=self.user,
            category=category,
            transaction_type='expense',
            is_anomaly=False,
        ).values_list('base_amount', flat=True)

        amounts = [float(a) for a in txns]
        if len(amounts) < 5:
            return {'mean': None, 'std': None, 'count': len(amounts)}
        return {
            'mean': np.mean(amounts),
            'std': np.std(amounts),
            'count': len(amounts),
        }

    def is_anomaly(self, transaction, z_threshold: float = 2.5) -> bool:
        if transaction.transaction_type != 'expense':
            return False
        stats = self.get_category_stats(transaction.category)
        if stats['mean'] is None or stats['std'] == 0:
            return False
        z_score = abs((float(transaction.base_amount) - stats['mean']) / stats['std'])
        return z_score > z_threshold

    def get_anomalies(self, days: int = 30):
        from backend.api.models import Transaction
        since = timezone.now() - timedelta(days=days)
        return Transaction.objects.filter(
            user=self.user, is_anomaly=True, date__gte=since
        )

    def batch_detect(self):
        """Re-run anomaly detection on recent transactions."""
        from backend.api.models import Transaction
        since = timezone.now() - timedelta(days=90)
        txns = Transaction.objects.filter(user=self.user, date__gte=since, transaction_type='expense')
        flagged = 0
        for txn in txns:
            is_flag = self.is_anomaly(txn)
            if is_flag != txn.is_anomaly:
                txn.is_anomaly = is_flag
                txn.save(update_fields=['is_anomaly'])
                flagged += 1
        return flagged
