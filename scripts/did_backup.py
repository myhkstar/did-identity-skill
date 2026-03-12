#!/usr/bin/env python3
"""Backup identity to R2"""
import argparse
import json
import sys
from pathlib import Path
import boto3
from cryptography.fernet import Fernet
import hashlib


def backup_identity(encrypt: bool = False, password: str = None):
    """Backup identity files to R2"""
    workspace = Path.home() / ".openclaw/workspace"
    identity_dir = workspace / "identity"
    
    if not identity_dir.exists():
        print("❌ Identity not initialized")
        sys.exit(1)
    
    # Initialize S3 client
    s3 = boto3.client(
        's3',
        endpoint_url='https://c491631d262f0421a5ba6741e10c29a6.r2.cloudflarestorage.com',
        aws_access_key_id='4f021dbce96a98b85ab8ecf56d414ff1',
        aws_secret_access_key='59d91adbb2687ff3c35dbc14c0fb8fccb23e3e9542fa538e561aa0dcdbe7e59b'
    )
    
    bucket = 'clawking-data'
    timestamp = "2026-03-12"
    
    # Files to backup
    files = ['private.key', 'public.key', 'did.json', 'metadata.json']
    
    for filename in files:
        filepath = identity_dir / filename
        if not filepath.exists():
            continue
        
        content = filepath.read_bytes()
        
        # Encrypt if requested
        if encrypt and password:
            key = hashlib.sha256(password.encode()).digest()
            f = Fernet(key)
            content = f.encrypt(content)
            remote_name = f"identity/backup-{timestamp}/{filename}.enc"
        else:
            remote_name = f"identity/backup-{timestamp}/{filename}"
        
        s3.put_object(Bucket=bucket, Key=remote_name, Body=content)
        print(f"✅ Uploaded: {remote_name}")
    
    print(f"\n✨ Backup complete: s3://{bucket}/identity/backup-{timestamp}/")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Backup identity to R2")
    parser.add_argument("--encrypt", action="store_true", help="Encrypt backup")
    parser.add_argument("--password", help="Encryption password")
    
    args = parser.parse_args()
    
    if args.encrypt and not args.password:
        print("❌ --password required when using --encrypt")
        sys.exit(1)
    
    backup_identity(args.encrypt, args.password)
