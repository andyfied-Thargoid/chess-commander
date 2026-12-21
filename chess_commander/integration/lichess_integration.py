"""
Lichess Integration Module for Chess Commander.

This module provides integration helpers for connecting Chess Commander
backends to the Lichess chess server API.

Lichess Bot API Endpoints:
- GET /api/account - Verify authentication
- GET /api/stream/event - Stream challenges and game notifications
- POST /api/challenge/{username} - Create outgoing challenge
- POST /api/challenge/{challengeId}/accept - Accept incoming challenge
- GET /api/bot/game/stream/{gameId} - Stream game state
- POST /api/bot/game/{gameId}/move/{move} - Submit move
- GET /api/game/{gameId} - Get game state and report
"""

import asyncio
import json
import logging
from dataclasses import dataclass
from typing import Optional, Dict, Any, List
import aiohttp

logger = logging.getLogger(__name__)


@dataclass
class LichessBotConfig:
    """Bot configuration for Lichess."""
    username: str
    token: str  # OAuth2 token with bot:play scope
    base_url: str = "https://lichess.org"


@dataclass
class LichessChallenge:
    """Challenge data from Lichess."""
    challenge_id: str
    opponent: str
    color: str  # "white" or "black"
    status: str  # "created", "started", "declined", etc.
    variant: Optional[str] = None
    speed: Optional[str] = None
    time_control: Optional[Dict[str, Any]] = None


@dataclass
class LichessGameState:
    """Game state from Lichess API."""
    game_id: str
    fen: str
    turn: str  # "white" or "black"
    legal_moves: List[str]
    status: str  # "created", "started", "abort", "mate", "stalemate", "draw", etc.
    move_history: List[str]
    our_color: Optional[str] = None
    white_time_remaining: Optional[int] = None
    black_time_remaining: Optional[int] = None


@dataclass
class LichessGameReport:
    """Game report from Lichess API."""
    game_id: str
    result: str
    fen: str
    pgn: str
    moves: List[str]
    termination: str
    white_player: Optional[Dict[str, Any]] = None
    black_player: Optional[Dict[str, Any]] = None


class LichessIntegration:
    """
    Integration helper for Chess Commander with Lichess server.
    
    Handles:
    - OAuth2 authentication
    - Event stream connection for challenges
    - Challenge creation and acceptance
    - Game streaming and state polling
    - Move submission with validation
    - Report retrieval
    """
    
    def __init__(self, config: LichessBotConfig):
        self.config = config
        self.base_url = config.base_url.rstrip('/')
        self.agent_id: Optional[str] = None
        self._session: Optional[aiohttp.ClientSession] = None
        self._authenticated = False
    
    @property
    def headers(self) -> Dict[str, str]:
        """Get authentication headers for Lichess API."""
        return {
            "Authorization": f"Bearer {self.config.token}"
        }
    
    async def __aenter__(self):
        self._session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self._session:
            await self._session.close()
    
    async def authenticate(self) -> bool:
        """
        Authenticate with Lichess using OAuth2 token.
        
        Returns:
            True if authenticated successfully
        """
        if self._authenticated:
            return True
        
        if not self._session:
            self._session = aiohttp.ClientSession()
        
        url = f"{self.base_url}/api/account"
        
        try:
            async with self._session.get(url, headers=self.headers) as response:
                if response.status == 200:
                    data = await response.json()
                    self.agent_id = data.get("id")
                    self._authenticated = True
                    logger.info(f"Authenticated as {self.config.username}")
                    return True
                else:
                    logger.error(f"Authentication failed: {response.status}")
                    return False
        except aiohttp.ClientError as e:
            logger.error(f"Authentication error: {e}")
            return False
    
    async def connect_event_stream(self) -> Optional[Dict[str, Any]]:
        """
        Connect to Lichess event stream for challenges and game notifications.
        
        Returns:
            First event from stream, or None if error
        """
        if not self._authenticated:
            await self.authenticate()
        
        if not self._session:
            self._session = aiohttp.ClientSession()
        
        url = f"{self.base_url}/api/stream/event"
        
        try:
            async with self._session.get(url, headers=self.headers) as response:
                if response.status == 200:
                    # Read first event
                    async for line in response.content:
                        if line:
                            event = json.loads(line.decode('utf-8'))
                            return event
                else:
                    logger.error(f"Failed to connect to event stream: {response.status}")
                    return None
        except aiohttp.ClientError as e:
            logger.error(f"Event stream error: {e}")
            return None
    
    async def create_challenge(
        self,
        opponent_username: str,
        variant: str = "standard",
        speed: str = "blitz",
        time_minutes: int = 5,
        time_increment_seconds: int = 0
    ) -> Optional[str]:
        """
        Create an outgoing challenge to another player.
        
        Args:
            opponent_username: Username of opponent
            variant: Chess variant (standard, chess960, etc.)
            speed: Game speed (bullet, blitz, classical, etc.)
            time_minutes: Initial time in minutes
            time_increment_seconds: Increment per move in seconds
            
        Returns:
            Challenge ID if created, None otherwise
        """
        if not self._authenticated:
            await self.authenticate()
        
        if not self._session:
            self._session = aiohttp.ClientSession()
        
        url = f"{self.base_url}/api/challenge/{opponent_username}"
        
        payload = {
            "variant": variant,
            "speed": speed,
            "timeControl": {
                "type": "clock",
                "limit": time_minutes,
                "increment": time_increment_seconds
            }
        }
        
        try:
            async with self._session.post(url, json=payload, headers=self.headers) as response:
                if response.status == 200:
                    data = await response.json()
                    challenge_id = data.get("challenge", {}).get("id")
                    logger.info(f"Created challenge {challenge_id} to {opponent_username}")
                    return challenge_id
                else:
                    logger.error(f"Challenge creation failed: {response.status}")
                    return None
        except aiohttp.ClientError as e:
            logger.error(f"Challenge creation error: {e}")
            return None
    
    async def accept_challenge(self, challenge_id: str) -> bool:
        """
        Accept an incoming challenge.
        
        Args:
            challenge_id: Challenge identifier
            
        Returns:
            True if accepted successfully
        """
        if not self._authenticated:
            await self.authenticate()
        
        if not self._session:
            self._session = aiohttp.ClientSession()
        
        url = f"{self.base_url}/api/challenge/{challenge_id}/accept"
        
        try:
            async with self._session.post(url, headers=self.headers) as response:
                if response.status == 200:
                    logger.info(f"Accepted challenge {challenge_id}")
                    return True
                else:
                    logger.error(f"Challenge acceptance failed: {response.status}")
                    return False
        except aiohttp.ClientError as e:
            logger.error(f"Challenge acceptance error: {e}")
            return False
    
    async def get_game_state(self, game_id: str) -> Optional[LichessGameState]:
        """
        Get current game state.
        
        Args:
            game_id: Game identifier
            
        Returns:
            Game state or None if error
        """
        if not self._authenticated:
            await self.authenticate()
        
        if not self._session:
            self._session = aiohttp.ClientSession()
        
        url = f"{self.base_url}/api/game/{game_id}"
        
        try:
            async with self._session.get(url, headers=self.headers) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    # Determine our color
                    our_color = None
                    if self.agent_id:
                        white_player = data.get("white", {})
                        black_player = data.get("black", {})
                        if white_player.get("id") == self.agent_id:
                            our_color = "white"
                        elif black_player.get("id") == self.agent_id:
                            our_color = "black"
                    
                    # Extract legal moves if available
                    legal_moves = data.get("legalMoves", [])
                    
                    # Extract move history
                    moves = data.get("moves", "")
                    move_history = moves.split() if moves else []
                    
                    # Extract clock times
                    clock = data.get("clock", {})
                    white_time = clock.get("white", {}).get("millis")
                    black_time = clock.get("black", {}).get("millis")
                    
                    return LichessGameState(
                        game_id=game_id,
                        fen=data.get("fen", ""),
                        turn=data.get("turn", ""),
                        legal_moves=legal_moves,
                        status=data.get("status", "started"),
                        move_history=move_history,
                        our_color=our_color,
                        white_time_remaining=white_time,
                        black_time_remaining=black_time
                    )
                else:
                    logger.error(f"Get game state failed: {response.status}")
                    return None
        except aiohttp.ClientError as e:
            logger.error(f"Get game state error: {e}")
            return None
    
    async def stream_game(self, game_id: str) -> Optional[LichessGameState]:
        """
        Connect to Lichess game stream for real-time updates.
        
        Args:
            game_id: Game identifier
            
        Returns:
            First game state from stream, or None if error
        """
        if not self._authenticated:
            await self.authenticate()
        
        if not self._session:
            self._session = aiohttp.ClientSession()
        
        url = f"{self.base_url}/api/bot/game/stream/{game_id}"
        
        try:
            async with self._session.get(url, headers=self.headers) as response:
                if response.status == 200:
                    # Read first game state
                    async for line in response.content:
                        if line:
                            data = json.loads(line.decode('utf-8'))
                            # Convert to LichessGameState
                            # (simplified - real implementation would parse full game state)
                            return LichessGameState(
                                game_id=game_id,
                                fen=data.get("fen", ""),
                                turn=data.get("turn", ""),
                                legal_moves=[],  # Would need to derive from FEN
                                status=data.get("status", "started"),
                                move_history=[],
                                our_color=None
                            )
                else:
                    logger.error(f"Failed to connect to game stream: {response.status}")
                    return None
        except aiohttp.ClientError as e:
            logger.error(f"Game stream error: {e}")
            return None
    
    async def submit_move(self, game_id: str, move_uci: str) -> bool:
        """
        Submit a move to Lichess.
        
        Args:
            game_id: Game identifier
            move_uci: Move in UCI format (e.g., "e2e4")
            
        Returns:
            True if move accepted
        """
        if not self._authenticated:
            await self.authenticate()
        
        if not self._session:
            self._session = aiohttp.ClientSession()
        
        url = f"{self.base_url}/api/bot/game/{game_id}/move/{move_uci}"
        
        try:
            async with self._session.post(url, headers=self.headers) as response:
                if response.status == 200:
                    logger.info(f"Submitted move {move_uci} to game {game_id}")
                    return True
                else:
                    error_data = await response.text()
                    logger.error(f"Move submission failed: {error_data}")
                    return False
        except aiohttp.ClientError as e:
            logger.error(f"Move submission error: {e}")
            return False
    
    async def get_game_report(self, game_id: str) -> Optional[LichessGameReport]:
        """
        Get game report after completion.
        
        Args:
            game_id: Game identifier
            
        Returns:
            Game report or None if error
        """
        if not self._authenticated:
            await self.authenticate()
        
        if not self._session:
            self._session = aiohttp.ClientSession()
        
        url = f"{self.base_url}/api/game/{game_id}"
        
        try:
            async with self._session.get(url, headers=self.headers) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    # Extract PGN
                    pgn_url = f"{self.base_url}/game/{game_id}.pgn"
                    pgn = ""
                    async with self._session.get(pgn_url) as pgn_response:
                        if pgn_response.status == 200:
                            pgn = await pgn_response.text()
                    
                    # Extract moves
                    moves = data.get("moves", "")
                    move_list = moves.split() if moves else []
                    
                    # Determine result and termination
                    status = data.get("status", "")
                    winner = data.get("winner")
                    
                    if status == "mate":
                        result = "1-0" if winner == "white" else "0-1"
                        termination = "checkmate"
                    elif status == "stalemate":
                        result = "1/2-1/2"
                        termination = "stalemate"
                    elif status == "draw":
                        result = "1/2-1/2"
                        termination = "draw"
                    elif status == "resign":
                        result = "1-0" if winner == "white" else "0-1"
                        termination = "resignation"
                    elif status == "timeout":
                        result = "1-0" if winner == "white" else "0-1"
                        termination = "timeout"
                    else:
                        result = "*"
                        termination = "unknown"
                    
                    return LichessGameReport(
                        game_id=game_id,
                        result=result,
                        fen=data.get("fen", ""),
                        pgn=pgn,
                        moves=move_list,
                        termination=termination,
                        white_player=data.get("white"),
                        black_player=data.get("black")
                    )
                else:
                    logger.error(f"Get report failed: {response.status}")
                    return None
        except aiohttp.ClientError as e:
            logger.error(f"Get report error: {e}")
            return None
    
    def is_our_turn(self, game_state: LichessGameState) -> bool:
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
    
    def is_game_over(self, game_state: LichessGameState) -> bool:
        """
        Check if game is over.
        
        Args:
            game_state: Current game state
            
        Returns:
            True if game is over
        """
        return game_state.status in ["mate", "stalemate", "draw", "resign", "timeout", "abort"]
    
    async def play_game_loop(
        self,
        game_id: str,
        move_selector,
        max_moves: int = 200,
        poll_interval: float = 1.0
    ) -> Optional[LichessGameReport]:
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