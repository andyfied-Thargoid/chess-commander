"""
P40 Player Client for Chess Commander.

Implements a shared P40 (llama.cpp) client for the Acornsoft and Thompson
profiles. This client:
- Authenticates with OAuth2 token (scope: bot:play)
- Connects to Lichess event stream for challenges and game notifications
- Handles game streaming and real-time state updates
- Calls the selected backend strategy/P40 prompt
- Submits exactly one UCI move per turn
- Handles ambiguous responses safely (re-reads state before retry)
- Preserves Lichess report plus strategy evidence

Lichess remains the referee and match authority.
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
    lichess_token: str  # OAuth2 token with bot:play scope
    lichess_username: str  # Bot username on Lichess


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
    High-level P40 player client for Lichess.
    
    Implements the Phase 4 client flow:
    1. Authenticate with OAuth2 token (scope: bot:play)
    2. Connect to Lichess event stream
    3. Handle challenges and game notifications
    4. Stream game state in real-time
    5. Call backend strategy/P40 prompt
    6. Parse exactly one UCI move
    7. Submit to Lichess
    8. Handle ambiguous responses safely
    9. Stop on completion and preserve report
    """
    
    def __init__(
        self,
        profile: PlayerProfile,
        lichess_base_url: str = "https://lichess.org",
        backend: Optional[ChessBackend] = None
    ):
        self.profile = profile
        self.lichess_base_url = lichess_base_url.rstrip('/')
        self.p40_client = P40Client(profile.p40_config)
        self.backend = backend
        
        self._authenticated = False
        self._current_game: Optional[str] = None
        self._event_stream_session: Optional[aiohttp.ClientSession] = None
    
    @property
    def headers(self) -> Dict[str, str]:
        """Get authentication headers for Lichess API."""
        return {
            "Authorization": f"Bearer {self.profile.lichess_token}"
        }
    
    async def authenticate(self) -> bool:
        """
        Authenticate with Lichess using OAuth2 token.
        
        Returns:
            True if authenticated successfully
        """
        if self._authenticated:
            return True
        
        url = f"{self.lichess_base_url}/api/account"
        
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, headers=self.headers) as response:
                    if response.status == 200:
                        self._authenticated = True
                        logger.info(f"Authenticated as {self.profile.lichess_username}")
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
        
        url = f"{self.lichess_base_url}/api/stream/event"
        
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, headers=self.headers) as response:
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
    
    async def create_challenge(self, opponent_username: str) -> Optional[str]:
        """
        Create an outgoing challenge to another player.
        
        Args:
            opponent_username: Username of opponent
            
        Returns:
            Challenge ID if created, None otherwise
        """
        if not self._authenticated:
            await self.authenticate()
        
        url = f"{self.lichess_base_url}/api/challenge/{opponent_username}"
        
        async with aiohttp.ClientSession() as session:
            try:
                async with session.post(url, headers=self.headers) as response:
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
        
        url = f"{self.lichess_base_url}/api/challenge/{challenge_id}/accept"
        
        async with aiohttp.ClientSession() as session:
            try:
                async with session.post(url, headers=self.headers) as response:
                    if response.status == 200:
                        logger.info(f"Accepted challenge {challenge_id}")
                        return True
                    else:
                        logger.error(f"Challenge acceptance failed: {response.status}")
                        return False
            except aiohttp.ClientError as e:
                logger.error(f"Challenge acceptance error: {e}")
                return False
    
    async def join_game(self, game_id: str) -> bool:
        """
        Join a specific game (called after challenge acceptance).
        
        Args:
            game_id: Game identifier
            
        Returns:
            True if joined successfully
        """
        self._current_game = game_id
        logger.info(f"Joined game {game_id}")
        return True
    
    async def get_game_state(self, game_id: str) -> Optional[Dict[str, Any]]:
        """
        Get current game state via Lichess API.
        
        Args:
            game_id: Game identifier
            
        Returns:
            Game state dict or None if error
        """
        url = f"{self.lichess_base_url}/api/game/{game_id}"
        
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, headers=self.headers) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        return None
            except aiohttp.ClientError as e:
                logger.error(f"Get game state error: {e}")
                return None
    
    async def stream_game(self, game_id: str) -> Optional[Dict[str, Any]]:
        """
        Connect to Lichess game stream for real-time updates.
        
        Args:
            game_id: Game identifier
            
        Returns:
            First game state from stream, or None if error
        """
        url = f"{self.lichess_base_url}/api/bot/game/stream/{game_id}"
        
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, headers=self.headers) as response:
                    if response.status == 200:
                        # Read first game state
                        async for line in response.content:
                            if line:
                                game_state = json.loads(line.decode('utf-8'))
                                return game_state
                    else:
                        logger.error(f"Failed to connect to game stream: {response.status}")
                        return None
            except aiohttp.ClientError as e:
                logger.error(f"Game stream error: {e}")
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
        Submit a move to Lichess.
        
        Args:
            game_id: Game identifier
            move_uci: Move in UCI format
            
        Returns:
            True if submitted successfully
        """
        if not self._authenticated:
            await self.authenticate()
        
        url = f"{self.lichess_base_url}/api/bot/game/{game_id}/move/{move_uci}"
        
        async with aiohttp.ClientSession() as session:
            try:
                async with session.post(url, headers=self.headers) as response:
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
        Play a complete game on Lichess.
        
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
            # Get game state via Lichess API
            state = await self.get_game_state(game_id)
            
            if not state:
                logger.error(f"Failed to get game state for {game_id}")
                break
            
            # Check if game is over
            if state.get("status") in ["checkmate", "stalemate", "draw", "resign"]:
                logger.info(f"Game {game_id} ended: {state.get('status')}")
                break
            
            # Check if it's our turn
            current_turn = state.get("turn")
            our_color = state.get("our_color")  # This would come from challenge response
            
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
        Get game report after completion from Lichess.
        
        Args:
            game_id: Game identifier
            
        Returns:
            Report dict or None
        """
        url = f"{self.lichess_base_url}/api/game/{game_id}"
        
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, headers=self.headers) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        return None
            except aiohttp.ClientError as e:
                logger.error(f"Get report error: {e}")
                return None


# Factory functions for the two profiles
def create_p40_acornsoft_client(
    lichess_token: str,
    lichess_username: str,
    lichess_base_url: str = "https://lichess.org"
) -> P40PlayerClient:
    """Create P40 client for Acornsoft profile."""
    profile = PlayerProfile(
        profile_id="p40_acornsoft",
        backend_type=BackendType.ACORNSOFT,
        source_sha256="72d14af1fced97aca88e6532fac54b213b7b81b819a5a8a435be39837afb037b",
        strategy_revision="acornsoft-approx-v2",
        p40_config=P40Config(),
        lichess_token=lichess_token,
        lichess_username=lichess_username
    )
    return P40PlayerClient(profile, lichess_base_url)


def create_p40_thompson_client(
    lichess_token: str,
    lichess_username: str,
    lichess_base_url: str = "https://lichess.org"
) -> P40PlayerClient:
    """Create P40 client for Thompson profile."""
    profile = PlayerProfile(
        profile_id="p40_thompson",
        backend_type=BackendType.THOMPSON,
        source_sha256="80120f0f346194a388ebb7152d9970ec635612fee38b733d7002f113b941eb95",
        strategy_revision="oracle-v1-center-control",
        p40_config=P40Config(),
        lichess_token=lichess_token,
        lichess_username=lichess_username
    )
    return P40PlayerClient(profile, lichess_base_url)