# Phase 3 oracle comparison: after d2d4

Date: 2026-12-09
Fixture: `after_d2d4`
FEN: `rnbqkbnr/pppppppp/8/8/3PP3/8/PPP2PPP/RNBQKBNR b KQkq - 0 1`

Thompson Chess 2.32/1 produced `e7e5` in three fresh emulator runs after the
human move `d2d4`. The black pawn was visibly on e5 in each final board frame.
The reply is legal and the post-move FEN is:

`rnbqkbnr/pppppppp/8/4p3/3PP3/8/PPP2PPP/RNBQKBNR w KQkq - 0 2`

The native Thompson backend also selects `e7e5`, with trace
`candidates=20;top_score=-15;center_bonus=15`. `d7d5` remains tied in the
current bounded evaluation, so this second match strengthens but does not prove
historical search fidelity. Additional tactical and developed-position oracle
fixtures remain necessary.

Structured results are in `references/oracles/phase3-after-d2d4-comparison.json`.
