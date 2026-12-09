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
| Thompson | `e7e5` | `g8h6` | yes | documented deviation |

Acornsoft's native approximation selected the oracle move with trace
`depth=2;nodes=680;budget_ms=1000;timed_out=false`, ten ranked candidates, and
52 ms latency in this run.

The Thompson native backend selected `g8h6`, the first candidate in its current
material-tied ordering. It currently exposes no comparable search trace and is
implemented as a simplified material-based approximation. This is a real
behavioral mismatch, not an oracle or legality failure; Thompson historical
fidelity must not be claimed until candidate ordering/evaluation and trace
behavior are improved and rechecked against additional oracle positions.

Structured results are in `references/oracles/phase3-after-e2e4-comparison.json`.
The screenshots, disk images, and raw emulator state remain outside Git.
