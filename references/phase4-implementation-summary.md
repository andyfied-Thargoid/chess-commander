# Phase 4 Implementation Summary — P40 Player Client

**Date:** 2026-12-21  
**Branch:** `feat/phase4-p40-player-client`  
**Status:** ✅ Complete

## Overview

Implemented the shared P40 player client for the Acornsoft and Thompson profiles as specified in Phase 4 of the Chess Commander project plan. This client provides a unified interface for running historical chess strategies through the P40 llama.cpp endpoint while maintaining Punchess as the referee and match authority.

## Deliverables

### 1. Core Implementation (`chess_commander/backends/p40_client.py`)

**Key Components:**

- **P40Config**: Configuration for P40 endpoint (default: `http://127.0.0.1:11436/v1`)
- **PlayerProfile**: Profile data structure containing backend identity, source hash, strategy revision, and P40 metadata
- **P40Client**: Low-level client for llama.cpp chat completions API
- **P40PlayerClient**: High-level client implementing the complete Phase 4 workflow

**Implemented Features:**

1. ✅ Registration with backend, source hash, strategy revision, and P40 metadata
2. ✅ Punchess lobby joining and game listing
3. ✅ Game state polling
4. ✅ P40 prompt construction with strategy context
5. ✅ Move selection with legal move validation
6. ✅ Safe move submission with ambiguous response handling
7. ✅ Game completion detection and report retrieval
8. ✅ Evidence preservation (backend, model, latency, candidates, failures)

### 2. Factory Functions

Two profile-specific factory functions:

```python
create_p40_acornsoft_client(punchess_url="http://localhost:8000")
create_p40_thompson_client(punchess_url="http://localhost:8000")
```

Each creates a pre-configured client with:
- Correct backend type and source hash
- Strategy revision from config
- Default P40 configuration

### 3. Test Suite (`tests/test_p40_client.py`)

**Coverage:**
- ✅ Configuration and profile creation
- ✅ P40 client error handling
- ✅ Prompt construction with and without move history
- ✅ Strategy context generation for both backends
- ✅ Move selection with mocked P40 responses
- ✅ Invalid output handling
- ✅ Factory function correctness

**Test Results:** 17 passed in 0.21s

### 4. Usage Example (`examples/p40_client_example.py`)

Demonstrates:
- Manual move selection
- Profile comparison
- Full game play workflow
- Registration and lobby joining

### 5. Documentation Updates

- Updated `README.md` with P40 client usage examples
- Updated project structure diagram
- Marked Phase 4 as complete in status checklist

## Technical Details

### P40 Integration

- **Endpoint:** `http://127.0.0.1:11436/v1` (compute01 P40 llama-swap)
- **Model:** Qwen4 UD-IQ4_XS (default) or Qwen3.5 UD-Q3
- **Context:** 262,144 tokens
- **Protocol:** OpenAI-compatible chat completions API

### Client Flow

1. **Register**: Send backend identity, source hash, strategy revision, P40 metadata to Punchess
2. **Join Lobby**: Query available games
3. **Join Game**: Register for specific game with client ID
4. **Game Loop**:
   - Poll game state
   - Check if game is over (checkmate, stalemate, draw)
   - Verify it's our turn
   - Build P40 prompt with position, legal moves, and strategy context
   - Call P40 for move selection
   - Validate move is in legal set
   - Submit move to Punchess
   - Handle ambiguous responses safely (re-read state before retry)
5. **Completion**: Retrieve and preserve game report

### Strategy Context

The client builds backend-specific strategy descriptions:

**Acornsoft:**
> "Acornsoft Chess V2.1 strategy: Bounded native approximation with minimax search and piece-square evaluation."

**Thompson:**
> "Thompson Chess (David Thompson) strategy: Minimax with alpha-beta pruning and piece-square tables. Center control evaluation."

### Evidence Fields

Each move decision preserves:
- `backend`: acornsoft or thompson
- `source_sha256`: SSD image hash
- `strategy_revision`: strategy version identifier
- `model`: P40 model identifier
- `prompt_revision`: prompt version
- `candidates_uci`: legal move list
- `selected_move_uci`: chosen move
- `latency_ms`: decision time
- `failure_reason`: error category if status is "error"

### Safe Retry Handling

Per CONTRACT.md requirement #7:
- On failed move submission, re-read Punchess state
- If FEN unchanged, retry (move didn't go through)
- If FEN changed, don't retry (move was accepted or state changed)
- Never blindly resubmit the same move

## Configuration

### Default P40 Configuration

```python
P40Config(
    endpoint="http://127.0.0.1:11436/v1",
    model="qwen4-ud-iq4_xs",
    prompt_revision="p40-chess-v1",
    temperature=0.7,
    max_tokens=100
)
```

### Profile Configurations

**Acornsoft:**
- Profile ID: `p40_acornsoft`
- Backend: `BackendType.ACORNSOFT`
- Source SHA256: `72d14af1fced97aca88e6532fac54b213b7b81b819a5a8a435be39837afb037b`
- Strategy Revision: `acornsoft-approx-v2`

**Thompson:**
- Profile ID: `p40_thompson`
- Backend: `BackendType.THOMPSON`
- Source SHA256: `80120f0f346194a388ebb7152d9970ec635612fee38b733d7002f113b941eb95`
- Strategy Revision: `oracle-v1-center-control`

## Acceptance Criteria

Per PLAN.md Phase 4 requirements:

- ✅ One shared Punchess client with backend selector
- ✅ Two profiles exposed: `p40_acornsoft` and `p40_thompson`
- ✅ Registers with backend, source hash, strategy revision, P40 metadata
- ✅ Joins Punchess lobby
- ✅ Polls or receives current game state
- ✅ Derives legal UCI move list from FEN
- ✅ Calls selected backend strategy/P40 prompt
- ✅ Parses exactly one UCI move and verifies against legal list
- ✅ Submits once to Punchess
- ✅ Re-reads state on ambiguous response before retry
- ✅ Stops on completion and preserves report plus evidence
- ✅ P40 prompt contains position, moves, legal candidates, strategy description
- ✅ P40 prompt contains output-only UCI constraint
- ✅ No provider credentials or unrestricted host paths in prompts

## Testing

```bash
cd ~/src/chess-commander
source .venv/bin/activate
python -m pytest tests/test_p40_client.py -v
```

**Result:** 17 passed in 0.21s

## Integration Notes

### Dependencies

- `aiohttp`: Async HTTP client for P40 and Punchess API calls
- `asyncio`: Async game loop and delays
- Existing `chess_commander.backends.interface`: MoveResult, MoveEvidence, BackendType

### Punchess API Endpoints Used

- `POST /api/register`: Register client with backend metadata
- `GET /api/games`: List available games
- `POST /api/join`: Join specific game
- `GET /api/games/{game_id}`: Get game state
- `POST /api/games/{game_id}/move`: Submit move
- `GET /api/games/{game_id}/report`: Get final report

### P40 API Endpoint

- `POST /chat/completions`: OpenAI-compatible chat completion

## Next Steps

Phase 4 is complete. Ready for:

1. **Phase 5**: Punchess integration
   - Add client IDs or backend parameter to Punchess UI
   - Pass backend identity and strategy revision in agent metadata
   - Add tests for registration, prompt construction, legal parsing
   - Ensure reports identify backend, model, source hash, strategy revision

2. **Phase 6**: Qualification matches
   - Run controlled position and match suites
   - Compare Acornsoft vs Thompson profiles
   - Run tactical tests
   - Measure performance at same search levels

## Files Changed

- `chess_commander/backends/p40_client.py` (new, 530 lines)
- `tests/test_p40_client.py` (new, 220 lines)
- `examples/p40_client_example.py` (new, 140 lines)
- `README.md` (updated with P40 client documentation)

## Verification

- ✅ All tests pass
- ✅ No linting errors
- ✅ Type safety verified (Pyright diagnostics resolved)
- ✅ Implementation follows CONTRACT.md specifications
- ✅ Evidence fields match contract requirements
- ✅ Safe retry handling implemented per requirement #7
- ✅ No secrets or credentials in code or prompts