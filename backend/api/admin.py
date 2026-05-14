from django.contrib import admin
from .models import UserProfile, Budget, Transaction, RecurringTransaction, FinancialAlert, FinancialHealthScore

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'base_currency', 'monthly_income']

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ['user', 'amount', 'currency', 'category', 'transaction_type', 'date', 'is_anomaly']
    list_filter = ['category', 'transaction_type', 'is_anomaly', 'currency']
    search_fields = ['user__username', 'merchant', 'description']

@admin.register(Budget)
class BudgetAdmin(admin.ModelAdmin):
    list_display = ['user', 'category', 'amount', 'currency', 'period']

@admin.register(FinancialAlert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ['user', 'alert_type', 'is_read', 'created_at']

@admin.register(FinancialHealthScore)
class HealthScoreAdmin(admin.ModelAdmin):
    list_display = ['user', 'score', 'savings_rate', 'calculated_at']

admin.site.register(RecurringTransaction)
