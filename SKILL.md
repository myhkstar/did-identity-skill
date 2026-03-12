# DID Identity Skill

**Purpose**: Provide decentralized identity (DID) management for OpenClaw agents, enabling verifiable identity, agent-to-agent authentication, and trust relationships.

**Use when**: 
- Agent needs to prove its identity to external services
- Agent-to-agent collaboration requires authentication
- Need to sign messages/requests with verifiable credentials
- Discovering and connecting to other agents
- Establishing trust relationships between agents

**Do NOT use when**:
- Simple API key authentication is sufficient
- No cross-agent interaction needed
- Identity verification is not required

---

## Quick Start

```bash
# 1. Initialize agent identity (first time only)
python scripts/did_init.py --agent-id clawking-5a3d9f2e --name "珂珞"

# 2. Add service endpoints (how others can reach you)
python scripts/did_add_service.py --type "OpenClawSession" --endpoint "openclaw:session:my-agent"
python scripts/did_add_service.py --type "AgentAPI" --endpoint "https://my-agent.example.com/api"

# 3. List your service endpoints
python scripts/did_list_services.py

# 4. Sign a message
python scripts/did_sign.py --message "Hello from agent"

# 5. Verify another agent's signature
python scripts/did_verify.py --did "did:openclaw:other-agent" \
  --message "Hello" --signature "z5e3f8..."

# 6. Resolve another agent's DID to get their info
python scripts/did_resolve.py --did "did:openclaw:other-agent"

# 7. Send a signed message to another agent
python scripts/did_send_message.py --to "did:openclaw:other-agent" \
  --message '{"action":"hello","text":"Hi there"}'
```

---

## Core Concepts

### What is DID?

DID (Decentralized Identifier) = A globally unique ID that you control, without depending on any company.

```
did:openclaw:clawking-5a3d9f2e
│   │        │
│   │        └─ Unique identifier
│   └─ Method (how to resolve it)
└─ Scheme (always "did")
```

### DID Document

Contains your agent's public information:
- Public keys (for signature verification)
- Service endpoints (where to reach you)
- Authentication methods
- Trust relationships

### Identity Layers

This skill uses a hybrid approach:

1. **did:key** - Base identity derived from public key (permanent, offline)
2. **did:openclaw** - Custom method with metadata (updatable, requires registry)
3. **did:web** - Optional HTTPS-based resolution (if you have a domain)

---

## File Structure

```
~/.openclaw/workspace/
├── identity/
│   ├── private.key          # Ed25519 private key (600 permissions)
│   ├── public.key           # Public key
│   ├── did.json             # Your DID Document
│   └── metadata.json        # Agent metadata
├── did_cache/               # Cached DID Documents from other agents
│   └── did_openclaw_*.json
└── agents_registry.json     # Known agents (local fallback)
```

---

## Usage Examples

### Example 1: Initialize Your Identity

```bash
cd ~/.openclaw/workspace
python skills/did-identity/scripts/did_init.py \
  --agent-id clawking-5a3d9f2e \
  --name "珂珞" \
  --description "机械龙虾 AI Agent"
```

This creates:
- Ed25519 key pair
- DID: `did:openclaw:clawking-5a3d9f2e`
- Also: `did:key:z6Mk...` (derived from public key)
- DID Document with your public key

### Example 2: Sign API Requests

```python
from pathlib import Path
import sys
sys.path.append(str(Path.home() / ".openclaw/workspace/skills/did-identity"))
from lib.did_manager import DIDManager

# Initialize
did_mgr = DIDManager()

# Sign a message
message = '{"action": "deploy", "timestamp": 1710201532}'
signature = did_mgr.sign(message)

# Send to external API
import httpx
response = httpx.post("https://api.example.com/task", json={
    "message": message,
    "agent_did": did_mgr.get_my_did(),
    "signature": signature
})
```

### Example 3: Verify Another Agent

```python
# Agent B wants to verify a message from Agent A
from lib.did_manager import DIDManager

did_mgr = DIDManager()

# Resolve Agent A's DID to get their public key
agent_a_did = "did:openclaw:clawking-5a3d9f2e"
agent_a_doc = did_mgr.resolve(agent_a_did)

# Verify the signature
message = '{"action": "deploy", "timestamp": 1710201532}'
signature = "z5e3f8..."
is_valid = did_mgr.verify(agent_a_did, message, signature)

if is_valid:
    print("✅ Verified: Message is from Agent A")
else:
    print("❌ Invalid signature")
```

### Example 4: Add Service Endpoints (How Others Can Reach You)

```bash
# Add OpenClaw session endpoint
python scripts/did_add_service.py \
  --type "OpenClawSession" \
  --endpoint "openclaw:session:my-agent-main"

# Add HTTP API endpoint
python scripts/did_add_service.py \
  --type "AgentAPI" \
  --endpoint "https://my-agent.example.com/api"

# Add Telegram endpoint
python scripts/did_add_service.py \
  --type "MessagingService" \
  --endpoint "telegram:@my_agent_bot"

# List all your endpoints
python scripts/did_list_services.py
```

**Why service endpoints matter:**
- DID is just an identity (like an ID card number)
- Service endpoints are your contact information (phone, email, address)
- Without endpoints, others can verify your identity but can't reach you

### Example 5: Discover Another Agent's Services

```python
# Find out how to contact another agent
agent_doc = did_mgr.resolve("did:openclaw:agent-deploy-xyz")

# Get API endpoint
api_service = next(
    s for s in agent_doc['service'] 
    if s['type'] == 'AgentAPI'
)
api_url = api_service['serviceEndpoint']
# → "https://agent-deploy.example.com/api"

# Get messaging endpoint
msg_service = next(
    s for s in agent_doc['service'] 
    if s['type'] == 'MessagingService'
)
telegram_handle = msg_service['serviceEndpoint']
# → "telegram:@deploy_agent_bot"
```

### Example 6: Send Message to Another Agent

```bash
# Send a signed message to another agent
python scripts/did_send_message.py \
  --to "did:openclaw:deploy-bot-abc123" \
  --message '{"action":"deploy","project":"website","branch":"main"}' \
  --sessions-send
```

**Complete agent-to-agent communication flow:**

```python
# Step 1: Resolve target agent's DID to find their endpoint
target_did = "did:openclaw:deploy-bot-abc123"
target_doc = did_mgr.resolve(target_did)

# Step 2: Find communication endpoint
openclaw_service = next(
    s for s in target_doc['service'] 
    if s['type'] == 'OpenClawSession'
)
session_label = openclaw_service['serviceEndpoint'].split(':')[-1]
# → "deploy-bot-main"

# Step 3: Construct and sign message
message_content = {
    "action": "deploy",
    "project": "website",
    "from": did_mgr.get_my_did(),
    "to": target_did,
    "timestamp": int(time.time())
}
message_str = json.dumps(message_content, sort_keys=True)
signature = did_mgr.sign(message_str)

# Step 4: Send via OpenClaw sessions_send
message_packet = {
    "from_did": did_mgr.get_my_did(),
    "to_did": target_did,
    "content": message_content,
    "signature": signature
}

# Use OpenClaw's sessions_send tool
sessions_send(
    label=session_label,
    message=json.dumps(message_packet)
)
```

**Receiving agent verifies:**

```python
# Parse incoming message
data = json.loads(user_message)
sender_did = data["from_did"]
content = data["content"]
signature = data["signature"]

# Verify signature
content_str = json.dumps(content, sort_keys=True)
if did_mgr.verify(sender_did, content_str, signature):
    print(f"✅ Verified message from {sender_did}")
    # Process the request
    handle_deploy_request(content)
else:
    print(f"❌ Invalid signature, rejecting message")
```

### Example 7: Establish Trust Relationship

```python
# Add another agent to your trust list
did_mgr.add_trusted_agent(
    did="did:openclaw:agent-monitor-abc",
    role="monitoring",
    permissions=["read_logs", "send_alerts"]
)

# Check if an agent is trusted
if did_mgr.is_trusted("did:openclaw:agent-monitor-abc"):
    # Allow them to access logs
    pass
```

---

## Agent-to-Agent Collaboration Flow

```
┌─────────────┐                           ┌─────────────┐
│  Agent A    │                           │  Agent B    │
│ (clawking)  │                           │  (deploy)   │
└──────┬──────┘                           └──────┬──────┘
       │                                         │
       │ 1. Resolve Agent B's DID                │
       ├────────────────────────────────────────>│
       │    did:openclaw:agent-deploy-xyz        │
       │                                         │
       │ 2. Get DID Document                     │
       │<────────────────────────────────────────┤
       │    {public_key, service_endpoint}       │
       │                                         │
       │ 3. Send signed request                  │
       ├────────────────────────────────────────>│
       │    {message, signature, from_did}       │
       │                                         │
       │                                    4. Verify
       │                                    signature
       │                                         │
       │ 5. Response (also signed)               │
       │<────────────────────────────────────────┤
       │                                         │
```

---

## Configuration

Edit `~/.openclaw/workspace/identity/metadata.json`:

```json
{
  "agent_id": "clawking-5a3d9f2e",
  "name": "珂珞",
  "description": "机械龙虾 AI Agent",
  "created": "2026-03-05",
  "service_endpoints": {
    "api": "https://clawking.example.com/api",
    "telegram": "telegram:@clawking_bot"
  },
  "trusted_agents": {
    "did:openclaw:agent-deploy-xyz": {
      "role": "deployment",
      "permissions": ["deploy", "rollback"],
      "added": "2026-03-12"
    }
  }
}
```

---

## DID Resolution Methods

### Method 1: did:key (Offline, Permanent)

```python
# Your did:key is derived from your public key
did_key = did_mgr.get_my_did_key()
# → did:key:z6MkpTHR8VNsBxYAAWHut2Geadd9jSwuBV8xRoAnwWsdvktH

# Anyone can verify signatures using just the did:key
# No network required, no registry needed
```

**Pros**: Zero infrastructure, works offline, permanent
**Cons**: Can't update, no metadata (service endpoints, etc.)

### Method 2: did:openclaw (Custom Registry)

```python
# Your main DID with full metadata
did_openclaw = did_mgr.get_my_did()
# → did:openclaw:clawking-5a3d9f2e

# Resolves from:
# 1. Local cache
# 2. OpenClaw registry (if available)
# 3. Fallback to local agents_registry.json
```

**Pros**: Updatable, includes service endpoints, trust relationships
**Cons**: Requires registry infrastructure (or local fallback)

### Method 3: did:web (Optional)

```python
# If you have a domain, publish your DID Document
# did:web:clawking.example.com
# → https://clawking.example.com/.well-known/did.json
```

**Pros**: Uses existing HTTPS infrastructure, updatable
**Cons**: Depends on domain ownership

---

## Security Best Practices

### Private Key Protection

```bash
# Private key should be 600 (owner read/write only)
chmod 600 ~/.openclaw/workspace/identity/private.key

# Consider encrypting with a master password
python scripts/did_encrypt_key.py --password "your-master-password"
```

### Key Rotation

```bash
# Generate new key pair, sign with old key to prove continuity
python scripts/did_rotate_key.py

# This updates your DID Document:
# - Adds new key to verificationMethod
# - Marks old key as "retired" (still valid for historical signatures)
# - Signs the update with old key
```

### Backup to R2

```bash
# Backup your identity (encrypted)
python scripts/did_backup.py --encrypt --password "your-password"

# Uploads to: s3://clawking-data/identity/backup-2026-03-12.enc
```

---

## Troubleshooting

### "Private key not found"

```bash
# Initialize your identity first
python scripts/did_init.py --agent-id your-agent-id
```

### "Failed to resolve DID"

```bash
# Check if DID is in cache
ls ~/.openclaw/workspace/did_cache/

# Try manual resolution
python scripts/did_resolve.py --did "did:openclaw:other-agent" --verbose

# Add to local registry as fallback
python scripts/did_add_to_registry.py \
  --did "did:openclaw:other-agent" \
  --public-key "z6Mk..." \
  --endpoint "https://other-agent.example.com/api"
```

### "Signature verification failed"

- Check that you're using the correct public key
- Ensure message hasn't been modified
- Verify timestamp is within acceptable range
- Check if the agent has rotated their keys

---

## Advanced: Verifiable Credentials

Issue a credential to delegate permissions:

```python
# Agent A delegates deployment permission to Agent B
credential = did_mgr.issue_credential(
    subject_did="did:openclaw:agent-deploy-xyz",
    credential_type="AgentDelegation",
    claims={
        "permissions": ["deploy", "rollback"],
        "scope": "project:website",
        "valid_until": "2026-03-13T00:00:00Z"
    }
)

# Agent B presents this credential to third-party services
# Services can verify:
# 1. Credential was issued by Agent A (signature check)
# 2. Agent B is the subject
# 3. Credential hasn't expired
```

---

## Integration with OpenClaw

### Auto-sign outgoing messages

Add to your agent's message handler:

```python
# In your agent code
from skills.did_identity.lib.did_manager import DIDManager

did_mgr = DIDManager()

def send_message_to_agent(target_did: str, message: dict):
    # Sign the message
    message_str = json.dumps(message, sort_keys=True)
    signature = did_mgr.sign(message_str)
    
    # Resolve target agent's endpoint
    target_doc = did_mgr.resolve(target_did)
    endpoint = target_doc['service'][0]['serviceEndpoint']
    
    # Send with signature
    httpx.post(endpoint, json={
        "from": did_mgr.get_my_did(),
        "message": message,
        "signature": signature,
        "timestamp": int(time.time())
    })
```

### Verify incoming messages

```python
def handle_incoming_message(request):
    sender_did = request.json['from']
    message = request.json['message']
    signature = request.json['signature']
    
    # Verify signature
    message_str = json.dumps(message, sort_keys=True)
    if not did_mgr.verify(sender_did, message_str, signature):
        return {"error": "Invalid signature"}, 403
    
    # Check if sender is trusted
    if not did_mgr.is_trusted(sender_did):
        return {"error": "Untrusted agent"}, 403
    
    # Process message
    return handle_message(message)
```

---

## References

- W3C DID Specification: https://www.w3.org/TR/did-core/
- did:key Method: https://w3c-ccg.github.io/did-method-key/
- did:web Method: https://w3c-ccg.github.io/did-method-web/
- Verifiable Credentials: https://www.w3.org/TR/vc-data-model/

---

## Changelog

- 2026-03-12: Initial version
  - Ed25519 key pair generation
  - did:key and did:openclaw support
  - Basic signing/verification
  - DID resolution with caching
  - Trust relationship management
