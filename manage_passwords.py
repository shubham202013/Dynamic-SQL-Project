#!/usr/bin/env python3
"""
Database Password Management Script
This script helps you manage user passwords directly in the database
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from db.connection import SessionLocal
from auth.models import User

def list_users():
    """List all users with their email and password"""
    db = SessionLocal()
    try:
        users = db.query(User).all()
        if not users:
            print("No users found in the database.")
            return
        
        print("\n" + "="*60)
        print("CURRENT USERS")
        print("="*60)
        for user in users:
            print(f"ID: {user.id}")
            print(f"Email: {user.email}")
            print(f"Password: {user.password}")
            print(f"Created: {user.created_at}")
            print("-" * 40)
    finally:
        db.close()

def update_password(email, new_password):
    """Update password for a specific user"""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == email).first()
        if not user:
            print(f"User with email '{email}' not found.")
            return False
        
        old_password = user.password
        user.password = new_password
        db.commit()
        
        print(f"Password updated successfully for {email}")
        print(f"Old password: {old_password}")
        print(f"New password: {new_password}")
        return True
    except Exception as e:
        print(f"Error updating password: {e}")
        db.rollback()
        return False
    finally:
        db.close()

def create_user(email, password):
    """Create a new user"""
    db = SessionLocal()
    try:
        # Check if user already exists
        existing_user = db.query(User).filter(User.email == email).first()
        if existing_user:
            print(f"User with email '{email}' already exists.")
            return False
        
        new_user = User(email=email, password=password)
        db.add(new_user)
        db.commit()
        
        print(f"User created successfully:")
        print(f"Email: {email}")
        print(f"Password: {password}")
        return True
    except Exception as e:
        print(f"Error creating user: {e}")
        db.rollback()
        return False
    finally:
        db.close()

def delete_user(email):
    """Delete a user"""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == email).first()
        if not user:
            print(f"User with email '{email}' not found.")
            return False
        
        db.delete(user)
        db.commit()
        
        print(f"User '{email}' deleted successfully.")
        return True
    except Exception as e:
        print(f"Error deleting user: {e}")
        db.rollback()
        return False
    finally:
        db.close()

def main():
    """Main function with command line interface"""
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python manage_passwords.py list                    - List all users")
        print("  python manage_passwords.py update <email> <password> - Update password")
        print("  python manage_passwords.py create <email> <password> - Create user")
        print("  python manage_passwords.py delete <email>           - Delete user")
        return
    
    command = sys.argv[1].lower()
    
    if command == "list":
        list_users()
    
    elif command == "update":
        if len(sys.argv) != 4:
            print("Usage: python manage_passwords.py update <email> <password>")
            return
        email = sys.argv[2]
        password = sys.argv[3]
        update_password(email, password)
    
    elif command == "create":
        if len(sys.argv) != 4:
            print("Usage: python manage_passwords.py create <email> <password>")
            return
        email = sys.argv[2]
        password = sys.argv[3]
        create_user(email, password)
    
    elif command == "delete":
        if len(sys.argv) != 3:
            print("Usage: python manage_passwords.py delete <email>")
            return
        email = sys.argv[2]
        delete_user(email)
    
    else:
        print(f"Unknown command: {command}")
        print("Available commands: list, update, create, delete")

if __name__ == "__main__":
    main()
