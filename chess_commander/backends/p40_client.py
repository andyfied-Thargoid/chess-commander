"""
P40 Player Client for Chess Commander.

Implements a shared P40 (llama.cpp) client for the Acornsoft and Thompson
profiles. This client:
- Registers with backend, source hash, strategy revision, and P40 metadata
- Joins the Punchess lobby
- Polls game state
- Calls the selected backend strategy/P40 prompt
- Submits exactly one UCI move per turn
- Handles ambiguous responses safely (re-reads state before retry)
- Preserves Punchess report plus strategy evidence

Punchess remains the referee and match authority.
"""

import asyncio
import json
import time
import logging
from dataclasses import dataclass, asdict
from typing import Optional, Dict, Any, List
import aiohttp

from .interface import MoveResult, MoveEvidence, BackendType, ChessBackend

logger = logging.getLogger(__name__)


@dataclass
class P40Config:
    """Configuration for P40 endpoint."""
    endpoint: str = "http://127.0.0.1:11436/v1"
    model: str = "qwen4-ud-iq4_xs"
    prompt_revision: str = "p40-chess-v1"
    temperature: float = 0.7
    max_tokens: int = 100


@dataclass
class PlayerProfile:
    """Profile for a P40 player client."""
    profile_id: str
    backend_type: BackendType
    source_sha256: str
    strategy_revision: str
    p40_config: P40Config


class P40Client:
    """Client for interacting with P40 llama.cpp endpoint."""
    
    def __init__(self, config: P40Config):
        self.config = config
        self.session: Optional[aiohttp.ClientSession] = None
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def complete(
        self,
        prompt: str,
        system_prompt: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Send a completion request to P40.
        
        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            
        Returns:
            Response dict with 'content' and metadata
        """
        if not self.session:
            self.session = aiohttp.ClientSession()
        
        url = f"{self.config.endpoint}/chat/completions"
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        payload = {
            "model": self.config.model,
            "messages": messages,
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
            "stream": False
        }
        
        try:
            async with self.session.post(url, json=payload) as response:
                if response.status != 200:
                    logger.error(f"P40 request failed: {response.status}")
                    return {"error": f"HTTP {response.status}"}
                
                data = await response.json()
                return {
                    "content": data["choices"][0]["message"]["content"],
                    "model": data.get("model"),
                    "usage": data.get("usage")
                }
        except aiohttp.ClientError as e:
            logger.error(f"P40 client error: {e}")
            return {"error": str(e)}


class P40PlayerClient:
    """
    High-level P40 player client for Punchess.
    
    Implements the Phase 4 client flow:
    1. Register with backend, source hash, strategy revision, P40 metadata
    2. Join Punchess lobby
    3. Poll game state
    4. Call backend strategy/P40 prompt
    5. Parse exactly one UCI move
    6. Submit once to Punchess
    7. Handle ambiguous responses safely
    8. Stop on completion and preserve report
    """
    
    def __init__(
        self,
        profile: PlayerProfile,
        punchess_url: str = "http://localhost:8000",
        backend: Optional[ChessBackend] = None
    ):
        self.profile = profile
        self.punchess_url = punchess_url.rstrip('/')
        self.p40_client = P40Client(profile.p40_config)
        self.backend = backend
        
        self._registered = False
        self._current_game: Optional[str] = None
    
    async def register(self) -> bool:
        """
        Register with Punchess lobby.
        
        Returns:
            True if registered successfully
        """
        if self._registered:
            return True
        
        url = f"{self.punchess_url}/api/register"
        
        registration_data = {
            "client_id": self.profile.profile_id,
            "backend": self.profile.backend_type.value,
            "source_sha256": self.profile.source_sha256,
            "strategy_revision": self.profile.strategy_revision,
            "p40_model": self.profile.p40_config.model,
            "prompt_revision": self.profile.p40_config.prompt_revision
        }
        
        async with aiohttp.ClientSession() as session:
            try:
                async with session.post(url, json=registration_data) as response:
                    if response.status == 200:
                        self._registered = True
                        logger.info(f"Registered as {self.profile.profile_id}")
                        return True
                    else:
                        logger.error(f"Registration failed: {response.status}")
                        return False
            except aiohttp.ClientError as e:
                logger.error(f"Registration error: {e}")
                return False
    
    async def join_lobby(self) -> List[str]:
        """
        Join Punchess lobby and get available games.
        
        Returns:
            List of game IDs
        """
        if not self._registered:
            await self.register()
        
        url = f"{self.punchess_url}/api/games"
        
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data.get("game_ids", [])
                    else:
                        logger.error(f"Failed to list games: {response.status}")
                        return []
            except aiohttp.ClientError as e:
                logger.error(f"List games error: {e}")
                return []
    
    async def join_game(self, game_id: str) -> bool:
        """
        Join a specific game.
        
        Args:
            game_id: Game identifier
            
        Returns:
            True if joined successfully
        """
        if not self._registered:
            await self.register()
        
        url = f"{self.punchess_url}/api/join"
        
        data = {
            "game_id": game_id,
            "client_id": self.profile.profile_id,
            "backend": self.profile.backend_type.value
        }
        
        async with aiohttp.ClientSession() as session:
            try:
                async with session.post(url, json=data) as response:
                    if response.status == 200:
                        self._current_game = game_id
                        logger.info(f"Joined game {game_id}")
                        return True
                    else:
                        logger.error(f"Join game failed: {response.status}")
                        return False
            except aiohttp.ClientError as e:
                logger.error(f"Join game error: {e}")
                return False
    
    async def get_game_state(self, game_id: str) -> Optional[Dict[str, Any]]:
        """
        Get current game state.
        
        Args:
            game_id: Game identifier
            
        Returns:
            Game state dict or None if error
        """
        url = f"{self.punchess_url}/api/games/{game_id}"
        
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        return None
            except aiohttp.ClientError as e:
                logger.error(f"Get game state error: {e}")
                return None
    
    def build_p40_prompt(
        self,
        fen: str,
        legal_moves: List[str],
        move_history: Optional[List[str]] = None
    ) -> str:
        """
        Build P40 prompt for move selection.
        
        Args:
            fen: Current position FEN
            legal_moves: List of legal UCI moves
            move_history: Optional move history
            
        Returns:
            Formatted prompt string
        """
        prompt_parts = [
            "You are a chess engine playing a game.",
            f"Current position (FEN): {fen}",
            f"Legal moves: {', '.join(legal_moves)}"
        ]
        
        if move_history:
            prompt_parts.append(f"Move history: {' '.join(move_history)}")
        
        prompt_parts.append(
            "Select exactly one legal move in UCI format (e.g., e2e4). "
            "Output ONLY the move, nothing else."
        )
        
        return "\n\n".join(prompt_parts)
    
    def build_strategy_context(self) -> str:
        """
        Build strategy context for P40 based on backend type.
        
        Returns:
            Strategy description string
        """
        if self.profile.backend_type == BackendType.ACORNSOFT:
            return (
                "Acornsoft Chess V2.1 strategy: Bounded native approximation with "
                "minimax search and piece-square evaluation."
            )
        elif self.profile.backend_type == BackendType.THOMPSON:
            return (
                "Thompson Chess (David Thompson) strategy: Minimax with alpha-beta "
                "pruning and piece-square tables. Center control evaluation."
            )
        else:
            return f"{self.profile.backend_type.value} chess strategy"
    
    async def choose_move(
        self,
        fen: str,
        legal_moves: List[str],
        clock: Dict[str, int],
        move_history: Optional[List[str]] = None
    ) -> MoveResult:
        """
        Choose a move using P40 with backend strategy context.
        
        Args:
            fen: Current position FEN
            legal_moves: List of legal UCI moves
            clock: Time control dict
            move_history: Optional move history
            
        Returns:
            MoveResult with selected move and evidence
        """
        start_time = time.time()
        request_id = f"{self.profile.profile_id}-{int(start_time * 1000)}"
        
        # Build P40 prompt with strategy context
        strategy_context = self.build_strategy_context()
        user_prompt = self.build_p40_prompt(fen, legal_moves, move_history)
        
        system_prompt = f"""You are a chess engine using the {strategy_context}
You must select exactly one legal move from the provided list.
Output ONLY the UCI move (e.g., e2e4), nothing else."""
        
        # Call P40
        response = await self.p40_client.complete(
            prompt=user_prompt,
            system_prompt=system_prompt
        )
        
        latency_ms = int((time.time() - start_time) * 1000)
        
        if "error" in response:
            return MoveResult(
                request_id=request_id,
                status="error",
                move_uci=None,
                evidence=MoveEvidence(
                    backend=self.profile.backend_type,
                    source_sha256=self.profile.source_sha256,
                    strategy_revision=self.profile.strategy_revision,
                    model=self.profile.p40_config.model,
                    prompt_revision=self.profile.p40_config.prompt_revision,
                    selected_move_uci=None,
                    latency_ms=latency_ms,
                    failure_reason=f"p40_error: {response['error']}"
                )
            )
        
        # Parse move from response
        content = response.get("content", "").strip()
        
        # Extract UCI move (should be first token)
        move_uci = content.split()[0] if content else None
        
        # Validate move is in legal set
        if move_uci and move_uci in legal_moves:
            return MoveResult(
                request_id=request_id,
                status="ok",
                move_uci=move_uci,
                evidence=MoveEvidence(
                    backend=self.profile.backend_type,
                    source_sha256=self.profile.source_sha256,
                    strategy_revision=self.profile.strategy_revision,
                    model=self.profile.p40_config.model,
                    prompt_revision=self.profile.p40_config.prompt_revision,
                    candidates_uci=legal_moves,
                    selected_move_uci=move_uci,
                    latency_ms=latency_ms,
                    failure_reason=None
                )
            )
        else:
            return MoveResult(
                request_id=request_id,
                status="error",
                move_uci=None,
                evidence=MoveEvidence(
                    backend=self.profile.backend_type,
                    source_sha256=self.profile.source_sha256,
                    strategy_revision=self.profile.strategy_revision,
                    model=self.profile.p40_config.model,
                    prompt_revision=self.profile.p40_config.prompt_revision,
                    selected_move_uci=None,
                    latency_ms=latency_ms,
                    failure_reason=f"model_output_invalid: {content}"
                )
            )
    
    async def submit_move(self, game_id: str, move_uci: str) -> bool:
        """
        Submit a move to Punchess.
        
        Args:
            game_id: Game identifier
            move_uci: Move in UCI format
            
        Returns:
            True if submitted successfully
        """
        url = f"{self.punchess_url}/api/games/{game_id}/move"
        
        data = {
            "move": move_uci,
            "client_id": self.profile.profile_id
        }
        
        async with aiohttp.ClientSession() as session:
            try:
                async with session.post(url, json=data) as response:
                    if response.status == 200:
                        logger.info(f"Submitted move {move_uci} to game {game_id}")
                        return True
                    else:
                        logger.error(f"Move submission failed: {response.status}")
                        return False
            except aiohttp.ClientError as e:
                logger.error(f"Move submission error: {e}")
                return False
    
    async def play_game(self, game_id: str) -> Optional[str]:
        """
        Play a complete game on Punchess.
        
        Args:
            game_id: Game identifier
            
        Returns:
            Last move UCI if game completed, None otherwise
        """
        if not await self.join_game(game_id):
            return None
        
        move_uci: Optional[str] = None
        move_history: List[str] = []
        
        while True:
            # Get game state
            state = await self.get_game_state(game_id)
            
            if not state:
                logger.error(f"Failed to get game state for {game_id}")
                break
            
            # Check if game is over
            if state.get("status") in ["checkmate", "stalemate", "draw"]:
                logger.info(f"Game {game_id} ended: {state.get('status')}")
                break
            
            # Check if it's our turn
            current_turn = state.get("turn")
            our_color = state.get("our_color")  # This would come from registration
            
            if current_turn != our_color:
                # Not our turn, wait
                await asyncio.sleep(1)
                continue
            
            # Get position and legal moves
            fen = state.get("fen")
            legal_moves = state.get("legal_moves", [])
            
            if not fen or not legal_moves:
                logger.error(f"No legal moves in game {game_id}")
                break
            
            # Choose move
            move_result = await self.choose_move(
                fen=fen,
                legal_moves=legal_moves,
                clock={
                    "white_ms": state.get("white_time_left", 300000),
                    "black_ms": state.get("black_time_left", 300000),
                    "increment_ms": 0
                },
                move_history=move_history
            )
            
            if move_result.status != "ok" or not move_result.evidence:
                logger.error(f"Move selection failed: {move_result.evidence.failure_reason if move_result.evidence else 'unknown'}")
                return None
            
            move_uci = move_result.move_uci
            if not move_uci:
                logger.error("No move selected")
                return None
                
            move_history.append(move_uci)
            
            # Submit move
            success = await self.submit_move(game_id, move_uci)
            
            if not success:
                # Re-read state before retry (safe handling of ambiguous response)
                updated_state = await self.get_game_state(game_id)
                if updated_state and updated_state.get("fen") == fen:
                    # Our move didn't go through, retry
                    logger.warning(f"Move submission failed, state unchanged, retrying")
                    continue
                else:
                    # Move was accepted or state changed, don't retry
                    break
            
            # Small delay before next turn
            await asyncio.sleep(0.5)
        
        return move_uci
    
    async def get_game_report(self, game_id: str) -> Optional[Dict[str, Any]]:
        """
        Get game report after completion.
        
        Args:
            game_id: Game identifier
            
        Returns:
            Report dict or None
        """
        url = f"{self.punchess_url}/api/games/{game_id}/report"
        
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        return None
            except aiohttp.ClientError as e:
                logger.error(f"Get report error: {e}")
                return None


# Factory functions for the two profiles
def create_p40_acornsoft_client(
    punchess_url: str = "http://localhost:8000"
) -> P40PlayerClient:
    """Create P40 client for Acornsoft profile."""
    profile = PlayerProfile(
        profile_id="p40_acornsoft",
        backend_type=BackendType.ACORNSOFT,
        source_sha256="72d14af1fced97aca88e6532fac54b213b7b81b819a5a8a435be39837afb037b",
        strategy_revision="acornsoft-approx-v2",
        p40_config=P40Config()
    )
    return P40PlayerClient(profile, punchess_url)


def create_p40_thompson_client(
    punchess_url: str = "http://localhost:8000"
) -> P40PlayerClient:
    """Create P40 client for Thompson profile."""
    profile = PlayerProfile(
        profile_id="p40_thompson",
        backend_type=BackendType.THOMPSON,
        source_sha256="80120f0f346194a388ebb7152d9970ec635612fee38b733d7002f113b941eb95",
        strategy_revision="oracle-v1-center-control",
        p40_config=P40Config()
    )
    return P40PlayerClient(profile, punchess_url)