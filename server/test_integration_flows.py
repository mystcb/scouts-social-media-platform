"""
Integration tests for complete user flows in Scouts Social Platform
Tests the full end-to-end workflows including:
- Registration → Login → Post → Like → Logout
- Video upload and playback
- Real-time updates with multiple clients
- Profile creation and editing
"""
import pytest
import json
import os
import tempfile
import io
from server.app import app, socketio
from server.database import DatabaseManager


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
    
    test_db = DatabaseManager(db_path)
    test_db.initialize()
    
    # Replace global managers with test instances
    import server.app as app_module
    app_module.db = test_db
    app_module.auth_manager = AuthManager(test_db)
    app_module.user_manager = UserManager(test_db, avatar_dir)
    app_module.post_manager = PostManager(test_db)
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


class TestCompleteUserFlows:
    """Test complete user workflows end-to-end"""
    
    def test_registration_login_post_like_logout_flow(self, client):
        """
        Test the complete flow: Registration → Login → Post → Like → Logout
        This validates Requirements: All (comprehensive flow)
        """
        # Step 1: Register a new user
        register_response = client.post('/api/auth/register', json={
            'username': 'scout_user',
            'password': 'secure_password123'
        })
        assert register_response.status_code == 201
        register_data = json.loads(register_response.data)
        assert 'user' in register_data
        assert register_data['user']['username'] == 'scout_user'
        user_id = register_data['user']['id']
        
        # Step 2: Login with the registered user
        login_response = client.post('/api/auth/login', json={
            'username': 'scout_user',
            'password': 'secure_password123'
        })
        assert login_response.status_code == 200
        login_data = json.loads(login_response.data)
        assert 'session_id' in login_data
        assert 'user' in login_data
        session_id = login_data['session_id']
        
        # Step 3: Verify authenticated access
        me_response = client.get('/api/auth/me',
                                 headers={'Authorization': f'Bearer {session_id}'})
        assert me_response.status_code == 200
        me_data = json.loads(me_response.data)
        assert me_data['user']['username'] == 'scout_user'
        
        # Step 4: Create a post
        post_response = client.post('/api/posts', json={
            'content': 'My first post on Scouts Social Platform!'
        }, headers={'Authorization': f'Bearer {session_id}'})
        assert post_response.status_code == 201
        post_data = json.loads(post_response.data)
        assert 'post' in post_data
        assert post_data['post']['content'] == 'My first post on Scouts Social Platform!'
        post_id = post_data['post']['id']
        
        # Step 5: Verify post appears in feed
        feed_response = client.get('/api/posts',
                                   headers={'Authorization': f'Bearer {session_id}'})
        assert feed_response.status_code == 200
        feed_data = json.loads(feed_response.data)
        assert 'posts' in feed_data
        assert len(feed_data['posts']) > 0
        assert any(p['id'] == post_id for p in feed_data['posts'])
        
        # Step 6: Like the post
        like_response = client.post(f'/api/posts/{post_id}/like',
                                    headers={'Authorization': f'Bearer {session_id}'})
        assert like_response.status_code == 200
        like_data = json.loads(like_response.data)
        assert like_data['like_count'] == 1
        
        # Step 7: Verify like persists
        post_detail_response = client.get(f'/api/posts/{post_id}',
                                         headers={'Authorization': f'Bearer {session_id}'})
        assert post_detail_response.status_code == 200
        post_detail_data = json.loads(post_detail_response.data)
        assert post_detail_data['post']['like_count'] == 1
        assert post_detail_data['post']['liked_by_current_user'] == True
        
        # Step 8: Unlike the post
        unlike_response = client.delete(f'/api/posts/{post_id}/like',
                                       headers={'Authorization': f'Bearer {session_id}'})
        assert unlike_response.status_code == 200
        unlike_data = json.loads(unlike_response.data)
        assert unlike_data['like_count'] == 0
        
        # Step 9: Logout
        logout_response = client.post('/api/auth/logout',
                                     headers={'Authorization': f'Bearer {session_id}'})
        assert logout_response.status_code == 200
        
        # Step 10: Verify session is invalidated
        invalid_access_response = client.get('/api/auth/me',
                                            headers={'Authorization': f'Bearer {session_id}'})
        assert invalid_access_response.status_code == 401
    
    def test_video_upload_and_playback_flow(self, client):
        """
        Test video upload and playback end-to-end
        This validates Requirements: 6.1, 6.2, 6.3, 7.1, 7.2
        """
        # Step 1: Register and login
        client.post('/api/auth/register', json={
            'username': 'video_user',
            'password': 'password123'
        })
        login_response = client.post('/api/auth/login', json={
            'username': 'video_user',
            'password': 'password123'
        })
        session_id = json.loads(login_response.data)['session_id']
        
        # Step 2: Create a mock video file
        video_content = b'fake video content for testing'
        video_file = (io.BytesIO(video_content), 'test_video.mp4')
        
        # Step 3: Upload video
        upload_response = client.post('/api/media/video',
                                     data={'video': video_file},
                                     content_type='multipart/form-data',
                                     headers={'Authorization': f'Bearer {session_id}'})
        assert upload_response.status_code == 201
        upload_data = json.loads(upload_response.data)
        assert 'video' in upload_data
        video_id = upload_data['video']['id']
        
        # Step 4: Create a post with the video
        post_response = client.post('/api/posts', json={
            'content': 'Check out this video!',
            'video_id': video_id
        }, headers={'Authorization': f'Bearer {session_id}'})
        assert post_response.status_code == 201
        post_data = json.loads(post_response.data)
        assert post_data['post']['video_id'] == video_id
        
        # Step 5: Retrieve the video
        video_response = client.get(f'/api/media/video/{video_id}',
                                   headers={'Authorization': f'Bearer {session_id}'})
        assert video_response.status_code == 200
        assert video_response.data == video_content
        
        # Step 6: Verify post with video appears in feed
        feed_response = client.get('/api/posts',
                                  headers={'Authorization': f'Bearer {session_id}'})
        feed_data = json.loads(feed_response.data)
        video_posts = [p for p in feed_data['posts'] if p.get('video_id') == video_id]
        assert len(video_posts) > 0
    
    def test_profile_creation_and_editing_flow(self, client):
        """
        Test profile creation and editing
        This validates Requirements: 2.1, 2.2, 2.3, 2.4
        """
        # Step 1: Register user (creates initial profile)
        register_response = client.post('/api/auth/register', json={
            'username': 'profile_user',
            'password': 'password123'
        })
        assert register_response.status_code == 201
        user_data = json.loads(register_response.data)['user']
        user_id = user_data['id']
        
        # Step 2: Login
        login_response = client.post('/api/auth/login', json={
            'username': 'profile_user',
            'password': 'password123'
        })
        session_id = json.loads(login_response.data)['session_id']
        
        # Step 3: Get initial profile
        profile_response = client.get(f'/api/users/{user_id}',
                                     headers={'Authorization': f'Bearer {session_id}'})
        assert profile_response.status_code == 200
        profile_data = json.loads(profile_response.data)
        assert profile_data['user']['username'] == 'profile_user'
        
        # Step 4: Update profile username
        update_response = client.put(f'/api/users/{user_id}', json={
            'username': 'updated_profile_user'
        }, headers={'Authorization': f'Bearer {session_id}'})
        assert update_response.status_code == 200
        
        # Step 5: Verify profile update
        updated_profile_response = client.get(f'/api/users/{user_id}',
                                             headers={'Authorization': f'Bearer {session_id}'})
        updated_profile_data = json.loads(updated_profile_response.data)
        assert updated_profile_data['user']['username'] == 'updated_profile_user'
        
        # Step 6: Set preset avatar using update_profile
        # Note: Preset avatars are set via the UserManager, not the upload endpoint
        import server.app as app_module
        result = app_module.user_manager.set_avatar_preset(user_id, 'avatar_scout_1')
        assert result == True
        
        # Step 7: Verify avatar update
        final_profile_response = client.get(f'/api/users/{user_id}',
                                           headers={'Authorization': f'Bearer {session_id}'})
        final_profile_data = json.loads(final_profile_response.data)
        assert final_profile_data['user']['avatar_type'] == 'preset'
        assert final_profile_data['user']['avatar_path'] == 'avatar_scout_1'
    
    def test_multi_user_interaction_flow(self, client):
        """
        Test interactions between multiple users
        This validates Requirements: 3.3, 4.3, 5.1, 5.2, 10.1, 10.2
        """
        # Step 1: Create first user
        client.post('/api/auth/register', json={
            'username': 'user1',
            'password': 'password123'
        })
        login1_response = client.post('/api/auth/login', json={
            'username': 'user1',
            'password': 'password123',
            'device_id': 'device_user1'
        })
        session1 = json.loads(login1_response.data)['session_id']
        
        # Step 2: Create second user
        client.post('/api/auth/register', json={
            'username': 'user2',
            'password': 'password123'
        })
        login2_response = client.post('/api/auth/login', json={
            'username': 'user2',
            'password': 'password123',
            'device_id': 'device_user2'
        })
        session2 = json.loads(login2_response.data)['session_id']
        
        # Step 3: User1 creates a post
        post_response = client.post('/api/posts', json={
            'content': 'Hello from user1!'
        }, headers={'Authorization': f'Bearer {session1}'})
        assert post_response.status_code == 201, f"Post creation failed: {post_response.data}"
        post_data = json.loads(post_response.data)
        assert 'post' in post_data, f"Response missing 'post' key: {post_data}"
        post_id = post_data['post']['id']
        
        # Step 4: User2 sees the post in feed
        feed_response = client.get('/api/posts',
                                  headers={'Authorization': f'Bearer {session2}'})
        feed_data = json.loads(feed_response.data)
        assert any(p['id'] == post_id for p in feed_data['posts'])
        
        # Step 5: User2 likes user1's post
        like_response = client.post(f'/api/posts/{post_id}/like',
                                   headers={'Authorization': f'Bearer {session2}'})
        assert like_response.status_code == 200
        
        # Step 6: User1 sees the like on their post
        post_detail_response = client.get(f'/api/posts/{post_id}',
                                         headers={'Authorization': f'Bearer {session1}'})
        post_detail_data = json.loads(post_detail_response.data)
        assert post_detail_data['post']['like_count'] == 1
        
        # Step 7: User2 replies to user1's post
        reply_response = client.post(f'/api/posts/{post_id}/reply', json={
            'content': 'Great post, user1!'
        }, headers={'Authorization': f'Bearer {session2}'})
        assert reply_response.status_code == 201
        reply_id = json.loads(reply_response.data)['reply']['id']
        
        # Step 8: User1 sees the reply
        post_with_replies_response = client.get(f'/api/posts/{post_id}',
                                               headers={'Authorization': f'Bearer {session1}'})
        post_with_replies_data = json.loads(post_with_replies_response.data)
        assert 'replies' in post_with_replies_data['post']
        assert any(r['id'] == reply_id for r in post_with_replies_data['post']['replies'])
        
        # Step 9: User1 likes user2's reply
        reply_like_response = client.post(f'/api/posts/{reply_id}/like',
                                         headers={'Authorization': f'Bearer {session1}'})
        assert reply_like_response.status_code == 200
    
    def test_reply_threading_flow(self, client):
        """
        Test reply threading and hierarchical structure
        This validates Requirements: 4.1, 4.2, 4.4
        """
        # Setup: Register and login
        client.post('/api/auth/register', json={
            'username': 'thread_user',
            'password': 'password123'
        })
        login_response = client.post('/api/auth/login', json={
            'username': 'thread_user',
            'password': 'password123'
        })
        session_id = json.loads(login_response.data)['session_id']
        
        # Step 1: Create original post
        post_response = client.post('/api/posts', json={
            'content': 'Original post for threading test'
        }, headers={'Authorization': f'Bearer {session_id}'})
        post_id = json.loads(post_response.data)['post']['id']
        
        # Step 2: Create first-level reply
        reply1_response = client.post(f'/api/posts/{post_id}/reply', json={
            'content': 'First level reply'
        }, headers={'Authorization': f'Bearer {session_id}'})
        assert reply1_response.status_code == 201
        reply1_id = json.loads(reply1_response.data)['reply']['id']
        
        # Step 3: Create second first-level reply
        reply2_response = client.post(f'/api/posts/{post_id}/reply', json={
            'content': 'Another first level reply'
        }, headers={'Authorization': f'Bearer {session_id}'})
        assert reply2_response.status_code == 201
        reply2_id = json.loads(reply2_response.data)['reply']['id']
        
        # Step 4: Get post with all replies
        post_detail_response = client.get(f'/api/posts/{post_id}',
                                         headers={'Authorization': f'Bearer {session_id}'})
        post_detail_data = json.loads(post_detail_response.data)
        
        # Step 5: Verify reply structure
        assert 'replies' in post_detail_data['post']
        replies = post_detail_data['post']['replies']
        assert len(replies) == 2
        reply_ids = [r['id'] for r in replies]
        assert reply1_id in reply_ids
        assert reply2_id in reply_ids
        
        # Step 6: Verify parent relationship
        for reply in replies:
            assert reply['parent_post_id'] == post_id
    
    def test_character_limit_enforcement_flow(self, client):
        """
        Test that character limit is enforced in posts
        This validates Requirements: 3.4
        """
        # Setup: Register and login
        client.post('/api/auth/register', json={
            'username': 'limit_user',
            'password': 'password123'
        })
        login_response = client.post('/api/auth/login', json={
            'username': 'limit_user',
            'password': 'password123'
        })
        session_id = json.loads(login_response.data)['session_id']
        
        # Step 1: Create post within limit (280 characters)
        valid_content = 'a' * 280
        valid_response = client.post('/api/posts', json={
            'content': valid_content
        }, headers={'Authorization': f'Bearer {session_id}'})
        assert valid_response.status_code == 201
        
        # Step 2: Attempt to create post exceeding limit
        invalid_content = 'a' * 281
        invalid_response = client.post('/api/posts', json={
            'content': invalid_content
        }, headers={'Authorization': f'Bearer {session_id}'})
        assert invalid_response.status_code == 400
        error_data = json.loads(invalid_response.data)
        assert 'error' in error_data
    
    def test_session_persistence_across_requests(self, client):
        """
        Test that sessions persist across multiple requests
        This validates Requirements: 1.2, 1.3
        """
        # Step 1: Register and login
        client.post('/api/auth/register', json={
            'username': 'session_user',
            'password': 'password123'
        })
        login_response = client.post('/api/auth/login', json={
            'username': 'session_user',
            'password': 'password123'
        })
        session_id = json.loads(login_response.data)['session_id']
        
        # Step 2: Make multiple authenticated requests
        for i in range(5):
            response = client.get('/api/auth/me',
                                headers={'Authorization': f'Bearer {session_id}'})
            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['user']['username'] == 'session_user'
        
        # Step 3: Create posts with same session
        for i in range(3):
            post_response = client.post('/api/posts', json={
                'content': f'Post number {i+1}'
            }, headers={'Authorization': f'Bearer {session_id}'})
            assert post_response.status_code == 201
        
        # Step 4: Verify all posts were created
        feed_response = client.get('/api/posts',
                                  headers={'Authorization': f'Bearer {session_id}'})
        feed_data = json.loads(feed_response.data)
        assert len(feed_data['posts']) >= 3


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
