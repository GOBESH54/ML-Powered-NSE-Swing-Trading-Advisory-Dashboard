from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    upstox_access_token: str = os.getenv("UPSTOX_ACCESS_TOKEN", "")
    upstox_api_key: str = os.getenv("UPSTOX_API_KEY", "")
    upstox_api_secret: str = os.getenv("UPSTOX_API_SECRET", "")
    upstox_redirect_uri: str = os.getenv("UPSTOX_REDIRECT_URI", "")
    news_api_key: str = os.getenv("NEWS_API_KEY", "")

    capital: float = float(os.getenv("CAPITAL", "1000000"))
    risk_per_trade: float = float(os.getenv("RISK_PER_TRADE", "0.02"))

    min_price: float = 100.0
    min_turnover: float = 5e7
    atr_ratio_min: float = 0.015
    atr_ratio_max: float = 0.06

    history_days: int = int(os.getenv("HISTORY_DAYS", "450"))
    lookback_chart_days: int = 120
    target_days: int = 5
    target_atr_mult: float = 1.5
    top_n: int = 10
    universe_limit: int = int(os.getenv("UNIVERSE_LIMIT", "0"))
    use_gpu: bool = os.getenv("USE_GPU", "1").strip().lower() in {"1", "true", "yes"}
    fetch_workers: int = int(os.getenv("FETCH_WORKERS", "10"))
    api_timeout_seconds: int = int(os.getenv("API_TIMEOUT_SECONDS", "20"))

    output_dir: Path = Path(os.getenv("OUTPUT_DIR", "outputs"))


settings = Settings()
