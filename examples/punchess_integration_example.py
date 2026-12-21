"""
Example usage of Phase 5 Punchess Integration.

This demonstrates how to use the P40-Punchess bridge to play games
using the Acornsoft and Thompson profiles.
"""

import asyncio
import logging
from chess_commander.integration import (
    create_acornsoft_bridge,
    create_thompson_bridge
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)


async def play_with_acornsoft(punchess_url: str = "http://localhost:2700"):
    """Play a game using the Acornsoft profile."""
    print("=== Acornsoft Profile ===")
    
    # Create bridge
    bridge = create_acornsoft_bridge(punchess_url)
    
    # Register with Punchess
    await bridge.register(display_name="Acornsoft Chess Bot")
    
    # Join lobby and play
    result = await bridge.join_and_play(max_moves=100)
    
    if result:
        print(f"\nGame completed!")
        print(f"Result: {result['result']}")
        print(f"Moves: {len(result['moves'])}")
        print(f"Backend: {result['backend']}")
        print(f"Strategy: {result['strategy_revision']}")
        print(f"PGN:\n{result['pgn']}")
    else:
        print("Game did not complete")


async def play_with_thompson(punchess_url: str = "http://localhost:2700"):
    """Play a game using the Thompson profile."""
    print("\n=== Thompson Profile ===")
    
    # Create bridge
    bridge = create_thompson_bridge(punchess_url)
    
    # Register with Punchess
    await bridge.register(display_name="Thompson Chess Bot")
    
    # Join lobby and play
    result = await bridge.join_and_play(max_moves=100)
    
    if result:
        print(f"\nGame completed!")
        print(f"Result: {result['result']}")
        print(f"Moves: {len(result['moves'])}")
        print(f"Backend: {result['backend']}")
        print(f"Strategy: {result['strategy_revision']}")
    else:
        print("Game did not complete")


async def play_specific_game(game_id: str, profile: str = "acornsoft"):
    """Play a specific game instead of joining lobby."""
    if profile == "acornsoft":
        bridge = create_acornsoft_bridge()
    else:
        bridge = create_thompson_bridge()
    
    await bridge.register()
    
    result = await bridge.play_game(game_id)
    
    if result:
        print(f"Game {game_id} completed: {result['result']}")
    else:
        print(f"Game {game_id} failed")


async def compare_profiles(punchess_url: str = "http://localhost:2700"):
    """Compare both profiles on the same position."""
    from chess_commander.backends.p40_client import (
        create_p40_acornsoft_client,
        create_p40_thompson_client
    )
    
    acornsoft_client = create_p40_acornsoft_client(punchess_url)
    thompson_client = create_p40_thompson_client(punchess_url)
    
    # Test position
    fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
    legal_moves = ["e2e4", "d2d4", "g1f3", "b1c3"]
    clock = {"white_ms": 300000, "black_ms": 300000, "increment_ms": 0}
    
    print("\n=== Profile Comparison ===")
    print(f"Position: {fen}")
    print(f"Legal moves: {legal_moves}")
    
    acornsoft_result = await acornsoft_client.choose_move(fen, legal_moves, clock)
    thompson_result = await thompson_client.choose_move(fen, legal_moves, clock)
    
    print(f"\nAcornsoft: {acornsoft_result.move_uci}")
    print(f"Thompson: {thompson_result.move_uci}")
    print(f"Agreement: {acornsoft_result.move_uci == thompson_result.move_uci}")


async def main():
    """Main example runner."""
    print("Chess Commander Phase 5 - Punchess Integration Examples\n")
    
    # Example 1: Compare profiles (doesn't require Punchess server)
    await compare_profiles()
    
    # Example 2: Play with Acornsoft (requires running Punchess server)
    # Uncomment to test with actual server
    # await play_with_acornsoft("http://localhost:2700")
    
    # Example 3: Play with Thompson (requires running Punchess server)
    # await play_with_thompson("http://localhost:2700")
    
    # Example 4: Play specific game
    # await play_specific_game("game-123", "acornsoft")


if __name__ == "__main__":
    asyncio.run(main())