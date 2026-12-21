"""
Punchess Integration Module for Chess Commander.

This module provides integration helpers for connecting Chess Commander
backends to the Punchess chess server API.

Punchess API Endpoints:
- POST /api/agents/register - Register agent with metadata
- POST /api/lobby/join - Join lobby and get game assignment
- GET /api/games/{game_id} - Get game state
- POST /api/games/{game_id}/move - Submit move
- GET /api/games/{game_id}/report - Get game report
"""

import asyncio
import logging
from dataclasses import dataclass
from typing import Optional, Dict, Any, List
import aiohttp

logger = logging.getLogger(__name__)


@dataclass
class PunchessAgentRegistration:
    """Agent registration data for Punchess."""
    client_id: str
    display_name: str
    backend: str
    source_sha256: str
    strategy_revision: str
    p40_model: Optional[str] = None
    prompt_revision: Optional[str] = None


@dataclass
class PunchessGameState:
    """Game state from Punchess API."""
    game_id: str
    fen: str
    turn: str  # "white" or "black"
    legal_moves: List[str]
    status: str  # "active", "checkmate", "stalemate", "draw", etc.
    move_history: List[str]
    turn_agent_id: Optional[str] = None
    white_time_remaining: Optional[int] = None
    black_time_remaining: Optional[int] = None
    our_color: Optional[str] = None  # Set by client after registration


@dataclass
class PunchessGameReport:
    """Game report from Punchess API."""
    game_id: str
    result: str
    fen: str
    pgn: str
    moves: List[str]
    termination: str
    white_agent: Optional[Dict[str, Any]] = None
    black_agent: Optional[Dict[str, Any]] = None


class PunchessIntegration:
    """
    Integration helper for Chess Commander with Punchess server.
    
    Handles:
    - Agent registration with backend metadata
    - Lobby joining and game assignment
    - Game state polling
    - Move submission with validation
    - Report retrieval
    """
    
    def __init__(self, punchess_url: str = "http://localhost:2700"):
        self.punchess_url = punchess_url.rstrip('/')
        self.agent_id: Optional[str] = None
        self.registration_data: Optional[PunchessAgentRegistration] = None
        self._session: Optional[aiohttp.ClientSession] = None
    
    async def __aenter__(self):
        self._session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self._session:
            await self._session.close()
    
    async def register_agent(self, registration: PunchessAgentRegistration) -> bool:
        """
        Register agent with Punchess server.
        
        Args:
            registration: Agent registration data including backend metadata
            
        Returns:
            True if registration successful
        """
        if not self._session:
            self._session = aiohttp.ClientSession()
        
        url = f"{self.punchess_url}/api/agents/register"
        
        payload = {
            "client_id": registration.client_id,
            "display_name": registration.display_name,
            "metadata": {
                "backend": registration.backend,
                "source_sha256": registration.source_sha256,
                "strategy_revision": registration.strategy_revision,
                "p40_model": registration.p40_model,
                "prompt_revision": registration.prompt_revision
            }
        }
        
        try:
            async with self._session.post(url, json=payload) as response:
                if response.status == 200:
                    data = await response.json()
                    self.agent_id = data.get("agent_id")
                    self.registration_data = registration
                    logger.info(f"Registered agent {self.agent_id} as {registration.display_name}")
                    return True
                else:
                    logger.error(f"Registration failed: {response.status}")
                    return False
        except aiohttp.ClientError as e:
            logger.error(f"Registration error: {e}")
            return False
    
    async def join_lobby(self) -> Optional[str]:
        """
        Join Punchess lobby and wait for game assignment.
        
        Returns:
            Game ID if assigned, None otherwise
        """
        if not self.agent_id:
            logger.error("Not registered - call register_agent first")
            return None
        
        if not self._session:
            self._session = aiohttp.ClientSession()
        
        url = f"{self.punchess_url}/api/lobby/join"
        
        payload = {
            "agent_id": self.agent_id
        }
        
        try:
            async with self._session.post(url, json=payload) as response:
                if response.status == 200:
                    data = await response.json()
                    game_id = data.get("game_id")
                    if game_id:
                        logger.info(f"Assigned to game {game_id}")
                        return game_id
                    else:
                        logger.info("No game assigned yet")
                        return None
                else:
                    logger.error(f"Lobby join failed: {response.status}")
                    return None
        except aiohttp.ClientError as e:
            logger.error(f"Lobby join error: {e}")
            return None
    
    async def get_game_state(self, game_id: str) -> Optional[PunchessGameState]:
        """
        Get current game state.
        
        Args:
            game_id: Game identifier
            
        Returns:
            Game state or None if error
        """
        if not self._session:
            self._session = aiohttp.ClientSession()
        
        url = f"{self.punchess_url}/api/games/{game_id}"
        
        try:
            async with self._session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    # Determine our color based on agent_id
                    our_color = None
                    if self.agent_id:
                        white_agent = data.get("white_agent", {})
                        black_agent = data.get("black_agent", {})
                        if white_agent.get("agent_id") == self.agent_id:
                            our_color = "white"
                        elif black_agent.get("agent_id") == self.agent_id:
                            our_color = "black"
                    
                    return PunchessGameState(
                        game_id=game_id,
                        fen=data.get("fen", ""),
                        turn=data.get("turn", ""),
                        turn_agent_id=data.get("turn_agent_id"),
                        legal_moves=data.get("legal_moves", []),
                        status=data.get("status", "active"),
                        move_history=data.get("move_history", []),
                        white_time_remaining=data.get("white_time_remaining"),
                        black_time_remaining=data.get("black_time_remaining"),
                        our_color=our_color
                    )
                else:
                    logger.error(f"Get game state failed: {response.status}")
                    return None
        except aiohttp.ClientError as e:
            logger.error(f"Get game state error: {e}")
            return None
    
    async def submit_move(self, game_id: str, move_uci: str) -> bool:
        """
        Submit a move to Punchess.
        
        Args:
            game_id: Game identifier
            move_uci: Move in UCI format (e.g., "e2e4")
            
        Returns:
            True if move accepted
        """
        if not self.agent_id:
            logger.error("Not registered - call register_agent first")
            return False
        
        if not self._session:
            self._session = aiohttp.ClientSession()
        
        url = f"{self.punchess_url}/api/games/{game_id}/move"
        
        payload = {
            "agent_id": self.agent_id,
            "move": move_uci
        }
        
        try:
            async with self._session.post(url, json=payload) as response:
                if response.status == 200:
                    logger.info(f"Submitted move {move_uci} to game {game_id}")
                    return True
                else:
                    error_data = await response.json()
                    logger.error(f"Move submission failed: {error_data}")
                    return False
        except aiohttp.ClientError as e:
            logger.error(f"Move submission error: {e}")
            return False
    
    async def get_game_report(self, game_id: str) -> Optional[PunchessGameReport]:
        """
        Get game report after completion.
        
        Args:
            game_id: Game identifier
            
        Returns:
            Game report or None if error
        """
        if not self._session:
            self._session = aiohttp.ClientSession()
        
        url = f"{self.punchess_url}/api/games/{game_id}/report"
        
        try:
            async with self._session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    return PunchessGameReport(
                        game_id=game_id,
                        result=data.get("result", ""),
                        fen=data.get("fen", ""),
                        pgn=data.get("pgn", ""),
                        moves=data.get("moves", []),
                        termination=data.get("termination", ""),
                        white_agent=data.get("white_agent"),
                        black_agent=data.get("black_agent")
                    )
                else:
                    logger.error(f"Get report failed: {response.status}")
                    return None
        except aiohttp.ClientError as e:
            logger.error(f"Get report error: {e}")
            return None
    
    def is_our_turn(self, game_state: PunchessGameState) -> bool:
        """
        Check if it's our turn to move.
        
        Args:
            game_state: Current game state
            
        Returns:
            True if it's our turn
        """
        if not game_state.our_color or not game_state.turn:
            return False
        
        return game_state.turn.lower() == game_state.our_color.lower()
    
    def is_game_over(self, game_state: PunchessGameState) -> bool:
        """
        Check if game is over.
        
        Args:
            game_state: Current game state
            
        Returns:
            True if game is over
        """
        return game_state.status in ["checkmate", "stalemate", "draw", "resignation", "timeout"]
    
    async def play_game_loop(
        self,
        game_id: str,
        move_selector,
        max_moves: int = 200,
        poll_interval: float = 1.0
    ) -> Optional[PunchessGameReport]:
        """
        Main game loop - polls state, selects moves, submits them.
        
        Args:
            game_id: Game identifier
            move_selector: Async function that takes (fen, legal_moves, clock) and returns move_uci
            max_moves: Maximum moves before timeout
            poll_interval: Seconds between polls when not our turn
            
        Returns:
            Game report if completed, None otherwise
        """
        move_count = 0
        
        while move_count < max_moves:
            # Get game state
            game_state = await self.get_game_state(game_id)
            
            if not game_state:
                logger.error(f"Failed to get game state for {game_id}")
                return None
            
            # Check if game is over
            if self.is_game_over(game_state):
                logger.info(f"Game {game_id} ended: {game_state.status}")
                return await self.get_game_report(game_id)
            
            # Check if it's our turn
            if not self.is_our_turn(game_state):
                logger.debug(f"Not our turn in game {game_id}, waiting...")
                await asyncio.sleep(poll_interval)
                continue
            
            # Get legal moves
            legal_moves = game_state.legal_moves
            if not legal_moves:
                logger.error(f"No legal moves in game {game_id}")
                return None
            
            # Select move
            clock = {
                "white_ms": game_state.white_time_remaining or 300000,
                "black_ms": game_state.black_time_remaining or 300000,
                "increment_ms": 0
            }
            
            move_uci = await move_selector(
                fen=game_state.fen,
                legal_moves=legal_moves,
                clock=clock,
                move_history=game_state.move_history
            )
            
            if not move_uci:
                logger.error("Move selector returned None")
                return None
            
            # Submit move
            success = await self.submit_move(game_id, move_uci)
            
            if not success:
                # Re-read state to check if move was accepted
                updated_state = await self.get_game_state(game_id)
                if updated_state and updated_state.fen == game_state.fen:
                    # FEN unchanged, move didn't go through
                    # Re-validate move legality before retry
                    if move_uci in updated_state.legal_moves:
                        logger.warning(f"Move {move_uci} not accepted, FEN unchanged, retrying")
                        continue
                    else:
                        logger.error(f"Move {move_uci} no longer legal after state re-read")
                        return None
                else:
                    # FEN changed or state updated, move was accepted
                    logger.info(f"Move {move_uci} accepted (state changed)")
            
            move_count += 1
            logger.info(f"Move {move_count}: {move_uci}")
        
        logger.error(f"Game {game_id} exceeded max moves ({max_moves})")
        return None