# README — Chess Commander

> Chess orchestration and agent match control plane

## Overview

Chess Commander implements a framework for running chess backends against the Punchess referee system. This repository contains:

- **Chess backends**: Native reimplementations of classic chess programs
- **Punchess integration**: Client for game server interaction
- **Test suite**: Unit tests for backend validation
- **Documentation**: Phase completion reports and API reference

## Project Structure

```
chess-commander/
├── chess_commander/           # Python package
│   ├── __init__.py
│   ├── server.py             # Entry point
│   └── backends/
│       ├── interface.py      # Abstract base class
│       ├── acornsoft.py      # Acornsoft Chess V2.1
│       ├── thompson.py       # Thompson Chess 2.32/1
│       ├── punchess_client.py # Punchess integration
│       └── p40_client.py     # P40 player client (Phase 4)
├── examples/                 # Usage examples
│   └── p40_client_example.py
├── tests/                    # Unit tests
│   ├── test_thompson_backend.py
│   └── test_p40_client.py
├── config/                   # Configuration
│   └── backends.yaml
├── references/               # Reference documentation
│   └── pr-review-regression-tests.md
└── tools/                    # P-code analysis tools
```

## Installation

```bash
cd ~/src/chess-commander
pip install -r requirements.txt
```

## Usage

### Run Server

```bash
python3 -m chess_commander.server
```

### Use Backend Programmatically

```python
from chess_commander.backends.thompson import ThompsonChessBackend

backend = ThompsonChessBackend(
    source_path='/mnt/marmot/project-data/chess-commander/Computer_Concepts_Chess_DThompson.ssd',
    strategy_revision='oracle-v1-center-control'
)

result = backend.choose_move(
    position='rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1',
    legal_moves=['e2e4', 'e2e3', 'g1f3'],
    clock={'white_ms': 300000, 'black_ms': 300000, 'increment_ms': 0},
    request_id='game-1'
)

print(f"Selected: {result.move_uci}")  # e2e4
```

### Play on Punchess

```python
from chess_commander.backends.thompson import ThompsonChessBackend
from chess_commander.backends.punchess_client import PunchessChessClient

backend = ThompsonChessBackend(...)
client = PunchessChessClient(punchess_url="http://localhost:8000", backend=backend)

move = await client.play_game("game-123")
```

### Use P40 Player Client (Phase 4)

The P40 player client provides a shared interface for running Acornsoft and Thompson profiles through the P40 llama.cpp endpoint:

```python
from chess_commander.backends.p40_client import (
    create_p40_acornsoft_client,
    create_p40_thompson_client
)

# Create Acornsoft profile client
acornsoft_client = create_p40_acornsoft_client()
await acornsoft_client.register()

# Create Thompson profile client
thompson_client = create_p40_thompson_client()
await thompson_client.register()

# Play a game
game_id = "game-123"
await acornsoft_client.join_game(game_id)
last_move = await acornsoft_client.play_game(game_id)
```

Or use manual move selection:

```python
from chess_commander.backends.p40_client import P40Config

client = create_p40_acornsoft_client()

fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
legal_moves = ["e2e4", "d2d4", "g1f3"]
clock = {"white_ms": 300000, "black_ms": 300000, "increment_ms": 0}

result = await client.choose_move(fen, legal_moves, clock)
print(f"Selected: {result.move_uci}")
```

See `examples/p40_client_example.py` for complete usage examples.

## Testing

```bash
python3 -m pytest tests/ -v
```

## Documentation

- [PR review regression tests](references/pr-review-regression-tests.md) — Interface and test patterns

## Current Status and Next Steps

- [x] Native backends implemented for Acornsoft, Thompson, Spectrum Chess I/II, 16K Superchess, The Turk, and 3D Chess
- [x] Complete the bounded Phase 3 emulator/oracle checkpoint; Thompson tactical fidelity remains explicitly unverified
- [x] Implement the shared P40 player client for the Acornsoft and Thompson profiles (Phase 4)
- [ ] Integrate the profiles with Punchess while preserving Punchess as the referee (Phase 5)
- [ ] Deploy Punchess and run bounded qualification matches/live games (Phase 6)

## License

Proprietary — Chess Commander Project

## Credits

- **David Thompson** — Original Thompson Chess algorithm (1970s)
- **Punchess** — Game referee system
