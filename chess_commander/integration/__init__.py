"""Integration module initialization."""

from .punchess_integration import (
    PunchessIntegration,
    PunchessAgentRegistration,
    PunchessGameState,
    PunchessGameReport
)

from .p40_punchess_bridge import (
    P40PunchessBridge,
    create_acornsoft_bridge,
    create_thompson_bridge
)

__all__ = [
    'PunchessIntegration',
    'PunchessAgentRegistration',
    'PunchessGameState',
    'PunchessGameReport',
    'P40PunchessBridge',
    'create_acornsoft_bridge',
    'create_thompson_bridge'
]