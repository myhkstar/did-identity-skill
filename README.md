# DID Identity Skill

Decentralized identity management for OpenClaw agents.

## Installation

```bash
pip install cryptography httpx boto3 --break-system-packages
```

## Quick Test

```bash
cd ~/.openclaw/workspace/skills/did-identity

# 1. Initialize your identity
python scripts/did_init.py \
  --agent-id test-agent-001 \
  --name "Test Agent"

# 2. Add service endpoints (how others reach you)
python scripts/did_add_service.py \
  --type "OpenClawSession" \
  --endpoint "openclaw:session:test-agent-main"

# 3. List your endpoints
python scripts/did_list_services.py

# 4. Sign a message
python scripts/did_sign.py --message "Hello World"

# 5. Verify (using your own DID)
python scripts/did_verify.py \
  --did "did:openclaw:test-agent-001" \
  --message "Hello World" \
  --signature "<paste signature from above>"
```

## Agent-to-Agent Communication

```bash
# Send a signed message to another agent
python scripts/did_send_message.py \
  --to "did:openclaw:other-agent" \
  --message '{"action":"hello","text":"Hi there"}' \
  --sessions-send
```

## Files

- `SKILL.md` - Full documentation
- `lib/did_manager.py` - Core DID management library
- `scripts/did_init.py` - Initialize agent identity
- `scripts/did_add_service.py` - Add service endpoints
- `scripts/did_list_services.py` - List service endpoints
- `scripts/did_sign.py` - Sign messages
- `scripts/did_verify.py` - Verify signatures
- `scripts/did_resolve.py` - Resolve DIDs
- `scripts/did_send_message.py` - Send signed messages
- `scripts/did_backup.py` - Backup to R2

## Usage in Agent Code

```python
from skills.did_identity.lib.did_manager import DIDManager

did_mgr = DIDManager()

# Sign outgoing messages
signature = did_mgr.sign("Hello from agent")

# Verify incoming messages
is_valid = did_mgr.verify(
    "did:openclaw:other-agent",
    "Hello",
    signature
)

# Resolve DID to find how to contact them
agent_doc = did_mgr.resolve("did:openclaw:other-agent")
endpoint = agent_doc['service'][0]['serviceEndpoint']
```

See `SKILL.md` for complete documentation.
