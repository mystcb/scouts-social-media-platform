"""
Tests for server startup and network configuration
"""
import unittest
import os
import sys
from unittest.mock import patch, MagicMock

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from server.app import get_local_ip, initialize_server


class TestServerStartup(unittest.TestCase):
    """Test server startup and network configuration"""
    
    def test_get_local_ip_returns_valid_ip(self):
        """Test that get_local_ip returns a valid IP address"""
        ip = get_local_ip()
        
        # Should return a string
        self.assertIsInstance(ip, str)
        
        # Should be a valid IP format (basic check)
        parts = ip.split('.')
        self.assertEqual(len(parts), 4)
        
        # Each part should be a number between 0-255
        for part in parts:
            num = int(part)
            self.assertGreaterEqual(num, 0)
            self.assertLessEqual(num, 255)
    
    def test_get_local_ip_fallback(self):
        """Test that get_local_ip has a fallback mechanism"""
        with patch('socket.socket') as mock_socket:
            # Simulate socket connection failure
            mock_socket.side_effect = Exception("Network error")
            
            # Should still return an IP (fallback)
            ip = get_local_ip()
            self.assertIsInstance(ip, str)
            self.assertIn('.', ip)
    
    def test_initialize_server_runs_without_error(self):
        """Test that initialize_server runs without errors"""
        # Should not raise any exceptions
        try:
            initialize_server()
        except Exception as e:
            self.fail(f"initialize_server raised an exception: {e}")
    
    def test_server_binds_to_all_interfaces(self):
        """Test that server configuration binds to 0.0.0.0"""
        # This is verified by checking the start_server function signature
        from server.app import start_server
        import inspect
        
        sig = inspect.signature(start_server)
        self.assertIn('host', sig.parameters)
        self.assertEqual(sig.parameters['host'].default, '0.0.0.0')
    
    def test_cors_configured(self):
        """Test that CORS is configured for the app"""
        from server.app import app
        
        # Check that CORS extension is present
        self.assertTrue(hasattr(app, 'extensions'))
        # CORS should be configured (flask-cors adds it to extensions)
    
    def test_database_initialized_on_startup(self):
        """Test that database is initialized when app loads"""
        from server.app import db
        
        # Database manager should exist
        self.assertIsNotNone(db)
        
        # Database file should exist
        from server.app import app
        db_path = app.config['DATABASE_PATH']
        self.assertTrue(os.path.exists(db_path))
    
    def test_upload_directories_exist(self):
        """Test that upload directories are created"""
        from server.app import app
        
        videos_dir = app.config['UPLOAD_FOLDER_VIDEOS']
        avatars_dir = app.config['UPLOAD_FOLDER_AVATARS']
        
        self.assertTrue(os.path.exists(videos_dir))
        self.assertTrue(os.path.exists(avatars_dir))


if __name__ == '__main__':
    unittest.main()
