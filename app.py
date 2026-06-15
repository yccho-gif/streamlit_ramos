# -*- coding: utf-8 -*-

import datetime as dt

import pandas as pd
import streamlit as st
import yfinance as yf


st.set_page_config(
    page_title="국내 주식 10종목 대시보드",
    page_icon="📈",
    layout="wide",
)


STOCKS = {
    "삼성전자": "005930.KS",
    "SK하이닉스": "000660.KS",
    "LG에너지솔루션": "373220.KS",
    "삼성바이오로직스": "207940.KS",
    "현대차": "005380.KS",
    "NAVER": "035420.KS",
    "카카오": "035720.KS",
    "포스코홀딩스": "005490.KS",
    "KB금융": "105560.KS",
    "신한지주": "055550.KS",
}


@st.cache_data(ttl=60 * 30, show_spinner=False)
def load_price_data(tickers: list[str], period: str = "1y") -> pd.DataFrame:
    return yf.download(
        tickers=tickers,
        period=period,
        auto_adjust=True,
        group_by="ticker",
        threads=True,
        progress=False,
    )


def extract_close_series(raw: pd.DataFrame, ticker: str) -> pd.Series:
    if raw.empty:
        return pd.Series(dtype="float64")

    if isinstance(raw.columns, pd.MultiIndex):
        if (ticker, "Close") in raw.columns:
            return raw[(ticker, "Close")].dropna()
        return pd.Series(dtype="float64")

    if "Close" in raw.columns:
        return raw["Close"].dropna()

    return pd.Series(dtype="float64")


def latest_close_frame(raw: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for name, ticker in STOCKS.items():
        series = extract_close_series(raw, ticker)
        if len(series) >= 2:
            latest_close = float(series.iloc[-1])
            prev_close = float(series.iloc[-2])
            change = latest_close - prev_close
            change_pct = (change / prev_close * 100) if prev_close else 0.0
        elif len(series) == 1:
            latest_close = float(series.iloc[-1])
            prev_close = latest_close
            change = 0.0
            change_pct = 0.0
        else:
            latest_close = None
            change = None
            change_pct = None

        rows.append(
            {
                "종목": name,
                "티커": ticker,
                "종가": latest_close,
                "변동": change,
                "변동률(%)": change_pct,
            }
        )

    return pd.DataFrame(rows)


st.markdown(
    """
    <style>
    .block-container { padding-top: 1.5rem; }
    .hero {
        padding: 1.4rem 1.5rem;
        border-radius: 1.2rem;
        background: linear-gradient(135deg, #0f172a 0%, #1d4ed8 45%, #0ea5e9 100%);
        color: white;
        box-shadow: 0 18px 45px rgba(2, 8, 23, 0.18);
        margin-bottom: 1.2rem;
    }
    .hero h1 { margin: 0; font-size: 2rem; }
    .hero p { margin: 0.5rem 0 0; opacity: 0.9; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="hero">
      <h1>국내 주식 10종목 대시보드</h1>
      <p>yfinance로 데이터를 수집해 최근 추이와 종가 정보를 한눈에 확인합니다.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

tickers = list(STOCKS.values())

with st.spinner("데이터를 불러오는 중입니다..."):
    price_data = load_price_data(tickers)

latest_df = latest_close_frame(price_data)
latest_df["종가"] = latest_df["종가"].map(lambda x: f"{x:,.2f}" if pd.notna(x) else "N/A")
latest_df["변동"] = latest_df["변동"].map(lambda x: f"{x:,.2f}" if pd.notna(x) else "N/A")
latest_df["변동률(%)"] = latest_df["변동률(%)"].map(lambda x: f"{x:,.2f}%" if pd.notna(x) else "N/A")

st.subheader("종목 요약")
st.dataframe(latest_df, use_container_width=True, hide_index=True)

st.subheader("종목 선택")
selected_name = st.selectbox("차트를 볼 종목을 선택하세요", list(STOCKS.keys()))
selected_ticker = STOCKS[selected_name]

selected_close = extract_close_series(price_data, selected_ticker)
if selected_close.empty:
    st.warning("선택한 종목의 데이터를 불러오지 못했습니다.")
    st.stop()

selected_close = selected_close.to_frame(name="Close")
selected_close.index = pd.to_datetime(selected_close.index)

col1, col2, col3 = st.columns(3)
last_close = float(selected_close["Close"].iloc[-1])
first_close = float(selected_close["Close"].iloc[0])
last_30 = selected_close.tail(30)["Close"]

col1.metric("최근 종가", f"{last_close:,.2f}")
col2.metric("1년 시작 대비", f"{(last_close / first_close - 1) * 100:,.2f}%")
col3.metric("최근 30거래일 평균", f"{last_30.mean():,.2f}")

st.line_chart(selected_close, height=380)

st.subheader("최근 20개 거래일 데이터")
st.dataframe(selected_close.tail(20).sort_index(ascending=False), use_container_width=True)

st.caption(f"기준 시각: {dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} / 한국장 종목 코드 기준")
