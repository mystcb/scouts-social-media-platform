"""
User Manager for Scouts Social Platform
Handles user profile management, creation, and avatar operations
"""
import time
import os
import shutil
from typing import Optional, Dict, Any, List
from server.database import DatabaseManager


class UserManager:
    """
    Manages user profiles, creation, and avatar operations.
    Handles user CRUD operations and avatar management (preset, upload, camera).
    """
    
    def __init__(self, db: DatabaseManager, avatar_upload_path: str):
        """
        Initialize the UserManager with database and avatar storage path.
        
        Args:
            db: DatabaseManager instance for database operations
            avatar_upload_path: Path to directory for storing uploaded avatars
        """
        self.db = db
        self.avatar_upload_path = avatar_upload_path
        
        # Ensure avatar directory exists
        os.makedirs(avatar_upload_path, exist_ok=True)
    
    def create_user(self, username: str, password_hash: str, avatar_type: Optional[str] = None, 
                   avatar_path: Optional[str] = None, role: str = 'scout') -> Dict[str, Any]:
        """
        Create a new user with username uniqueness validation.
        
        Args:
            username: Unique username for the user
            password_hash: Hashed password (should be hashed by AuthManager)
            avatar_type: Type of avatar ('preset', 'uploaded', 'camera'), optional
            avatar_path: Path or identifier for the avatar, optional
            role: User role ('scout' or 'leader'), defaults to 'scout'
            
        Returns:
            Dictionary containing the created user's information
            
        Raises:
            ValueError: If username already exists
        """
        # Check username uniqueness
        existing_users = self.db.query(
            "SELECT id FROM users WHERE username = ?",
            (username,)
        )
        
        if existing_users:
            raise ValueError(f"Username '{username}' already exists")
        
        # Create user
        current_time = int(time.time())
        result = self.db.execute(
            """
            INSERT INTO users (username, password_hash, avatar_type, avatar_path, role, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (username, password_hash, avatar_type, avatar_path, role, current_time, current_time)
        )
        
        user_id = result['lastrowid']
        
        return {
            'id': user_id,
            'username': username,
            'avatar_type': avatar_type,
            'avatar_path': avatar_path,
            'role': role,
            'created_at': current_time,
            'updated_at': current_time
        }
    
    def get_user(self, user_id: int) -> Optional[Dict[str, Any]]:
        """
        Retrieve a user profile by user ID.
        
        Args:
            user_id: ID of the user to retrieve
            
        Returns:
            Dictionary containing user information, or None if not found
        """
        users = self.db.query(
            """SELECT id, username, avatar_type, avatar_path, role, display_name, hobbies, patrol, 
               created_at, updated_at FROM users WHERE id = ?""",
            (user_id,)
        )
        
        if not users:
            return None
        
        user = users[0]
        return {
            'id': user['id'],
            'username': user['username'],
            'avatar_type': user['avatar_type'],
            'avatar_path': user['avatar_path'],
            'role': user['role'],
            'display_name': user['display_name'],
            'hobbies': user['hobbies'],
            'patrol': user['patrol'],
            'created_at': user['created_at'],
            'updated_at': user['updated_at']
        }
    
    def get_user_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve a user profile by username.
        
        Args:
            username: Username of the user to retrieve
            
        Returns:
            Dictionary containing user information, or None if not found
        """
        users = self.db.query(
            """SELECT id, username, avatar_type, avatar_path, role, display_name, hobbies, patrol,
               created_at, updated_at FROM users WHERE username = ?""",
            (username,)
        )
        
        if not users:
            return None
        
        user = users[0]
        return {
            'id': user['id'],
            'username': user['username'],
            'avatar_type': user['avatar_type'],
            'avatar_path': user['avatar_path'],
            'role': user['role'],
            'display_name': user['display_name'],
            'hobbies': user['hobbies'],
            'patrol': user['patrol'],
            'created_at': user['created_at'],
            'updated_at': user['updated_at']
        }
    
    def update_profile(self, user_id: int, username: Optional[str] = None,
                      avatar_type: Optional[str] = None, avatar_path: Optional[str] = None,
                      display_name: Optional[str] = None, hobbies: Optional[str] = None,
                      patrol: Optional[str] = None) -> bool:
        """
        Update user profile information.
        
        Args:
            user_id: ID of the user to update
            username: New username (optional, must be unique if provided)
            avatar_type: New avatar type (optional)
            avatar_path: New avatar path (optional)
            display_name: New display name (optional)
            hobbies: New hobbies (optional)
            patrol: New patrol (optional)
            
        Returns:
            True if update was successful, False if user not found
            
        Raises:
            ValueError: If new username already exists for another user
        """
        # Check if user exists
        user = self.get_user(user_id)
        if not user:
            return False
        
        # If username is being changed, check uniqueness
        if username and username != user['username']:
            existing = self.db.query(
                "SELECT id FROM users WHERE username = ? AND id != ?",
                (username, user_id)
            )
            if existing:
                raise ValueError(f"Username '{username}' already exists")
        
        # Validate patrol if provided
        valid_patrols = ['Panther', 'Cobra', 'Buffalo', 'Wolves', 'Young Leader', 'Leader', None]
        if patrol is not None and patrol not in valid_patrols:
            raise ValueError(f"Invalid patrol. Must be one of: {', '.join([p for p in valid_patrols if p])}")
        
        # Build update query dynamically based on provided fields
        update_fields = []
        params = []
        
        if username is not None:
            update_fields.append("username = ?")
            params.append(username)
        
        if avatar_type is not None:
            update_fields.append("avatar_type = ?")
            params.append(avatar_type)
        
        if avatar_path is not None:
            update_fields.append("avatar_path = ?")
            params.append(avatar_path)
        
        if display_name is not None:
            update_fields.append("display_name = ?")
            params.append(display_name)
        
        if hobbies is not None:
            update_fields.append("hobbies = ?")
            params.append(hobbies)
        
        if patrol is not None:
            update_fields.append("patrol = ?")
            params.append(patrol)
        
        # Always update the updated_at timestamp
        update_fields.append("updated_at = ?")
        params.append(int(time.time()))
        
        # Add user_id to params for WHERE clause
        params.append(user_id)
        
        # Execute update if there are fields to update
        if update_fields:
            sql = f"UPDATE users SET {', '.join(update_fields)} WHERE id = ?"
            result = self.db.execute(sql, tuple(params))
            return result['rowcount'] > 0
        
        return True
    
    def set_avatar_preset(self, user_id: int, preset_name: str) -> bool:
        """
        Set a user's avatar to a preset avatar.
        
        Args:
            user_id: ID of the user
            preset_name: Name/identifier of the preset avatar
            
        Returns:
            True if successful, False if user not found
        """
        return self.update_profile(user_id, avatar_type='preset', avatar_path=preset_name)
    
    def set_avatar_upload(self, user_id: int, file_data: bytes, filename: str) -> Optional[str]:
        """
        Upload and set a user's avatar from uploaded file data.
        
        Args:
            user_id: ID of the user
            file_data: Binary data of the image file
            filename: Original filename (used to determine extension)
            
        Returns:
            Path to the saved avatar file, or None if user not found
        """
        user = self.get_user(user_id)
        if not user:
            return None
        
        # Generate unique filename
        file_ext = os.path.splitext(filename)[1]
        avatar_filename = f"user_{user_id}_{int(time.time())}{file_ext}"
        avatar_path = os.path.join(self.avatar_upload_path, avatar_filename)
        
        # Save file
        with open(avatar_path, 'wb') as f:
            f.write(file_data)
        
        # Update user profile with URL path (not filesystem path)
        avatar_url_path = f"/uploads/avatars/{avatar_filename}"
        self.update_profile(user_id, avatar_type='uploaded', avatar_path=avatar_url_path)
        
        return avatar_url_path
    
    def set_avatar_camera(self, user_id: int, image_data: bytes, filename: str = 'camera.jpg') -> Optional[str]:
        """
        Set a user's avatar from camera capture.
        
        Args:
            user_id: ID of the user
            image_data: Binary data of the captured image
            filename: Filename for the captured image (default: 'camera.jpg')
            
        Returns:
            Path to the saved avatar file, or None if user not found
        """
        user = self.get_user(user_id)
        if not user:
            return None
        
        # Generate unique filename
        file_ext = os.path.splitext(filename)[1] or '.jpg'
        avatar_filename = f"user_{user_id}_camera_{int(time.time())}{file_ext}"
        avatar_path = os.path.join(self.avatar_upload_path, avatar_filename)
        
        # Save file
        with open(avatar_path, 'wb') as f:
            f.write(image_data)
        
        # Update user profile with URL path (not filesystem path)
        avatar_url_path = f"/uploads/avatars/{avatar_filename}"
        self.update_profile(user_id, avatar_type='camera', avatar_path=avatar_url_path)
        
        return avatar_url_path
    
    def get_all_users(self) -> List[Dict[str, Any]]:
        """
        Retrieve all users in the system.
        
        Returns:
            List of dictionaries containing user information
        """
        users = self.db.query(
            "SELECT id, username, avatar_type, avatar_path, role, created_at, updated_at FROM users ORDER BY created_at DESC"
        )
        
        return [
            {
                'id': user['id'],
                'username': user['username'],
                'avatar_type': user['avatar_type'],
                'avatar_path': user['avatar_path'],
                'role': user['role'],
                'created_at': user['created_at'],
                'updated_at': user['updated_at']
            }
            for user in users
        ]
    def update_user_role(self, user_id: int, new_role: str) -> bool:
        """
        Update a user's role.

        Args:
            user_id: ID of the user to update
            new_role: New role value ('scout' or 'leader')

        Returns:
            True if update successful, False if user not found

        Raises:
            ValueError: If new_role is not 'scout' or 'leader'
        """
        # Validate role
        if new_role not in ['scout', 'leader']:
            raise ValueError(f"Invalid role value. Must be 'scout' or 'leader', got '{new_role}'")

        # Check if user exists
        user = self.get_user(user_id)
        if not user:
            return False

        # Update role
        current_time = int(time.time())
        result = self.db.execute(
            "UPDATE users SET role = ?, updated_at = ? WHERE id = ?",
            (new_role, current_time, user_id)
        )

        return result['rowcount'] > 0

    def get_all_users_with_roles(self) -> List[Dict[str, Any]]:
        """
        Retrieve all users with role field included.

        Returns:
            List of user dictionaries ordered by created_at DESC (newest first)
        """
        users = self.db.query(
            """SELECT id, username, avatar_type, avatar_path, role, display_name, hobbies, patrol,
               created_at, updated_at FROM users ORDER BY created_at DESC"""
        )

        return [
            {
                'id': user['id'],
                'username': user['username'],
                'avatar_type': user['avatar_type'],
                'avatar_path': user['avatar_path'],
                'role': user['role'],
                'display_name': user['display_name'],
                'hobbies': user['hobbies'],
                'patrol': user['patrol'],
                'created_at': user['created_at'],
                'updated_at': user['updated_at']
            }
            for user in users
        ]

    
    def delete_user(self, user_id: int) -> bool:
        """
        Delete a user from the system.
        Note: This will cascade delete all related data (posts, likes, sessions).
        
        Args:
            user_id: ID of the user to delete
            
        Returns:
            True if user was deleted, False if user not found
        """
        result = self.db.execute(
            "DELETE FROM users WHERE id = ?",
            (user_id,)
        )
        
        return result['rowcount'] > 0
