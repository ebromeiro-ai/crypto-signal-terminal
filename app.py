import os
import time
from datetime import datetime, timezone
import pandas as pd
import requests

SUPABASE_URL = os.environ["SUPABASE_URL"].rstrip("/")
SUPABASE_KEY = os.environ["SUPABASE_SERVICE_KEY"]

ASSETS = {
    "BTC/USD": "XBTUSD",
    "ETH/USD": "ETHUSD",
    "SOL/USD": "SOLUSD",
    "XRP/USD": "XRPUSD",
    "ADA/USD": "ADAUSD",
    "DOGE/USD": "XDGUSD",
    "AVAX/USD": "AVAXUSD",
    "DOT/USD": "DOTUSD",
    "LINK/USD": "LINKUSD",
    "POL/USD": "POLUSD",
    "LTC/USD": "LTCUSD",
    "UNI/USD": "UNIUSD",
    "ATOM/USD": "ATOMUSD",
    "NEAR/USD": "NEARUSD",
    "SUI/USD": "SUIUSD",
}


def compute_rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, pd.NA)
    return (100 - (100 / (1 + rs))).fillna(50.0)


def fetch_kraken_ohlc(pair: str) -> pd.DataFrame:
    resp = requests.get(
        "https://api.kraken.com/0/public/OHLC",
        params={"pair": pair, "interval": 60},
        timeout=20,
    )
    resp.raise_for_status()
    payload = resp.json()
    if payload.get("error"):
        raise RuntimeError(f"Erro Kraken ({pair}): {payload['error']}")

    result_key = [k for k in payload["result"].keys() if k != "last"][0]
    df = pd.DataFrame(
        payload["result"][result_key],
        columns=["time", "open", "high", "low", "close", "vwap", "volume", "count"],
    )
    df["candle_time"] = pd.to_datetime(df["time"], unit="s", utc=True)
    df["price"] = df["close"].astype(float)
    df = df.sort_values("candle_time").reset_index(drop=True)

    df["ema_9"] = df["price"].ewm(span=9, adjust=False).mean()
    df["ema_21"] = df["price"].ewm(span=21, adjust=False).mean()
    df["rsi_14"] = compute_rsi(df["price"], 14)

    def classify(row):
        if row["ema_9"] > row["ema_21"] and row["rsi_14"] < 70:
            return "COMPRA"
        if row["ema_9"] < row["ema_21"] and row["rsi_14"] > 30:
            return "VENDA"
        return "NEUTRO"

    df["signal"] = df.apply(classify, axis=1)
    return df.tail(120)


def upsert_supabase(symbol: str, df: pd.DataFrame) -> None:
    records = [
        {
            "symbol": symbol,
            "timeframe": "1h",
            "candle_time": row["candle_time"].isoformat(),
            "price": round(float(row["price"]), 4),
            "ema_9": round(float(row["ema_9"]), 4),
            "ema_21": round(float(row["ema_21"]), 4),
            "rsi_14": round(float(row["rsi_14"]), 2),
            "signal": row["signal"],
        }
        for _, row in df.iterrows()
    ]

    resp = requests.post(
        f"{SUPABASE_URL}/rest/v1/crypto_signals",
        headers={
            "apikey": SUPABASE_KEY,
            "Authorization": f"Bearer {SUPABASE_KEY}",
            "Content-Type": "application/json",
            "Prefer": "resolution=merge-duplicates",
        },
        params={"on_conflict": "symbol,timeframe,candle_time"},
        json=records,
        timeout=30,
    )
    resp.raise_for_status()
    print(f"[{datetime.now(timezone.utc).isoformat()}] {symbol}: {len(records)} registos gravados.")


if __name__ == "__main__":
    for sym, kraken_pair in ASSETS.items():
        try:
            data = fetch_kraken_ohlc(kraken_pair)
            upsert_supabase(sym, data)
        except Exception as exc:
            print(f"Aviso ao coletar {sym}: {exc}")
        time.sleep(0.4)
