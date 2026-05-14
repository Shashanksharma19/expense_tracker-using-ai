import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import json

API_BASE = "http://localhost:8000/api"

st.set_page_config(
    page_title="AI Expense Tracker",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Session State ---
if 'token' not in st.session_state:
    st.session_state.token = None
if 'user' not in st.session_state:
    st.session_state.user = None


def api_headers():
    return {"Authorization": f"Bearer {st.session_state.token}"}


def api_get(endpoint, params=None):
    try:
        r = requests.get(f"{API_BASE}/{endpoint}", headers=api_headers(), params=params, timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        st.error(f"API Error: {e}")
        return None


def api_post(endpoint, data, auth=True):
    headers = api_headers() if auth else {"Content-Type": "application/json"}
    try:
        r = requests.post(f"{API_BASE}/{endpoint}", headers=headers, json=data, timeout=10)
        r.raise_for_status()
        return r.json()
    except requests.HTTPError as e:
        st.error(f"Error: {e.response.text}")
        return None


# ========== AUTH PAGES ==========
def login_page():
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("## 💰 AI Expense Tracker")
        st.markdown("### Login")
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        if st.button("Login", use_container_width=True):
            resp = requests.post(f"{API_BASE}/token/", json={"username": username, "password": password})
            if resp.status_code == 200:
                data = resp.json()
                st.session_state.token = data['access']
                user = api_get("profile/")
                st.session_state.user = user
                st.success("Logged in!")
                st.rerun()
            else:
                st.error("Invalid credentials.")
        st.markdown("---")
        st.markdown("Don't have an account?")
        if st.button("Register"):
            st.session_state['show_register'] = True
            st.rerun()


def register_page():
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("## 💰 AI Expense Tracker")
        st.markdown("### Create Account")
        username = st.text_input("Username")
        email = st.text_input("Email")
        first_name = st.text_input("First Name")
        last_name = st.text_input("Last Name")
        password = st.text_input("Password", type="password")
        base_currency = st.selectbox("Base Currency", ["INR", "USD", "EUR", "GBP", "JPY", "AUD", "CAD"])
        monthly_income = st.number_input("Monthly Income", min_value=0.0, step=100.0)
        if st.button("Register", use_container_width=True):
            data = {
                "username": username, "email": email, "first_name": first_name,
                "last_name": last_name, "password": password,
                "base_currency": base_currency, "monthly_income": monthly_income,
            }
            result = api_post("register/", data, auth=False)
            if result:
                st.success("Account created! Please login.")
                st.session_state['show_register'] = False
                st.rerun()
        if st.button("Back to Login"):
            st.session_state['show_register'] = False
            st.rerun()


# ========== DASHBOARD ==========
def dashboard():
    summary = api_get("transactions/summary/")
    alerts = api_get("alerts/", params={"is_read": False})
    health_scores = api_get("health-score/")

    col1, col2, col3, col4 = st.columns(4)
    if summary:
        col1.metric("💵 Income", f"₹{summary['total_income']:,.0f}")
        col2.metric("💸 Expenses", f"₹{summary['total_expense']:,.0f}")
        col3.metric("💰 Savings", f"₹{summary['savings']:,.0f}")
        col4.metric("📊 Transactions", summary['transaction_count'])

    st.markdown("---")
    col_left, col_right = st.columns(2)

    # Spending by category pie chart
    if summary and summary.get('by_category'):
        with col_left:
            st.subheader("Spending by Category")
            df = pd.DataFrame(summary['by_category'])
            fig = px.pie(df, names='category', values='total', color_discrete_sequence=px.colors.qualitative.Set3)
            st.plotly_chart(fig, use_container_width=True)

    # Health score gauge
    if health_scores:
        with col_right:
            st.subheader("Financial Health Score")
            score = health_scores[0]['score']
            fig = go.Figure(go.Indicator(
                mode="gauge+number",
                value=score,
                domain={'x': [0, 1], 'y': [0, 1]},
                gauge={
                    'axis': {'range': [0, 100]},
                    'bar': {'color': "#2ecc71" if score >= 70 else "#e67e22" if score >= 40 else "#e74c3c"},
                    'steps': [
                        {'range': [0, 40], 'color': "#ffeaea"},
                        {'range': [40, 70], 'color': "#fff4e6"},
                        {'range': [70, 100], 'color': "#e8f8f0"},
                    ],
                },
                title={'text': "Health Score"}
            ))
            st.plotly_chart(fig, use_container_width=True)

    # Alerts
    if alerts and len(alerts.get('results', alerts if isinstance(alerts, list) else [])) > 0:
        alert_list = alerts if isinstance(alerts, list) else alerts.get('results', [])
        unread = [a for a in alert_list if not a['is_read']]
        if unread:
            st.subheader(f"🔔 Alerts ({len(unread)} unread)")
            for alert in unread[:5]:
                color = {"overspending": "🔴", "anomaly": "⚠️", "budget_limit": "🟠"}.get(alert['alert_type'], "🔵")
                st.warning(f"{color} {alert['message']}")


# ========== TRANSACTIONS PAGE ==========
def transactions_page():
    st.subheader("📋 Transactions")
    col1, col2, col3 = st.columns(3)
    with col1:
        start = st.date_input("From", value=datetime.now().date() - timedelta(days=30))
    with col2:
        end = st.date_input("To", value=datetime.now().date())
    with col3:
        category_filter = st.selectbox("Category", ["All", "food", "transport", "shopping", "entertainment", "health", "utilities", "education", "travel", "subscriptions", "other"])

    params = {"start_date": start.isoformat(), "end_date": end.isoformat()}
    if category_filter != "All":
        params["category"] = category_filter

    data = api_get("transactions/", params=params)
    if data:
        txns = data.get('results', data) if isinstance(data, dict) else data
        if txns:
            df = pd.DataFrame(txns)
            df['date'] = pd.to_datetime(df['date']).dt.strftime('%Y-%m-%d %H:%M')
            df['anomaly'] = df['is_anomaly'].apply(lambda x: "⚠️" if x else "")
            st.dataframe(
                df[['date', 'amount', 'currency', 'base_amount', 'category', 'transaction_type', 'merchant', 'payment_method', 'anomaly']],
                use_container_width=True
            )
        else:
            st.info("No transactions found.")

    st.markdown("---")
    st.subheader("➕ Add Transaction")
    with st.form("add_transaction"):
        col1, col2 = st.columns(2)
        with col1:
            amount = st.number_input("Amount", min_value=0.01, step=0.01)
            currency = st.selectbox("Currency", ["INR", "USD", "EUR", "GBP", "JPY", "AUD", "CAD"])
            category = st.selectbox("Category", ["food", "transport", "shopping", "entertainment", "health", "utilities", "education", "travel", "subscriptions", "other"])
            txn_type = st.selectbox("Type", ["expense", "income"])
        with col2:
            merchant = st.text_input("Merchant / Payee")
            description = st.text_area("Description")
            payment_method = st.selectbox("Payment Method", ["card", "cash", "upi", "netbanking", "other"])
            txn_date = st.date_input("Date", value=datetime.now().date())
        submitted = st.form_submit_button("Add Transaction")
        if submitted:
            payload = {
                "amount": amount, "currency": currency, "category": category,
                "transaction_type": txn_type, "merchant": merchant,
                "description": description, "payment_method": payment_method,
                "date": f"{txn_date}T12:00:00Z"
            }
            result = api_post("transactions/", payload)
            if result:
                st.success("Transaction added!")
                st.rerun()


# ========== BUDGET PAGE ==========
def budget_page():
    st.subheader("📊 Budget Management")
    budgets = api_get("budgets/")
    if budgets:
        budget_list = budgets.get('results', budgets) if isinstance(budgets, dict) else budgets
        for b in budget_list:
            spent = b.get('spent', 0)
            total = float(b['amount'])
            pct = min(spent / total * 100, 100) if total > 0 else 0
            color = "🟢" if pct < 70 else "🟠" if pct < 90 else "🔴"
            st.markdown(f"**{color} {b['category'].title()}** — {b['currency']} {total:,.0f} ({b['period']})")
            st.progress(pct / 100)
            st.caption(f"Spent: {spent:,.0f} | Remaining: {b.get('remaining', total - spent):,.0f}")

    st.markdown("---")
    st.subheader("➕ Create Budget")
    with st.form("create_budget"):
        col1, col2 = st.columns(2)
        with col1:
            category = st.selectbox("Category", ["food", "transport", "shopping", "entertainment", "health", "utilities", "education", "travel", "subscriptions", "other"])
            amount = st.number_input("Budget Amount", min_value=1.0, step=100.0)
            currency = st.selectbox("Currency", ["INR", "USD", "EUR", "GBP"])
        with col2:
            period = st.selectbox("Period", ["monthly", "weekly", "yearly"])
            start_date = st.date_input("Start Date", value=datetime.now().date())
        submitted = st.form_submit_button("Create Budget")
        if submitted:
            result = api_post("budgets/", {"category": category, "amount": amount, "currency": currency, "period": period, "start_date": start_date.isoformat()})
            if result:
                st.success("Budget created!")
                st.rerun()


# ========== ANALYTICS PAGE ==========
def analytics_page():
    st.subheader("🤖 AI Insights & Analytics")
    col1, col2 = st.columns(2)
    with col1:
        start = st.date_input("From", value=datetime.now().date() - timedelta(days=90))
    with col2:
        end = st.date_input("To", value=datetime.now().date())

    report = api_get("report/", params={"start_date": start.isoformat(), "end_date": end.isoformat()})
    predictions = api_get("transactions/predict/")
    health = api_get("health-score/")

    if report:
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Income", f"₹{report['total_income']:,.0f}")
        col2.metric("Expenses", f"₹{report['total_expense']:,.0f}")
        col3.metric("Savings", f"₹{report['savings']:,.0f}")
        col4.metric("Savings Rate", f"{report['savings_rate']:.1f}%")

        if report.get('by_category'):
            df = pd.DataFrame(report['by_category'])
            fig = px.bar(df, x='category', y='total', title="Spending by Category", color='total', color_continuous_scale='RdYlGn_r')
            st.plotly_chart(fig, use_container_width=True)

    if predictions and predictions.get('predictions'):
        st.subheader("🔮 Next Month Expense Predictions")
        pred_df = pd.DataFrame(list(predictions['predictions'].items()), columns=['Category', 'Predicted Amount'])
        fig = px.bar(pred_df, x='Category', y='Predicted Amount', title="Predicted Expenses by Category", color='Predicted Amount', color_continuous_scale='Blues')
        st.plotly_chart(fig, use_container_width=True)
        st.metric("Total Predicted Expense", f"₹{predictions['total_predicted']:,.0f}")

    if health:
        st.subheader("📈 Health Score History")
        df = pd.DataFrame(health)
        df['calculated_at'] = pd.to_datetime(df['calculated_at']).dt.strftime('%Y-%m-%d')
        fig = px.line(df, x='calculated_at', y='score', title="Financial Health Score Over Time", markers=True)
        fig.update_yaxes(range=[0, 100])
        st.plotly_chart(fig, use_container_width=True)


# ========== FX CONVERTER ==========
def fx_page():
    st.subheader("💱 Currency Converter")
    col1, col2, col3 = st.columns(3)
    with col1:
        from_cur = st.selectbox("From", ["USD", "INR", "EUR", "GBP", "JPY", "AUD", "CAD"], index=0)
    with col2:
        to_cur = st.selectbox("To", ["INR", "USD", "EUR", "GBP", "JPY", "AUD", "CAD"], index=0)
    with col3:
        amount = st.number_input("Amount", min_value=0.01, value=1.0)
    if st.button("Convert"):
        rate_data = api_get("fx-rate/", params={"from": from_cur, "to": to_cur})
        if rate_data:
            converted = amount * rate_data['rate']
            st.success(f"**{amount} {from_cur} = {converted:.4f} {to_cur}**")
            st.caption(f"Rate: 1 {from_cur} = {rate_data['rate']:.6f} {to_cur}")


# ========== MAIN APP ==========
def main():
    if st.session_state.get('show_register'):
        register_page()
        return

    if not st.session_state.token:
        login_page()
        return

    with st.sidebar:
        user = st.session_state.user
        if user:
            st.markdown(f"### 👤 {user.get('first_name', user.get('username', 'User'))}")
            base_cur = user.get('profile', {}).get('base_currency', 'INR')
            st.caption(f"Base Currency: {base_cur}")
        st.markdown("---")
        page = st.radio("Navigate", ["🏠 Dashboard", "📋 Transactions", "📊 Budgets", "🤖 Analytics", "💱 FX Converter"])
        st.markdown("---")
        if st.button("🚪 Logout"):
            st.session_state.token = None
            st.session_state.user = None
            st.rerun()

    st.title("💰 AI-Powered Expense Tracker")
    if page == "🏠 Dashboard":
        dashboard()
    elif page == "📋 Transactions":
        transactions_page()
    elif page == "📊 Budgets":
        budget_page()
    elif page == "🤖 Analytics":
        analytics_page()
    elif page == "💱 FX Converter":
        fx_page()


if __name__ == "__main__":
    main()
