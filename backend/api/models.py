from django.db import models
from django.contrib.auth.models import User


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    base_currency = models.CharField(max_length=3, default='INR')
    monthly_income = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username}'s Profile"


class Budget(models.Model):
    PERIOD_CHOICES = [('monthly', 'Monthly'), ('weekly', 'Weekly'), ('yearly', 'Yearly')]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='budgets')
    category = models.CharField(max_length=100)
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    currency = models.CharField(max_length=3, default='INR')
    period = models.CharField(max_length=10, choices=PERIOD_CHOICES, default='monthly')
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.category} ({self.period})"


class Transaction(models.Model):
    PAYMENT_CHOICES = [
        ('cash', 'Cash'), ('card', 'Credit/Debit Card'),
        ('upi', 'UPI'), ('netbanking', 'Net Banking'), ('other', 'Other'),
    ]
    CATEGORY_CHOICES = [
        ('food', 'Food & Dining'), ('transport', 'Transport'),
        ('shopping', 'Shopping'), ('entertainment', 'Entertainment'),
        ('health', 'Health & Medical'), ('utilities', 'Utilities'),
        ('education', 'Education'), ('travel', 'Travel'),
        ('subscriptions', 'Subscriptions'), ('other', 'Other'),
    ]
    TYPE_CHOICES = [('income', 'Income'), ('expense', 'Expense')]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='transactions')
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    currency = models.CharField(max_length=3, default='INR')
    base_amount = models.DecimalField(max_digits=15, decimal_places=2, help_text="Amount in user's base currency")
    exchange_rate = models.DecimalField(max_digits=15, decimal_places=6, default=1.0)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, default='other')
    transaction_type = models.CharField(max_length=10, choices=TYPE_CHOICES, default='expense')
    merchant = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_CHOICES, default='card')
    date = models.DateTimeField()
    is_recurring = models.BooleanField(default=False)
    is_anomaly = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date']

    def __str__(self):
        return f"{self.user.username} - {self.amount} {self.currency} ({self.category})"


class RecurringTransaction(models.Model):
    FREQ_CHOICES = [('daily', 'Daily'), ('weekly', 'Weekly'), ('monthly', 'Monthly'), ('yearly', 'Yearly')]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='recurring_transactions')
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    currency = models.CharField(max_length=3, default='INR')
    category = models.CharField(max_length=50)
    merchant = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    frequency = models.CharField(max_length=10, choices=FREQ_CHOICES, default='monthly')
    next_due_date = models.DateField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.merchant} ({self.frequency})"


class FinancialAlert(models.Model):
    ALERT_TYPES = [
        ('overspending', 'Overspending Alert'),
        ('anomaly', 'Anomaly Detected'),
        ('budget_limit', 'Budget Limit Reached'),
        ('recurring_due', 'Recurring Payment Due'),
        ('health_score', 'Health Score Update'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='alerts')
    alert_type = models.CharField(max_length=30, choices=ALERT_TYPES)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - {self.alert_type}"


class FinancialHealthScore(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='health_scores')
    score = models.FloatField()
    savings_rate = models.FloatField()
    budget_adherence = models.FloatField()
    spending_consistency = models.FloatField()
    anomaly_rate = models.FloatField()
    calculated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-calculated_at']

    def __str__(self):
        return f"{self.user.username} - Score: {self.score:.1f}"
