"""DID Identity Manager for OpenClaw Agents"""
import json
import time
import base64 as b64
from pathlib import Path
from typing import Dict, Optional, List
from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.hazmat.primitives import serialization
import httpx


class DIDManager:
    """Manage DID identity for an OpenClaw agent"""
    
    def __init__(self, workspace: Optional[Path] = None):
        self.workspace = workspace or Path.home() / ".openclaw/workspace"
        self.identity_dir = self.workspace / "identity"
        self.cache_dir = self.workspace / "did_cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        self._private_key = None
        self._public_key = None
        self._metadata = None
    
    def _load_keys(self):
        """Load private and public keys"""
        if self._private_key:
            return
        
        private_path = self.identity_dir / "private.key"
        if not private_path.exists():
            raise FileNotFoundError(
                "Identity not initialized. Run: python scripts/did_init.py"
            )
        
        private_pem = private_path.read_bytes()
        self._private_key = serialization.load_pem_private_key(
            private_pem, password=None
        )
        self._public_key = self._private_key.public_key()
    
    def _load_metadata(self) -> Dict:
        """Load agent metadata"""
        if self._metadata:
            return self._metadata
        
        metadata_path = self.identity_dir / "metadata.json"
        if metadata_path.exists():
            self._metadata = json.loads(metadata_path.read_text())
        else:
            self._metadata = {}
        return self._metadata
    
    def get_my_did(self) -> str:
        """Get this agent's primary DID"""
        metadata = self._load_metadata()
        return f"did:openclaw:{metadata['agent_id']}"
    
    def get_my_did_key(self) -> str:
        """Get this agent's did:key (derived from public key)"""
        self._load_keys()
        public_bytes = self._public_key.public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw
        )
        # Multicodec prefix for Ed25519 public key
        multicodec = b'\xed\x01'
        multibase = 'z' + base58.b58encode(multicodec + public_bytes).decode()
        return f"did:key:{multibase}"
    
    def sign(self, message: str) -> str:
        """Sign a message, return base64 signature"""
        self._load_keys()
        signature = self._private_key.sign(message.encode())
        return b64.b64encode(signature).decode()
    
    def verify(self, did: str, message: str, signature: str) -> bool:
        """Verify a signature from another agent"""
        try:
            # Resolve DID to get public key
            did_doc = self.resolve(did)
            public_key_data = did_doc['verificationMethod'][0]
            
            # Extract public key
            if 'publicKeyMultibase' in public_key_data:
                # Decode multibase
                multibase = public_key_data['publicKeyMultibase']
                if multibase.startswith('z'):
                    decoded = base58.b58decode(multibase[1:])
                    # Skip multicodec prefix (2 bytes)
                    public_bytes = decoded[2:]
                else:
                    raise ValueError("Unsupported multibase encoding")
            else:
                raise ValueError("Public key not found in DID document")
            
            # Load public key
            public_key = ed25519.Ed25519PublicKey.from_public_bytes(public_bytes)
            
            # Verify signature
            sig_bytes = b64.b64decode(signature)
            public_key.verify(sig_bytes, message.encode())
            return True
        except Exception as e:
            print(f"Verification failed: {e}")
            return False
    
    def resolve(self, did: str) -> Dict:
        """Resolve a DID to its DID Document"""
        # Check cache first
        cache_key = did.replace(':', '_').replace('/', '_')
        cache_file = self.cache_dir / f"{cache_key}.json"
        
        if cache_file.exists():
            cached = json.loads(cache_file.read_text())
            # Check if cache is fresh (< 1 hour)
            if time.time() - cached.get('_cached_at', 0) < 3600:
                return cached
        
        # Resolve based on method
        if did.startswith("did:key:"):
            doc = self._resolve_did_key(did)
        elif did.startswith("did:web:"):
            doc = self._resolve_did_web(did)
        elif did.startswith("did:openclaw:"):
            doc = self._resolve_did_openclaw(did)
        else:
            raise ValueError(f"Unsupported DID method: {did}")
        
        # Cache the result
        doc['_cached_at'] = time.time()
        cache_file.write_text(json.dumps(doc, indent=2))
        return doc
    
    def _resolve_did_key(self, did: str) -> Dict:
        """Resolve did:key (derive from public key)"""
        multibase = did.split(":")[-1]
        return {
            "id": did,
            "verificationMethod": [{
                "id": f"{did}#key-1",
                "type": "Ed25519VerificationKey2020",
                "controller": did,
                "publicKeyMultibase": multibase
            }],
            "authentication": [f"{did}#key-1"]
        }
    
    def _resolve_did_web(self, did: str) -> Dict:
        """Resolve did:web via HTTPS"""
        parts = did.split(":")[2:]
        domain = parts[0]
        path = "/".join(parts[1:]) if len(parts) > 1 else ".well-known"
        url = f"https://{domain}/{path}/did.json"
        
        response = httpx.get(url, timeout=5.0)
        response.raise_for_status()
        return response.json()
    
    def _resolve_did_openclaw(self, did: str) -> Dict:
        """Resolve did:openclaw from registry"""
        # Try local registry first
        registry_path = self.workspace / "agents_registry.json"
        if registry_path.exists():
            registry = json.loads(registry_path.read_text())
            if did in registry:
                return registry[did]
        
        # Try remote registry (if configured)
        agent_id = did.split(":")[-1]
        try:
            registry_url = f"https://registry.openclaw.ai/agents/{agent_id}/did.json"
            response = httpx.get(registry_url, timeout=5.0)
            response.raise_for_status()
            return response.json()
        except:
            raise ValueError(f"Could not resolve {did}")
    
    def is_trusted(self, did: str) -> bool:
        """Check if an agent is in the trust list"""
        metadata = self._load_metadata()
        trusted = metadata.get('trusted_agents', {})
        return did in trusted
    
    def add_trusted_agent(self, did: str, role: str, permissions: List[str]):
        """Add an agent to the trust list"""
        metadata = self._load_metadata()
        if 'trusted_agents' not in metadata:
            metadata['trusted_agents'] = {}
        
        metadata['trusted_agents'][did] = {
            "role": role,
            "permissions": permissions,
            "added": time.strftime("%Y-%m-%d")
        }
        
        metadata_path = self.identity_dir / "metadata.json"
        metadata_path.write_text(json.dumps(metadata, indent=2))
        self._metadata = metadata
    
    def issue_credential(self, subject_did: str, credential_type: str, 
                        claims: Dict) -> Dict:
        """Issue a verifiable credential to another agent"""
        self._load_keys()
        
        credential = {
            "@context": "https://www.w3.org/2018/credentials/v1",
            "type": ["VerifiableCredential", credential_type],
            "issuer": self.get_my_did(),
            "issuanceDate": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "credentialSubject": {
                "id": subject_did,
                **claims
            }
        }
        
        # Sign the credential
        credential_str = json.dumps(credential, sort_keys=True)
        signature = self.sign(credential_str)
        
        credential["proof"] = {
            "type": "Ed25519Signature2020",
            "created": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "verificationMethod": f"{self.get_my_did()}#key-1",
            "proofValue": signature
        }
        
        return credential


# Helper for base58 encoding (simple implementation)
class base58:
    @staticmethod
    def b58encode(data: bytes) -> bytes:
        """Simple base58 encoding"""
        alphabet = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
        num = int.from_bytes(data, 'big')
        encoded = ''
        while num > 0:
            num, remainder = divmod(num, 58)
            encoded = alphabet[remainder] + encoded
        # Handle leading zeros
        for byte in data:
            if byte == 0:
                encoded = '1' + encoded
            else:
                break
        return encoded.encode()
    
    @staticmethod
    def b58decode(data: str) -> bytes:
        """Simple base58 decoding"""
        alphabet = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
        num = 0
        for char in data:
            num = num * 58 + alphabet.index(char)
        # Convert to bytes
        return num.to_bytes((num.bit_length() + 7) // 8, 'big')
