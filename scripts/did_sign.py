#!/usr/bin/env python3
"""Sign a message with agent's private key"""
import argparse
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))
from lib.did_manager import DIDManager


def sign_message(message: str):
    """Sign a message and output signature"""
    did_mgr = DIDManager()
    
    try:
        signature = did_mgr.sign(message)
        my_did = did_mgr.get_my_did()
        
        print(f"Message: {message}")
        print(f"From: {my_did}")
        print(f"Signature: {signature}")
        
        return signature
    except FileNotFoundError as e:
        print(f"❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Sign a message")
    parser.add_argument("--message", required=True, help="Message to sign")
    
    args = parser.parse_args()
    sign_message(args.message)
