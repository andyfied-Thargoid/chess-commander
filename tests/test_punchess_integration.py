"""Tests for Punchess integration module."""

import pytest
from unittest.mock import Mock, AsyncMock, patch
import json

from chess_commander.integration.punchess_integration import (
    PunchessIntegration,
    PunchessAgentRegistration,
    PunchessGameState,
    PunchessGameReport
)
from chess_commander.integration.p40_punchess_bridge import (
    P40PunchessBridge,
    create_acornsoft_bridge,
    create_thompson_bridge
)
from chess_commander.backends.interface import BackendType


class TestPunchessAgentRegistration:
    """Test agent registration data structure."""
    
    def test_registration_creation(self):
        """Test creating agent registration."""
        registration = PunchessAgentRegistration(
            client_id="test-client",
            display_name="Test Agent",
            backend="acornsoft",
            source_sha256="abc123",
            strategy_revision="v1.0",
            p40_model="qwen4",
            prompt_revision="p1"
        )
        
        assert registration.client_id == "test-client"
        assert registration.display_name == "Test Agent"
        assert registration.backend == "acornsoft"
        assert registration.source_sha256 == "abc123"
        assert registration.strategy_revision == "v1.0"
        assert registration.p40_model == "qwen4"
        assert registration.prompt_revision == "p1"


class TestPunchessGameState:
    """Test game state data structure."""
    
    def test_game_state_creation(self):
        """Test creating game state."""
        state = PunchessGameState(
            game_id="game-123",
            fen="rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
            turn="white",
            turn_agent_id="agent-456",
            legal_moves=["e2e4", "d2d4"],
            status="active",
            move_history=[],
            white_time_remaining=300000,
            black_time_remaining=300000,
            our_color="white"
        )
        
        assert state.game_id == "game-123"
        assert state.turn == "white"
        assert state.our_color == "white"
        assert len(state.legal_moves) == 2


class TestPunchessIntegration:
    """Test Punchess integration helper."""
    
    @pytest.fixture
    def integration(self):
        """Create integration instance."""
        return PunchessIntegration("http://localhost:2700")
    
    def test_initialization(self, integration):
        """Test integration initialization."""
        assert integration.punchess_url == "http://localhost:2700"
        assert integration.agent_id is None
        assert integration.registration_data is None
    
    @pytest.mark.asyncio
    async def test_register_agent(self, integration):
        """Test agent registration."""
        registration = PunchessAgentRegistration(
            client_id="test-client",
            display_name="Test Agent",
            backend="acornsoft",
            source_sha256="abc123",
            strategy_revision="v1.0"
        )
        
        # Mock the HTTP session
        with patch.object(integration, '_session') as mock_session:
            mock_response = AsyncMock()
            mock_response.status = 200
            mock_response.json = AsyncMock(return_value={"agent_id": "test-agent-123"})
            mock_session.post.return_value.__aenter__.return_value = mock_response
            
            result = await integration.register_agent(registration)
            
            # Verify registration succeeded
            assert result is True
            assert integration.agent_id == "test-agent-123"
            assert integration.registration_data == registration
    
    @pytest.mark.asyncio
    async def test_is_our_turn(self, integration):
        """Test turn detection."""
        state = PunchessGameState(
            game_id="game-123",
            fen="test",
            turn="white",
            legal_moves=[],
            status="active",
            move_history=[],
            our_color="white"
        )
        
        assert integration.is_our_turn(state) is True
        
        state.our_color = "black"
        assert integration.is_our_turn(state) is False
    
    @pytest.mark.asyncio
    async def test_is_game_over(self, integration):
        """Test game over detection."""
        state = PunchessGameState(
            game_id="game-123",
            fen="test",
            turn="white",
            legal_moves=[],
            status="active",
            move_history=[]
        )
        
        assert integration.is_game_over(state) is False
        
        # Test all game over states
        for status in ["checkmate", "stalemate", "draw", "resignation", "timeout"]:
            state.status = status
            assert integration.is_game_over(state) is True, f"Failed for status: {status}"


class TestP40PunchessBridge:
    """Test P40-Punchess bridge."""
    
    @pytest.fixture
    def acornsoft_bridge(self):
        """Create Acornsoft bridge."""
        return create_acornsoft_bridge()
    
    @pytest.fixture
    def thompson_bridge(self):
        """Create Thompson bridge."""
        return create_thompson_bridge()
    
    def test_bridge_creation(self, acornsoft_bridge, thompson_bridge):
        """Test bridge creation."""
        assert acornsoft_bridge.p40_client.profile.backend_type == BackendType.ACORNSOFT
        assert thompson_bridge.p40_client.profile.backend_type == BackendType.THOMPSON
        
        assert acornsoft_bridge.punchess.punchess_url == "http://localhost:2700"
        assert thompson_bridge.punchess.punchess_url == "http://localhost:2700"
    
    def test_factory_functions(self):
        """Test factory functions create correct bridges."""
        acornsoft = create_acornsoft_bridge("http://custom:3000")
        thompson = create_thompson_bridge("http://custom:3000")
        
        assert acornsoft.p40_client.profile.profile_id == "p40_acornsoft"
        assert thompson.p40_client.profile.profile_id == "p40_thompson"
        
        assert acornsoft.punchess.punchess_url == "http://custom:3000"
        assert thompson.punchess.punchess_url == "http://custom:3000"
    
    @pytest.mark.asyncio
    async def test_move_selector(self, acornsoft_bridge):
        """Test move selector function."""
        fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
        legal_moves = ["e2e4", "d2d4", "g1f3"]
        clock = {"white_ms": 300000, "black_ms": 300000, "increment_ms": 0}
        
        # Mock the P40 client's choose_move
        with patch.object(acornsoft_bridge.p40_client, 'choose_move') as mock_choose:
            mock_result = Mock()
            mock_result.status = "ok"
            mock_result.move_uci = "e2e4"
            mock_result.evidence = Mock()
            mock_choose.return_value = mock_result
            
            move = await acornsoft_bridge.move_selector(fen, legal_moves, clock, [])
            
            assert move == "e2e4"
            mock_choose.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_move_selector_error(self, acornsoft_bridge):
        """Test move selector with error."""
        fen = "test"
        legal_moves = ["e2e4"]
        clock = {"white_ms": 300000, "black_ms": 300000, "increment_ms": 0}
        
        # Mock the P40 client's choose_move with error
        with patch.object(acornsoft_bridge.p40_client, 'choose_move') as mock_choose:
            mock_result = Mock()
            mock_result.status = "error"
            mock_result.move_uci = None
            mock_result.evidence = Mock()
            mock_result.evidence.failure_reason = "p40_error"
            mock_choose.return_value = mock_result
            
            move = await acornsoft_bridge.move_selector(fen, legal_moves, clock, [])
            
            assert move is None


class TestIntegrationWorkflow:
    """Test complete integration workflow."""
    
    @pytest.mark.asyncio
    async def test_registration_workflow(self):
        """Test complete registration workflow."""
        bridge = create_acornsoft_bridge()
        
        # Verify bridge is created
        assert bridge.p40_client is not None
        assert bridge.punchess is not None
        assert bridge._registered is False
        
        # Note: Actual registration test would require a running Punchess server
        # This is a structural test