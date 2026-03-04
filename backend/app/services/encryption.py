"""Encryption service for credentials"""

import json
import base64
from cryptography.fernet import Fernet
from typing import Dict, Any
from app.config import get_settings

settings = get_settings()

# Initialize Fernet cipher
cipher = Fernet(settings.ENCRYPTION_KEY.encode())


def encrypt_credentials(credentials: Dict[str, Any]) -> str:
    """Encrypt credentials dictionary"""
    try:
        json_data = json.dumps(credentials)
        encrypted_data = cipher.encrypt(json_data.encode())
        return base64.b64encode(encrypted_data).decode()
    except Exception as e:
        raise ValueError(f"Failed to encrypt credentials: {e}")


def decrypt_credentials(encrypted_data: str) -> Dict[str, Any]:
    """Decrypt credentials"""
    try:
        decoded_data = base64.b64decode(encrypted_data.encode())
        decrypted_data = cipher.decrypt(decoded_data)
        return json.loads(decrypted_data.decode())
    except Exception as e:
        raise ValueError(f"Failed to decrypt credentials: {e}")
