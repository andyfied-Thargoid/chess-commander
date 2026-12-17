# B-Em cross-emulator validation — Thompson Modify & Play

**Status:** completed cross-check; tactical oracle remains unavailable.
**Date:** 2026-12-17.
**Program:** Computer Concepts Chess / Thompson Chess 2.32/1.
**Reference image:** `Computer_Concepts_Chess_DThompson.ssd`.

## Purpose

The native b2 investigation established that Thompson's `Modify & Play`
editor accepted square edits but did not leave the editor after the documented
Return command. B-Em was built and used as an independent BBC Micro emulator
to determine whether that behavior was caused by b2's keyboard, SDL, X11, or
focus path.

## Reproducible setup

- B-Em repository: `https://github.com/stardot/b-em.git`
- B-Em source revision: `a76c3655140a9fc3c70ecef25660932e0890b1e5`
- B-Em executable: `/tmp/b-em/b-em`
- Build: `./autogen.sh && ./configure && make -j2`
- Allegro dependencies: 5.2.11 (`allegro-5`, `allegro_font-5`,
  `allegro_image-5`)
- Thompson SSD SHA-256:
  `80120f0f346194a388ebb7152d9970ec635612fee38b733d7002f113b941eb95`
- Launch form:
  `DISPLAY=:0 XDG_CONFIG_HOME=/tmp/bem-config /tmp/b-em/b-em -m3 -disc <ssd> -autoboot -log /tmp/bem-thompson.log`

An isolated Xvfb run was attempted but could not be used because Xvfb is not
installed on the T14. The validation therefore used the existing local display
and kernel-level `ydotool` input. The B-Em process was stopped after the test.
The temporary checkout remains outside the Chess Commander repository under
`/tmp`; screenshots also remain outside Git under `/tmp`.

## Observed sequence

1. B-Em booted the Thompson SSD and displayed the program's documentation.
2. The documentation pages were advanced until the Thompson main menu appeared.
3. Main-menu option `7` entered `Modify & Play`.
4. Selecting `B` displayed the board editor.
5. Entering `a7` removed the black pawn, confirming that square editing worked.
6. Sending a clean Return left the program in the editor.
7. Sending Return after the verified `a7` edit also left the program in the
   editor; the pawn remained absent.

External evidence frames:

- `/tmp/bem-thompson-menu2.png`
- `/tmp/bem-thompson-modify.png`
- `/tmp/bem-thompson-editor-return.png`
- `/tmp/bem-thompson-modified-return.png`

## Result and boundary

B-Em reproduces the b2 result: Thompson accepts the edit but does not visibly
transition from `Modify & Play` to a playable position after Return. This is a
cross-emulator observation, not an emulator-input failure. It is consistent
with a Thompson program/editor state limitation or an undocumented exit
condition that has not been identified.

No tactical oracle is recorded. The edited board never produced a subsequent
computer reply, so it cannot be used as reference evidence for mate, check,
promotion, en-passant, or other tactical positions.

The Phase 3 evidence boundary is therefore:

- Thompson opening replies `e2e4 -> e7e5` and `d2d4 -> e7e5` are each verified
  across three fresh runs under the documented level/time configuration.
- Native Thompson produces legal moves across the corpus and matches those two
  measured opening fixtures under `oracle-v1-center-control`.
- Tactical historical fidelity is not established. The native tactical sweep
  remains an approximation, including the recorded `mate_in_one` deviation.
- Further heuristic tuning without a tactical oracle would be speculative and
  is intentionally deferred.
