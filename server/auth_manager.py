"""
Authentication Manager for Scouts Social Platform
Handles user authentication, session management, and password hashing
"""
import bcrypt
import secrets
import time
from typing import Optional, Dict, Any
from server.database import DatabaseManager


class AuthManager:
    """
    Manages user authentication and session operations.
    Handles password hashing, login validation, session creation, and logout.
    """
    
    def __init__(self, db: DatabaseManager):
        """
        Initialize the AuthManager with a database connection.
        
        Args:
            db: DatabaseManager instance for database operations
        """
        self.db = db
        self.session_lifetime = 86400  # 24 hours in seconds
    
    def hash_password(self, password: str) -> str:
        """
        Hash a password using bcrypt.
        
        Args:
            password: Plain text password to hash
            
        Returns:
            Hashed password as a string
        """
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
        return hashed.decode('utf-8')
    
    def verify_password(self, password: str, password_hash: str) -> bool:
        """
        Verify a password against a hash.
        
        Args:
            password: Plain text password to verify
            password_hash: Hashed password to compare against
            
        Returns:
            True if password matches, False otherwise
        """
        return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))
    
    def login(self, username: str, password: str, device_id: str) -> Optional[Dict[str, Any]]:
        """
        Authenticate a user and create a session.
        Enforces one session per device by terminating existing sessions.
        
        Args:
            username: Username for authentication
            password: Plain text password for authentication
            device_id: Unique identifier for the device
            
        Returns:
            Dictionary containing session_id and user info if successful, None otherwise
        """
        # Query user by username
        users = self.db.query(
            "SELECT id, username, password_hash FROM users WHERE username = ?",
            (username,)
        )
        
        if not users:
            return None
        
        user = users[0]
        
        # Verify password
        if not self.verify_password(password, user['password_hash']):
            return None
        
        # Terminate existing sessions for this device (one session per device)
        self.db.execute(
            "DELETE FROM sessions WHERE device_id = ?",
            (device_id,)
        )
        
        # Create new session
        session_id = secrets.token_urlsafe(32)
        created_at = int(time.time())
        expires_at = created_at + self.session_lifetime
        
        self.db.execute(
            "INSERT INTO sessions (session_id, user_id, device_id, created_at, expires_at) VALUES (?, ?, ?, ?, ?)",
            (session_id, user['id'], device_id, created_at, expires_at)
        )
        
        return {
            'session_id': session_id,
            'user_id': user['id'],
            'username': user['username'],
            'expires_at': expires_at
        }
    
    def validate_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Validate a session token and return user information.
        Always fetches fresh user data to ensure avatar and profile changes are reflected.
        
        Args:
            session_id: Session token to validate
            
        Returns:
            Dictionary containing user info if session is valid, None otherwise
        """
        current_time = int(time.time())
        
        # Query session and join with user data (always get fresh user data)
        sessions = self.db.query(
            """
            SELECT s.session_id, s.user_id, s.expires_at, u.username, u.avatar_type, u.avatar_path, u.role
            FROM sessions s
            JOIN users u ON s.user_id = u.id
            WHERE s.session_id = ? AND s.expires_at > ?
            """,
            (session_id, current_time)
        )
        
        if not sessions:
            return None
        
        session = sessions[0]
        
        return {
            'session_id': session['session_id'],
            'user_id': session['user_id'],
            'username': session['username'],
            'avatar_type': session['avatar_type'],
            'avatar_path': session['avatar_path'],
            'role': session['role'],
            'expires_at': session['expires_at']
        }
    
    def logout(self, session_id: str) -> bool:
        """
        Terminate a session by removing it from the database.
        
        Args:
            session_id: Session token to terminate
            
        Returns:
            True if session was terminated, False if session didn't exist
        """
        result = self.db.execute(
            "DELETE FROM sessions WHERE session_id = ?",
            (session_id,)
        )
        
        return result['rowcount'] > 0
    
    def cleanup_expired_sessions(self) -> int:
        """
        Remove all expired sessions from the database.
        This should be called periodically to clean up old sessions.
        
        Returns:
            Number of sessions removed
        """
        current_time = int(time.time())
        result = self.db.execute(
            "DELETE FROM sessions WHERE expires_at <= ?",
            (current_time,)
        )
        
        return result['rowcount']
