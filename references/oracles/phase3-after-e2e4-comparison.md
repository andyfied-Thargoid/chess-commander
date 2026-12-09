# Phase 3 oracle comparison: after e2e4

Date: 2026-12-09
Fixture: `after_e2e4`
FEN: `rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1`

The Acornsoft Chess V2.1 and Thompson Chess 2.32/1 emulator runs each
produced `e7e5` in three fresh runs. The move is legal for the fixture and the
post-move FEN is:

`rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq - 0 2`

Native comparison:

| Backend | Oracle | Native | Legal | Result |
|---|---|---|---|---|
| Acornsoft | `e7e5` | `e7e5` | yes | match |
| Thompson | `e7e5` | `e7e5` | yes | match on this fixture |

Acornsoft's native approximation selected the oracle move with trace
`depth=2;nodes=680;budget_ms=1000;timed_out=false`, ten ranked candidates, and
52 ms latency in this run.

The Thompson native backend now applies a bounded center-control bonus. It
selects `e7e5` on this fixture and exposes trace
`candidates=20;top_score=0;center_bonus=15`. `d7d5` remains tied at the same
score, so this is a fixture-level match, not proof of historical search
fidelity. Additional oracle positions are required before claiming that the
center-control term reproduces Thompson's broader behavior.

Structured results are in `references/oracles/phase3-after-e2e4-comparison.json`.
The screenshots, disk images, and raw emulator state remain outside Git.
