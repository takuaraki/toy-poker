"""Tests for play-kuhn / play-leduc CLI (human vs strategy)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from toy_poker.core.rng import make_rng
from toy_poker.examples import play_kuhn, play_leduc
from toy_poker.games.kuhn import KuhnGame
from toy_poker.games.leduc import LeducGame
from toy_poker.solvers.cfr import CFRSolver, save_strategy


def _write_strategy(game: KuhnGame | LeducGame, path: Path) -> None:
    solver = CFRSolver(game)
    solver.iterate()
    save_strategy(solver.average_strategy(), path)


def test_kuhn_strategy_requires_human(tmp_path: Path) -> None:
    path = tmp_path / "kuhn.json"
    _write_strategy(KuhnGame(), path)
    with pytest.raises(SystemExit):
        play_kuhn.main(["--strategy", str(path)])


def test_leduc_strategy_requires_human(tmp_path: Path) -> None:
    path = tmp_path / "leduc.json"
    _write_strategy(LeducGame(), path)
    with pytest.raises(SystemExit):
        play_leduc.main(["--strategy", str(path)])


def test_kuhn_human_vs_strategy_completes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "kuhn.json"
    _write_strategy(KuhnGame(), path)
    outputs: list[str] = []

    play_kuhn._play_human_game(
        KuhnGame(),
        make_rng(0),
        human_seat=0,
        strategy_path=path,
        mode="argmax",
        seed=0,
        log_dir=tmp_path / "hands",
        enable_log=False,
        input_fn=lambda _prompt: "1",
        output_fn=outputs.append,
    )

    captured = capsys.readouterr()
    assert "Human vs Strategy AI" in captured.out
    assert "Returns:" in captured.out


def test_leduc_human_vs_strategy_completes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "leduc.json"
    _write_strategy(LeducGame(), path)

    play_leduc._play_human_game(
        LeducGame(),
        make_rng(0),
        human_seat=0,
        strategy_path=path,
        mode="sample",
        seed=0,
        log_dir=tmp_path / "hands",
        enable_log=False,
        input_fn=lambda _prompt: "1",
        output_fn=lambda _line: None,
    )

    captured = capsys.readouterr()
    assert "Human vs Strategy AI" in captured.out
    assert "Returns:" in captured.out


def test_kuhn_human_without_strategy_still_uses_random(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    play_kuhn._play_human_game(
        KuhnGame(),
        make_rng(0),
        human_seat=0,
        strategy_path=None,
        seed=0,
        log_dir=tmp_path / "hands",
        input_fn=lambda _prompt: "1",
        output_fn=lambda _line: None,
    )
    captured = capsys.readouterr()
    assert "Human vs Random AI" in captured.out
    assert not (tmp_path / "hands").exists()


def test_kuhn_human_vs_strategy_writes_hand_logs(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "kuhn.json"
    log_dir = tmp_path / "hands"
    _write_strategy(KuhnGame(), path)

    play_kuhn._play_human_game(
        KuhnGame(),
        make_rng(0),
        human_seat=0,
        strategy_path=path,
        mode="argmax",
        seed=42,
        log_dir=log_dir,
        enable_log=True,
        input_fn=lambda _prompt: "1",
        output_fn=lambda _line: None,
    )

    captured = capsys.readouterr()
    assert "Saved hand log:" in captured.out
    txt_files = list(log_dir.glob("kuhn_*.txt"))
    json_files = list(log_dir.glob("kuhn_*.json"))
    assert len(txt_files) == 1
    assert len(json_files) == 1

    payload = json.loads(json_files[0].read_text(encoding="utf-8"))
    assert payload["game"] == "kuhn"
    assert payload["seed"] == 42
    assert payload["strategy_path"] == str(path)
    assert payload["decisions"]
    assert "infoset" in payload["decisions"][0]


def test_resolve_human_seat_random_is_reproducible() -> None:
    assert play_kuhn._resolve_human_seat("0", make_rng(0)) == 0
    assert play_kuhn._resolve_human_seat("1", make_rng(0)) == 1
    seat_a = play_kuhn._resolve_human_seat("random", make_rng(7))
    seat_b = play_kuhn._resolve_human_seat("random", make_rng(7))
    assert seat_a == seat_b
    assert seat_a in {0, 1}


def test_kuhn_no_log_skips_files(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "kuhn.json"
    log_dir = tmp_path / "hands"
    _write_strategy(KuhnGame(), path)

    play_kuhn._play_human_game(
        KuhnGame(),
        make_rng(0),
        human_seat=0,
        strategy_path=path,
        mode="argmax",
        seed=1,
        log_dir=log_dir,
        enable_log=False,
        input_fn=lambda _prompt: "1",
        output_fn=lambda _line: None,
    )

    captured = capsys.readouterr()
    assert "Saved hand log:" not in captured.out
    assert not log_dir.exists()
