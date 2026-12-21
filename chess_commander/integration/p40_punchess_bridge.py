"""
P40-Punchess Bridge for Chess Commander.

This module connects the P40 player client (Phase 4) with the Punchess
integration layer (Phase 5) to create a complete chess-playing agent.
"""

import asyncio
import logging
from typing import Optional, Dict, Any

from .punchess_integration import (
    PunchessIntegration,
    PunchessAgentRegistration,
    PunchessGameState
)
from ..backends.p40_client import (
    P40PlayerClient,
    create_p40_acornsoft_client,
    create_p40_thompson_client
)

logger = logging.getLogger(__name__)


class P40PunchessBridge:
    """
    Bridge between P40 player client and Punchess server.
    
    Coordinates:
    - Agent registration with Punchess
    - Game loop coordination
    - Move selection via P40
    - Evidence preservation
    """
    
    def __init__(
        self,
        p40_client: P40PlayerClient,
        punchess_url: str = "http://localhost:2700"
    ):
        self.p40_client = p40_client
        self.punchess = PunchessIntegration(punchess_url)
        self._registered = False
    
    async def register(self, display_name: Optional[str] = None) -> bool:
        """
        Register with Punchess using P40 client's profile.
        
        Args:
            display_name: Optional display name (defaults to profile_id)
            
        Returns:
            True if registration successful
        """
        if self._registered:
            return True
        
        profile = self.p40_client.profile
        
        registration = PunchessAgentRegistration(
            client_id=profile.profile_id,
            display_name=display_name or profile.profile_id,
            backend=profile.backend_type.value,
            source_sha256=profile.source_sha256,
            strategy_revision=profile.strategy_revision,
            p40_model=profile.p40_config.model,
            prompt_revision=profile.p40_config.prompt_revision
        )
        
        success = await self.punchess.register_agent(registration)
        
        if success:
            self._registered = True
            logger.info(f"Registered {profile.profile_id} with Punchess")
        
        return success
    
    async def move_selector(
        self,
        fen: str,
        legal_moves: list,
        clock: Dict[str, int],
        move_history: list
    ) -> Optional[str]:
        """
        Move selector function for Punchess game loop.
        
        Args:
            fen: Current position FEN
            legal_moves: List of legal UCI moves
            clock: Time control dict
            move_history: Move history
            
        Returns:
            Selected move in UCI format, or None on error
        """
        result = await self.p40_client.choose_move(
            fen=fen,
            legal_moves=legal_moves,
            clock=clock,
            move_history=move_history
        )
        
        if result.status == "ok" and result.move_uci:
            logger.info(f"Selected move: {result.move_uci}")
            return result.move_uci
        else:
            failure_reason = result.evidence.failure_reason if result.evidence else "unknown"
            logger.error(f"Move selection failed: {failure_reason}")
            return None
    
    async def play_game(
        self,
        game_id: str,
        max_moves: int = 200
    ) -> Optional[Dict[str, Any]]:
        """
        Play a complete game on Punchess.
        
        Args:
            game_id: Game identifier
            max_moves: Maximum moves before timeout
            
        Returns:
            Game report or None if failed
        """
        if not self._registered:
            await self.register()
        
        logger.info(f"Starting game {game_id} with {self.p40_client.profile.profile_id}")
        
        report = await self.punchess.play_game_loop(
            game_id=game_id,
            move_selector=self.move_selector,
            max_moves=max_moves
        )
        
        if report:
            logger.info(f"Game {game_id} completed: {report.result}")
            
            # Convert report to dict for serialization
            return {
                "game_id": report.game_id,
                "result": report.result,
                "fen": report.fen,
                "pgn": report.pgn,
                "moves": report.moves,
                "termination": report.termination,
                "backend": self.p40_client.profile.backend_type.value,
                "source_sha256": self.p40_client.profile.source_sha256,
                "strategy_revision": self.p40_client.profile.strategy_revision,
                "p40_model": self.p40_client.profile.p40_config.model
            }
        else:
            logger.error(f"Game {game_id} failed or incomplete")
            return None
    
    async def join_and_play(
        self,
        max_moves: int = 200,
        max_lobby_retries: int = 10
    ) -> Optional[Dict[str, Any]]:
        """
        Join lobby, wait for game assignment, and play.
        
        Args:
            max_moves: Maximum moves per game
            max_lobby_retries: Maximum lobby join attempts
            
        Returns:
            Game report if completed, None otherwise
        """
        if not self._registered:
            await self.register()
        
        # Join lobby with retry limit
        game_id = None
        for attempt in range(max_lobby_retries):
            game_id = await self.punchess.join_lobby()
            if game_id:
                break
            logger.info(f"No game assigned yet (attempt {attempt + 1}/{max_lobby_retries}), retrying...")
            await asyncio.sleep(2)
        
        if not game_id:
            logger.error(f"Failed to join lobby after {max_lobby_retries} retries")
            return None
        
        # Play the game
        report = await self.play_game(game_id, max_moves)
        return report


# Factory functions for the two profiles
def create_acornsoft_bridge(
    punchess_url: str = "http://localhost:2700"
) -> P40PunchessBridge:
    """Create bridge for Acornsoft profile."""
    p40_client = create_p40_acornsoft_client(punchess_url)
    return P40PunchessBridge(p40_client, punchess_url)


def create_thompson_bridge(
    punchess_url: str = "http://localhost:2700"
) -> P40PunchessBridge:
    """Create bridge for Thompson profile."""
    p40_client = create_p40_thompson_client(punchess_url)
    return P40PunchessBridge(p40_client, punchess_url)