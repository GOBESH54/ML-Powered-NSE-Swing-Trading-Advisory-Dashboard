from __future__ import annotations

import csv
import gzip
from datetime import datetime
from io import StringIO

import pandas as pd
import requests
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer


class UpstoxDataClient:
    def __init__(self, access_token: str, timeout_seconds: int = 30) -> None:
        self.access_token = access_token
        self.timeout_seconds = timeout_seconds
        self.base_url = "https://api.upstox.com/v2"
        self.headers = {
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/json",
        }

    def get_instruments(self) -> pd.DataFrame:
        url = "https://assets.upstox.com/market-quote/instruments/exchange/complete.csv.gz"
        resp = requests.get(url, timeout=60)
        resp.raise_for_status()
        text = gzip.decompress(resp.content).decode("utf-8", errors="ignore")

        reader = csv.reader(StringIO(text))
        header = next(reader)
        rows = list(reader)
        df = pd.DataFrame(rows, columns=header)

        df["instrument_key"] = df.get("instrument_key", df.iloc[:, 0])
        df["trading_symbol"] = df.get("trading_symbol", df.iloc[:, 2]).astype(str).str.upper()
        df["name"] = df.get("name", df.get("short_name", df["trading_symbol"]))
        if "segment" not in df.columns:
            df["segment"] = df["instrument_key"].astype(str).str.split("|").str[0]
        return df

    def get_daily_ohlcv(self, instrument_key: str, from_date: datetime, to_date: datetime) -> pd.DataFrame:
        url = (
            f"{self.base_url}/historical-candle/{instrument_key}/day/"
            f"{to_date.strftime('%Y-%m-%d')}/{from_date.strftime('%Y-%m-%d')}"
        )
        resp = requests.get(url, headers=self.headers, timeout=self.timeout_seconds)
        resp.raise_for_status()
        candles = resp.json().get("data", {}).get("candles", [])
        if not candles:
            return pd.DataFrame()

        df = pd.DataFrame(candles, columns=["date", "open", "high", "low", "close", "volume", "oi"])
        df["date"] = pd.to_datetime(df["date"]).dt.tz_localize(None)
        for c in ["open", "high", "low", "close", "volume"]:
            df[c] = pd.to_numeric(df[c], errors="coerce")
        df = df.drop(columns=["oi"]).dropna().sort_values("date").reset_index(drop=True)
        return df


class NewsSentimentClient:
    def __init__(self, api_key: str) -> None:
        self.api_key = api_key
        self.analyzer = SentimentIntensityAnalyzer()

    def score_symbol(self, query: str, days: int = 5) -> float:
        if not self.api_key:
            return 0.0
        url = "https://newsapi.org/v2/everything"
        from_date = (datetime.utcnow() - pd.Timedelta(days=days)).strftime("%Y-%m-%d")
        params = {
            "q": query,
            "language": "en",
            "sortBy": "publishedAt",
            "from": from_date,
            "apiKey": self.api_key,
            "pageSize": 40,
        }
        try:
            resp = requests.get(url, params=params, timeout=20)
            resp.raise_for_status()
            articles = resp.json().get("articles", [])
            if not articles:
                return 0.0
            vals = []
            for a in articles:
                text = f"{a.get('title','')} {a.get('description','')}".strip()
                if text:
                    vals.append(self.analyzer.polarity_scores(text)["compound"])
            return float(sum(vals) / len(vals)) if vals else 0.0
        except requests.RequestException:
            return 0.0
