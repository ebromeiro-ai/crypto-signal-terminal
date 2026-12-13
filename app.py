import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import requests
import streamlit as st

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
        padding-top: 1.1rem;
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
        padding: 12px 18px;
        margin-bottom: 12px;
    }
    .inst-title {
        font-family: 'JetBrains Mono', monospace;
        font-size: 1.15rem;
        font-weight: 700;
        letter-spacing: 0.06em;
        color: #F8FAFC;
    }
    .inst-sub {
        font-size: 0.78rem;
        color: #94A3B8;
        margin-top: 2px;
    }
    .inst-badge {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.75rem;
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
        padding: 12px 14px;
        height: 100%;
    }
    .kpi-label {
        font-size: 0.70rem;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: #8A99B5;
        margin-bottom: 5px;
    }
    .kpi-value {
        font-family: 'JetBrains Mono', monospace;
        font-size: 1.32rem;
        font-weight: 700;
        color: #F8FAFC;
    }
    .kpi-delta-pos {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.78rem;
        color: #10B981;
        margin-top: 4px;
    }
    .kpi-delta-neg {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.78rem;
        color: #EF4444;
        margin-top: 4px;
    }
    .kpi-delta-gold {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.78rem;
        color: #F59E0B;
        margin-top: 4px;
    }
    .kpi-delta-neu {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.78rem;
        color: #94A3B8;
        margin-top: 4px;
    }
    .sig-buy { color: #10B981; font-weight: 700; }
    .sig-sell { color: #EF4444; font-weight: 700; }
    .sig-neu { color: #F59E0B; font-weight: 700; }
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
    df["candle_time"] = pd.to_datetime(df["time"], unit="s", utc=True)
    for col in ["open", "high", "low", "close", "vwap", "volume"]:
        df[col] = df[col].astype(float)
    df = df.sort_values("candle_time").reset_index(drop=True)

    # Médias Institucionais & Bandas de Bollinger
    df["ema_9"] = df["close"].ewm(span=9, adjust=False).mean()
    df["ema_21"] = df["close"].ewm(span=21, adjust=False).mean()
    df["ema_50"] = df["close"].ewm(span=50, adjust=False).mean()
    df["bb_mid"] = df["close"].rolling(20).mean()
    bb_std = df["close"].rolling(20).std()
    df["bb_upper"] = df["bb_mid"] + 2 * bb_std
    df["bb_lower"] = df["bb_mid"] - 2 * bb_std

    # RSI 14 & MACD (12, 26, 9)
    df["rsi_14"] = compute_rsi(df["close"], 14)
    ema12 = df["close"].ewm(span=12, adjust=False).mean()
    ema26 = df["close"].ewm(span=26, adjust=False).mean()
    df["macd"] = ema12 - ema26
    df["macd_signal"] = df["macd"].ewm(span=9, adjust=False).mean()
    df["macd_hist"] = df["macd"] - df["macd_signal"]

    # ATR 14 (Volatilidade Institucional)
    tr1 = df["high"] - df["low"]
    tr2 = (df["high"] - df["close"].shift(1)).abs()
    tr3 = (df["low"] - df["close"].shift(1)).abs()
    df["atr_14"] = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1).ewm(alpha=1 / 14, adjust=False).mean()

    def classify(row):
        if row["ema_9"] > row["ema_21"] and row["rsi_14"] < 70:
            return "COMPRA"
        if row["ema_9"] < row["ema_21"] and row["rsi_14"] > 30:
            return "VENDA"
        return "NEUTRO"

    df["signal"] = df.apply(classify, axis=1)
    df["signal_flip"] = df["signal"].where(df["signal"] != df["signal"].shift(1), None)
    return df.tail(160).reset_index(drop=True)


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
candles_view = st.sidebar.slider("Janela de Candles (1H)", min_value=30, max_value=160, value=80)
oscillator_mode = st.sidebar.selectbox("Oscilador Inferior", ["RSI (14) + Bandas", "MACD (12, 26, 9)"])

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
show_bb = st.sidebar.checkbox("Bandas de Bollinger (20, 2)", value=False)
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

df = df_full.tail(candles_view).copy()
if tz_choice == "Brasília (BRT)":
    df["display_time"] = df["candle_time"].dt.tz_convert("America/Sao_Paulo")
    tz_tag = "BRT"
else:
    df["display_time"] = df["candle_time"]
    tz_tag = "UTC"

latest = df.iloc[-1]
prev = df.iloc[-2]
current_price = float(latest["close"])
delta_1h = (current_price - float(prev["close"])) / float(prev["close"]) * 100
db_status = f"SUPABASE SYNC: {len(df_db)} REGISTROS" if not df_db.empty else "FEED DIRETO KRAKEN"

# --- CÁLCULO DO PONTO DE ENTRADA, STOP LOSS, STOP GAIN E EXPANSÃO ---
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
exp_dist = exp_mult * atr_ref  # Projeção de Expansão (ex: ~161.8% do alvo)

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

# --- CABEÇALHO SUPERIOR ---
st.markdown(
    f"""
    <div class="inst-header">
        <div>
            <div class="inst-title">QUANTUM DESK // TERMINAL INSTITUCIONAL CRIPTO</div>
            <div class="inst-sub">DICA DE ZOOM: ARRASTE NO GRÁFICO PARA APROXIMAR • SCROLL DO RATO PARA ZOOM • DUPLO CLIQUE PARA RESETAR</div>
        </div>
        <div class="inst-badge">● LIVE FEED | {db_status}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- 6 CARDS KPI: PREÇO + ENTRADA + STOP LOSS + STOP GAIN + EXPANSÃO + PONTOS ATÉ PROJEÇÃO ---
sig_class = "sig-sell" if is_short else "sig-buy"
delta_class = "kpi-delta-pos" if delta_1h >= 0 else "kpi-delta-neg"
run_class = "kpi-delta-pos" if pts_since_entry >= 0 else "kpi-delta-neg"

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
            <div class="kpi-label">PONTO DE ENTRADA ({side_label})</div>
            <div class="kpi-value" style="color:#38BDF8;">${entry_price:,.4f}</div>
            <div class="{run_class}">ANDOU: {pts_since_entry:+,.4f} pts</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with c3:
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
with c4:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">STOP GAIN (ALVO R:R 1:{rr_tp:.1f})</div>
            <div class="kpi-value" style="color:#10B981;">${tp_price:,.4f}</div>
            <div class="kpi-delta-pos">FALTAM: {pts_to_tp:+,.4f} pts ({pct_to_tp:+.2f}%)</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with c5:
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
with c6:
    total_proj_pts = abs(exp_price - entry_price)
    total_proj_pct = (total_proj_pts / entry_price) * 100
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">AMPLITUDE TOTAL PROJEÇÃO</div>
            <div class="kpi-value">{total_proj_pts:,.4f} pts</div>
            <div class="kpi-delta-neu">ALVO TOTAL: +{total_proj_pct:.2f}% DA ENTRADA</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

# --- ABAS DO TERMINAL ---
tab_chart, tab_scanner, tab_risk = st.tabs(
    ["📈 GRÁFICO INSTITUCIONAL (ZOOM + PROJEÇÕES)", "📡 SCANNER MULTI-ATIVOS (15 CRIPTOS)", "🛡️ CALCULADORA DE RISCO & SIZING"]
)

with tab_chart:
    fig = make_subplots(
        rows=3,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.03,
        row_heights=[0.64, 0.15, 0.21],
    )

    # 1. Candlesticks OHLC
    fig.add_trace(
        go.Candlestick(
            x=df["display_time"],
            open=df["open"],
            high=df["high"],
            low=df["low"],
            close=df["close"],
            name="OHLC",
            increasing_line_color="#10B981",
            increasing_fillcolor="#10B981",
            decreasing_line_color="#EF4444",
            decreasing_fillcolor="#EF4444",
        ),
        row=1,
        col=1,
    )

    # Médias Móveis
    fig.add_trace(
        go.Scatter(x=df["display_time"], y=df["ema_9"], name="EMA 9", line=dict(color="#38BDF8", width=1.4)),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(x=df["display_time"], y=df["ema_21"], name="EMA 21", line=dict(color="#F59E0B", width=1.4)),
        row=1,
        col=1,
    )
    if show_ema50:
        fig.add_trace(
            go.Scatter(x=df["display_time"], y=df["ema_50"], name="EMA 50", line=dict(color="#A855F7", width=1.5)),
            row=1,
            col=1,
        )
    if show_vwap:
        fig.add_trace(
            go.Scatter(
                x=df["display_time"],
                y=df["vwap"],
                name="VWAP",
                line=dict(color="#94A3B8", width=1.2, dash="dot"),
            ),
            row=1,
            col=1,
        )
    if show_bb:
        fig.add_trace(
            go.Scatter(
                x=df["display_time"],
                y=df["bb_upper"],
                name="BB Sup",
                line=dict(color="rgba(148, 163, 184, 0.4)", width=1),
            ),
            row=1,
            col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=df["display_time"],
                y=df["bb_lower"],
                name="BB Inf",
                fill="tonexty",
                fillcolor="rgba(56, 189, 248, 0.05)",
                line=dict(color="rgba(148, 163, 184, 0.4)", width=1),
            ),
            row=1,
            col=1,
        )

    # --- LINHAS DE ENTRADA, STOP LOSS, STOP GAIN E EXPANSÃO NO GRÁFICO ---
    if show_trade_levels:
        x_start = df["display_time"].iloc[0]
        x_end = df["display_time"].iloc[-1]

        levels = [
            (
                entry_price,
                "#38BDF8",
                "dash",
                f"ENTRADA: ${entry_price:,.4f}",
            ),
            (
                sl_price,
                "#EF4444",
                "dashdot",
                f"STOP LOSS: ${sl_price:,.4f} (-{sl_dist:,.4f} pts)",
            ),
            (
                tp_price,
                "#10B981",
                "dash",
                f"STOP GAIN: ${tp_price:,.4f} ({pts_to_tp:+,.4f} pts restantes)",
            ),
            (
                exp_price,
                "#F59E0B",
                "dot",
                f"EXPANSÃO: ${exp_price:,.4f} ({pts_to_exp:+,.4f} pts até alvo)",
            ),
        ]

        for lvl_price, lvl_color, lvl_dash, lvl_label in levels:
            fig.add_trace(
                go.Scatter(
                    x=[x_start, x_end],
                    y=[lvl_price, lvl_price],
                    mode="lines",
                    name=lvl_label,
                    line=dict(color=lvl_color, width=1.6, dash=lvl_dash),
                ),
                row=1,
                col=1,
            )
            fig.add_annotation(
                x=x_end,
                y=lvl_price,
                text=f"  {lvl_label}",
                showarrow=False,
                xanchor="left",
                font=dict(color=lvl_color, size=10, family="JetBrains Mono"),
                bgcolor="rgba(11, 14, 20, 0.85)",
                row=1,
                col=1,
            )

    # Setas apenas nas viradas de regime
    if show_flips:
        flips_buy = df[df["signal_flip"] == "COMPRA"]
        flips_sell = df[df["signal_flip"] == "VENDA"]
        fig.add_trace(
            go.Scatter(
                x=flips_buy["display_time"],
                y=flips_buy["low"] * 0.996,
                mode="markers+text",
                text=["COMPRA"] * len(flips_buy),
                textposition="bottom center",
                textfont=dict(color="#10B981", size=10, family="JetBrains Mono"),
                name="Gatilho COMPRA",
                marker=dict(symbol="triangle-up", size=11, color="#10B981"),
            ),
            row=1,
            col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=flips_sell["display_time"],
                y=flips_sell["high"] * 1.004,
                mode="markers+text",
                text=["VENDA"] * len(flips_sell),
                textposition="top center",
                textfont=dict(color="#EF4444", size=10, family="JetBrains Mono"),
                name="Gatilho VENDA",
                marker=dict(symbol="triangle-down", size=11, color="#EF4444"),
            ),
            row=1,
            col=1,
        )

    # 2. Volume Direcional
    vol_colors = ["#10B981" if c >= o else "#EF4444" for c, o in zip(df["close"], df["open"])]
    fig.add_trace(
        go.Bar(
            x=df["display_time"],
            y=df["volume"],
            name="Volume",
            marker_color=vol_colors,
            opacity=0.75,
        ),
        row=2,
        col=1,
    )

    # 3. Oscilador Inferior (RSI ou MACD)
    if oscillator_mode == "RSI (14) + Bandas":
        fig.add_trace(
            go.Scatter(
                x=df["display_time"],
                y=df["rsi_14"],
                name="RSI 14",
                line=dict(color="#38BDF8", width=1.8),
            ),
            row=3,
            col=1,
        )
        fig.add_hline(y=70, line_dash="dash", line_color="rgba(239,68,68,0.6)", row=3, col=1)
        fig.add_hline(y=30, line_dash="dash", line_color="rgba(16,185,129,0.6)", row=3, col=1)
        fig.update_yaxes(title_text="RSI (14)", range=[0, 100], row=3, col=1)
    else:
        hist_colors = ["#10B981" if h >= 0 else "#EF4444" for h in df["macd_hist"]]
        fig.add_trace(
            go.Bar(x=df["display_time"], y=df["macd_hist"], name="Hist MACD", marker_color=hist_colors, opacity=0.7),
            row=3,
            col=1,
        )
        fig.add_trace(
            go.Scatter(x=df["display_time"], y=df["macd"], name="MACD", line=dict(color="#38BDF8", width=1.5)),
            row=3,
            col=1,
        )
        fig.add_trace(
            go.Scatter(x=df["display_time"], y=df["macd_signal"], name="Sinal MACD", line=dict(color="#F59E0B", width=1.5)),
            row=3,
            col=1,
        )
        fig.update_yaxes(title_text="MACD", row=3, col=1)

    # Configuração de ZOOM FLUIDO (Drag to Zoom + Scroll Zoom + Double-click Reset)
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#0B0E14",
        plot_bgcolor="#0F131C",
        height=760,
        dragmode="zoom",
        hovermode="closest",
        xaxis_rangeslider_visible=False,
        margin=dict(l=15, r=210, t=40, b=15),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.01,
            xanchor="left",
            x=0,
            font=dict(family="JetBrains Mono", size=10),
        ),
    )
    fig.update_xaxes(showgrid=True, gridcolor="#1A2234", fixedrange=False)
    fig.update_yaxes(showgrid=True, gridcolor="#1A2234", side="right", fixedrange=False)
    fig.update_yaxes(title_text="Preço (USD)", row=1, col=1)
    fig.update_yaxes(title_text="Volume", row=2, col=1)

    plotly_config = {
        "scrollZoom": True,
        "displayModeBar": True,
        "displaylogo": False,
        "modeBarButtonsToAdd": ["drawline", "eraseshape"],
    }
    st.plotly_chart(fig, use_container_width=True, config=plotly_config)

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

    r1, r2, r3, r4 = st.columns(4)
    r1.metric("Direção & Entrada", f"{side_label}", f"Entrada: ${entry_price:,.4f}")
    r2.metric("Stop Loss (Risco Máx)", f"${sl_price:,.4f}", f"-${risk_usd:,.2f} (-{sl_dist:,.4f} pts)")
    r3.metric("Stop Gain (Alvo 1)", f"${tp_price:,.4f}", f"+${profit_tp_usd:,.2f} ({pts_to_tp:+,.4f} pts)")
    r4.metric("Expansão (Alvo 2)", f"${exp_price:,.4f}", f"+${profit_exp_usd:,.2f} ({pts_to_exp:+,.4f} pts)")

    st.info(
        f"**Tamanho Recomendado da Posição:** `{qty_units:,.4f}` unidades de `{symbol}` "
        f"(Exposição total de **${position_notional:,.2f} USD** para arriscar exatamente **${risk_usd:,.2f} USD**)."
    )
