#!/usr/bin/env python3
"""List all service endpoints"""
import json
import sys
from pathlib import Path

def list_services():
    """List all service endpoints"""
    workspace = Path.home() / ".openclaw/workspace"
    identity_dir = workspace / "identity"
    
    if not identity_dir.exists():
        print("❌ Identity not initialized")
        sys.exit(1)
    
    did_doc_path = identity_dir / "did.json"
    did_doc = json.loads(did_doc_path.read_text())
    
    print(f"DID: {did_doc['id']}")
    print(f"\n📡 Service Endpoints:")
    
    services = did_doc.get('service', [])
    if not services:
        print("   (none configured)")
    else:
        for i, service in enumerate(services, 1):
            print(f"\n   {i}. {service['type']}")
            print(f"      ID: {service['id']}")
            print(f"      Endpoint: {service['serviceEndpoint']}")


if __name__ == "__main__":
    list_services()
