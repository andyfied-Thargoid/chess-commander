# Chess Commander - Lichess Migration Summary

**Date:** 2026-12-21  
**Status:** ✅ Plan Updated - Ready for Lichess Implementation

## Overview

The Chess Commander project plan has been updated to replace **Punchess** with **Lichess** as the primary chess server. This document summarizes the changes and what they mean for the project.

## What Changed

### From Punchess to Lichess

| Aspect | Punchess (Previous) | Lichess (New) |
|--------|---------------------|---------------|
| **Server Type** | Local in-memory referee | Production chess server |
| **Authentication** | None (local) | OAuth2 with `bot:play` scope |
| **Game Discovery** | Lobby joining | Challenge system |
| **State Updates** | Polling | Real-time streaming |
| **API Maturity** | Custom/internal | Comprehensive, documented |
| **Bot Account** | N/A | Requires irreversible upgrade |
| **Game Types** | Custom | Challenge games only |

### Updated Phases

#### Phase 4: P40 Player Client
**Previous:** Targeted Punchess API  
**Now:** Targets Lichess Bot API

**New Client Flow:**
1. Authenticate with OAuth2 token (scope: `bot:play`)
2. Connect to event stream (`GET /api/stream/event`)
3. Accept incoming challenges or create outgoing challenges
4. Connect to game stream (`GET /api/bot/game/stream/{gameId}`)
5. Derive legal moves from FEN
6. Call P40 for move selection
7. Submit move (`POST /api/bot/game/{gameId}/move/{move}`)
8. Handle ambiguous responses safely
9. Preserve Lichess report plus strategy evidence

#### Phase 5: Lichess Integration
**Previous:** Configure Punchess server  
**Now:** Set up Lichess Bot accounts

**Requirements:**
- Create two Lichess accounts
- Upgrade to Bot accounts (irreversible)
- Generate OAuth2 tokens with `bot:play` scope
- Configure bot display names and descriptions
- Test against Lichess dev server (`https://lichess.dev`)
- Store tokens securely (never in Git)

#### Phase 6: Qualification Matches
**Previous:** Compare against minimax client  
**Now:** Compare against existing Lichess bots

**Match Types:**
1. Backend versus deterministic legal-move baseline
2. Acornsoft profile versus Thompson profile
3. Each profile versus existing Lichess bots (Stockfish, Lc0)
4. Fixed-position tactical tests
5. Full matches at bounded move and wall-clock limits
6. Restart, disconnect, timeout, illegal-output, and ambiguous-response tests

## Impact on Existing Code

### What Remains Valid ✅

The architectural patterns from Phase 4 and Phase 5 are still valid:

- **P40 Client Structure**: The core P40 client logic remains the same
- **Strategy Context**: Backend-specific prompts for Acornsoft and Thompson
- **Evidence Preservation**: Tracking backend, model, latency, candidates
- **Safe Retry Handling**: Re-reads state before retry
- **Move Validation**: Verifies moves against legal move list
- **Test Structure**: Test patterns and coverage remain applicable

### What Needs Refactoring 🔧

The following code needs adaptation for Lichess:

1. **API Endpoints**: Change from Punchess endpoints to Lichess Bot API
2. **Authentication**: Add OAuth2 token handling
3. **Game Discovery**: Replace lobby joining with challenge system
4. **State Management**: Switch from polling to real-time streaming
5. **Configuration**: Update for Lichess account setup

### Files Affected

**Phase 4 (P40 Client):**
- `chess_commander/backends/p40_client.py` - Needs Lichess API integration
- `tests/test_p40_client.py` - Update mocks for Lichess API

**Phase 5 (Integration):**
- `chess_commander/integration/punchess_integration.py` - Rename to `lichess_integration.py`
- `chess_commander/integration/p40_punchess_bridge.py` - Rename to `p40_lichess_bridge.py`
- `tests/test_punchess_integration.py` - Rename and update

## Lichess Bot API Resources

### Documentation
- **API Reference**: https://lichess.org/api
- **Bot Account Setup**: https://lichess.org/account/oauth/token/create
- **Official Python Client**: https://github.com/lichess-bot-devs/lichess-bot

### Key Endpoints
- **Bot Account Upgrade**: `POST /api/bot/account/upgrade`
- **Event Stream**: `GET /api/stream/event`
- **Game Stream**: `GET /api/bot/game/stream/{gameId}`
- **Move Submission**: `POST /api/bot/game/{gameId}/move/{move}`
- **Challenge Creation**: `POST /api/challenge/{username}`
- **Challenge Acceptance**: `POST /api/challenge/{challengeId}/accept`

### Authentication
- **Scope Required**: `bot:play`
- **Token Storage**: Environment variables or secrets manager
- **Never Commit**: Tokens must never be committed to Git

## Security Requirements

### Token Management
- Store OAuth2 tokens in environment variables
- Use secrets manager for production deployment
- Never commit tokens to version control
- Rotate tokens regularly

### Lichess TOS Compliance
- **No Sandbagging**: Don't intentionally lose games
- **No Constant Aborting**: Don't repeatedly abort games
- **No Boosting**: Don't manipulate ratings
- **Challenge Games Only**: Bots cannot play pools or tournaments

### Testing
- Test against Lichess dev server (`https://lichess.dev`) first
- Verify all API integrations before production
- Monitor for TOS violations
- Handle disconnections and timeouts gracefully

## Next Steps

### Immediate (Before Implementation)

1. **Create Lichess Bot Accounts**
   - Create two new Lichess accounts
   - Verify accounts have not played any games
   - Upgrade to Bot accounts (irreversible)
   - Generate OAuth2 tokens with `bot:play` scope

2. **Set Up Development Environment**
   - Configure token storage (environment variables)
   - Set up Lichess dev server access
   - Review Lichess Bot API documentation
   - Study official `lichess-bot` client

3. **Plan Refactoring**
   - Review existing Phase 4 and Phase 5 code
   - Identify specific changes needed
   - Plan test updates
   - Estimate implementation timeline

### Implementation Phase

1. **Refactor Phase 4: P40 Client**
   - Update API endpoints to Lichess Bot API
   - Add OAuth2 authentication
   - Implement challenge handling
   - Switch to real-time game streaming
   - Update tests

2. **Refactor Phase 5: Integration**
   - Rename Punchess modules to Lichess
   - Update integration code for Lichess API
   - Add Bot account configuration
   - Update tests

3. **Phase 6: Qualification Matches**
   - Set up challenge system
   - Identify Lichess bots for comparison
   - Run match suites
   - Collect and analyze results

### Testing Strategy

1. **Unit Tests**: Mock Lichess API responses
2. **Integration Tests**: Test against Lichess dev server
3. **End-to-End Tests**: Play challenge games on dev server
4. **Performance Tests**: Measure latency and reliability
5. **TOS Compliance Tests**: Verify no violations

## Benefits of Lichess Migration

### Advantages ✅

1. **Production-Grade Server**: Lichess is a mature, reliable chess server
2. **Comprehensive API**: Well-documented Bot API with extensive features
3. **Real-Time Streaming**: Better than polling for game state updates
4. **Official Client**: Reference implementation available (`lichess-bot`)
5. **Community**: Large user base and existing bots for comparison
6. **Free**: No server infrastructure to maintain
7. **PGN Export**: Built-in game export and replay functionality

### Considerations ⚠️

1. **Irreversible Bot Upgrade**: Account cannot revert to normal account
2. **Challenge-Only**: No pools or tournaments (challenge games only)
3. **TOS Compliance**: Must follow Lichess rules strictly
4. **Rate Limits**: May have API rate limits to respect
5. **Network Dependency**: Requires internet connection

## Current Status

- ✅ **Plan Updated**: PR #19 merged to main
- ✅ **Documentation**: PLAN.md reflects Lichess integration
- ⏸️ **Implementation Paused**: Awaiting Lichess account setup
- ⏸️ **Code Refactoring**: Not started (blocked by account setup)

## Related Documents

- **Updated Plan**: `PLAN.md` (main branch)
- **Phase 4 Summary**: `references/phase4-implementation-summary.md`
- **Phase 5 Summary**: `references/phase5-implementation-summary.md`
- **Completion Summary**: `PHASE4_PHASE5_COMPLETION.md`

## Questions to Resolve

1. **Which Lichess accounts to use?**
   - Create new accounts or use existing?
   - What display names and descriptions?

2. **Token Storage Method?**
   - Environment variables for development
   - Secrets manager for production?

3. **Testing Strategy?**
   - Dev server first, then production?
   - How many test games before production?

4. **Comparison Bots?**
   - Which Lichess bots to use for Phase 6?
   - Stockfish, Lc0, or other engines?

5. **Timeline?**
   - When to proceed with implementation?
   - Any deadlines or milestones?

---

**The plan is updated and ready for Lichess implementation once accounts are set up and decisions are made.**