#!/usr/bin/env python3
"""Initialize DID identity for an OpenClaw agent"""
import argparse
import json
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.hazmat.primitives import serialization


def init_identity(agent_id: str, name: str, description: str = ""):
    """Initialize agent identity with DID"""
    workspace = Path.home() / ".openclaw/workspace"
    identity_dir = workspace / "identity"
    identity_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate Ed25519 key pair
    print("🔑 Generating Ed25519 key pair...")
    private_key = ed25519.Ed25519PrivateKey.generate()
    public_key = private_key.public_key()
    
    # Save private key
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    )
    private_path = identity_dir / "private.key"
    private_path.write_bytes(private_pem)
    private_path.chmod(0o600)
    print(f"✅ Private key saved: {private_path}")
    
    # Save public key
    public_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    )
    public_path = identity_dir / "public.key"
    public_path.write_bytes(public_pem)
    print(f"✅ Public key saved: {public_path}")
    
    # Generate DIDs
    public_bytes = public_key.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw
    )
    
    # did:key (base58 multibase encoding)
    import sys
    sys.path.append(str(Path(__file__).parent.parent))
    from lib.did_manager import base58 as b58
    multicodec = b'\xed\x01'
    multibase = 'z' + b58.b58encode(multicodec + public_bytes).decode()
    did_key = f"did:key:{multibase}"
    
    # did:openclaw
    did_openclaw = f"did:openclaw:{agent_id}"
    
    print(f"\n🆔 Your DIDs:")
    print(f"   Primary: {did_openclaw}")
    print(f"   Permanent: {did_key}")
    
    # Create DID Document
    did_doc = {
        "@context": [
            "https://www.w3.org/ns/did/v1",
            "https://w3id.org/security/suites/ed25519-2020/v1"
        ],
        "id": did_openclaw,
        "alsoKnownAs": [did_key],
        "verificationMethod": [{
            "id": f"{did_openclaw}#key-1",
            "type": "Ed25519VerificationKey2020",
            "controller": did_openclaw,
            "publicKeyMultibase": multibase
        }],
        "authentication": [f"{did_openclaw}#key-1"],
        "service": []
    }
    
    did_path = identity_dir / "did.json"
    did_path.write_text(json.dumps(did_doc, indent=2))
    print(f"✅ DID Document saved: {did_path}")
    
    # Save metadata
    metadata = {
        "agent_id": agent_id,
        "name": name,
        "description": description,
        "created": "2026-03-12",
        "did": did_openclaw,
        "did_key": did_key,
        "service_endpoints": {},
        "trusted_agents": {}
    }
    
    metadata_path = identity_dir / "metadata.json"
    metadata_path.write_text(json.dumps(metadata, indent=2))
    print(f"✅ Metadata saved: {metadata_path}")
    
    print(f"\n✨ Identity initialized for: {name}")
    print(f"\n📝 Next steps:")
    print(f"   1. Add service endpoints in {metadata_path}")
    print(f"   2. Sign messages: python scripts/did_sign.py --message 'Hello'")
    print(f"   3. Backup to R2: python scripts/did_backup.py")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initialize DID identity")
    parser.add_argument("--agent-id", required=True, help="Agent ID (e.g., clawking-5a3d9f2e)")
    parser.add_argument("--name", required=True, help="Agent name")
    parser.add_argument("--description", default="", help="Agent description")
    
    args = parser.parse_args()
    init_identity(args.agent_id, args.name, args.description)
