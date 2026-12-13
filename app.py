import pandas as pd
import requests
import streamlit as st
from streamlit_lightweight_charts import renderLightweightCharts

st.set_page_config(
    page_title="QUANTUM DESK // Institutional Crypto Terminal",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- ESTILO INSTITUCIONAL BLOOMBERG / QUANT DESK ---
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
        background-color: #0B0E14;
        color: #E2E8F0;
    }
    .stApp {
        background-color: #0B0E14;
    }
    section[data-testid="stSidebar"] {
        background-color: #0F131C;
        border-right: 1px solid #1E2536;
    }
    .block-container {
        padding-top: 2.8rem;
        padding-bottom: 1.5rem;
        max-width: 98%;
    }
    .inst-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        background: linear-gradient(90deg, #111622 0%, #161D2E 100%);
        border: 1px solid #232C42;
        border-left: 4px solid #38BDF8;
        border-radius: 6px;
        padding: 10px 16px;
        margin-bottom: 10px;
    }
    .inst-title {
        font-family: 'JetBrains Mono', monospace;
        font-size: 1.10rem;
        font-weight: 700;
        letter-spacing: 0.06em;
        color: #F8FAFC;
    }
    .inst-sub {
        font-size: 0.75rem;
        color: #94A3B8;
        margin-top: 2px;
    }
    .inst-badge {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.74rem;
        background-color: #172033;
        border: 1px solid #2A3958;
        color: #38BDF8;
        padding: 5px 10px;
        border-radius: 4px;
    }
    .kpi-card {
        background-color: #111622;
        border: 1px solid #1E2638;
        border-radius: 6px;
        padding: 10px 12px;
        height: 100%;
    }
    .kpi-label {
        font-size: 0.68rem;
        text-transform: uppercase;
        letter-spacing: 0.07em;
        color: #8A99B5;
        margin-bottom: 4px;
    }
    .kpi-value {
        font-family: 'JetBrains Mono', monospace;
        font-size: 1.22rem;
        font-weight: 700;
        color: #F8FAFC;
    }
    .kpi-delta-pos {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.75rem;
        color: #10B981;
        margin-top: 3px;
    }
    .kpi-delta-neg {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.75rem;
        color: #EF4444;
        margin-top: 3px;
    }
    .kpi-delta-gold {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.75rem;
        color: #F59E0B;
        margin-top: 3px;
    }
    .kpi-delta-neu {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.75rem;
        color: #94A3B8;
        margin-top: 3px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

SUPABASE_URL = st.secrets["SUPABASE_URL"].rstrip("/")
SUPABASE_ANON_KEY = st.secrets["SUPABASE_ANON_KEY"]

ASSETS = {
    "Bitcoin (BTC/USD)": ("BTC/USD", "XBTUSD"),
    "Ethereum (ETH/USD)": ("ETH/USD", "ETHUSD"),
    "Solana (SOL/USD)": ("SOL/USD", "SOLUSD"),
    "Ripple (XRP/USD)": ("XRP/USD", "XRPUSD"),
    "Cardano (ADA/USD)": ("ADA/USD", "ADAUSD"),
    "Dogecoin (DOGE/USD)": ("DOGE/USD", "XDGUSD"),
    "Avalanche (AVAX/USD)": ("AVAX/USD", "AVAXUSD"),
    "Polkadot (DOT/USD)": ("DOT/USD", "DOTUSD"),
    "Chainlink (LINK/USD)": ("LINK/USD", "LINKUSD"),
    "Polygon (POL/USD)": ("POL/USD", "POLUSD"),
    "Litecoin (LTC/USD)": ("LTC/USD", "LTCUSD"),
    "Uniswap (UNI/USD)": ("UNI/USD", "UNIUSD"),
    "Cosmos (ATOM/USD)": ("ATOM/USD", "ATOMUSD"),
    "NEAR Protocol (NEAR/USD)": ("NEAR/USD", "NEARUSD"),
    "Sui (SUI/USD)": ("SUI/USD", "SUIUSD"),
}


def compute_rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, pd.NA)
    return (100 - (100 / (1 + rs))).fillna(50.0)


@st.cache_data(ttl=90)
def load_supabase_signals(symbol: str, limit: int = 120) -> pd.DataFrame:
    try:
        resp = requests.get(
            f"{SUPABASE_URL}/rest/v1/crypto_signals",
            headers={
                "apikey": SUPABASE_ANON_KEY,
                "Authorization": f"Bearer {SUPABASE_ANON_KEY}",
            },
            params={
                "select": "symbol,timeframe,candle_time,price,ema_9,ema_21,rsi_14,signal",
                "symbol": f"eq.{symbol}",
                "timeframe": "eq.1h",
                "order": "candle_time.desc",
                "limit": str(limit),
            },
            timeout=12,
        )
        resp.raise_for_status()
        rows = resp.json()
        if not rows:
            return pd.DataFrame()
        df = pd.DataFrame(rows)
        df["candle_time"] = pd.to_datetime(df["candle_time"], utc=True)
        return df.sort_values("candle_time").reset_index(drop=True)
    except Exception:
        return pd.DataFrame()


@st.cache_data(ttl=60)
def load_institutional_ohlcv(kraken_pair: str) -> pd.DataFrame:
    resp = requests.get(
        "https://api.kraken.com/0/public/OHLC",
        params={"pair": kraken_pair, "interval": 60},
        timeout=15,
    )
    resp.raise_for_status()
    payload = resp.json()
    result_key = [k for k in payload["result"].keys() if k != "last"][0]
    df = pd.DataFrame(
        payload["result"][result_key],
        columns=["time", "open", "high", "low", "close", "vwap", "volume", "count"],
    )
    df["time"] = df["time"].astype(int)
    df["candle_time"] = pd.to_datetime(df["time"], unit="s", utc=True)
    for col in ["open", "high", "low", "close", "vwap", "volume"]:
        df[col] = df[col].astype(float)
    df = df.sort_values("time").drop_duplicates(subset=["time"]).reset_index(drop=True)

    df["ema_9"] = df["close"].ewm(span=9, adjust=False).mean()
    df["ema_21"] = df["close"].ewm(span=21, adjust=False).mean()
    df["ema_50"] = df["close"].ewm(span=50, adjust=False).mean()
    df["rsi_14"] = compute_rsi(df["close"], 14)

    tr1 = df["high"] - df["low"]
    tr2 = (df["high"] - df["close"].shift(1)).abs()
    tr3 = (df["low"] - df["close"].shift(1)).abs()
    df["atr_14"] = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1).ewm(alpha=1 / 14, adjust=False).mean()

    candle_range = (df["high"] - df["low"]).replace(0, pd.NA)
    buy_ratio = ((df["close"] - df["low"]) / candle_range).fillna(0.5).clip(0.0, 1.0)
    sell_ratio = 1.0 - buy_ratio

    df["buy_pct"] = buy_ratio * 100.0
    df["sell_pct"] = sell_ratio * 100.0
    df["buy_vol"] = df["volume"] * buy_ratio
    df["sell_vol"] = df["volume"] * sell_ratio
    df["vol_delta"] = df["buy_vol"] - df["sell_vol"]
    df["vol_ma20"] = df["volume"].rolling(20, min_periods=1).mean()

    def classify(row):
        if row["ema_9"] > row["ema_21"] and row["rsi_14"] < 70:
            return "COMPRA"
        if row["ema_9"] < row["ema_21"] and row["rsi_14"] > 30:
            return "VENDA"
        return "NEUTRO"

    df["signal"] = df.apply(classify, axis=1)
    df["signal_flip"] = df["signal"].where(df["signal"] != df["signal"].shift(1), None)
    return df.tail(220).reset_index(drop=True)


@st.cache_data(ttl=120)
def build_scanner_table() -> pd.DataFrame:
    rows = []
    for label, (sym, _) in ASSETS.items():
        df_s = load_supabase_signals(sym, limit=25)
        if not df_s.empty:
            last = df_s.iloc[-1]
            prev_1h = df_s.iloc[-2] if len(df_s) > 1 else last
            prev_24h = df_s.iloc[0]
            chg_1h = ((last["price"] - prev_1h["price"]) / prev_1h["price"] * 100) if prev_1h["price"] else 0.0
            chg_24h = ((last["price"] - prev_24h["price"]) / prev_24h["price"] * 100) if prev_24h["price"] else 0.0
            spread_ema = ((last["ema_9"] - last["ema_21"]) / last["ema_21"] * 100) if last["ema_21"] else 0.0
            rows.append(
                {
                    "Ativo": label,
                    "Ticker": sym,
                    "Preço (USD)": round(float(last["price"]), 4),
                    "Var. 1H (%)": round(chg_1h, 2),
                    "Var. 24H (%)": round(chg_24h, 2),
                    "EMA 9": round(float(last["ema_9"]), 4),
                    "EMA 21": round(float(last["ema_21"]), 4),
                    "Spread EMA (%)": round(spread_ema, 2),
                    "RSI (14)": round(float(last["rsi_14"]), 2),
                    "Regime": last["signal"],
                }
            )
    return pd.DataFrame(rows)


# --- BARRA LATERAL INSTITUCIONAL ---
st.sidebar.markdown("### ⚙️ PARÂMETROS DO TERMINAL")
selected_label = st.sidebar.selectbox("Ativo Principal", list(ASSETS.keys()))
symbol, kraken_pair = ASSETS[selected_label]

tz_choice = st.sidebar.radio("Fuso Horário", ["Brasília (BRT)", "UTC"], horizontal=True)
vol_mode = st.sidebar.radio(
    "Modo do Painel de Volume",
    ["Delta Força Compra vs Venda", "Volume Total + Média 20"],
)

st.sidebar.markdown("---")
st.sidebar.markdown("### 🎯 NÍVEIS OPERACIONAIS & EXPANSÃO")
show_trade_levels = st.sidebar.checkbox("Plotar Entrada / SL / TP / Expansão", value=True)
entry_anchor = st.sidebar.radio(
    "Referência do Ponto de Entrada",
    ["Último Gatilho (Virada)", "Preço Atual (Mercado)"],
)
sl_mult = st.sidebar.slider("Multiplicador Stop Loss (ATR)", min_value=1.0, max_value=3.0, value=1.5, step=0.25)
tp_mult = st.sidebar.slider("Multiplicador Stop Gain (ATR)", min_value=2.0, max_value=6.0, value=3.0, step=0.5)
exp_mult = st.sidebar.slider("Projeção de Expansão (ATR)", min_value=3.0, max_value=8.0, value=4.85, step=0.25)

st.sidebar.markdown("---")
st.sidebar.markdown("### 📊 OVERLAYS TÉCNICOS")
show_ema50 = st.sidebar.checkbox("EMA 50 (Tendência Macro)", value=True)
show_vwap = st.sidebar.checkbox("VWAP Kraken (Liquidez)", value=True)
show_flips = st.sidebar.checkbox("Setas de Virada de Regime", value=True)

st.sidebar.markdown("---")
st.sidebar.markdown("### 🛡️ GESTÃO DE RISCO")
capital_usd = st.sidebar.number_input("Capital Alocado (USD)", min_value=100.0, value=5000.0, step=500.0)
risk_pct = st.sidebar.slider("Risco por Operação (%)", min_value=0.5, max_value=5.0, value=1.5, step=0.5)

st.sidebar.markdown("---")
if st.sidebar.button("🔄 Sincronizar Terminal", use_container_width=True):
    st.cache_data.clear()
    st.rerun()

# --- CARREGAMENTO DOS DADOS ---
df_full = load_institutional_ohlcv(kraken_pair)
df_db = load_supabase_signals(symbol, limit=5)

tz_offset_sec = -3 * 3600 if tz_choice == "Brasília (BRT)" else 0
df_full["chart_time"] = df_full["time"] + tz_offset_sec

latest = df_full.iloc[-1]
prev = df_full.iloc[-2]
current_price = float(latest["close"])
delta_1h = (current_price - float(prev["close"])) / float(prev["close"]) * 100
db_status = f"SUPABASE SYNC: {len(df_db)} REGISTROS" if not df_db.empty else "FEED DIRETO KRAKEN"

sig = latest["signal"]
is_short = sig == "VENDA"
side_label = "SHORT (VENDA)" if is_short else "LONG (COMPRA)"

flips_df = df_full[df_full["signal_flip"].isin(["COMPRA", "VENDA"])]
if entry_anchor == "Último Gatilho (Virada)" and not flips_df.empty:
    last_flip = flips_df.iloc[-1]
    entry_price = float(last_flip["close"])
    atr_ref = float(last_flip["atr_14"])
    is_short = last_flip["signal_flip"] == "VENDA"
    side_label = "SHORT (VENDA)" if is_short else "LONG (COMPRA)"
    entry_origin = f"Gatilho em {last_flip['candle_time'].strftime('%d/%m %H:%M')} UTC"
else:
    entry_price = current_price
    atr_ref = float(latest["atr_14"])
    entry_origin = "Execução a Mercado (Preço Atual)"

sl_dist = sl_mult * atr_ref
tp_dist = tp_mult * atr_ref
exp_dist = exp_mult * atr_ref

if is_short:
    sl_price = entry_price + sl_dist
    tp_price = entry_price - tp_dist
    exp_price = entry_price - exp_dist
    pts_since_entry = entry_price - current_price
    pts_to_tp = current_price - tp_price
    pts_to_exp = current_price - exp_price
else:
    sl_price = entry_price - sl_dist
    tp_price = entry_price + tp_dist
    exp_price = entry_price + exp_dist
    pts_since_entry = current_price - entry_price
    pts_to_tp = tp_price - current_price
    pts_to_exp = exp_price - current_price

pct_to_tp = (pts_to_tp / current_price) * 100
pct_to_exp = (pts_to_exp / current_price) * 100
pct_sl = (sl_dist / entry_price) * 100
rr_tp = tp_dist / sl_dist if sl_dist > 0 else 0.0
rr_exp = exp_dist / sl_dist if sl_dist > 0 else 0.0

st.markdown(
    f"""
    <div class="inst-header">
        <div>
            <div class="inst-title">QUANTUM DESK // TRADINGVIEW ENGINE + ORDER FLOW DELTA</div>
            <div class="inst-sub">PAINEL 1: PREÇO & PROJEÇÕES • PAINEL 2: FORÇA DE COMPRA VS. VENDA (DELTA) • PAINEL 3: RSI (14)</div>
        </div>
        <div class="inst-badge">● LIVE FEED | {db_status}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

delta_class = "kpi-delta-pos" if delta_1h >= 0 else "kpi-delta-neg"
run_class = "kpi-delta-pos" if pts_since_entry >= 0 else "kpi-delta-neg"
buy_p = float(latest["buy_pct"])
sell_p = float(latest["sell_pct"])
force_class = "kpi-delta-pos" if buy_p >= sell_p else "kpi-delta-neg"

c1, c2, c3, c4, c5, c6 = st.columns(6)
with c1:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{symbol} • PREÇO ATUAL</div>
            <div class="kpi-value">${current_price:,.4f}</div>
            <div class="{delta_class}">{delta_1h:+.2f}% (1H) | RSI {latest['rsi_14']:.1f}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with c2:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">FORÇA DE FLUXO (CANDLE 1H)</div>
            <div class="kpi-value">{buy_p:.0f}% C / {sell_p:.0f}% V</div>
            <div class="{force_class}">DELTA: {latest['vol_delta']:+,.2f} un.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with c3:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">ENTRADA ({side_label})</div>
            <div class="kpi-value" style="color:#38BDF8;">${entry_price:,.4f}</div>
            <div class="{run_class}">ANDOU: {pts_since_entry:+,.4f} pts</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with c4:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">STOP LOSS ({sl_mult}x ATR)</div>
            <div class="kpi-value" style="color:#EF4444;">${sl_price:,.4f}</div>
            <div class="kpi-delta-neg">RISCO: {sl_dist:,.4f} pts (-{pct_sl:.2f}%)</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with c5:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">STOP GAIN (R:R 1:{rr_tp:.1f})</div>
            <div class="kpi-value" style="color:#10B981;">${tp_price:,.4f}</div>
            <div class="kpi-delta-pos">FALTAM: {pts_to_tp:+,.4f} pts ({pct_to_tp:+.2f}%)</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with c6:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">EXPANSÃO (PROJ. 1:{rr_exp:.1f})</div>
            <div class="kpi-value" style="color:#F59E0B;">${exp_price:,.4f}</div>
            <div class="kpi-delta-gold">ATÉ EXPANSÃO: {pts_to_exp:+,.4f} pts ({pct_to_exp:+.2f}%)</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)

tab_chart, tab_scanner, tab_risk = st.tabs(
    ["📈 GRÁFICO TRADINGVIEW + FORÇA DE COMPRA/VENDA", "📡 SCANNER MULTI-ATIVOS (15 CRIPTOS)", "🛡️ CALCULADORA DE RISCO & SIZING"]
)

with tab_chart:
    candles_data = [
        {
            "time": int(row["chart_time"]),
            "open": round(float(row["open"]), 4),
            "high": round(float(row["high"]), 4),
            "low": round(float(row["low"]), 4),
            "close": round(float(row["close"]), 4),
        }
        for _, row in df_full.iterrows()
    ]

    ema9_data = [{"time": int(r["chart_time"]), "value": round(float(r["ema_9"]), 4)} for _, r in df_full.iterrows()]
    ema21_data = [{"time": int(r["chart_time"]), "value": round(float(r["ema_21"]), 4)} for _, r in df_full.iterrows()]
    ema50_data = [{"time": int(r["chart_time"]), "value": round(float(r["ema_50"]), 4)} for _, r in df_full.iterrows()]
    vwap_data = [{"time": int(r["chart_time"]), "value": round(float(r["vwap"]), 4)} for _, r in df_full.iterrows()]

    markers = []
    if show_flips:
        for _, r in df_full.iterrows():
            if r["signal_flip"] == "COMPRA":
                markers.append(
                    {
                        "time": int(r["chart_time"]),
                        "position": "belowBar",
                        "color": "#10B981",
                        "shape": "arrowUp",
                        "text": "COMPRA",
                    }
                )
            elif r["signal_flip"] == "VENDA":
                markers.append(
                    {
                        "time": int(r["chart_time"]),
                        "position": "aboveBar",
                        "color": "#EF4444",
                        "shape": "arrowDown",
                        "text": "VENDA",
                    }
                )

    price_lines = []
    if show_trade_levels:
        price_lines = [
            {
                "price": round(entry_price, 4),
                "color": "#38BDF8",
                "lineWidth": 2,
                "lineStyle": 2,
                "axisLabelVisible": True,
                "title": f"ENTRADA ({pts_since_entry:+.2f} pts)",
            },
            {
                "price": round(sl_price, 4),
                "color": "#EF4444",
                "lineWidth": 2,
                "lineStyle": 2,
                "axisLabelVisible": True,
                "title": f"STOP LOSS (-{sl_dist:.2f} pts)",
            },
            {
                "price": round(tp_price, 4),
                "color": "#10B981",
                "lineWidth": 2,
                "lineStyle": 2,
                "axisLabelVisible": True,
                "title": f"STOP GAIN ({pts_to_tp:+.2f} pts)",
            },
            {
                "price": round(exp_price, 4),
                "color": "#F59E0B",
                "lineWidth": 2,
                "lineStyle": 1,
                "axisLabelVisible": True,
                "title": f"EXPANSÃO ({pts_to_exp:+.2f} pts)",
            },
        ]

    main_series = [
        {
            "type": "Candlestick",
            "data": candles_data,
            "options": {
                "upColor": "#10B981",
                "downColor": "#EF4444",
                "borderVisible": False,
                "wickUpColor": "#10B981",
                "wickDownColor": "#EF4444",
                "priceFormat": {"type": "price", "precision": 4, "minMove": 0.0001},
            },
            "markers": markers,
            "priceLines": price_lines,
        },
        {
            "type": "Line",
            "data": ema9_data,
            "options": {"color": "#38BDF8", "lineWidth": 2, "title": "EMA 9", "priceLineVisible": False},
        },
        {
            "type": "Line",
            "data": ema21_data,
            "options": {"color": "#F59E0B", "lineWidth": 2, "title": "EMA 21", "priceLineVisible": False},
        },
    ]

    if show_ema50:
        main_series.append(
            {
                "type": "Line",
                "data": ema50_data,
                "options": {"color": "#A855F7", "lineWidth": 2, "title": "EMA 50", "priceLineVisible": False},
            }
        )
    if show_vwap:
        main_series.append(
            {
                "type": "Line",
                "data": vwap_data,
                "options": {"color": "#94A3B8", "lineWidth": 1, "lineStyle": 2, "title": "VWAP", "priceLineVisible": False},
            }
        )

    if vol_mode == "Delta Força Compra vs Venda":
        delta_bars = [
            {
                "time": int(r["chart_time"]),
                "value": round(float(r["vol_delta"]), 4),
                "color": "#10B981" if r["vol_delta"] >= 0 else "#EF4444",
            }
            for _, r in df_full.iterrows()
        ]
        cum_delta = df_full["vol_delta"].rolling(14, min_periods=1).mean()
        delta_trend = [
            {"time": int(r["chart_time"]), "value": round(float(val), 4)}
            for (_, r), val in zip(df_full.iterrows(), cum_delta)
        ]
        volume_series = [
            {
                "type": "Histogram",
                "data": delta_bars,
                "options": {
                    "title": "DELTA COMPRA/VENDA",
                    "priceFormat": {"type": "volume"},
                },
                "priceLines": [
                    {
                        "price": 0,
                        "color": "rgba(226, 232, 240, 0.35)",
                        "lineWidth": 1,
                        "lineStyle": 2,
                        "axisLabelVisible": False,
                        "title": "EQUILÍBRIO",
                    }
                ],
            },
            {
                "type": "Line",
                "data": delta_trend,
                "options": {
                    "color": "#F59E0B",
                    "lineWidth": 2,
                    "title": "FLUXO LÍQUIDO (14H)",
                    "priceLineVisible": False,
                },
            },
        ]
    else:
        total_bars = [
            {
                "time": int(r["chart_time"]),
                "value": round(float(r["volume"]), 4),
                "color": "rgba(16, 185, 129, 0.75)" if r["buy_pct"] >= 50 else "rgba(239, 68, 68, 0.75)",
            }
            for _, r in df_full.iterrows()
        ]
        vol_ma_line = [
            {"time": int(r["chart_time"]), "value": round(float(r["vol_ma20"]), 4)}
            for _, r in df_full.iterrows()
        ]
        volume_series = [
            {
                "type": "Histogram",
                "data": total_bars,
                "options": {"title": "VOLUME", "priceFormat": {"type": "volume"}},
            },
            {
                "type": "Line",
                "data": vol_ma_line,
                "options": {"color": "#F59E0B", "lineWidth": 2, "title": "MÉDIA VOL 20", "priceLineVisible": False},
            },
        ]

    rsi_data = [{"time": int(r["chart_time"]), "value": round(float(r["rsi_14"]), 2)} for _, r in df_full.iterrows()]
    rsi_series = [
        {
            "type": "Line",
            "data": rsi_data,
            "options": {"color": "#38BDF8", "lineWidth": 2, "title": "RSI 14"},
            "priceLines": [
                {"price": 70, "color": "rgba(239, 68, 68, 0.7)", "lineWidth": 1, "lineStyle": 2, "axisLabelVisible": True, "title": "OB 70"},
                {"price": 30, "color": "rgba(16, 185, 129, 0.7)", "lineWidth": 1, "lineStyle": 2, "axisLabelVisible": True, "title": "OS 30"},
            ],
        }
    ]

    base_layout = {
        "background": {"type": "solid", "color": "#0F131C"},
        "textColor": "#94A3B8",
        "fontFamily": "JetBrains Mono, monospace",
    }
    base_grid = {
        "vertLines": {"color": "#1A2234"},
        "horzLines": {"color": "#1A2234"},
    }
    base_time = {
        "borderColor": "#232C42",
        "timeVisible": True,
        "secondsVisible": False,
        "rightOffset": 14,
    }

    chart_options_main = {
        "height": 440,
        "layout": base_layout,
        "grid": base_grid,
        "crosshair": {"mode": 0},
        "rightPriceScale": {
            "borderColor": "#232C42",
            "autoScale": True,
            "scaleMargins": {"top": 0.10, "bottom": 0.10},
        },
        "timeScale": base_time,
        "handleScroll": {"mouseWheel": True, "pressedMouseMove": True},
        "handleScale": {"axisPressedMouseMove": True, "mouseWheel": True, "pinch": True},
    }

    chart_options_vol = {
        "height": 155,
        "layout": base_layout,
        "grid": base_grid,
        "rightPriceScale": {
            "borderColor": "#232C42",
            "autoScale": True,
            "scaleMargins": {"top": 0.12, "bottom": 0.12},
        },
        "timeScale": base_time,
    }

    chart_options_rsi = {
        "height": 140,
        "layout": base_layout,
        "grid": base_grid,
        "rightPriceScale": {
            "borderColor": "#232C42",
            "autoScale": True,
        },
        "timeScale": base_time,
    }

    renderLightweightCharts(
        [
            {"chart": chart_options_main, "series": main_series},
            {"chart": chart_options_vol, "series": volume_series},
            {"chart": chart_options_rsi, "series": rsi_series},
        ],
        key=f"tv_3pane_{symbol}_{tz_choice}_{vol_mode}_{show_trade_levels}_{sl_mult}_{tp_mult}_{exp_mult}_{entry_anchor}",
    )

with tab_scanner:
    st.markdown("#### 📡 MATRIZ DE MONITORAMENTO EM TEMPO REAL (15 CRIPTOS)")
    df_scan = build_scanner_table()
    if df_scan.empty:
        st.info("Executa o workflow 'Atualizar Sinais Cripto' no GitHub Actions para popular todas as 15 criptomoedas.")
    else:
        col_f1, col_f2 = st.columns([1, 3])
        with col_f1:
            filter_sig = st.selectbox("Filtrar Regime", ["TODOS", "COMPRA", "VENDA", "NEUTRO"])
        if filter_sig != "TODOS":
            df_scan = df_scan[df_scan["Regime"] == filter_sig]

        def highlight_regime(val):
            if val == "COMPRA":
                return "color: #10B981; font-weight: bold;"
            if val == "VENDA":
                return "color: #EF4444; font-weight: bold;"
            return "color: #F59E0B; font-weight: bold;"

        styled = df_scan.style.map(highlight_regime, subset=["Regime"])
        st.dataframe(styled, use_container_width=True, hide_index=True, height=540)

with tab_risk:
    st.markdown(f"#### 🛡️ RESUMO DE EXECUÇÃO & SIZING — {selected_label} ({entry_origin})")
    risk_usd = capital_usd * (risk_pct / 100.0)
    qty_units = risk_usd / sl_dist if sl_dist > 0 else 0.0
    position_notional = qty_units * entry_price
    profit_tp_usd = qty_units * tp_dist
    profit_exp_usd = qty_units * exp_dist
    leverage_req = position_notional / capital_usd if capital_usd > 0 else 0.0

    dir_color = "#EF4444" if is_short else "#10B981"
    dir_arrow = "▼" if is_short else "▲"
    sl_dir_arrow = "▲" if is_short else "▼"
    tp_dir_arrow = "▼" if is_short else "▲"

    r1, r2, r3, r4 = st.columns(4)
    with r1:
        st.markdown(
            f"""
            <div class="kpi-card" style="border-left: 3px solid {dir_color};">
                <div class="kpi-label">DIREÇÃO & ENTRADA</div>
                <div class="kpi-value" style="color:{dir_color};">{dir_arrow} {side_label}</div>
                <div style="font-family:'JetBrains Mono',monospace; font-size:0.80rem; color:{dir_color}; margin-top:4px;">
                    {dir_arrow} Entrada: ${entry_price:,.4f}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with r2:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">STOP LOSS (RISCO MÁX)</div>
                <div class="kpi-value">${sl_price:,.4f}</div>
                <div class="kpi-delta-neg">{sl_dir_arrow} -${risk_usd:,.2f} (-{sl_dist:,.4f} pts)</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with r3:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">STOP GAIN (ALVO 1)</div>
                <div class="kpi-value">${tp_price:,.4f}</div>
                <div class="kpi-delta-pos">{tp_dir_arrow} +${profit_tp_usd:,.2f} ({pts_to_tp:+,.4f} pts)</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with r4:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">EXPANSÃO (ALVO 2)</div>
                <div class="kpi-value">${exp_price:,.4f}</div>
                <div class="kpi-delta-gold">{tp_dir_arrow} +${profit_exp_usd:,.2f} ({pts_to_exp:+,.4f} pts)</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
    st.info(
        f"**Tamanho Recomendado da Posição:** `{qty_units:,.4f}` unidades de `{symbol}` | "
        f"**Exposição Total:** `${position_notional:,.2f} USD` | "
        f"**Alavancagem Efetiva:** `{leverage_req:.2f}x` sobre a banca de `${capital_usd:,.2f} USD` "
        f"(Risco máximo de **${risk_usd:,.2f} USD** no Stop Loss)."
    )
