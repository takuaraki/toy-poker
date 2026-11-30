"""Tests for hand history logging."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

from toy_poker.agents.strategy import StrategyAgent
from toy_poker.core.rng import make_rng
from toy_poker.core.types import Strategy
from toy_poker.games.kuhn import KuhnGame
from toy_poker.games.leduc import LeducGame
from toy_poker.runner.hand import run_hand
from toy_poker.runner.hand_log import HandLogMeta, build_hand_log, write_hand_log
from toy_poker.solvers.cfr import CFRSolver


def _trained_strategy(game: KuhnGame | LeducGame) -> Strategy:
    solver = CFRSolver(game)
    for _ in range(20):
        solver.iterate()
    return solver.average_strategy()


def test_build_hand_log_kuhn_has_decisions_and_strategy_probs() -> None:
    game = KuhnGame()
    strategy = _trained_strategy(game)
    agents = [
        StrategyAgent(strategy=strategy, rng=make_rng(0), mode="argmax"),
        StrategyAgent(strategy=strategy, rng=make_rng(1), mode="argmax"),
    ]
    result = run_hand(game, agents, make_rng(2))
    meta = HandLogMeta(
        game="kuhn",
        human_seat=0,
        strategy_path="strategies/kuhn.json",
        mode="argmax",
        seed=2,
        started_at=datetime(2026, 11, 30, 12, 0, tzinfo=UTC),
    )
    payload = build_hand_log(result, meta, strategy)

    assert payload["game"] == "kuhn"
    assert payload["returns"] == result.returns
    assert payload["decisions"]
    assert "history_text" in payload
    ai_decisions = [d for d in payload["decisions"] if d["player"] == 1]
    assert ai_decisions
    assert "strategy_probs" in ai_decisions[0]
    human_decisions = [d for d in payload["decisions"] if d["player"] == 0]
    assert human_decisions
    assert "strategy_probs" not in human_decisions[0]


def test_write_hand_log_creates_txt_and_json(tmp_path: Path) -> None:
    game = LeducGame()
    strategy = _trained_strategy(game)
    agents = [
        StrategyAgent(strategy=strategy, rng=make_rng(0), mode="sample"),
        StrategyAgent(strategy=strategy, rng=make_rng(1), mode="sample"),
    ]
    result = run_hand(game, agents, make_rng(3))
    meta = HandLogMeta(
        game="leduc",
        human_seat=0,
        strategy_path="strategies/leduc.json",
        mode="sample",
        seed=3,
        started_at=datetime(2026, 11, 30, 12, 0, tzinfo=UTC),
    )
    txt_path, json_path = write_hand_log(
        tmp_path,
        result,
        meta,
        strategy,
        now=datetime(2026, 11, 30, 12, 0, 0),
    )

    assert txt_path.name == "leduc_20261130_120000.txt"
    assert json_path.name == "leduc_20261130_120000.json"
    text = txt_path.read_text(encoding="utf-8")
    assert "game: leduc" in text
    assert "seed: 3" in text
    assert "=== Leduc Hold'em" in text

    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert payload["seed"] == 3
    assert payload["decisions"]
    assert all("infoset" in d for d in payload["decisions"])
    assert all("action" in d for d in payload["decisions"])
