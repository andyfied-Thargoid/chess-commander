# Phase 3 handoff — 2026-12-17

## Current repository state

- Repository: `chess-commander`
- Branch: `feat/phase3-oracle-fidelity`
- HEAD: `527988e57ea895fe0b1f468a7cb4c94f685e0447`
- Remote branch was verified at the same SHA after the last push.
- Worktree was clean at handoff.

## Completed evidence

- Acornsoft: `e2e4 -> e7e5`, three independent runs.
- Thompson: `e2e4 -> e7e5`, three independent runs.
- Thompson: `d2d4 -> e7e5`, three independent runs.
- Native Thompson matches both measured Thompson opening fixtures under
  `oracle-v1-center-control`.
- All corpus outputs are legal; this is not evidence of full historical
  fidelity.
- Thompson `Modify & Play` square editing was verified in b2 and B-Em, but
  neither emulator exited the editor after Return. No tactical oracle was
  recorded.
- The cross-emulator result is documented in
  `references/bem-cross-emulator-validation.md`.

## Verification boundary

- Focused backend/oracle tests: `21 passed, 15 skipped`.
- Full pytest collection remains blocked by the environment's missing `PIL`
  dependency in `tests/test_emu_oracle_driver.py`.
- Thompson tactical behavior remains an explicit approximation. In particular,
  the native tactical sweep includes a recorded `mate_in_one` deviation.
- Do not tune the Thompson heuristic as if the two opening fixtures established
  general historical fidelity.

## Verification and CI boundary

Local validation was run on 2026-12-17 before handoff:

- Focused Phase 3 suite: `21 passed, 15 skipped`.
- Full test suite excluding `tests/test_emu_oracle_driver.py`:
  `36 passed, 15 skipped`.
- The initial unfiltered suite was blocked because `Pillow` was not declared
  in `requirements.txt`; the dependency is now declared and installed locally.
- After the dependency and emulator-driver test-harness fixes, the full local
  suite passes: `52 passed, 19 skipped`.
- `.venv/bin/ruff check .` reports 268 existing repository-wide findings,
  including import/export style issues and legacy test/tool warnings; no Ruff
  changes were made as part of this handoff.
- The repository has `.github/workflows/ci.yml`, which runs the full test suite
  on pushes and pull requests.
- No workflow was manually dispatched. PR pushes can trigger GitHub Actions
  automatically; the first PR run failed at collection before these fixes.
- No compute01 test run was performed: the dependency and lifecycle fixes were
  verified in the T14 project virtualenv, and compute01 has no documented
  canonical CI checkout/toolchain for this repository.

The PR should report the passing local suite and should not claim remote CI
success until the automatic exact-head run after these fixes completes.

## Handoff decision

The next work is Phase 4: implement the shared P40 client for the Acornsoft and
Thompson profiles, followed by the smallest Phase 5 Punchess integration. This
work does not require the visual emulator or another Thompson editor attempt.
It can be continued against compute01's native/P40 services, subject to the
normal remote-host verification and repository-boundary rules.

The visual emulator remains required only if the tactical Phase 3 gate is
reopened. The existing compute01 documentation says no BBC emulator or 6502
disassembler is currently installed there. Therefore compute01 can receive the
Phase 4/backend handoff now, but cannot independently resume Thompson visual
oracle capture until a BBC emulator/display toolchain is installed and verified.
The T14 b2/B-Em visual path is retained as the measured reference path, with
runtime state and screenshots outside Git.

## Do not do at handoff

- Do not add SSD images, emulator state, screenshots, credentials, or temporary
  B-Em builds to Git.
- Do not claim tactical Thompson fidelity from legal-move tests or opening
  matches alone.
- Do not begin Punchess changes on this branch; Phase 5 requires its own
  dedicated Punchess branch and verified remote owner/base.
