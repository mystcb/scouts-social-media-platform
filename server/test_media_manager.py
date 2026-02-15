"""
Unit tests for MediaManager
"""
import os
import tempfile
import shutil
import time
from io import BytesIO
from werkzeug.datastructures import FileStorage
from server.database import DatabaseManager
from server.media_manager import MediaManager


def create_test_video_file(filename: str, content: bytes = b'fake video content') -> FileStorage:
    """Helper to create a mock video file for testing"""
    return FileStorage(
        stream=BytesIO(content),
        filename=filename,
        content_type='video/mp4'
    )


def test_media_manager_initialization():
    """Test MediaManager initialization"""
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = os.path.join(temp_dir, 'test.db')
        upload_folder = os.path.join(temp_dir, 'uploads')
        
        db = DatabaseManager(db_path)
        db.initialize()
        
        media_manager = MediaManager(db, upload_folder)
        
        # Verify upload folder was created
        assert os.path.exists(upload_folder)
        assert media_manager.upload_folder == upload_folder
        
        db.close()
        print("✓ MediaManager initialization test passed")


def test_validate_video_format():
    """Test video format validation"""
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = os.path.join(temp_dir, 'test.db')
        upload_folder = os.path.join(temp_dir, 'uploads')
        
        db = DatabaseManager(db_path)
        db.initialize()
        media_manager = MediaManager(db, upload_folder)
        
        # Test valid formats
        valid_files = [
            create_test_video_file('video.mp4'),
            create_test_video_file('video.mov'),
            create_test_video_file('video.webm'),
        ]
        
        for file in valid_files:
            result = media_manager.validate_video(file)
            assert result['valid'] == True, f"Expected {file.filename} to be valid"
        
        # Test invalid formats
        invalid_file = create_test_video_file('video.avi')
        result = media_manager.validate_video(invalid_file)
        assert result['valid'] == False
        assert 'Unsupported format' in result['error']
        
        # Test no file
        result = media_manager.validate_video(None)
        assert result['valid'] == False
        assert 'No file provided' in result['error']
        
        db.close()
        print("✓ Video format validation test passed")


def test_upload_video():
    """Test video upload functionality"""
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = os.path.join(temp_dir, 'test.db')
        upload_folder = os.path.join(temp_dir, 'uploads')
        
        db = DatabaseManager(db_path)
        db.initialize()
        
        # Create a test user
        user_result = db.execute(
            "INSERT INTO users (username, password_hash, created_at, updated_at) VALUES (?, ?, ?, ?)",
            ('testuser', 'hash123', int(time.time()), int(time.time()))
        )
        user_id = user_result['lastrowid']
        
        media_manager = MediaManager(db, upload_folder)
        
        # Upload a video
        video_file = create_test_video_file('test_video.mp4', b'test video content')
        result = media_manager.upload_video(video_file, user_id)
        
        # Verify result
        assert 'id' in result
        assert result['user_id'] == user_id
        assert result['filename'] == 'test_video.mp4'
        assert result['mime_type'] == 'video/mp4'
        assert result['file_size'] > 0
        
        # Verify file was saved
        assert os.path.exists(result['file_path'])
        
        # Verify database entry
        video = media_manager.get_video(result['id'])
        assert video is not None
        assert video['id'] == result['id']
        assert video['user_id'] == user_id
        
        db.close()
        print("✓ Video upload test passed")


def test_upload_invalid_format():
    """Test that invalid formats are rejected"""
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = os.path.join(temp_dir, 'test.db')
        upload_folder = os.path.join(temp_dir, 'uploads')
        
        db = DatabaseManager(db_path)
        db.initialize()
        
        # Create a test user
        user_result = db.execute(
            "INSERT INTO users (username, password_hash, created_at, updated_at) VALUES (?, ?, ?, ?)",
            ('testuser', 'hash123', int(time.time()), int(time.time()))
        )
        user_id = user_result['lastrowid']
        
        media_manager = MediaManager(db, upload_folder)
        
        # Try to upload invalid format
        invalid_file = create_test_video_file('video.avi')
        
        try:
            media_manager.upload_video(invalid_file, user_id)
            assert False, "Should have raised ValueError"
        except ValueError as e:
            assert 'Unsupported format' in str(e)
        
        db.close()
        print("✓ Invalid format rejection test passed")


def test_get_video_stream():
    """Test video streaming functionality"""
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = os.path.join(temp_dir, 'test.db')
        upload_folder = os.path.join(temp_dir, 'uploads')
        
        db = DatabaseManager(db_path)
        db.initialize()
        
        # Create a test user
        user_result = db.execute(
            "INSERT INTO users (username, password_hash, created_at, updated_at) VALUES (?, ?, ?, ?)",
            ('testuser', 'hash123', int(time.time()), int(time.time()))
        )
        user_id = user_result['lastrowid']
        
        media_manager = MediaManager(db, upload_folder)
        
        # Upload a video
        video_file = create_test_video_file('test_video.mp4', b'streaming test content')
        upload_result = media_manager.upload_video(video_file, user_id)
        video_id = upload_result['id']
        
        # Get video stream
        stream_result = media_manager.get_video_stream(video_id)
        assert stream_result is not None
        
        file_path, mime_type = stream_result
        assert os.path.exists(file_path)
        assert mime_type == 'video/mp4'
        
        # Test non-existent video
        stream_result = media_manager.get_video_stream(99999)
        assert stream_result is None
        
        db.close()
        print("✓ Video streaming test passed")


def test_delete_video():
    """Test video deletion"""
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = os.path.join(temp_dir, 'test.db')
        upload_folder = os.path.join(temp_dir, 'uploads')
        
        db = DatabaseManager(db_path)
        db.initialize()
        
        # Create a test user
        user_result = db.execute(
            "INSERT INTO users (username, password_hash, created_at, updated_at) VALUES (?, ?, ?, ?)",
            ('testuser', 'hash123', int(time.time()), int(time.time()))
        )
        user_id = user_result['lastrowid']
        
        media_manager = MediaManager(db, upload_folder)
        
        # Upload a video
        video_file = create_test_video_file('test_video.mp4')
        upload_result = media_manager.upload_video(video_file, user_id)
        video_id = upload_result['id']
        file_path = upload_result['file_path']
        
        # Verify file exists
        assert os.path.exists(file_path)
        
        # Delete video
        result = media_manager.delete_video(video_id)
        assert result == True
        
        # Verify file was deleted
        assert not os.path.exists(file_path)
        
        # Verify database entry was deleted
        video = media_manager.get_video(video_id)
        assert video is None
        
        # Test deleting non-existent video
        result = media_manager.delete_video(99999)
        assert result == False
        
        db.close()
        print("✓ Video deletion test passed")


def test_get_user_videos():
    """Test retrieving all videos for a user"""
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = os.path.join(temp_dir, 'test.db')
        upload_folder = os.path.join(temp_dir, 'uploads')
        
        db = DatabaseManager(db_path)
        db.initialize()
        
        # Create test users
        user1_result = db.execute(
            "INSERT INTO users (username, password_hash, created_at, updated_at) VALUES (?, ?, ?, ?)",
            ('user1', 'hash123', int(time.time()), int(time.time()))
        )
        user1_id = user1_result['lastrowid']
        
        user2_result = db.execute(
            "INSERT INTO users (username, password_hash, created_at, updated_at) VALUES (?, ?, ?, ?)",
            ('user2', 'hash456', int(time.time()), int(time.time()))
        )
        user2_id = user2_result['lastrowid']
        
        media_manager = MediaManager(db, upload_folder)
        
        # Upload videos for user1
        video1 = create_test_video_file('video1.mp4')
        result1 = media_manager.upload_video(video1, user1_id)
        
        time.sleep(1)  # Delay to ensure different timestamps
        
        video2 = create_test_video_file('video2.mp4')
        result2 = media_manager.upload_video(video2, user1_id)
        
        # Upload video for user2
        video3 = create_test_video_file('video3.mp4')
        media_manager.upload_video(video3, user2_id)
        
        # Get user1's videos
        user1_videos = media_manager.get_user_videos(user1_id)
        assert len(user1_videos) == 2
        assert user1_videos[0]['filename'] == 'video2.mp4'  # Most recent first
        assert user1_videos[1]['filename'] == 'video1.mp4'
        
        # Get user2's videos
        user2_videos = media_manager.get_user_videos(user2_id)
        assert len(user2_videos) == 1
        assert user2_videos[0]['filename'] == 'video3.mp4'
        
        db.close()
        print("✓ Get user videos test passed")


def test_file_organization():
    """Test that videos are stored with organized naming"""
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = os.path.join(temp_dir, 'test.db')
        upload_folder = os.path.join(temp_dir, 'uploads')
        
        db = DatabaseManager(db_path)
        db.initialize()
        
        # Create a test user
        user_result = db.execute(
            "INSERT INTO users (username, password_hash, created_at, updated_at) VALUES (?, ?, ?, ?)",
            ('testuser', 'hash123', int(time.time()), int(time.time()))
        )
        user_id = user_result['lastrowid']
        
        media_manager = MediaManager(db, upload_folder)
        
        # Upload multiple videos
        for i in range(3):
            video_file = create_test_video_file(f'video{i}.mp4')
            result = media_manager.upload_video(video_file, user_id)
            
            # Verify file is in upload folder
            assert result['file_path'].startswith(upload_folder)
            
            # Verify filename has timestamp and unique ID
            filename = os.path.basename(result['file_path'])
            assert filename.endswith('.mp4')
            assert '_' in filename  # Should have timestamp_uuid format
            
            time.sleep(0.01)  # Small delay between uploads
        
        # Verify all files are in the upload folder
        files = os.listdir(upload_folder)
        assert len(files) == 3
        
        db.close()
        print("✓ File organization test passed")


if __name__ == '__main__':
    print("Running MediaManager tests...\n")
    
    test_media_manager_initialization()
    test_validate_video_format()
    test_upload_video()
    test_upload_invalid_format()
    test_get_video_stream()
    test_delete_video()
    test_get_user_videos()
    test_file_organization()
    
    print("\n✅ All MediaManager tests passed!")
