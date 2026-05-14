from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'transactions', views.TransactionViewSet, basename='transaction')
router.register(r'budgets', views.BudgetViewSet, basename='budget')
router.register(r'recurring', views.RecurringTransactionViewSet, basename='recurring')
router.register(r'alerts', views.AlertViewSet, basename='alert')

urlpatterns = [
    path('', include(router.urls)),
    path('register/', views.RegisterView.as_view(), name='register'),
    path('profile/', views.UserProfileView.as_view(), name='profile'),
    path('health-score/', views.HealthScoreView.as_view(), name='health-score'),
    path('fx-rate/', views.FXRateView.as_view(), name='fx-rate'),
    path('report/', views.ReportView.as_view(), name='report'),
]
