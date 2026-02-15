"""
Integration test for complete role management flow
Tests the end-to-end workflow for the Leaders/Admin Interface feature:
- Create test users with different roles
- Verify leader can access admin interface
- Verify scout cannot access admin interface
- Test role toggle updates database and UI
- Verify Leader badge appears/disappears correctly

This validates all requirements for the Leaders/Admin Interface feature.
"""
import pytest
import json
import os
import tempfile
from server.app import app, socketio


@pytest.fixture
def client():
    """Create a test client for the Flask app"""
    # Use a temporary database for testing
    db_fd, db_path = tempfile.mkstemp()
    
    # Create temporary upload directories
    temp_dir = tempfile.mkdtemp()
    avatar_dir = os.path.join(temp_dir, 'avatars')
    video_dir = os.path.join(temp_dir, 'videos')
    os.makedirs(avatar_dir, exist_ok=True)
    os.makedirs(video_dir, exist_ok=True)
    
    # Store original config
    original_db_path = app.config.get('DATABASE_PATH')
    original_avatar_dir = app.config.get('UPLOAD_FOLDER_AVATARS')
    original_video_dir = app.config.get('UPLOAD_FOLDER_VIDEOS')
    
    app.config['DATABASE_PATH'] = db_path
    app.config['UPLOAD_FOLDER_AVATARS'] = avatar_dir
    app.config['UPLOAD_FOLDER_VIDEOS'] = video_dir
    app.config['TESTING'] = True
    
    # Reinitialize database and managers for testing
    from server.database import DatabaseManager
    from server.auth_manager import AuthManager
    from server.user_manager import UserManager
    from server.post_manager import PostManager
    from server.media_manager import MediaManager
    from server.broadcast_manager import BroadcastManager
    from server.hashtag_manager import HashtagManager
    
    test_db = DatabaseManager(db_path)
    test_db.initialize()
    
    # Replace global managers with test instances
    import server.app as app_module
    app_module.db = test_db
    app_module.auth_manager = AuthManager(test_db)
    app_module.user_manager = UserManager(test_db, avatar_dir)
    app_module.hashtag_manager = HashtagManager(test_db)
    app_module.post_manager = PostManager(test_db, app_module.hashtag_manager)
    app_module.media_manager = MediaManager(test_db, video_dir)
    app_module.broadcast_manager = BroadcastManager(socketio, app_module.auth_manager, app_module.post_manager)
    
    with app.test_client() as client:
        yield client
    
    # Cleanup
    test_db.close()
    os.close(db_fd)
    os.unlink(db_path)
    
    # Clean up upload directories
    import shutil
    shutil.rmtree(temp_dir)
    
    # Restore original config
    if original_db_path:
        app.config['DATABASE_PATH'] = original_db_path
    if original_avatar_dir:
        app.config['UPLOAD_FOLDER_AVATARS'] = original_avatar_dir
    if original_video_dir:
        app.config['UPLOAD_FOLDER_VIDEOS'] = original_video_dir


def create_and_login_user(client, username, password, device_id='test-device', register=True):
    """Helper function to register and login a user"""
    # Register only if requested
    if register:
        register_response = client.post('/api/auth/register', json={
            'username': username,
            'password': password
        })
        assert register_response.status_code == 201
    
    # Login
    login_response = client.post('/api/auth/login', json={
        'username': username,
        'password': password,
        'device_id': device_id
    })
    assert login_response.status_code == 200
    
    return json.loads(login_response.data)


def promote_to_leader(user_id):
    """Helper function to promote a user to leader role directly in database"""
    import server.app as app_module
    result = app_module.user_manager.update_user_role(user_id, 'leader')
    return result


class TestRoleManagementIntegration:
    """Integration tests for complete role management flow"""
    
    def test_complete_role_management_flow(self, client):
        """
        Test the complete role management flow end-to-end:
        1. Create test users with different roles
        2. Verify leader can access admin interface
        3. Verify scout cannot access admin interface
        4. Test role toggle updates database and UI
        5. Verify Leader badge appears/disappears correctly
        
        This validates Requirements: All
        """
        # Step 1: Create test users with different roles
        print("\n=== Step 1: Creating test users ===")
        
        # Create first user (will become leader)
        leader_data = create_and_login_user(client, 'leader_user', 'password123', 'device-leader')
        leader_id = leader_data['user']['id']
        leader_session = leader_data['session_id']
        print(f"Created leader_user (ID: {leader_id})")
        
        # Create second user (scout)
        scout_data = create_and_login_user(client, 'scout_user', 'password123', 'device-scout')
        scout_id = scout_data['user']['id']
        scout_session = scout_data['session_id']
        print(f"Created scout_user (ID: {scout_id})")
        
        # Create third user (another scout)
        scout2_data = create_and_login_user(client, 'scout_user2', 'password123', 'device-scout2')
        scout2_id = scout2_data['user']['id']
        scout2_session = scout2_data['session_id']
        print(f"Created scout_user2 (ID: {scout2_id})")
        
        # Verify all users have default 'scout' role
        me_response = client.get('/api/auth/me', headers={'Authorization': f'Bearer {leader_session}'})
        me_data = json.loads(me_response.data)
        assert me_data['user']['role'] == 'scout', "New user should have default 'scout' role"
        print("✓ All users created with default 'scout' role")
        
        # Step 2: Promote first user to leader
        print("\n=== Step 2: Promoting user to leader ===")
        result = promote_to_leader(leader_id)
        assert result is True, "Failed to promote user to leader"
        print(f"✓ Promoted leader_user (ID: {leader_id}) to 'leader' role")
        
        # Login again to get fresh session with leader role
        leader_data = create_and_login_user(client, 'leader_user', 'password123', 'device-leader-2', register=False)
        leader_session = leader_data['session_id']
        
        # Verify leader role in session
        me_response = client.get('/api/auth/me', headers={'Authorization': f'Bearer {leader_session}'})
        me_data = json.loads(me_response.data)
        assert me_data['user']['role'] == 'leader', "User should have 'leader' role in session"
        print("✓ Leader role confirmed in session")
        
        # Step 3: Verify leader can access admin interface
        print("\n=== Step 3: Testing leader access to admin interface ===")
        admin_response = client.get('/api/admin/users', headers={'Authorization': f'Bearer {leader_session}'})
        assert admin_response.status_code == 200, f"Leader should access admin interface, got {admin_response.status_code}"
        admin_data = json.loads(admin_response.data)
        assert 'users' in admin_data, "Admin response should contain 'users' key"
        assert len(admin_data['users']) == 3, f"Should have 3 users, got {len(admin_data['users'])}"
        print(f"✓ Leader successfully accessed admin interface")
        print(f"  Found {len(admin_data['users'])} users in system")
        
        # Verify all required fields are present in user list
        for user in admin_data['users']:
            assert 'id' in user, "User should have 'id' field"
            assert 'username' in user, "User should have 'username' field"
            assert 'role' in user, "User should have 'role' field"
            assert 'created_at' in user, "User should have 'created_at' field"
            assert 'avatar_type' in user, "User should have 'avatar_type' field"
            assert 'avatar_path' in user, "User should have 'avatar_path' field"
        print("✓ All users have required fields")
        
        # Step 4: Verify scout cannot access admin interface
        print("\n=== Step 4: Testing scout access denial ===")
        scout_admin_response = client.get('/api/admin/users', headers={'Authorization': f'Bearer {scout_session}'})
        assert scout_admin_response.status_code == 403, f"Scout should be denied access, got {scout_admin_response.status_code}"
        scout_admin_data = json.loads(scout_admin_response.data)
        assert 'error' in scout_admin_data, "Error response should contain 'error' key"
        assert scout_admin_data['error']['code'] == 'FORBIDDEN', "Error code should be 'FORBIDDEN'"
        print("✓ Scout correctly denied access to admin interface")
        
        # Step 5: Test role toggle updates database
        print("\n=== Step 5: Testing role toggle functionality ===")
        
        # Toggle scout_user from scout to leader
        toggle_response = client.put(f'/api/admin/users/{scout_id}/role',
                                     headers={'Authorization': f'Bearer {leader_session}'},
                                     json={'role': 'leader'})
        assert toggle_response.status_code == 200, f"Role toggle should succeed, got {toggle_response.status_code}"
        toggle_data = json.loads(toggle_response.data)
        assert toggle_data['success'] is True, "Toggle response should indicate success"
        assert toggle_data['user_id'] == scout_id, "Response should contain correct user_id"
        assert toggle_data['new_role'] == 'leader', "Response should show new role as 'leader'"
        print(f"✓ Toggled scout_user (ID: {scout_id}) from 'scout' to 'leader'")
        
        # Verify role persists in database
        import server.app as app_module
        updated_user = app_module.user_manager.get_user(scout_id)
        assert updated_user['role'] == 'leader', "Role should persist in database"
        print("✓ Role change persisted in database")
        
        # Verify updated user can now access admin interface
        scout_data = create_and_login_user(client, 'scout_user', 'password123', 'device-scout-3', register=False)
        new_scout_session = scout_data['session_id']
        
        new_admin_response = client.get('/api/admin/users', headers={'Authorization': f'Bearer {new_scout_session}'})
        assert new_admin_response.status_code == 200, "Newly promoted leader should access admin interface"
        print("✓ Newly promoted leader can access admin interface")
        
        # Toggle back to scout
        toggle_back_response = client.put(f'/api/admin/users/{scout_id}/role',
                                         headers={'Authorization': f'Bearer {leader_session}'},
                                         json={'role': 'scout'})
        assert toggle_back_response.status_code == 200, "Role toggle back should succeed"
        toggle_back_data = json.loads(toggle_back_response.data)
        assert toggle_back_data['new_role'] == 'scout', "Role should be toggled back to 'scout'"
        print(f"✓ Toggled scout_user (ID: {scout_id}) back from 'leader' to 'scout'")
        
        # Step 6: Verify Leader badge appears/disappears correctly
        print("\n=== Step 6: Testing Leader badge display ===")
        
        # Create posts from both leader and scout
        leader_post_response = client.post('/api/posts', json={
            'content': 'Post from leader user'
        }, headers={'Authorization': f'Bearer {leader_session}'})
        assert leader_post_response.status_code == 201
        leader_post_id = json.loads(leader_post_response.data)['post']['id']
        print(f"✓ Created post from leader (post ID: {leader_post_id})")
        
        scout_post_response = client.post('/api/posts', json={
            'content': 'Post from scout user'
        }, headers={'Authorization': f'Bearer {scout_session}'})
        assert scout_post_response.status_code == 201
        scout_post_id = json.loads(scout_post_response.data)['post']['id']
        print(f"✓ Created post from scout (post ID: {scout_post_id})")
        
        # Get feed and verify role information is included
        feed_response = client.get('/api/posts', headers={'Authorization': f'Bearer {leader_session}'})
        assert feed_response.status_code == 200
        feed_data = json.loads(feed_response.data)
        
        # Find the posts in feed
        leader_post = next((p for p in feed_data['posts'] if p['id'] == leader_post_id), None)
        scout_post = next((p for p in feed_data['posts'] if p['id'] == scout_post_id), None)
        
        assert leader_post is not None, "Leader post should be in feed"
        assert scout_post is not None, "Scout post should be in feed"
        
        # Verify role information is present in posts
        assert 'user' in leader_post, "Post should contain user information"
        assert 'role' in leader_post['user'], "User information should contain role"
        assert leader_post['user']['role'] == 'leader', "Leader post should show 'leader' role"
        print(f"✓ Leader post (ID: {leader_post_id}) shows role='leader'")
        
        assert 'user' in scout_post, "Post should contain user information"
        assert 'role' in scout_post['user'], "User information should contain role"
        assert scout_post['user']['role'] == 'scout', "Scout post should show 'scout' role"
        print(f"✓ Scout post (ID: {scout_post_id}) shows role='scout'")
        
        # Step 7: Test role change affects badge display
        print("\n=== Step 7: Testing badge updates after role change ===")
        
        # Promote scout_user2 to leader
        promote_response = client.put(f'/api/admin/users/{scout2_id}/role',
                                      headers={'Authorization': f'Bearer {leader_session}'},
                                      json={'role': 'leader'})
        assert promote_response.status_code == 200
        print(f"✓ Promoted scout_user2 (ID: {scout2_id}) to 'leader'")
        
        # Create a new post from newly promoted leader
        scout2_data = create_and_login_user(client, 'scout_user2', 'password123', 'device-scout2-2', register=False)
        scout2_new_session = scout2_data['session_id']
        
        new_leader_post_response = client.post('/api/posts', json={
            'content': 'Post from newly promoted leader'
        }, headers={'Authorization': f'Bearer {scout2_new_session}'})
        assert new_leader_post_response.status_code == 201
        new_leader_post_id = json.loads(new_leader_post_response.data)['post']['id']
        print(f"✓ Created post from newly promoted leader (post ID: {new_leader_post_id})")
        
        # Verify new post shows leader role
        new_feed_response = client.get('/api/posts', headers={'Authorization': f'Bearer {leader_session}'})
        new_feed_data = json.loads(new_feed_response.data)
        new_leader_post = next((p for p in new_feed_data['posts'] if p['id'] == new_leader_post_id), None)
        
        assert new_leader_post is not None, "New leader post should be in feed"
        assert new_leader_post['user']['role'] == 'leader', "New post should show 'leader' role"
        print(f"✓ New post from promoted user shows role='leader'")
        
        # Demote back to scout
        demote_response = client.put(f'/api/admin/users/{scout2_id}/role',
                                     headers={'Authorization': f'Bearer {leader_session}'},
                                     json={'role': 'scout'})
        assert demote_response.status_code == 200
        print(f"✓ Demoted scout_user2 (ID: {scout2_id}) back to 'scout'")
        
        # Create another post after demotion
        scout2_data = create_and_login_user(client, 'scout_user2', 'password123', 'device-scout2-3', register=False)
        scout2_demoted_session = scout2_data['session_id']
        
        demoted_post_response = client.post('/api/posts', json={
            'content': 'Post after demotion'
        }, headers={'Authorization': f'Bearer {scout2_demoted_session}'})
        assert demoted_post_response.status_code == 201
        demoted_post_id = json.loads(demoted_post_response.data)['post']['id']
        print(f"✓ Created post after demotion (post ID: {demoted_post_id})")
        
        # Verify demoted post shows scout role
        final_feed_response = client.get('/api/posts', headers={'Authorization': f'Bearer {leader_session}'})
        final_feed_data = json.loads(final_feed_response.data)
        demoted_post = next((p for p in final_feed_data['posts'] if p['id'] == demoted_post_id), None)
        
        assert demoted_post is not None, "Demoted user post should be in feed"
        assert demoted_post['user']['role'] == 'scout', "Post after demotion should show 'scout' role"
        print(f"✓ Post after demotion shows role='scout'")
        
        # Step 8: Verify error handling
        print("\n=== Step 8: Testing error handling ===")
        
        # Test invalid role value
        invalid_role_response = client.put(f'/api/admin/users/{scout_id}/role',
                                          headers={'Authorization': f'Bearer {leader_session}'},
                                          json={'role': 'admin'})
        assert invalid_role_response.status_code == 400, "Invalid role should return 400"
        invalid_role_data = json.loads(invalid_role_response.data)
        assert 'error' in invalid_role_data, "Error response should contain 'error' key"
        print("✓ Invalid role value correctly rejected with 400")
        
        # Test non-existent user
        nonexistent_response = client.put('/api/admin/users/99999/role',
                                         headers={'Authorization': f'Bearer {leader_session}'},
                                         json={'role': 'leader'})
        assert nonexistent_response.status_code == 404, "Non-existent user should return 404"
        nonexistent_data = json.loads(nonexistent_response.data)
        assert 'error' in nonexistent_data, "Error response should contain 'error' key"
        print("✓ Non-existent user correctly returns 404")
        
        # Test scout trying to update roles
        scout_toggle_response = client.put(f'/api/admin/users/{scout2_id}/role',
                                          headers={'Authorization': f'Bearer {scout_session}'},
                                          json={'role': 'leader'})
        assert scout_toggle_response.status_code == 403, "Scout should not be able to update roles"
        print("✓ Scout correctly denied permission to update roles")
        
        print("\n=== All integration tests passed! ===")
        print("✓ Role management flow working correctly")
        print("✓ Access control enforced properly")
        print("✓ Database updates persist correctly")
        print("✓ Leader badge display reflects current roles")
        print("✓ Error handling works as expected")


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
