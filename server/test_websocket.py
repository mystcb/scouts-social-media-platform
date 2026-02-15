"""
Tests for WebSocket functionality
"""
import pytest
import os
import tempfile
from server.app import app, socketio, auth_manager, post_manager
from server.database import DatabaseManager
from server.broadcast_manager import BroadcastManager
import time


@pytest.fixture
def test_db():
    """Create a temporary test database"""
    # Create a temporary database file
    db_fd, db_path = tempfile.mkstemp(suffix='.db')
    
    # Initialize database
    test_database = DatabaseManager(db_path)
    test_database.initialize()
    
    yield test_database
    
    # Cleanup
    os.close(db_fd)
    os.unlink(db_path)


@pytest.fixture
def client(test_db):
    """Create a test client with isolated database"""
    app.config['TESTING'] = True
    app.config['DATABASE_PATH'] = test_db.db_path
    
    # Replace the global db with test_db for this test
    import server.app as app_module
    original_db = app_module.db
    app_module.db = test_db
    
    # Reinitialize managers with test database
    app_module.auth_manager = app_module.AuthManager(test_db)
    app_module.user_manager = app_module.UserManager(test_db, app.config['UPLOAD_FOLDER_AVATARS'])
    app_module.post_manager = app_module.PostManager(test_db)
    app_module.broadcast_manager = BroadcastManager(socketio, app_module.auth_manager, app_module.post_manager)
    
    with app.test_client() as client:
        yield client
    
    # Restore original db
    app_module.db = original_db


@pytest.fixture
def setup_test_user(client, test_db):
    """Create a test user and return credentials"""
    # Register a user
    response = client.post('/api/auth/register', json={
        'username': 'testuser',
        'password': 'password123'
    })
    
    assert response.status_code == 201
    
    # Login
    response = client.post('/api/auth/login', json={
        'username': 'testuser',
        'password': 'password123'
    })
    
    assert response.status_code == 200
    data = response.get_json()
    
    return {
        'session_id': data['session_id'],
        'user_id': data['user']['id'],
        'username': data['user']['username']
    }


def test_broadcast_manager_initialization():
    """Test that BroadcastManager is properly initialized"""
    assert broadcast_manager is not None
    assert broadcast_manager.socketio is not None
    assert broadcast_manager.auth_manager is not None
    assert broadcast_manager.post_manager is not None
    assert isinstance(broadcast_manager.connected_clients, dict)
    assert isinstance(broadcast_manager.socket_to_session, dict)


def test_broadcast_manager_initialization():
    """Test that BroadcastManager is properly initialized"""
    from server.app import broadcast_manager
    assert broadcast_manager is not None
    assert broadcast_manager.socketio is not None
    assert broadcast_manager.auth_manager is not None
    assert broadcast_manager.post_manager is not None
    assert isinstance(broadcast_manager.connected_clients, dict)
    assert isinstance(broadcast_manager.socket_to_session, dict)


def test_broadcast_manager_methods_exist():
    """Test that BroadcastManager has all required methods"""
    from server.app import broadcast_manager
    assert hasattr(broadcast_manager, 'register_client')
    assert hasattr(broadcast_manager, 'unregister_client')
    assert hasattr(broadcast_manager, 'broadcast_new_post')
    assert hasattr(broadcast_manager, 'broadcast_new_reply')
    assert hasattr(broadcast_manager, 'broadcast_like_update')
    assert hasattr(broadcast_manager, 'get_connected_count')
    assert hasattr(broadcast_manager, 'is_user_connected')


def test_broadcast_manager_client_registration(setup_test_user, client):
    """Test client registration and tracking"""
    import server.app as app_module
    bm = app_module.broadcast_manager
    
    initial_count = bm.get_connected_count()
    
    # Register a client
    socket_id = 'test_socket_123'
    session_id = setup_test_user['session_id']
    user_id = setup_test_user['user_id']
    username = setup_test_user['username']
    
    bm.register_client(socket_id, session_id, user_id, username)
    
    # Verify client is tracked
    assert bm.get_connected_count() == initial_count + 1
    assert bm.is_user_connected(user_id)
    assert session_id in bm.connected_clients
    assert bm.connected_clients[session_id]['socket_id'] == socket_id
    assert bm.connected_clients[session_id]['user_id'] == user_id
    assert bm.connected_clients[session_id]['username'] == username
    
    # Unregister client
    bm.unregister_client(socket_id)
    
    # Verify client is removed
    assert bm.get_connected_count() == initial_count
    assert not bm.is_user_connected(user_id)


def test_broadcast_new_post_method(setup_test_user, client):
    """Test that broadcast_new_post method can be called without errors"""
    import server.app as app_module
    bm = app_module.broadcast_manager
    
    session_id = setup_test_user['session_id']
    
    # Create a post
    response = client.post('/api/posts', 
        json={'content': 'Test post for broadcast'},
        headers={'Authorization': f'Bearer {session_id}'}
    )
    
    assert response.status_code == 201
    post_data = response.get_json()['post']
    
    # Test that broadcast method can be called
    try:
        bm.broadcast_new_post(post_data)
        # If no exception, the method works
        assert True
    except Exception as e:
        pytest.fail(f"broadcast_new_post raised an exception: {e}")


def test_broadcast_like_update_method(setup_test_user, client):
    """Test that broadcast_like_update method can be called without errors"""
    import server.app as app_module
    bm = app_module.broadcast_manager
    
    session_id = setup_test_user['session_id']
    
    # Create a post
    response = client.post('/api/posts', 
        json={'content': 'Test post'},
        headers={'Authorization': f'Bearer {session_id}'}
    )
    post_id = response.get_json()['post']['id']
    
    # Like the post
    response = client.post(f'/api/posts/{post_id}/like',
        headers={'Authorization': f'Bearer {session_id}'}
    )
    
    assert response.status_code == 200
    
    # Test that broadcast method can be called
    try:
        bm.broadcast_like_update(post_id, 1, setup_test_user['user_id'], 'like')
        assert True
    except Exception as e:
        pytest.fail(f"broadcast_like_update raised an exception: {e}")


def test_broadcast_new_reply_method(setup_test_user, client):
    """Test that broadcast_new_reply method can be called without errors"""
    import server.app as app_module
    bm = app_module.broadcast_manager
    
    session_id = setup_test_user['session_id']
    
    # Create a post
    response = client.post('/api/posts', 
        json={'content': 'Test post'},
        headers={'Authorization': f'Bearer {session_id}'}
    )
    post_id = response.get_json()['post']['id']
    
    # Create a reply
    response = client.post(f'/api/posts/{post_id}/reply',
        json={'content': 'Test reply'},
        headers={'Authorization': f'Bearer {session_id}'}
    )
    
    assert response.status_code == 201
    reply_data = response.get_json()['reply']
    
    # Test that broadcast method can be called
    try:
        bm.broadcast_new_reply(reply_data, post_id)
        assert True
    except Exception as e:
        pytest.fail(f"broadcast_new_reply raised an exception: {e}")


def test_api_endpoints_call_broadcast_methods(setup_test_user, client, monkeypatch):
    """Test that API endpoints actually call broadcast methods"""
    import server.app as app_module
    bm = app_module.broadcast_manager
    
    session_id = setup_test_user['session_id']
    
    # Track if broadcast methods were called
    broadcast_calls = {
        'new_post': False,
        'new_reply': False,
        'like_update': False
    }
    
    # Monkey patch broadcast methods to track calls
    original_broadcast_new_post = bm.broadcast_new_post
    original_broadcast_new_reply = bm.broadcast_new_reply
    original_broadcast_like_update = bm.broadcast_like_update
    
    def mock_broadcast_new_post(post):
        broadcast_calls['new_post'] = True
        return original_broadcast_new_post(post)
    
    def mock_broadcast_new_reply(reply, parent_post_id):
        broadcast_calls['new_reply'] = True
        return original_broadcast_new_reply(reply, parent_post_id)
    
    def mock_broadcast_like_update(post_id, like_count, user_id, action):
        broadcast_calls['like_update'] = True
        return original_broadcast_like_update(post_id, like_count, user_id, action)
    
    monkeypatch.setattr(bm, 'broadcast_new_post', mock_broadcast_new_post)
    monkeypatch.setattr(bm, 'broadcast_new_reply', mock_broadcast_new_reply)
    monkeypatch.setattr(bm, 'broadcast_like_update', mock_broadcast_like_update)
    
    # Create a post
    response = client.post('/api/posts', 
        json={'content': 'Test post'},
        headers={'Authorization': f'Bearer {session_id}'}
    )
    assert response.status_code == 201
    assert broadcast_calls['new_post'], "broadcast_new_post was not called when creating a post"
    
    post_id = response.get_json()['post']['id']
    
    # Create a reply
    response = client.post(f'/api/posts/{post_id}/reply',
        json={'content': 'Test reply'},
        headers={'Authorization': f'Bearer {session_id}'}
    )
    assert response.status_code == 201
    assert broadcast_calls['new_reply'], "broadcast_new_reply was not called when creating a reply"
    
    # Like the post
    response = client.post(f'/api/posts/{post_id}/like',
        headers={'Authorization': f'Bearer {session_id}'}
    )
    assert response.status_code == 200
    assert broadcast_calls['like_update'], "broadcast_like_update was not called when liking a post"


def test_websocket_connection():
    """Test that socketio instance is properly configured"""
    socket_client = socketio.test_client(app)
    assert socket_client.is_connected()
    socket_client.disconnect()


def test_session_validation_in_broadcast_manager(setup_test_user, client):
    """Test that BroadcastManager can validate sessions through auth_manager"""
    import server.app as app_module
    bm = app_module.broadcast_manager
    
    session_id = setup_test_user['session_id']
    
    # Validate that auth_manager is accessible and works
    user_info = bm.auth_manager.validate_session(session_id)
    
    assert user_info is not None
    assert user_info['user_id'] == setup_test_user['user_id']
    assert user_info['username'] == setup_test_user['username']
