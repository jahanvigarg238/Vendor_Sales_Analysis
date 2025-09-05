# app.py
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt
import seaborn as sns
from prophet import Prophet
from prophet.plot import plot_plotly
import plotly.express as px

# --------------------------
# Page Config
# --------------------------
st.set_page_config(page_title="Vendor Sales Analysis", layout="wide")

# --------------------------
# Load Dataset
# --------------------------
@st.cache_data
def load_data(file):
    df = pd.read_csv(file)
    # Ensure Date column is datetime
    if 'Date' in df.columns:
        df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
    return df

# --------------------------
# Sidebar
# --------------------------
st.sidebar.title("⚙️ Dashboard Controls")
uploaded_file = st.sidebar.file_uploader("📂 Upload Vendor Sales CSV", type=["csv"])
forecast_period = st.sidebar.slider("🔮 Forecast Days", min_value=30, max_value=180, value=90, step=10)

st.title("📊 Vendor Sales Analysis Dashboard")

if uploaded_file:
    df = load_data(uploaded_file)

    # --------------------------
    # Filters
    # --------------------------
    if 'VendorName' in df.columns:
        vendors = st.sidebar.multiselect("🏢 Select Vendors", df['VendorName'].unique(), default=df['VendorName'].unique())
        df = df[df['VendorName'].isin(vendors)]

    if 'Date' in df.columns:
        min_date, max_date = df['Date'].min(), df['Date'].max()
        date_range = st.sidebar.date_input("📅 Select Date Range", [min_date, max_date])
        if len(date_range) == 2:
            start_date, end_date = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
            df = df[(df['Date'] >= start_date) & (df['Date'] <= end_date)]

    # --------------------------
    # Data Preview & Download
    # --------------------------
    st.subheader("🔍 Data Preview")
    st.dataframe(df.head())

    st.download_button(
        label="📥 Download Filtered Data",
        data=df.to_csv(index=False).encode('utf-8'),
        file_name="filtered_vendor_data.csv",
        mime="text/csv"
    )

    # --------------------------
    # KPIs
    # --------------------------
    total_sales = df['TotalSalesDollars'].sum() if 'TotalSalesDollars' in df.columns else 0
    total_orders = df['TotalOrders'].sum() if 'TotalOrders' in df.columns else len(df)
    unique_vendors = df['VendorName'].nunique() if 'VendorName' in df.columns else "N/A"

    col1, col2, col3 = st.columns(3)
    col1.metric("💰 Total Sales ($)", f"{total_sales:,.2f}")
    col2.metric("📦 Total Orders", total_orders)
    col3.metric("🏢 Unique Vendors", unique_vendors)

    # --------------------------
    # Sales by Vendor
    # --------------------------
    if 'VendorName' in df.columns:
        st.subheader("📦 Sales by Vendor")
        vendor_sales = df.groupby('VendorName')['TotalSalesDollars'].sum().reset_index()
        vendor_sales = vendor_sales.sort_values(by='TotalSalesDollars', ascending=False)

        fig = px.bar(
            vendor_sales,
            x='VendorName', y='TotalSalesDollars',
            title="Sales by Vendor", color='TotalSalesDollars',
            height=500
        )
        st.plotly_chart(fig, use_container_width=True)

    # --------------------------
    # Sales Over Time
    # --------------------------
    if 'Date' in df.columns:
        st.subheader("📈 Sales Over Time")
        time_series = df.groupby('Date')['TotalSalesDollars'].sum().reset_index()

        fig = px.line(
            time_series, x='Date', y='TotalSalesDollars',
            title="Sales Over Time", markers=True
        )
        st.plotly_chart(fig, use_container_width=True)

        # --------------------------
        # Forecast with Prophet
        # --------------------------
        st.subheader(f"🔮 Sales Forecast (Next {forecast_period} Days)")
        ts = time_series.rename(columns={'Date': 'ds', 'TotalSalesDollars': 'y'})
        model = Prophet()
        model.fit(ts)
        future = model.make_future_dataframe(periods=forecast_period)
        forecast = model.predict(future)

        fig_forecast = plot_plotly(model, forecast)
        st.plotly_chart(fig_forecast, use_container_width=True)

        # Download forecast data
        st.download_button(
            label="📥 Download Forecast Data",
            data=forecast[['ds', 'yhat', 'yhat_lower', 'yhat_upper']].to_csv(index=False).encode('utf-8'),
            file_name="sales_forecast.csv",
            mime="text/csv"
        )

    # --------------------------
    # Correlation Heatmap
    # --------------------------
    st.subheader("📊 Correlation Heatmap")
    numeric_cols = df.select_dtypes(include='number')
    fig, ax = plt.subplots(figsize=(10, 6))
    sns.heatmap(numeric_cols.corr(), annot=True, cmap='coolwarm', ax=ax)
    st.pyplot(fig)

else:
    st.info("👆 Upload your Vendor Sales CSV file to start exploring the dashboard.")
