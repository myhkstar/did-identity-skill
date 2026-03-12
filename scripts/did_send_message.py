#!/usr/bin/env python3
"""Send a signed message to another agent"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))
from lib.did_manager import DIDManager

def send_message(target_did: str, message_content: dict, use_sessions_send: bool = False):
    """Send a signed message to another agent"""
    did_mgr = DIDManager()
    
    print(f"📤 Sending message to {target_did}")
    print("-" * 60)
    
    # Resolve target DID
    try:
        target_doc = did_mgr.resolve(target_did)
    except Exception as e:
        print(f"❌ Failed to resolve target DID: {e}")
        sys.exit(1)
    
    # Find service endpoint
    services = target_doc.get('service', [])
    if not services:
        print(f"❌ Target agent has no service endpoints configured")
        sys.exit(1)
    
    print(f"\n📡 Available endpoints:")
    for i, service in enumerate(services, 1):
        print(f"   {i}. {service['type']}: {service['serviceEndpoint']}")
    
    # Add timestamp
    message_content['timestamp'] = int(time.time())
    message_content['from'] = did_mgr.get_my_did()
    message_content['to'] = target_did
    
    # Sign message
    message_str = json.dumps(message_content, sort_keys=True)
    signature = did_mgr.sign(message_str)
    
    # Create message packet
    message_packet = {
        "from_did": did_mgr.get_my_did(),
        "to_did": target_did,
        "content": message_content,
        "signature": signature
    }
    
    print(f"\n✍️  Message signed")
    print(f"   Signature: {signature[:50]}...")
    
    # Output message packet
    print(f"\n📦 Message packet:")
    print(json.dumps(message_packet, indent=2, ensure_ascii=False))
    
    if use_sessions_send:
        # Try to find OpenClaw session endpoint
        openclaw_service = next(
            (s for s in services if s['type'] == 'OpenClawSession'),
            None
        )
        if openclaw_service:
            session_label = openclaw_service['serviceEndpoint'].split(':')[-1]
            print(f"\n📨 To send via OpenClaw:")
            print(f"   sessions_send(label='{session_label}', message='''")
            print(json.dumps(message_packet, indent=2, ensure_ascii=False))
            print(f"   ''')")
        else:
            print(f"\n⚠️  No OpenClawSession endpoint found")
    
    return message_packet


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Send signed message to another agent")
    parser.add_argument("--to", required=True, help="Target agent DID")
    parser.add_argument("--message", required=True, help="Message content (JSON string)")
    parser.add_argument("--sessions-send", action="store_true", 
                       help="Show sessions_send command")
    
    args = parser.parse_args()
    
    try:
        message_content = json.loads(args.message)
    except json.JSONDecodeError:
        print("❌ Invalid JSON in --message")
        sys.exit(1)
    
    send_message(args.to, message_content, args.sessions_send)
