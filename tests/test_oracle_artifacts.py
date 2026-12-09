"""Regression checks for the measured Phase 3 emulator oracle artifacts."""

from __future__ import annotations

import json
from pathlib import Path

import chess


ROOT = Path(__file__).parents[1]
ORACLES = ROOT / "references" / "oracles"
FEN_AFTER_E2E4 = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1"
EXPECTED_REPLY = "e7e5"


def load_json(name: str) -> dict:
    return json.loads((ORACLES / name).read_text())


def test_measured_oracles_have_three_legal_identical_runs() -> None:
    board = chess.Board(FEN_AFTER_E2E4)
    legal = {move.uci() for move in board.legal_moves}

    for name in ("acornsoft.oracle.json", "thompson.oracle.json"):
        position = load_json(name)["positions"]["after_e2e4"]
        runs = position["runs"]
        assert len(runs) == 3
        assert {run["move_uci"] for run in runs} == {EXPECTED_REPLY}
        assert all(run["move_uci"] in legal for run in runs)


def test_position_corpus_matches_measured_oracle() -> None:
    corpus = json.loads((ROOT / "POSITION_CORPUS.json").read_text())
    fixture = next(item for item in corpus["fixtures"] if item["id"] == "after_e2e4")

    assert fixture["fen"] == FEN_AFTER_E2E4
    assert fixture["legal_move_count"] == 20
    assert fixture["oracle"]["acornsoft"]["move_uci"] == EXPECTED_REPLY
    assert fixture["oracle"]["thompson"]["move_uci"] == EXPECTED_REPLY


def test_comparison_preserves_thompson_deviation() -> None:
    comparison = load_json("phase3-after-e2e4-comparison.json")
    results = {item["backend"]: item for item in comparison["results"]}

    assert results["acornsoft"]["match"] is True
    assert results["acornsoft"]["legal"] is True
    assert results["thompson"]["match"] is True
    assert results["thompson"]["legal"] is True
    assert results["thompson"]["native_move_uci"] == EXPECTED_REPLY
    assert results["thompson"]["trace"] == "candidates=20;top_score=0;center_bonus=15"
