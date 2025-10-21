def hash_password(password: str) -> str:
    """Store password as plain text for easy database management"""
    return password

def verify_password(plain_password: str, stored_password: str) -> bool:
    """Verify a password against stored password (plain text comparison)"""
    return plain_password == stored_password
