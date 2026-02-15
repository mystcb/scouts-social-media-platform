"""
Tests for admin API endpoints
"""
import pytest
import os
import tempfile
import json
from server.app import app


@pytest.fixture
def client():
    """Create a test client with a temporary database"""
    # Create a temporary database file
    db_fd, db_path = tempfile.mkstemp()
    
    # Store original config
    original_db_path = app.config.get('DATABASE_PATH')
    
    # Configure app for testing
    app.config['TESTING'] = True
    app.config['DATABASE_PATH'] = db_path
    
    # Initialize database and managers
    from server.database import DatabaseManager
    from server.auth_manager import AuthManager
    from server.user_manager import UserManager
    from server.post_manager import PostManager
    from server.media_manager import MediaManager
    from server.hashtag_manager import HashtagManager
    
    test_db = DatabaseManager(db_path)
    test_db.initialize()
    
    # Reinitialize managers with test database
    import server.app as app_module
    app_module.db = test_db
    app_module.auth_manager = AuthManager(test_db)
    app_module.user_manager = UserManager(test_db, app.config['UPLOAD_FOLDER_AVATARS'])
    app_module.hashtag_manager = HashtagManager(test_db)
    app_module.post_manager = PostManager(test_db, app_module.hashtag_manager)
    app_module.media_manager = MediaManager(test_db, app.config['UPLOAD_FOLDER_VIDEOS'])
    
    # Create test client
    with app.test_client() as client:
        yield client
    
    # Cleanup
    test_db.close()
    os.close(db_fd)
    os.unlink(db_path)
    
    # Restore original config
    if original_db_path:
        app.config['DATABASE_PATH'] = original_db_path


def create_and_login_user(client, username, password, device_id='test-device'):
    """Helper function to register and login a user"""
    # Register
    client.post('/api/auth/register', json={
        'username': username,
        'password': password
    })
    
    # Login
    response = client.post('/api/auth/login', json={
        'username': username,
        'password': password,
        'device_id': device_id
    })
    
    return json.loads(response.data)


def promote_to_leader(username):
    """Helper function to promote a user to leader role"""
    from server.user_manager import UserManager
    from server.database import DatabaseManager
    
    db = DatabaseManager(app.config['DATABASE_PATH'])
    user_manager = UserManager(db, app.config['UPLOAD_FOLDER_AVATARS'])
    
    # Get user by username
    user = user_manager.get_user_by_username(username)
    if user:
        user_manager.update_user_role(user['id'], 'leader')
    
    return user


def test_admin_users_endpoint_requires_leader(client):
    """Test that GET /api/admin/users requires leader role"""
    # Create and login as scout
    login_data = create_and_login_user(client, 'scout_user', 'password123')
    session_id = login_data['session_id']
    
    # Try to access admin endpoint as scout
    response = client.get('/api/admin/users', headers={
        'Authorization': f'Bearer {session_id}'
    })
    assert response.status_code == 403
    data = json.loads(response.data)
    assert 'error' in data
    assert data['error']['code'] == 'FORBIDDEN'


def test_admin_users_endpoint_with_leader(client):
    """Test that GET /api/admin/users works for leaders"""
    # Create and login as user
    login_data = create_and_login_user(client, 'leader_user', 'password123')
    
    # Promote to leader
    promote_to_leader('leader_user')
    
    # Login again to get fresh session with leader role
    login_data = create_and_login_user(client, 'leader_user', 'password123', 'test-device-2')
    session_id = login_data['session_id']
    
    # Access admin endpoint as leader
    response = client.get('/api/admin/users', headers={
        'Authorization': f'Bearer {session_id}'
    })
    assert response.status_code == 200
    data = json.loads(response.data)
    assert 'users' in data
    assert len(data['users']) == 1
    assert data['users'][0]['username'] == 'leader_user'
    assert data['users'][0]['role'] == 'leader'


def test_update_user_role_requires_leader(client):
    """Test that PUT /api/admin/users/<user_id>/role requires leader role"""
    # Create and login as scout
    login_data = create_and_login_user(client, 'scout_user', 'password123')
    session_id = login_data['session_id']
    user_id = login_data['user']['id']
    
    # Try to update role as scout
    response = client.put(f'/api/admin/users/{user_id}/role', 
                         headers={'Authorization': f'Bearer {session_id}'},
                         json={'role': 'leader'})
    assert response.status_code == 403
    data = json.loads(response.data)
    assert 'error' in data
    assert data['error']['code'] == 'FORBIDDEN'


def test_update_user_role_with_leader(client):
    """Test that PUT /api/admin/users/<user_id>/role works for leaders"""
    # Create two users
    leader_data = create_and_login_user(client, 'leader_user', 'password123', 'device-1')
    scout_data = create_and_login_user(client, 'scout_user', 'password123', 'device-2')
    scout_id = scout_data['user']['id']
    
    # Promote first user to leader
    promote_to_leader('leader_user')
    
    # Login as leader with fresh session
    leader_data = create_and_login_user(client, 'leader_user', 'password123', 'device-3')
    session_id = leader_data['session_id']
    
    # Update scout user to leader
    response = client.put(f'/api/admin/users/{scout_id}/role',
                         headers={'Authorization': f'Bearer {session_id}'},
                         json={'role': 'leader'})
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['success'] is True
    assert data['user_id'] == scout_id
    assert data['new_role'] == 'leader'


def test_update_user_role_invalid_role(client):
    """Test that invalid role values are rejected"""
    # Create and promote to leader
    login_data = create_and_login_user(client, 'leader_user', 'password123')
    user_id = login_data['user']['id']
    
    promote_to_leader('leader_user')
    
    # Login as leader with fresh session
    login_data = create_and_login_user(client, 'leader_user', 'password123', 'device-2')
    session_id = login_data['session_id']
    
    # Try to set invalid role
    response = client.put(f'/api/admin/users/{user_id}/role',
                         headers={'Authorization': f'Bearer {session_id}'},
                         json={'role': 'admin'})
    assert response.status_code == 400
    data = json.loads(response.data)
    assert 'error' in data
    assert data['error']['code'] == 'BAD_REQUEST'


def test_update_user_role_user_not_found(client):
    """Test that updating non-existent user returns 404"""
    # Create and promote to leader
    login_data = create_and_login_user(client, 'leader_user', 'password123')
    
    promote_to_leader('leader_user')
    
    # Login as leader with fresh session
    login_data = create_and_login_user(client, 'leader_user', 'password123', 'device-2')
    session_id = login_data['session_id']
    
    # Try to update non-existent user
    response = client.put('/api/admin/users/99999/role',
                         headers={'Authorization': f'Bearer {session_id}'},
                         json={'role': 'leader'})
    assert response.status_code == 404
    data = json.loads(response.data)
    assert 'error' in data
    assert data['error']['code'] == 'NOT_FOUND'
