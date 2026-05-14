import requests
import os
from functools import lru_cache
from datetime import datetime

# Static fallback rates (base: USD)
STATIC_RATES = {
    'USD': 1.0, 'INR': 83.5, 'EUR': 0.92, 'GBP': 0.79,
    'JPY': 149.5, 'AUD': 1.53, 'CAD': 1.36, 'CHF': 0.89,
    'CNY': 7.24, 'SGD': 1.34, 'AED': 3.67, 'SAR': 3.75,
}


def get_exchange_rate(from_currency: str, to_currency: str) -> float:
    """Get exchange rate between two currencies. Falls back to static rates."""
    if from_currency == to_currency:
        return 1.0
    try:
        api_key = os.environ.get('FX_API_KEY', '')
        if api_key and api_key != 'your_api_key_here':
            url = f"https://api.exchangeratesapi.io/v1/latest?access_key={api_key}&base={from_currency}&symbols={to_currency}"
            resp = requests.get(url, timeout=5)
            data = resp.json()
            if data.get('success'):
                return data['rates'][to_currency]
    except Exception:
        pass

    # Static fallback
    from_usd = STATIC_RATES.get(from_currency, 1.0)
    to_usd = STATIC_RATES.get(to_currency, 1.0)
    return to_usd / from_usd


def convert_amount(amount: float, from_currency: str, to_currency: str) -> dict:
    rate = get_exchange_rate(from_currency, to_currency)
    return {
        'original_amount': amount,
        'from_currency': from_currency,
        'converted_amount': round(amount * rate, 2),
        'to_currency': to_currency,
        'rate': rate,
    }
