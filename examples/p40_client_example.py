"""
Example usage of P40 Player Client for Chess Commander.

This demonstrates how to use the P40 client to play games on Punchess
using either the Acornsoft or Thompson backend profiles.
"""

import asyncio
from chess_commander.backends.p40_client import (
    create_p40_acornsoft_client,
    create_p40_thompson_client
)


async def play_with_acornsoft():
    """Play a game using the Acornsoft profile."""
    # Create client with default Punchess URL
    client = create_p40_acornsoft_client()
    
    # Or specify custom Punchess URL
    # client = create_p40_acornsoft_client("http://punchess.local:8000")
    
    # Register with Punchess
    await client.register()
    
    # List available games
    games = await client.join_lobby()
    print(f"Available games: {games}")
    
    if not games:
        print("No games available")
        return
    
    # Join the first game
    game_id = games[0]
    print(f"Joining game: {game_id}")
    
    # Play the game (this will loop until completion)
    last_move = await client.play_game(game_id)
    print(f"Game completed. Last move: {last_move}")
    
    # Get final report
    report = await client.get_game_report(game_id)
    if report:
        print(f"Game report: {report}")


async def play_with_thompson():
    """Play a game using the Thompson profile."""
    # Create client
    client = create_p40_thompson_client()
    
    # Register
    await client.register()
    
    # List and join a game
    games = await client.join_lobby()
    if not games:
        print("No games available")
        return
    
    game_id = games[0]
    await client.join_game(game_id)
    
    # Play
    last_move = await client.play_game(game_id)
    print(f"Thompson game completed. Last move: {last_move}")


async def manual_move_selection():
    """Example of manual move selection without full game loop."""
    from chess_commander.backends.p40_client import P40Config
    
    client = create_p40_acornsoft_client()
    
    # Example position from starting position
    fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
    legal_moves = ["e2e4", "d2d4", "g1f3", "b1c3", "c2c4", "a2a4", "h2h4"]
    clock = {
        "white_ms": 300000,
        "black_ms": 300000,
        "increment_ms": 0
    }
    
    # Get move from P40
    move_result = await client.choose_move(fen, legal_moves, clock)
    
    if move_result.status == "ok":
        print(f"Selected move: {move_result.move_uci}")
        print(f"Evidence: {move_result.evidence}")
    else:
        failure_reason = move_result.evidence.failure_reason if move_result.evidence else "unknown"
        print(f"Move selection failed: {failure_reason}")


async def compare_profiles():
    """Compare Acornsoft and Thompson profiles on the same position."""
    acornsoft_client = create_p40_acornsoft_client()
    thompson_client = create_p40_thompson_client()
    
    fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
    legal_moves = ["e2e4", "d2d4", "g1f3", "b1c3"]
    clock = {"white_ms": 300000, "black_ms": 300000, "increment_ms": 0}
    
    # Get moves from both profiles
    acornsoft_result = await acornsoft_client.choose_move(fen, legal_moves, clock)
    thompson_result = await thompson_client.choose_move(fen, legal_moves, clock)
    
    print("Acornsoft choice:", acornsoft_result.move_uci)
    print("Thompson choice:", thompson_result.move_uci)
    print("Agreement:", acornsoft_result.move_uci == thompson_result.move_uci)


async def main():
    """Main example runner."""
    print("=== Chess Commander P40 Client Examples ===\n")
    
    # Example 1: Manual move selection
    print("1. Manual move selection:")
    await manual_move_selection()
    print()
    
    # Example 2: Compare profiles
    print("2. Compare Acornsoft vs Thompson:")
    await compare_profiles()
    print()
    
    # Example 3: Full game play (commented out - requires running Punchess server)
    # print("3. Playing with Acornsoft:")
    # await play_with_acornsoft()
    # print()
    # 
    # print("4. Playing with Thompson:")
    # await play_with_thompson()


if __name__ == "__main__":
    asyncio.run(main())