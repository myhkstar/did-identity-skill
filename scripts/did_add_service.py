#!/usr/bin/env python3
"""Add service endpoint to DID Document"""
import argparse
import json
import sys
from pathlib import Path

def add_service_endpoint(service_type: str, endpoint: str, service_id: str = None):
    """Add a service endpoint to DID Document"""
    workspace = Path.home() / ".openclaw/workspace"
    identity_dir = workspace / "identity"
    
    if not identity_dir.exists():
        print("❌ Identity not initialized. Run: python scripts/did_init.py")
        sys.exit(1)
    
    # Load metadata
    metadata_path = identity_dir / "metadata.json"
    metadata = json.loads(metadata_path.read_text())
    
    # Load DID Document
    did_doc_path = identity_dir / "did.json"
    did_doc = json.loads(did_doc_path.read_text())
    
    my_did = metadata['did']
    
    # Generate service ID if not provided
    if not service_id:
        service_id = f"{my_did}#{service_type.lower().replace(' ', '-')}"
    
    # Create service entry
    service_entry = {
        "id": service_id,
        "type": service_type,
        "serviceEndpoint": endpoint
    }
    
    # Add to DID Document
    if 'service' not in did_doc:
        did_doc['service'] = []
    
    # Check if service type already exists
    existing = next((s for s in did_doc['service'] if s['type'] == service_type), None)
    if existing:
        print(f"⚠️  Service type '{service_type}' already exists")
        print(f"   Current endpoint: {existing['serviceEndpoint']}")
        response = input("   Replace? (y/n): ")
        if response.lower() != 'y':
            print("   Cancelled")
            return
        did_doc['service'].remove(existing)
    
    did_doc['service'].append(service_entry)
    
    # Save DID Document
    did_doc_path.write_text(json.dumps(did_doc, indent=2, ensure_ascii=False))
    
    # Update metadata
    if 'service_endpoints' not in metadata:
        metadata['service_endpoints'] = {}
    metadata['service_endpoints'][service_type] = endpoint
    metadata_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False))
    
    # Update local registry
    registry_path = workspace / "agents_registry.json"
    if registry_path.exists():
        registry = json.loads(registry_path.read_text())
        registry[my_did] = did_doc
        registry_path.write_text(json.dumps(registry, indent=2, ensure_ascii=False))
    
    print(f"✅ Service endpoint added")
    print(f"   Type: {service_type}")
    print(f"   Endpoint: {endpoint}")
    print(f"\n📝 Current service endpoints:")
    for service in did_doc['service']:
        print(f"   - {service['type']}: {service['serviceEndpoint']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Add service endpoint to DID")
    parser.add_argument("--type", required=True, 
                       help="Service type (e.g., AgentAPI, MessagingService, OpenClawSession)")
    parser.add_argument("--endpoint", required=True,
                       help="Service endpoint (e.g., https://api.example.com, telegram:@bot)")
    parser.add_argument("--id", help="Custom service ID (optional)")
    
    args = parser.parse_args()
    add_service_endpoint(args.type, args.endpoint, args.id)
