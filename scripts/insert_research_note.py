#!/usr/bin/env python3
"""Insert today's research-note template after the README section."""

from __future__ import annotations

import argparse
import re
import sys
from datetime import date
from pathlib import Path

NOTE_PATH = Path(__file__).resolve().parent.parent / "research-note.md"

TEMPLATE = """\
## {date}

現在の研究テーマ：人間の練習相手に最適なポーカーAI→暫定RQ：練習相手AIの戦略的な特性によって、人間のポーカーの練習効果はどのように変化するか？
現在のフェーズ：暫定RQの洗練（新規性や妥当性、既存研究との差分、評価方法、実験手法の確認）。たまに実験環境整備（簡単なものだけ）

- 暫定RQ洗練のマイルストーン
  - 暫定RQと同様の研究が既に行われていないか？
    →今回の調査範囲では確認できなかったので新規性はありそう
  - 基礎能力・搾取能力・被搾取耐性をどう区別して測定できるか？
  - 練習相手AIの戦略的な偏りをどのように設計・制御できるか？

今日やったこと：

- xxx

今日増えた研究資産：

- xxx

次回の最初の一手：

- xxx
"""

HEADING_RE = re.compile(r"^## (\d{4}-\d{2}-\d{2}|2026-MM-DD)\s*$", re.MULTILINE)
PLACEHOLDER_BLOCK_RE = re.compile(
    r"^## 2026-MM-DD\n"
    r"(?:.*\n)*?"
    r"(?=^## |\Z)",
    re.MULTILINE,
)


def build_entry(day: date) -> str:
    return TEMPLATE.format(date=day.isoformat())


def insert_entry(text: str, day: date) -> str:
    day_str = day.isoformat()
    if re.search(rf"^## {re.escape(day_str)}\s*$", text, re.MULTILINE):
        raise SystemExit(f"Entry for {day_str} already exists.")

    # Drop the unused MM-DD placeholder block if present.
    text = PLACEHOLDER_BLOCK_RE.sub("", text)

    match = HEADING_RE.search(text)
    if match is None:
        raise SystemExit("No daily entry heading found to insert before.")

    entry = build_entry(day)
    return text[: match.start()] + entry + "\n" + text[match.start() :]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--date",
        type=date.fromisoformat,
        default=date.today(),
        help="Entry date (YYYY-MM-DD). Defaults to today.",
    )
    parser.add_argument(
        "--path",
        type=Path,
        default=NOTE_PATH,
        help="Path to research-note.md",
    )
    args = parser.parse_args()

    path: Path = args.path
    if not path.exists():
        raise SystemExit(f"File not found: {path}")

    original = path.read_text(encoding="utf-8")
    updated = insert_entry(original, args.date)
    path.write_text(updated, encoding="utf-8")
    print(f"Inserted entry for {args.date.isoformat()} into {path}", file=sys.stderr)


if __name__ == "__main__":
    main()
