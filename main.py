from __future__ import annotations

import argparse
import json

from swing_dashboard.config import settings
from swing_dashboard.pipeline import run_daily_dashboard


def main() -> None:
    parser = argparse.ArgumentParser(description="NSE swing advisory dashboard (manual execution only)")
    parser.add_argument("--json", action="store_true", help="Print final payload as JSON")
    args = parser.parse_args()

    payload = run_daily_dashboard(settings)

    summary = payload.get("scan_summary")
    if summary:
        print(
            "Scan summary: "
            f"universe={summary['total_universe']}, "
            f"history_loaded={summary['history_loaded']}, "
            f"liquid_pass={summary['liquid_pass']}, "
            f"setup_detected={summary['setup_detected']}, "
            f"atr_pass={summary['atr_pass']}, "
            f"final_candidates={summary['final_candidates']}"
        )

    if "message" in payload:
        print(payload["message"])
        return

    print("Top candidates (manual advisory only):")
    for i, row in enumerate(payload["candidates"], start=1):
        print(
            f"{i}. {row['symbol']} | p={row['probability']:.2f} | score={row['rank_score']:.3f} | "
            f"entry={row['entry_price']:.2f} | stop={row['stop_loss']:.2f} | tgt={row['target_low']:.2f}-{row['target_high']:.2f}"
        )

    if args.json:
        print(json.dumps(payload, default=str, indent=2))


if __name__ == "__main__":
    main()
