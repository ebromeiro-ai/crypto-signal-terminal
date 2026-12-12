import logging
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st
from plotly.subplots import make_subplots


# ============================================================
# CONFIGURAÇÃO
# ============================================================

st.set_page_config(
    page_title="Crypto Signal Terminal",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

ASSETS = {
    "Bitcoin": "BTC/USD",
    "Ethereum": "ETH/USD",
}

TIMEFRAME = "1h"
BR_TZ = ZoneInfo("America/Sao_Paulo")

# O timestamp representa o início de um candle de 1 hora.
# A margem adicional tolera algum atraso na coleta agendada.
MAX_CANDLE_AGE = pd.Timedelta(hours=2, minutes=15)


# ============================================================
# ESTILO
# ============================================================

st.markdown(
    """
    <style>
        .block-container {
            padding-top: 2rem;
            padding-bottom: 2rem;
        }

        div[data-testid="stMetric"] {
            background-color: rgba(128, 128, 128, 0.08);
            border: 1px solid rgba(128, 128, 128, 0.2);
            padding: 16px;
            border-radius: 10px;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# DADOS
# ============================================================

def validate_secrets() -> tuple[str, str]:
    """Valida e retorna as credenciais obrigatórias do Supabase."""
    required_keys = ["SUPABASE_URL", "SUPABASE_ANON_KEY"]
    missing = [key for key in required_keys if key not in st.secrets or not st.secrets[key]]

    if missing:
        raise KeyError(
            f"Chaves ausentes em st.secrets: {', '.join(missing)}"
        )

    supabase_url = str(st.secrets["SUPABASE_URL"]).rstrip("/")
    anon_key = str(st.secrets["SUPABASE_ANON_KEY"])
    return supabase_url, anon_key


@st.cache_data(ttl=60, show_spinner=False)
def load_signals(symbol: str) -> pd.DataFrame:
    """Carrega até 500 registros do ativo selecionado."""

    supabase_url, anon_key = validate_secrets()

    response = requests.get(
        f"{supabase_url}/rest/v1/crypto_signals",
        headers={
            "apikey": anon_key,
            "Authorization": f"Bearer {anon_key}",
        },
        params={
            "select": (
                "symbol,timeframe,candle_time,price,"
                "ema_9,ema_21,rsi_14,signal,created_at"
            ),
            "symbol": f"eq.{symbol}",
            "timeframe": f"eq.{TIMEFRAME}",
            "order": "candle_time.desc",
            "limit": 500,
        },
        timeout=30,
    )

    response.raise_for_status()

    df = pd.DataFrame(response.json())

    if df.empty:
        return df

    df["candle_time"] = pd.to_datetime(
        df["candle_time"],
        utc=True,
        errors="coerce",
    )

    df["created_at"] = pd.to_datetime(
        df["created_at"],
        utc=True,
        errors="coerce",
    )

    for column in ["price", "ema_9", "ema_21", "rsi_14"]:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    df = df.dropna(
        subset=["candle_time", "price", "ema_9", "ema_21", "rsi_14"]
    )

    df = df.sort_values("candle_time").reset_index(drop=True)
    df["candle_time_brt"] = df["candle_time"].dt.tz_convert(BR_TZ)
    return df


def signal_label(signal: str) -> str:
    labels = {
        "COMPRA": "🟢 COMPRA",
        "VENDA": "🔴 VENDA",
        "NEUTRO": "⚪ NEUTRO",
    }
    return labels.get(signal, f"⚠️ {signal}")


def insert_time_gaps(df: pd.DataFrame, max_gap: pd.Timedelta = pd.Timedelta(hours=1, minutes=5)) -> pd.DataFrame:
    """Insere quebras (NaN) onde há lacunas de coleta para evitar linhas enganosas no gráfico."""
    if len(df) < 2:
        return df

    rows = []
    for i in range(len(df)):
        if i > 0:
            diff = df.loc[i, "candle_time"] - df.loc[i - 1, "candle_time"]
            if diff > max_gap:
                gap_row = {col: None for col in df.columns}
                gap_row["candle_time"] = df.loc[i - 1, "candle_time"] + pd.Timedelta(minutes=30)
                gap_row["candle_time_brt"] = df.loc[i - 1, "candle_time_brt"] + pd.Timedelta(minutes=30)
                rows.append(gap_row)
        rows.append(df.iloc[i].to_dict())

    return pd.DataFrame(rows)


def build_chart(df: pd.DataFrame, symbol: str, time_col: str, tz_label: str) -> go.Figure:
    """Cria gráficos dos registros coletados pela plataforma."""

    chart_df = insert_time_gaps(df)

    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.08,
        row_heights=[0.70, 0.30],
        subplot_titles=(
            f"{symbol} — preço de fechamento e médias móveis ({tz_label})",
            "RSI 14",
        ),
    )

    # Preço e médias móveis.
    for column, name, color in [
        ("price", "Fechamento", "#e6edf3"),
        ("ema_9", "EMA 9", "#00c2ff"),
        ("ema_21", "EMA 21", "#ffb020"),
    ]:
        fig.add_trace(
            go.Scatter(
                x=chart_df[time_col],
                y=chart_df[column],
                name=name,
                mode="lines",
                connectgaps=False,
                line=dict(color=color, width=2),
            ),
            row=1,
            col=1,
        )

    # Marca os eventos de sinal nos pontos registrados.
    for signal, color, marker in [
        ("COMPRA", "#00d18f", "triangle-up"),
        ("VENDA", "#ff5263", "triangle-down"),
    ]:
        events = df[df["signal"] == signal]

        if not events.empty:
            fig.add_trace(
                go.Scatter(
                    x=events[time_col],
                    y=events["price"],
                    name=signal,
                    mode="markers",
                    marker=dict(
                        color=color,
                        size=11,
                        symbol=marker,
                    ),
                ),
                row=1,
                col=1,
            )

    # RSI.
    fig.add_trace(
        go.Scatter(
            x=chart_df[time_col],
            y=chart_df["rsi_14"],
            name="RSI 14",
            mode="lines",
            connectgaps=False,
            line=dict(color="#b58cff", width=2),
        ),
        row=2,
        col=1,
    )

    for level in [30, 50, 70]:
        fig.add_hline(
            y=level,
            line_dash="dot",
            line_color="gray",
            opacity=0.6,
            row=2,
            col=1,
        )

    fig.update_yaxes(
        title_text="USD",
        row=1,
        col=1,
    )

    fig.update_yaxes(
        title_text="RSI",
        range=[0, 100],
        row=2,
        col=1,
    )

    fig.update_layout(
        template="plotly_dark",
        height=700,
        hovermode="x unified",
        margin=dict(l=20, r=20, t=70, b=20),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
        ),
    )

    return fig


# ============================================================
# BARRA LATERAL
# ============================================================

with st.sidebar:
    st.title("📊 Crypto Terminal")
    st.caption("Monitor de sinais • versão inicial")

    asset_name = st.selectbox(
        "Ativo",
        options=list(ASSETS.keys()),
    )

    symbol = ASSETS[asset_name]

    tz_option = st.radio(
        "Fuso horário",
        options=["Brasília (BRT)", "UTC"],
        horizontal=True,
    )

    st.write("**Mercado:** USD")
    st.write("**Intervalo:** 1 hora")
    st.write("**Fonte:** Kraken")

    if st.button("🔄 Atualizar dados", width="stretch"):
        load_signals.clear()
        st.rerun()

    st.divider()

    st.caption(
        "Estratégia experimental baseada em cruzamento "
        "de médias móveis e filtro RSI."
    )


# ============================================================
# CARREGAMENTO
# ============================================================

st.title("Crypto Signal Terminal")
st.caption("Monitoramento de sinais e indicadores de criptomoedas")

try:
    with st.spinner("Carregando dados..."):
        df = load_signals(symbol)

except KeyError as exc:
    logging.exception("Configuração ausente no Supabase")
    st.error(
        f"Erro de configuração: {exc}. "
        "Verifique o arquivo .streamlit/secrets.toml."
    )
    st.stop()

except Exception:
    logging.exception("Falha ao carregar sinais do Supabase")
    st.error(
        "Não foi possível carregar os dados. "
        "Verifique a conexão com o Supabase e os logs da aplicação."
    )
    st.stop()

if df.empty:
    st.info(
        "Ainda não há registros para este ativo. "
        "Execute o gerador de sinais primeiro."
    )
    st.stop()


# ============================================================
# STATUS E MÉTRICAS
# ============================================================

latest = df.iloc[-1]
now = pd.Timestamp.now(tz="UTC")
age = now - latest["candle_time"]

if age < pd.Timedelta(0):
    st.warning(
        "O horário do último candle está no futuro. "
        "Verifique os dados e o relógio do sistema."
    )
elif age > MAX_CANDLE_AGE:
    st.error(
        "Dados possivelmente desatualizados. "
        "Verifique o GitHub Actions e a coleta de preços."
    )
else:
    st.success("Dados recentes disponíveis.")

if tz_option == "Brasília (BRT)":
    time_col = "candle_time_brt"
    tz_label = "BRT"
    formatted_last_time = latest["candle_time_brt"].strftime("%d/%m/%Y %H:%M BRT")
else:
    time_col = "candle_time"
    tz_label = "UTC"
    formatted_last_time = latest["candle_time"].strftime("%d/%m/%Y %H:%M UTC")

st.caption(
    f"Início do último candle registrado: {formatted_last_time} | "
    "Cada candle representa uma hora."
)

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        label=f"{symbol} • último fechamento",
        value=f"US$ {latest['price']:,.2f}",
    )

with col2:
    st.metric(
        label="Último sinal",
        value=signal_label(latest["signal"]),
    )

with col3:
    st.metric(
        label="RSI 14",
        value=f"{latest['rsi_14']:.2f}",
    )

with col4:
    trend = (
        "EMA 9 acima da EMA 21"
        if latest["ema_9"] > latest["ema_21"]
        else "EMA 9 abaixo ou igual à EMA 21"
    )

    st.metric(
        label="Posição das médias",
        value="Alta" if latest["ema_9"] > latest["ema_21"] else "Baixa / igual",
        help=trend,
    )


# ============================================================
# GRÁFICOS
# ============================================================

st.subheader(f"Análise de mercado — {asset_name}")

st.plotly_chart(
    build_chart(df, symbol, time_col, tz_label),
    width="stretch",
)

st.caption(
    "O gráfico mostra apenas os candles coletados e armazenados pela plataforma. "
    "Interrupções nas linhas indicam lacunas onde a execução agendada falhou."
)


# ============================================================
# HISTÓRICO
# ============================================================

st.subheader("Histórico de sinais")

history = (
    df[
        [
            time_col,
            "symbol",
            "price",
            "ema_9",
            "ema_21",
            "rsi_14",
            "signal",
        ]
    ]
    .sort_values(time_col, ascending=False)
    .copy()
)

time_col_header = f"Candle ({tz_label})"

history.columns = [
    time_col_header,
    "Ativo",
    "Fechamento USD",
    "EMA 9",
    "EMA 21",
    "RSI 14",
    "Sinal",
]

st.dataframe(
    history,
    width="stretch",
    hide_index=True,
    column_config={
        time_col_header: st.column_config.DatetimeColumn(
            format="DD/MM/YYYY HH:mm",
        ),
        "Fechamento USD": st.column_config.NumberColumn(format="%.2f"),
        "EMA 9": st.column_config.NumberColumn(format="%.2f"),
        "EMA 21": st.column_config.NumberColumn(format="%.2f"),
        "RSI 14": st.column_config.NumberColumn(format="%.2f"),
    },
)

csv_data = history.to_csv(index=False).encode("utf-8")

st.download_button(
    label="⬇️ Baixar histórico em CSV",
    data=csv_data,
    file_name=f"{symbol.replace('/', '_')}_signals_{tz_label.lower()}.csv",
    mime="text/csv",
)

st.divider()

with st.expander("Como os sinais são calculados"):
    st.markdown(
        """
- **Compra:** EMA 9 cruza acima da EMA 21, com RSI entre 50 e 70.
- **Venda:** EMA 9 cruza abaixo da EMA 21, com RSI entre 30 e 50.
- **Neutro:** nenhuma das condições anteriores ocorre.

O cálculo utiliza o último candle fechado disponível. O sinal identifica um evento de cruzamento e não garante continuidade da tendência.
        """
    )

st.caption(
    "Uso educacional e informativo. Não constitui recomendação "
    "de investimento nem garantia de resultado."
)