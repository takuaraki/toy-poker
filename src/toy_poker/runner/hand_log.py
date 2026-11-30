"""Persist human vs strategy hand histories for research."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from toy_poker.core.types import Action, Strategy
from toy_poker.games.kuhn import INVALID_PLAYER, KuhnState
from toy_poker.games.leduc import INVALID_CARD, LeducState
from toy_poker.runner.format import format_hand, kuhn_action_label, leduc_action_label
from toy_poker.runner.hand import HandResult


@dataclass(frozen=True)
class HandLogMeta:
    """Metadata stored alongside a completed hand."""

    game: str
    human_seat: int
    strategy_path: str
    mode: str
    seed: int
    started_at: datetime


def build_hand_log(
    result: HandResult,
    meta: HandLogMeta,
    strategy: Strategy | None = None,
) -> dict[str, Any]:
    """Build a structured hand log by replaying the terminal state."""
    decisions = _collect_decisions(result, meta.human_seat, strategy)
    return {
        "game": meta.game,
        "human_seat": meta.human_seat,
        "strategy_path": meta.strategy_path,
        "mode": meta.mode,
        "seed": meta.seed,
        "started_at": meta.started_at.isoformat(timespec="seconds"),
        "returns": [float(value) for value in result.returns],
        "decisions": decisions,
        "history_text": format_hand(result),
    }


def write_hand_log(
    log_dir: Path,
    result: HandResult,
    meta: HandLogMeta,
    strategy: Strategy | None = None,
    *,
    now: datetime | None = None,
) -> tuple[Path, Path]:
    """Write ``.txt`` and ``.json`` hand logs under ``log_dir``."""
    log_dir.mkdir(parents=True, exist_ok=True)
    stamp = (now or datetime.now().astimezone()).strftime("%Y%m%d_%H%M%S")
    stem = f"{meta.game}_{stamp}"
    txt_path = log_dir / f"{stem}.txt"
    json_path = log_dir / f"{stem}.json"

    payload = build_hand_log(result, meta, strategy)
    txt_path.write_text(_format_text_log(payload), encoding="utf-8")
    json_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return txt_path, json_path


def _format_text_log(payload: dict[str, Any]) -> str:
    header = "\n".join(
        [
            f"game: {payload['game']}",
            f"started_at: {payload['started_at']}",
            f"human_seat: {payload['human_seat']}",
            f"strategy_path: {payload['strategy_path']}",
            f"mode: {payload['mode']}",
            f"seed: {payload['seed']}",
            f"returns: {payload['returns']}",
            "",
        ]
    )
    return header + str(payload["history_text"]) + "\n"


def _collect_decisions(
    result: HandResult,
    human_seat: int,
    strategy: Strategy | None,
) -> list[dict[str, Any]]:
    state = result.final_state
    if isinstance(state, KuhnState):
        return _collect_kuhn_decisions(state, human_seat, strategy)
    if isinstance(state, LeducState):
        return _collect_leduc_decisions(state, human_seat, strategy)
    msg = f"unsupported game state type: {type(state)!r}"
    raise TypeError(msg)


def _collect_kuhn_decisions(
    state: KuhnState,
    human_seat: int,
    strategy: Strategy | None,
) -> list[dict[str, Any]]:
    decisions: list[dict[str, Any]] = []
    replay = state.game.new_initial_state()

    for player, action in state.history:
        if player == INVALID_PLAYER:
            replay = replay.apply_action(action)
            continue

        decisions.append(
            _decision_record(
                replay,
                player=player,
                action=action,
                label=kuhn_action_label(replay, player, action),
                human_seat=human_seat,
                strategy=strategy,
            )
        )
        replay = replay.apply_action(action)

    return decisions


def _collect_leduc_decisions(
    state: LeducState,
    human_seat: int,
    strategy: Strategy | None,
) -> list[dict[str, Any]]:
    decisions: list[dict[str, Any]] = []
    replay = state.game.new_initial_state()

    for card in state.private_cards:
        if card == INVALID_CARD:
            break
        replay = replay.apply_action(card)

    for action in state.round1_sequence:
        player = replay.current_player()
        decisions.append(
            _decision_record(
                replay,
                player=player,
                action=action,
                label=leduc_action_label(replay, player, action),
                human_seat=human_seat,
                strategy=strategy,
            )
        )
        replay = replay.apply_action(action)

    if state.public_card != INVALID_CARD:
        replay = replay.apply_action(state.public_card)

    for action in state.round2_sequence:
        player = replay.current_player()
        decisions.append(
            _decision_record(
                replay,
                player=player,
                action=action,
                label=leduc_action_label(replay, player, action),
                human_seat=human_seat,
                strategy=strategy,
            )
        )
        replay = replay.apply_action(action)

    return decisions


def _decision_record(
    state: KuhnState | LeducState,
    *,
    player: int,
    action: Action,
    label: str,
    human_seat: int,
    strategy: Strategy | None,
) -> dict[str, Any]:
    infoset = state.information_state_string(player)
    legal = state.legal_actions()
    record: dict[str, Any] = {
        "player": player,
        "infoset": infoset,
        "legal_actions": list(legal),
        "action": int(action),
        "label": label,
    }
    if strategy is not None and player != human_seat:
        probs = strategy.get(infoset)
        if probs is not None:
            record["strategy_probs"] = {
                str(act): float(prob) for act, prob in sorted(probs.items())
            }
    return record


__all__ = [
    "HandLogMeta",
    "build_hand_log",
    "write_hand_log",
]
