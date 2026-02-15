"""
Basic tests for AuthManager and UserManager
"""
import os
import tempfile
import unittest
from server.database import DatabaseManager
from server.auth_manager import AuthManager
from server.user_manager import UserManager


class TestAuthAndUserManagers(unittest.TestCase):
    """Test suite for authentication and user management"""
    
    def setUp(self):
        """Set up test database and managers"""
        # Create temporary database
        self.db_fd, self.db_path = tempfile.mkstemp()
        self.avatar_dir = tempfile.mkdtemp()
        
        # Initialize database
        self.db = DatabaseManager(self.db_path)
        self.db.initialize()
        
        # Initialize managers
        self.auth_manager = AuthManager(self.db)
        self.user_manager = UserManager(self.db, self.avatar_dir)
    
    def tearDown(self):
        """Clean up test database"""
        self.db.close()
        os.close(self.db_fd)
        os.unlink(self.db_path)
        
        # Clean up avatar directory
        import shutil
        shutil.rmtree(self.avatar_dir)
    
    def test_create_user_with_unique_username(self):
        """Test creating a user with a unique username"""
        password_hash = self.auth_manager.hash_password("password123")
        user = self.user_manager.create_user("testuser", password_hash)
        
        self.assertIsNotNone(user)
        self.assertEqual(user['username'], "testuser")
        self.assertIn('id', user)
    
    def test_create_user_duplicate_username_fails(self):
        """Test that creating a user with duplicate username raises error"""
        password_hash = self.auth_manager.hash_password("password123")
        self.user_manager.create_user("testuser", password_hash)
        
        with self.assertRaises(ValueError):
            self.user_manager.create_user("testuser", password_hash)
    
    def test_password_hashing_and_verification(self):
        """Test password hashing and verification"""
        password = "mySecurePassword123"
        hashed = self.auth_manager.hash_password(password)
        
        # Verify correct password
        self.assertTrue(self.auth_manager.verify_password(password, hashed))
        
        # Verify incorrect password
        self.assertFalse(self.auth_manager.verify_password("wrongPassword", hashed))
    
    def test_login_with_valid_credentials(self):
        """Test login with valid credentials creates session"""
        # Create user
        password = "password123"
        password_hash = self.auth_manager.hash_password(password)
        user = self.user_manager.create_user("testuser", password_hash)
        
        # Login
        session = self.auth_manager.login("testuser", password, "device123")
        
        self.assertIsNotNone(session)
        self.assertIn('session_id', session)
        self.assertEqual(session['user_id'], user['id'])
        self.assertEqual(session['username'], "testuser")
    
    def test_login_with_invalid_credentials(self):
        """Test login with invalid credentials returns None"""
        # Create user
        password_hash = self.auth_manager.hash_password("password123")
        self.user_manager.create_user("testuser", password_hash)
        
        # Try login with wrong password
        session = self.auth_manager.login("testuser", "wrongpassword", "device123")
        self.assertIsNone(session)
        
        # Try login with non-existent user
        session = self.auth_manager.login("nonexistent", "password123", "device123")
        self.assertIsNone(session)
    
    def test_one_session_per_device(self):
        """Test that logging in terminates existing session for device"""
        # Create user
        password_hash = self.auth_manager.hash_password("password123")
        self.user_manager.create_user("testuser", password_hash)
        
        # First login
        session1 = self.auth_manager.login("testuser", "password123", "device123")
        session1_id = session1['session_id']
        
        # Second login on same device
        session2 = self.auth_manager.login("testuser", "password123", "device123")
        session2_id = session2['session_id']
        
        # Verify first session is invalid
        validated1 = self.auth_manager.validate_session(session1_id)
        self.assertIsNone(validated1)
        
        # Verify second session is valid
        validated2 = self.auth_manager.validate_session(session2_id)
        self.assertIsNotNone(validated2)
    
    def test_validate_session(self):
        """Test session validation"""
        # Create user and login
        password_hash = self.auth_manager.hash_password("password123")
        user = self.user_manager.create_user("testuser", password_hash)
        session = self.auth_manager.login("testuser", "password123", "device123")
        
        # Validate session
        validated = self.auth_manager.validate_session(session['session_id'])
        
        self.assertIsNotNone(validated)
        self.assertEqual(validated['user_id'], user['id'])
        self.assertEqual(validated['username'], "testuser")
    
    def test_logout(self):
        """Test logout invalidates session"""
        # Create user and login
        password_hash = self.auth_manager.hash_password("password123")
        self.user_manager.create_user("testuser", password_hash)
        session = self.auth_manager.login("testuser", "password123", "device123")
        
        # Logout
        result = self.auth_manager.logout(session['session_id'])
        self.assertTrue(result)
        
        # Verify session is invalid
        validated = self.auth_manager.validate_session(session['session_id'])
        self.assertIsNone(validated)
    
    def test_get_user(self):
        """Test retrieving user profile"""
        password_hash = self.auth_manager.hash_password("password123")
        created_user = self.user_manager.create_user("testuser", password_hash)
        
        retrieved_user = self.user_manager.get_user(created_user['id'])
        
        self.assertIsNotNone(retrieved_user)
        self.assertEqual(retrieved_user['username'], "testuser")
        self.assertEqual(retrieved_user['id'], created_user['id'])
    
    def test_update_profile(self):
        """Test updating user profile"""
        password_hash = self.auth_manager.hash_password("password123")
        user = self.user_manager.create_user("testuser", password_hash)
        
        # Update username
        result = self.user_manager.update_profile(user['id'], username="newusername")
        self.assertTrue(result)
        
        # Verify update
        updated_user = self.user_manager.get_user(user['id'])
        self.assertEqual(updated_user['username'], "newusername")
    
    def test_set_avatar_preset(self):
        """Test setting preset avatar"""
        password_hash = self.auth_manager.hash_password("password123")
        user = self.user_manager.create_user("testuser", password_hash)
        
        result = self.user_manager.set_avatar_preset(user['id'], "avatar1")
        self.assertTrue(result)
        
        # Verify avatar
        updated_user = self.user_manager.get_user(user['id'])
        self.assertEqual(updated_user['avatar_type'], "preset")
        self.assertEqual(updated_user['avatar_path'], "avatar1")
    def test_update_user_role_valid(self):
        """Test updating user role with valid values"""
        password_hash = self.auth_manager.hash_password("password123")
        user = self.user_manager.create_user("testuser", password_hash)

        # Update to leader
        result = self.user_manager.update_user_role(user['id'], 'leader')
        self.assertTrue(result)

        # Verify update
        updated_user = self.user_manager.get_user(user['id'])
        self.assertEqual(updated_user['role'], 'leader')

        # Update back to scout
        result = self.user_manager.update_user_role(user['id'], 'scout')
        self.assertTrue(result)

        # Verify update
        updated_user = self.user_manager.get_user(user['id'])
        self.assertEqual(updated_user['role'], 'scout')

    def test_update_user_role_invalid(self):
        """Test updating user role with invalid value raises ValueError"""
        password_hash = self.auth_manager.hash_password("password123")
        user = self.user_manager.create_user("testuser", password_hash)

        # Try invalid role
        with self.assertRaises(ValueError) as context:
            self.user_manager.update_user_role(user['id'], 'admin')

        self.assertIn("Invalid role value", str(context.exception))

    def test_update_user_role_nonexistent_user(self):
        """Test updating role for non-existent user returns False"""
        result = self.user_manager.update_user_role(99999, 'leader')
        self.assertFalse(result)

    def test_get_all_users_with_roles(self):
        """Test retrieving all users with roles"""
        password_hash = self.auth_manager.hash_password("password123")

        # Create multiple users
        user1 = self.user_manager.create_user("user1", password_hash)
        user2 = self.user_manager.create_user("user2", password_hash, role='leader')
        user3 = self.user_manager.create_user("user3", password_hash)

        # Get all users
        users = self.user_manager.get_all_users_with_roles()

        # Verify count
        self.assertEqual(len(users), 3)

        # Verify all have role field
        for user in users:
            self.assertIn('role', user)
            self.assertIn(user['role'], ['scout', 'leader'])
            self.assertIn('id', user)
            self.assertIn('username', user)
            self.assertIn('created_at', user)

        # Verify ordering (newest first - check that created_at is descending)
        for i in range(len(users) - 1):
            self.assertGreaterEqual(users[i]['created_at'], users[i + 1]['created_at'])

        # Verify specific roles
        user2_in_list = next(u for u in users if u['id'] == user2['id'])
        self.assertEqual(user2_in_list['role'], 'leader')

        user1_in_list = next(u for u in users if u['id'] == user1['id'])
        self.assertEqual(user1_in_list['role'], 'scout')




if __name__ == '__main__':
    unittest.main()
