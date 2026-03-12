#!/usr/bin/env python3
"""Resolve a DID to get agent information"""
import argparse
import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))
from lib.did_manager import DIDManager


def resolve_did(did: str, verbose: bool = False):
    """Resolve a DID and display information"""
    did_mgr = DIDManager()
    
    try:
        print(f"🔍 Resolving {did}...")
        did_doc = did_mgr.resolve(did)
        
        if verbose:
            print(json.dumps(did_doc, indent=2))
        else:
            print(f"\n✅ DID Document:")
            print(f"   ID: {did_doc['id']}")
            
            if 'verificationMethod' in did_doc:
                print(f"   Public Key: {did_doc['verificationMethod'][0].get('publicKeyMultibase', 'N/A')}")
            
            if 'service' in did_doc and did_doc['service']:
                print(f"   Services:")
                for svc in did_doc['service']:
                    print(f"      - {svc['type']}: {svc['serviceEndpoint']}")
    except Exception as e:
        print(f"❌ Failed to resolve: {e}")
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Resolve a DID")
    parser.add_argument("--did", required=True, help="DID to resolve")
    parser.add_argument("--verbose", action="store_true", help="Show full DID Document")
    
    args = parser.parse_args()
    resolve_did(args.did, args.verbose)
