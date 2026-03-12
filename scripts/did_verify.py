#!/usr/bin/env python3
"""Verify a signature from another agent"""
import argparse
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))
from lib.did_manager import DIDManager


def verify_signature(did: str, message: str, signature: str):
    """Verify a signature"""
    did_mgr = DIDManager()
    
    try:
        is_valid = did_mgr.verify(did, message, signature)
        
        if is_valid:
            print(f"✅ Valid signature from {did}")
        else:
            print(f"❌ Invalid signature")
            sys.exit(1)
    except Exception as e:
        print(f"❌ Verification failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Verify a signature")
    parser.add_argument("--did", required=True, help="Sender's DID")
    parser.add_argument("--message", required=True, help="Original message")
    parser.add_argument("--signature", required=True, help="Signature to verify")
    
    args = parser.parse_args()
    verify_signature(args.did, args.message, args.signature)
