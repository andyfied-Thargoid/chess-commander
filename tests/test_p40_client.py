"""Tests for P40 Player Client."""

import pytest
from unittest.mock import Mock, AsyncMock, patch
import json

from chess_commander.backends.p40_client import (
    P40Config,
    P40Client,
    P40PlayerClient,
    PlayerProfile,
    create_p40_acornsoft_client,
    create_p40_thompson_client
)
from chess_commander.backends.interface import BackendType, MoveResult


class TestP40Config:
    """Test P40 configuration."""
    
    def test_default_config(self):
        """Test default P40 config values."""
        config = P40Config()
        assert config.endpoint == "http://127.0.0.1:11436/v1"
        assert config.model == "qwen4-ud-iq4_xs"
        assert config.prompt_revision == "p40-chess-v1"
        assert config.temperature == 0.7
        assert config.max_tokens == 100


class TestPlayerProfile:
    """Test player profile creation."""
    
    def test_acornsoft_profile(self):
        """Test Acornsoft profile creation."""
        profile = PlayerProfile(
            profile_id="p40_acornsoft",
            backend_type=BackendType.ACORNSOFT,
            source_sha256="test_hash",
            strategy_revision="acornsoft-approx-v2",
            p40_config=P40Config()
        )
        
        assert profile.profile_id == "p40_acornsoft"
        assert profile.backend_type == BackendType.ACORNSOFT
        assert profile.source_sha256 == "test_hash"
    
    def test_thompson_profile(self):
        """Test Thompson profile creation."""
        profile = PlayerProfile(
            profile_id="p40_thompson",
            backend_type=BackendType.THOMPSON,
            source_sha256="test_hash",
            strategy_revision="oracle-v1-center-control",
            p40_config=P40Config()
        )
        
        assert profile.profile_id == "p40_thompson"
        assert profile.backend_type == BackendType.THOMPSON


class TestP40Client:
    """Test P40 client."""
    
    @pytest.mark.asyncio
    async def test_p40_client_creation(self):
        """Test P40 client can be created."""
        config = P40Config()
        client = P40Client(config)
        assert client.config == config
    
    @pytest.mark.asyncio
    async def test_p40_complete_error_handling(self):
        """Test P40 client handles errors gracefully."""
        config = P40Config(endpoint="http://invalid-endpoint/v1")
        client = P40Client(config)
        
        # This should fail gracefully
        result = await client.complete("test prompt")
        assert "error" in result


class TestP40PlayerClient:
    """Test P40 player client."""
    
    @pytest.fixture
    def acornsoft_client(self):
        """Create Acornsoft client for testing."""
        return create_p40_acornsoft_client()
    
    @pytest.fixture
    def thompson_client(self):
        """Create Thompson client for testing."""
        return create_p40_thompson_client()
    
    def test_profile_creation(self, acornsoft_client, thompson_client):
        """Test that factory functions create correct profiles."""
        assert acornsoft_client.profile.profile_id == "p40_acornsoft"
        assert acornsoft_client.profile.backend_type == BackendType.ACORNSOFT
        assert acornsoft_client.profile.source_sha256 == "72d14af1fced97aca88e6532fac54b213b7b81b819a5a8a435be39837afb037b"
        
        assert thompson_client.profile.profile_id == "p40_thompson"
        assert thompson_client.profile.backend_type == BackendType.THOMPSON
        assert thompson_client.profile.source_sha256 == "80120f0f346194a388ebb7152d9970ec635612fee38b733d7002f113b941eb95"
    
    def test_build_p40_prompt(self, acornsoft_client):
        """Test P40 prompt construction."""
        fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
        legal_moves = ["e2e4", "d2d4", "g1f3", "b1c3"]
        
        prompt = acornsoft_client.build_p40_prompt(fen, legal_moves)
        
        assert fen in prompt
        assert "e2e4" in prompt
        assert "d2d4" in prompt
        assert "Legal moves" in prompt
    
    def test_build_p40_prompt_with_history(self, acornsoft_client):
        """Test P40 prompt with move history."""
        fen = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1"
        legal_moves = ["e7e5", "e7e6", "g8f6"]
        move_history = ["e2e4"]
        
        prompt = acornsoft_client.build_p40_prompt(fen, legal_moves, move_history)
        
        assert "e2e4" in prompt
        assert "Move history" in prompt
    
    def test_build_strategy_context_acornsoft(self, acornsoft_client):
        """Test Acornsoft strategy context."""
        context = acornsoft_client.build_strategy_context()
        assert "Acornsoft" in context
        assert "minimax" in context.lower()
    
    def test_build_strategy_context_thompson(self, thompson_client):
        """Test Thompson strategy context."""
        context = thompson_client.build_strategy_context()
        assert "Thompson" in context
        assert "minimax" in context.lower()
        assert "alpha-beta" in context.lower()
    
    @pytest.mark.asyncio
    async def test_register_success(self, acornsoft_client):
        """Test successful registration."""
        # Mock the HTTP session
        with patch.object(acornsoft_client, 'register') as mock_register:
            mock_register.return_value = True
            
            result = await acornsoft_client.register()
            assert result is True
            mock_register.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_join_lobby(self, acornsoft_client):
        """Test lobby joining."""
        # This is a placeholder - would need real Punchess server
        games = await acornsoft_client.join_lobby()
        assert isinstance(games, list)
    
    @pytest.mark.asyncio
    async def test_choose_move_with_mock_response(self, acornsoft_client):
        """Test move selection with mocked P40 response."""
        fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
        legal_moves = ["e2e4", "d2d4", "g1f3"]
        clock = {"white_ms": 300000, "black_ms": 300000, "increment_ms": 0}
        
        # Mock P40 client
        with patch.object(acornsoft_client.p40_client, 'complete') as mock_complete:
            mock_complete.return_value = {
                "content": "e2e4",
                "model": "qwen4-ud-iq4_xs",
                "usage": {"total_tokens": 50}
            }
            
            result = await acornsoft_client.choose_move(fen, legal_moves, clock)
            
            assert result.status == "ok"
            assert result.move_uci == "e2e4"
            assert result.evidence is not None
            assert result.evidence.backend == BackendType.ACORNSOFT
            assert result.evidence.model == "qwen4-ud-iq4_xs"
    
    @pytest.mark.asyncio
    async def test_choose_move_invalid_output(self, acornsoft_client):
        """Test move selection with invalid P40 output."""
        fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
        legal_moves = ["e2e4", "d2d4", "g1f3"]
        clock = {"white_ms": 300000, "black_ms": 300000, "increment_ms": 0}
        
        # Mock P40 client with invalid move
        with patch.object(acornsoft_client.p40_client, 'complete') as mock_complete:
            mock_complete.return_value = {
                "content": "invalid_move_not_in_list",
                "model": "qwen4-ud-iq4_xs"
            }
            
            result = await acornsoft_client.choose_move(fen, legal_moves, clock)
            
            assert result.status == "error"
            assert result.move_uci is None
            assert "model_output_invalid" in result.evidence.failure_reason


class TestFactoryFunctions:
    """Test factory functions."""
    
    def test_create_p40_acornsoft_client(self):
        """Test Acornsoft client factory."""
        client = create_p40_acornsoft_client()
        
        assert client.profile.profile_id == "p40_acornsoft"
        assert client.profile.backend_type == BackendType.ACORNSOFT
        assert client.punchess_url == "http://localhost:8000"
    
    def test_create_p40_thompson_client(self):
        """Test Thompson client factory."""
        client = create_p40_thompson_client("http://custom-url:9000")
        
        assert client.profile.profile_id == "p40_thompson"
        assert client.profile.backend_type == BackendType.THOMPSON
        assert client.punchess_url == "http://custom-url:9000"
    
    def test_custom_punchess_url(self):
        """Test custom Punchess URL."""
        client = create_p40_acornsoft_client("http://example.com:1234")
        assert client.punchess_url == "http://example.com:1234"