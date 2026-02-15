"""
Test REST API endpoints for Scouts Social Platform
"""
import pytest
import json
import os
import tempfile
from server.app import app, db
from server.auth_manager import AuthManager
from server.user_manager import UserManager


@pytest.fixture
def client():
    """Create a test client for the Flask app"""
    # Use a temporary database for testing
    db_fd, db_path = tempfile.mkstemp()
    
    # Store original config
    original_db_path = app.config.get('DATABASE_PATH')
    
    app.config['DATABASE_PATH'] = db_path
    app.config['TESTING'] = True
    
    # Reinitialize database and managers for testing
    from server.database import DatabaseManager
    from server.auth_manager import AuthManager
    from server.user_manager import UserManager
    from server.post_manager import PostManager
    from server.media_manager import MediaManager
    
    test_db = DatabaseManager(db_path)
    test_db.initialize()
    
    # Replace global managers with test instances
    import server.app as app_module
    app_module.db = test_db
    app_module.auth_manager = AuthManager(test_db)
    app_module.user_manager = UserManager(test_db, app.config['UPLOAD_FOLDER_AVATARS'])
    app_module.post_manager = PostManager(test_db)
    app_module.media_manager = MediaManager(test_db, app.config['UPLOAD_FOLDER_VIDEOS'])
    
    with app.test_client() as client:
        yield client
    
    # Cleanup
    test_db.close()
    os.close(db_fd)
    os.unlink(db_path)
    
    # Restore original config
    if original_db_path:
        app.config['DATABASE_PATH'] = original_db_path


def test_health_endpoint(client):
    """Test health check endpoint"""
    response = client.get('/api/health')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['status'] == 'healthy'


def test_register_endpoint(client):
    """Test user registration endpoint"""
    response = client.post('/api/auth/register', 
                          json={'username': 'testuser', 'password': 'password123'})
    assert response.status_code == 201
    data = json.loads(response.data)
    assert 'user' in data
    assert data['user']['username'] == 'testuser'


def test_register_duplicate_username(client):
    """Test registration with duplicate username"""
    # Register first user
    client.post('/api/auth/register', 
               json={'username': 'testuser', 'password': 'password123'})
    
    # Try to register with same username
    response = client.post('/api/auth/register', 
                          json={'username': 'testuser', 'password': 'password456'})
    assert response.status_code == 409
    data = json.loads(response.data)
    assert 'error' in data


def test_login_endpoint(client):
    """Test user login endpoint"""
    # Register user first
    client.post('/api/auth/register', 
               json={'username': 'testuser', 'password': 'password123'})
    
    # Login
    response = client.post('/api/auth/login', 
                          json={'username': 'testuser', 'password': 'password123'})
    assert response.status_code == 200
    data = json.loads(response.data)
    assert 'session_id' in data
    assert 'user' in data
    assert data['user']['username'] == 'testuser'


def test_login_invalid_credentials(client):
    """Test login with invalid credentials"""
    response = client.post('/api/auth/login', 
                          json={'username': 'nonexistent', 'password': 'wrongpass'})
    assert response.status_code == 401
    data = json.loads(response.data)
    assert 'error' in data


def test_get_current_user(client):
    """Test getting current user info"""
    # Register and login
    client.post('/api/auth/register', 
               json={'username': 'testuser', 'password': 'password123'})
    login_response = client.post('/api/auth/login', 
                                 json={'username': 'testuser', 'password': 'password123'})
    session_id = json.loads(login_response.data)['session_id']
    
    # Get current user
    response = client.get('/api/auth/me', 
                         headers={'Authorization': f'Bearer {session_id}'})
    assert response.status_code == 200
    data = json.loads(response.data)
    assert 'user' in data
    assert data['user']['username'] == 'testuser'


def test_logout_endpoint(client):
    """Test logout endpoint"""
    # Register and login
    client.post('/api/auth/register', 
               json={'username': 'testuser', 'password': 'password123'})
    login_response = client.post('/api/auth/login', 
                                 json={'username': 'testuser', 'password': 'password123'})
    session_id = json.loads(login_response.data)['session_id']
    
    # Logout
    response = client.post('/api/auth/logout', 
                          headers={'Authorization': f'Bearer {session_id}'})
    assert response.status_code == 200
    
    # Try to access protected endpoint after logout
    response = client.get('/api/auth/me', 
                         headers={'Authorization': f'Bearer {session_id}'})
    assert response.status_code == 401


def test_create_post(client):
    """Test creating a post"""
    # Register and login
    client.post('/api/auth/register', 
               json={'username': 'testuser', 'password': 'password123'})
    login_response = client.post('/api/auth/login', 
                                 json={'username': 'testuser', 'password': 'password123'})
    session_id = json.loads(login_response.data)['session_id']
    
    # Create post
    response = client.post('/api/posts', 
                          json={'content': 'This is a test post'},
                          headers={'Authorization': f'Bearer {session_id}'})
    assert response.status_code == 201
    data = json.loads(response.data)
    assert 'post' in data
    assert data['post']['content'] == 'This is a test post'


def test_get_posts(client):
    """Test getting posts feed"""
    # Register and login
    client.post('/api/auth/register', 
               json={'username': 'testuser', 'password': 'password123'})
    login_response = client.post('/api/auth/login', 
                                 json={'username': 'testuser', 'password': 'password123'})
    session_id = json.loads(login_response.data)['session_id']
    
    # Create a post
    client.post('/api/posts', 
               json={'content': 'Test post'},
               headers={'Authorization': f'Bearer {session_id}'})
    
    # Get posts
    response = client.get('/api/posts', 
                         headers={'Authorization': f'Bearer {session_id}'})
    assert response.status_code == 200
    data = json.loads(response.data)
    assert 'posts' in data
    assert len(data['posts']) > 0


def test_like_post(client):
    """Test liking a post"""
    # Register and login
    client.post('/api/auth/register', 
               json={'username': 'testuser', 'password': 'password123'})
    login_response = client.post('/api/auth/login', 
                                 json={'username': 'testuser', 'password': 'password123'})
    session_id = json.loads(login_response.data)['session_id']
    
    # Create a post
    post_response = client.post('/api/posts', 
                                json={'content': 'Test post'},
                                headers={'Authorization': f'Bearer {session_id}'})
    post_id = json.loads(post_response.data)['post']['id']
    
    # Like the post
    response = client.post(f'/api/posts/{post_id}/like', 
                          headers={'Authorization': f'Bearer {session_id}'})
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['like_count'] == 1


def test_unlike_post(client):
    """Test unliking a post"""
    # Register and login
    client.post('/api/auth/register', 
               json={'username': 'testuser', 'password': 'password123'})
    login_response = client.post('/api/auth/login', 
                                 json={'username': 'testuser', 'password': 'password123'})
    session_id = json.loads(login_response.data)['session_id']
    
    # Create and like a post
    post_response = client.post('/api/posts', 
                                json={'content': 'Test post'},
                                headers={'Authorization': f'Bearer {session_id}'})
    post_id = json.loads(post_response.data)['post']['id']
    client.post(f'/api/posts/{post_id}/like', 
               headers={'Authorization': f'Bearer {session_id}'})
    
    # Unlike the post
    response = client.delete(f'/api/posts/{post_id}/like', 
                            headers={'Authorization': f'Bearer {session_id}'})
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['like_count'] == 0


def test_create_reply(client):
    """Test creating a reply to a post"""
    # Register and login
    client.post('/api/auth/register', 
               json={'username': 'testuser', 'password': 'password123'})
    login_response = client.post('/api/auth/login', 
                                 json={'username': 'testuser', 'password': 'password123'})
    session_id = json.loads(login_response.data)['session_id']
    
    # Create a post
    post_response = client.post('/api/posts', 
                                json={'content': 'Original post'},
                                headers={'Authorization': f'Bearer {session_id}'})
    post_id = json.loads(post_response.data)['post']['id']
    
    # Create a reply
    response = client.post(f'/api/posts/{post_id}/reply', 
                          json={'content': 'This is a reply'},
                          headers={'Authorization': f'Bearer {session_id}'})
    assert response.status_code == 201
    data = json.loads(response.data)
    assert 'reply' in data
    assert data['reply']['content'] == 'This is a reply'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
