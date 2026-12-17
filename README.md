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
│       └── punchess_client.py # Punchess integration
├── tests/                    # Unit tests
│   └── test_thompson_backend.py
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

## Testing

```bash
python3 -m pytest tests/ -v
```

## Documentation

- [PR review regression tests](references/pr-review-regression-tests.md) — Interface and test patterns

## Current Status and Next Steps

- [x] Native backends implemented for Acornsoft, Thompson, Spectrum Chess I/II, 16K Superchess, The Turk, and 3D Chess
- [x] Complete the bounded Phase 3 emulator/oracle checkpoint; Thompson tactical fidelity remains explicitly unverified
- [ ] Implement the shared P40 player client for the Acornsoft and Thompson profiles
- [ ] Integrate the profiles with Punchess while preserving Punchess as the referee
- [ ] Deploy Punchess and run bounded qualification matches/live games

## License

Proprietary — Chess Commander Project

## Credits

- **David Thompson** — Original Thompson Chess algorithm (1970s)
- **Punchess** — Game referee system
