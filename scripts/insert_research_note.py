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

現在の研究テーマ：人間の練習相手に最適なポーカーAI
現在のフェーズ：暫定RQの設定。先行研究調査。たまに実験環境整備

- 先行研究調査のマイルストーン：調査上の問いを明らかにする
  - ポーカーの実力はどう測定されているか。ある程度把握済み
  - 少ない対戦数で運の影響をどう低減するか。DIVATなどを把握済み
  - AIは相手の戦略をどう推定・搾取するか。ある程度把握済み
  - 人間の相手戦略推定・搾取能力はどう測定されているか。ある程度調査できた
  - 練習相手AIによる戦略的能力の向上はどう研究されているか。1つ論文読んだ
- 暫定RQ設定のマイルストーン
  - これまでの知見の整理：研究背景、既存研究で明らかになっていること、未解明のこと
  - 暫定RQ設定：主となる研究上の問いと、それに付随する問いを整理する。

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
