"""
User identification utility - converts email to UUID-based user ID.
"""

import uuid
import hashlib
from typing import Optional


def email_to_user_id(email: str) -> str:
    """
    Convert an email address to a deterministic UUID-based user ID.
    Uses UUID5 (SHA-1 based) for deterministic hashing.
    
    Args:
        email: User's email address
    
    Returns:
        UUID string (e.g., "550e8400-e29b-41d4-a716-446655440000")
    """
    # Normalize email (lowercase, strip whitespace)
    normalized_email = email.lower().strip()
    
    # Use UUID5 with a namespace UUID for deterministic hashing
    # Using DNS namespace UUID for email addresses
    namespace = uuid.NAMESPACE_DNS
    user_uuid = uuid.uuid5(namespace, normalized_email)
    
    return str(user_uuid)


def get_user_id_from_email(email: Optional[str] = None) -> str:
    """
    Get or prompt for user email and convert to user ID.
    
    Args:
        email: Optional email address (if None, will prompt user)
    
    Returns:
        UUID-based user ID
    """
    if email:
        return email_to_user_id(email)
    
    # Prompt for email
    while True:
        email_input = input("📧 Please enter your email address: ").strip()
        if email_input:
            if "@" in email_input and "." in email_input.split("@")[1]:
                user_id = email_to_user_id(email_input)
                print(f"✅ User ID: {user_id}")
                return user_id
            else:
                print("⚠️  Please enter a valid email address (e.g., user@example.com)")
        else:
            print("⚠️  Email address cannot be empty")

