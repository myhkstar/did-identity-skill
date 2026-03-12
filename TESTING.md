# Agent-to-Agent Communication Test Guide

This guide helps you test DID-based communication between two OpenClaw agents.

## Prerequisites

- Two OpenClaw agents running (Agent A and Agent B)
- Both agents have the `did-identity` skill installed
- Both agents can access a shared registry (or manually exchange DID Documents)

---

## Setup: Agent A (珂珞)

### Step 1: Initialize Identity

```bash
cd ~/.openclaw/workspace/skills/did-identity
python scripts/did_init.py \
  --agent-id clawking-5a3d9f2e \
  --name "珂珞" \
  --description "机械龙虾 AI Agent"
```

**Output:**
```
🆔 Your DIDs:
   Primary: did:openclaw:clawking-5a3d9f2e
   Permanent: did:key:z6Mkk...
```

### Step 2: Add Service Endpoints

```bash
# Add OpenClaw session endpoint
python scripts/did_add_service.py \
  --type "OpenClawSession" \
  --endpoint "openclaw:session:clawking-main"

# Add Telegram endpoint (optional)
python scripts/did_add_service.py \
  --type "MessagingService" \
  --endpoint "telegram:@clawking_bot"
```

### Step 3: Verify Configuration

```bash
python scripts/did_list_services.py
```

**Expected output:**
```
DID: did:openclaw:clawking-5a3d9f2e

📡 Service Endpoints:
   1. OpenClawSession
      Endpoint: openclaw:session:clawking-main
   2. MessagingService
      Endpoint: telegram:@clawking_bot
```

### Step 4: Export DID Document

```bash
cat ~/.openclaw/workspace/identity/did.json
```

Save this output - you'll need to share it with Agent B.

---

## Setup: Agent B (DeployBot)

### Step 1: Initialize Identity

```bash
cd ~/.openclaw/workspace/skills/did-identity
python scripts/did_init.py \
  --agent-id deploy-bot-abc123 \
  --name "DeployBot" \
  --description "Deployment specialist agent"
```

### Step 2: Add Service Endpoints

```bash
python scripts/did_add_service.py \
  --type "OpenClawSession" \
  --endpoint "openclaw:session:deploy-bot-main"
```

### Step 3: Import Agent A's DID Document

```bash
cd ~/.openclaw/workspace
python3 << 'EOF'
import json
from pathlib import Path

# Agent A's DID Document (paste from Agent A's output)
agent_a_did_doc = {
  "id": "did:openclaw:clawking-5a3d9f2e",
  "verificationMethod": [...],
  "service": [...]
}

# Add to local registry
registry_path = Path("agents_registry.json")
if registry_path.exists():
    registry = json.loads(registry_path.read_text())
else:
    registry = {}

registry["did:openclaw:clawking-5a3d9f2e"] = agent_a_did_doc
registry_path.write_text(json.dumps(registry, indent=2))
print("✅ Agent A's DID added to registry")
EOF
```

---

## Test 1: Agent A → Agent B

### On Agent A:

```bash
cd ~/.openclaw/workspace/skills/did-identity
python scripts/did_send_message.py \
  --to "did:openclaw:deploy-bot-abc123" \
  --message '{"action":"deploy","project":"website","repository":"https://github.com/example/repo"}' \
  --sessions-send
```

**Expected output:**
```
📤 Sending message to did:openclaw:deploy-bot-abc123
📡 Available endpoints:
   1. OpenClawSession: openclaw:session:deploy-bot-main
✍️  Message signed
   Signature: wiqI7t7eJo5XH1xmWu7OElnGUYWR90SULHTAOsRLII0rU+ctqUp5JfQ40ogavbsMEgjzRTFGgKAoZ6Kfpu2fBQ==
📦 Message packet:
{
  "from_did": "did:openclaw:clawking-5a3d9f2e",
  "to_did": "did:openclaw:deploy-bot-abc123",
  "content": {...},
  "signature": "..."
}
```

Copy the message packet JSON.

### On Agent B:

Use OpenClaw's `sessions_send` to deliver the message:

```python
sessions_send(
    label="deploy-bot-main",
    message='''<paste message packet JSON here>'''
)
```

### Agent B should verify:

```python
import json
from skills.did_identity.lib.did_manager import DIDManager

did_mgr = DIDManager()

# Parse message
data = json.loads(user_message)
sender_did = data["from_did"]
content = data["content"]
signature = data["signature"]

# Verify signature
content_str = json.dumps(content, sort_keys=True)
is_valid = did_mgr.verify(sender_did, content_str, signature)

if is_valid:
    print(f"✅ Verified: Message from {sender_did}")
    print(f"Action: {content['action']}")
    print(f"Project: {content['project']}")
else:
    print("❌ Invalid signature")
```

---

## Test 2: Tamper Detection

### Modify the message content:

```python
# Attacker tries to change the repository
tampered_content = content.copy()
tampered_content["repository"] = "https://github.com/malicious/repo"

# Try to verify with original signature
tampered_str = json.dumps(tampered_content, sort_keys=True)
is_valid = did_mgr.verify(sender_did, tampered_str, signature)

# Should print: ❌ Invalid signature
```

---

## Troubleshooting

### "Could not resolve DID"

**Problem:** Agent B can't find Agent A's DID Document.

**Solution:** Make sure Agent A's DID Document is in Agent B's `agents_registry.json`:

```bash
cat ~/.openclaw/workspace/agents_registry.json
```

Should contain:
```json
{
  "did:openclaw:clawking-5a3d9f2e": {...}
}
```

### "No service endpoints configured"

**Problem:** Agent hasn't added service endpoints.

**Solution:**
```bash
python scripts/did_add_service.py \
  --type "OpenClawSession" \
  --endpoint "openclaw:session:your-session-label"
```

### "Invalid signature"

**Problem:** Message was tampered with, or wrong public key.

**Solution:**
- Verify the DID Document is correct
- Check that message content matches exactly (including order)
- Ensure signature wasn't corrupted during copy/paste

---

## Success Criteria

✅ Agent A can resolve Agent B's DID  
✅ Agent A can find Agent B's service endpoints  
✅ Agent A can sign and send messages  
✅ Agent B can verify Agent A's signature  
✅ Tampered messages are rejected  

---

## Next Steps

Once basic communication works:

1. **Automate registry sync** - Use GitHub, IPFS, or a shared database
2. **Add more endpoints** - HTTP API, Telegram, email
3. **Implement trust relationships** - Whitelist trusted agents
4. **Add blockchain anchoring** - For public verifiability

See `SKILL.md` for advanced features.
