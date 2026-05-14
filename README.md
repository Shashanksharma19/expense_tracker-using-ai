# 💰 AI-Powered Expense Tracker

A full-stack AI expense tracking system with multi-currency support, ML-based insights, and financial health scoring.

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│           Presentation Layer (Streamlit UI)              │
│  Dashboard | Transactions | Budgets | Analytics | FX     │
└────────────────────┬────────────────────────────────────┘
                     │ REST API (JWT Auth)
┌────────────────────▼────────────────────────────────────┐
│            Backend Server Layer (Django DRF)             │
│  Auth | Budgets | Transactions | Reports | FX Service    │
└──────────┬──────────────────────┬───────────────────────┘
           │                      │
┌──────────▼──────────┐  ┌───────▼────────────────────────┐
│  ML Models Layer    │  │     Database Layer (MySQL)       │
│  - Anomaly Detector │  │  Users | Transactions | Budgets  │
│  - Health Scorer    │  │  Alerts | Health Scores          │
│  - Expense Predictor│  └────────────────────────────────┘
└─────────────────────┘
```

## 📁 Project Structure

```
ai_expense_tracker/
├── manage.py
├── backend/
│   ├── settings.py          # Django configuration
│   ├── urls.py              # Root URL routing
│   ├── requirements.txt     # Backend dependencies
│   ├── utils/
│   │   └── fx_service.py    # Currency conversion service
│   └── api/
│       ├── models.py        # Database models
│       ├── serializers.py   # DRF serializers
│       ├── views.py         # API viewsets & views
│       ├── urls.py          # API URL routing
│       └── admin.py         # Django admin config
├── ml_models/
│   ├── anomaly_detector.py  # Z-score anomaly detection
│   ├── health_scorer.py     # Financial health scoring
│   └── expense_predictor.py # Weighted moving avg prediction
├── frontend/
│   ├── app.py               # Streamlit main application
│   └── requirements.txt     # Frontend dependencies
└── database/
    └── schema.sql           # MySQL schema reference
```

## ⚙️ Setup Instructions

### Prerequisites
- Python 3.10+
- MySQL 8.0+
- pip

### 1. Database Setup
```bash
mysql -u root -p < database/schema.sql
```

### 2. Backend Setup
```bash
cd ai_expense_tracker
pip install -r backend/requirements.txt

# Set environment variables (or create .env file)
export DB_NAME=expense_tracker
export DB_USER=root
export DB_PASSWORD=your_password
export DB_HOST=localhost
export DB_PORT=3306
export FX_API_KEY=your_fx_api_key   # optional

# Run migrations
python manage.py makemigrations api
python manage.py migrate

# Create superuser (optional)
python manage.py createsuperuser

# Start Django server
python manage.py runserver 8000
```

### 3. Frontend Setup
```bash
cd frontend
pip install -r requirements.txt
streamlit run app.py
```

The app will be available at: http://localhost:8501

## 🔑 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /api/register/ | Create account |
| POST | /api/token/ | Login (get JWT) |
| POST | /api/token/refresh/ | Refresh token |
| GET/POST | /api/transactions/ | List/create transactions |
| GET | /api/transactions/summary/ | Monthly summary |
| GET | /api/transactions/predict/ | ML expense predictions |
| GET/POST | /api/budgets/ | Budget management |
| GET/POST | /api/recurring/ | Recurring transactions |
| GET | /api/alerts/ | Financial alerts |
| GET | /api/health-score/ | Health score history |
| GET | /api/fx-rate/ | Currency exchange rate |
| GET | /api/report/ | Detailed report |

## 🤖 ML Models

### Anomaly Detector
- Uses Z-score statistical method
- Flags transactions > 2.5 std deviations from category mean
- Triggers alerts automatically on anomaly detection

### Health Scorer (0–100)
- **Savings Rate** (40%) — income vs expense ratio
- **Budget Adherence** (30%) — spending vs budgets
- **Spending Consistency** (20%) — coefficient of variation
- **Anomaly Rate** (10%) — unusual transaction frequency

### Expense Predictor
- Weighted moving average over last 3 months
- Weights: most recent (50%), 1 month ago (30%), 2 months ago (20%)
- Predicts per-category and total expenses

## 🌐 Supported Currencies
INR, USD, EUR, GBP, JPY, AUD, CAD, CHF, CNY, SGD, AED, SAR

## 🔒 Security
- JWT authentication (1hr access, 7-day refresh)
- Password hashing via Django auth
- CORS configuration for frontend

## 🚀 Future Scope
- Live FX API integration
- Deep learning models (LSTM) for forecasting
- Bank API integration for auto-import
- Mobile app (React Native)
- Voice-based financial assistant (NLP)
- Blockchain for secure record storage
