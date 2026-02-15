"""
Media Manager for Scouts Social Platform
Handles video upload, storage, retrieval, and streaming
"""
import os
import time
import uuid
from typing import Optional, Dict, Any, BinaryIO
from werkzeug.datastructures import FileStorage
from server.database import DatabaseManager


class MediaManager:
    """
    Manages video uploads, storage, and retrieval.
    Validates video formats and organizes files in a structured directory.
    """
    
    # Supported video formats
    ALLOWED_EXTENSIONS = {'mp4', 'mov', 'webm'}
    
    # MIME type mapping
    MIME_TYPES = {
        'mp4': 'video/mp4',
        'mov': 'video/quicktime',
        'webm': 'video/webm'
    }
    
    def __init__(self, db: DatabaseManager, upload_folder: str):
        """
        Initialize the MediaManager.
        
        Args:
            db: DatabaseManager instance for database operations
            upload_folder: Path to the directory where videos will be stored
        """
        self.db = db
        self.upload_folder = upload_folder
        
        # Ensure upload folder exists
        os.makedirs(upload_folder, exist_ok=True)
    
    def _get_file_extension(self, filename: str) -> Optional[str]:
        """
        Extract file extension from filename.
        
        Args:
            filename: Name of the file
            
        Returns:
            File extension in lowercase, or None if no extension
        """
        if '.' in filename:
            return filename.rsplit('.', 1)[1].lower()
        return None
    
    def _is_allowed_format(self, filename: str) -> bool:
        """
        Check if the file format is allowed.
        
        Args:
            filename: Name of the file
            
        Returns:
            True if format is allowed, False otherwise
        """
        extension = self._get_file_extension(filename)
        return extension in self.ALLOWED_EXTENSIONS if extension else False
    
    def _generate_unique_filename(self, original_filename: str) -> str:
        """
        Generate a unique filename to prevent collisions.
        
        Args:
            original_filename: Original name of the uploaded file
            
        Returns:
            Unique filename with timestamp and UUID
        """
        extension = self._get_file_extension(original_filename)
        timestamp = int(time.time())
        unique_id = str(uuid.uuid4())[:8]
        return f"{timestamp}_{unique_id}.{extension}"
    
    def validate_video(self, file: FileStorage) -> Dict[str, Any]:
        """
        Validate video file format and properties.
        
        Args:
            file: FileStorage object from Flask request
            
        Returns:
            Dictionary with 'valid' boolean and optional 'error' message
        """
        if not file:
            return {'valid': False, 'error': 'No file provided'}
        
        if not file.filename:
            return {'valid': False, 'error': 'No filename provided'}
        
        if not self._is_allowed_format(file.filename):
            extension = self._get_file_extension(file.filename)
            return {
                'valid': False,
                'error': f'Unsupported format: {extension}. Allowed formats: {", ".join(self.ALLOWED_EXTENSIONS)}'
            }
        
        return {'valid': True}
    
    def upload_video(self, file: FileStorage, user_id: int) -> Dict[str, Any]:
        """
        Upload and store a video file.
        
        Args:
            file: FileStorage object from Flask request
            user_id: ID of the user uploading the video
            
        Returns:
            Dictionary containing video information including video_id
            
        Raises:
            ValueError: If validation fails
        """
        # Validate the video
        validation = self.validate_video(file)
        if not validation['valid']:
            raise ValueError(validation['error'])
        
        # Generate unique filename
        unique_filename = self._generate_unique_filename(file.filename)
        file_path = os.path.join(self.upload_folder, unique_filename)
        
        # Save the file
        file.save(file_path)
        
        # Get file size
        file_size = os.path.getsize(file_path)
        
        # Determine MIME type
        extension = self._get_file_extension(file.filename)
        mime_type = self.MIME_TYPES.get(extension, 'video/mp4')
        
        # Store video metadata in database
        created_at = int(time.time())
        result = self.db.execute(
            """
            INSERT INTO videos (user_id, filename, file_path, file_size, mime_type, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_id, file.filename, file_path, file_size, mime_type, created_at)
        )
        
        video_id = result['lastrowid']
        
        return {
            'id': video_id,
            'user_id': user_id,
            'filename': file.filename,
            'file_path': file_path,
            'file_size': file_size,
            'mime_type': mime_type,
            'created_at': created_at
        }
    
    def get_video(self, video_id: int) -> Optional[Dict[str, Any]]:
        """
        Retrieve video metadata from database.
        
        Args:
            video_id: ID of the video to retrieve
            
        Returns:
            Dictionary containing video information, or None if not found
        """
        results = self.db.query(
            """
            SELECT id, user_id, filename, file_path, thumbnail_path, 
                   file_size, duration, mime_type, created_at
            FROM videos
            WHERE id = ?
            """,
            (video_id,)
        )
        
        if not results:
            return None
        
        row = results[0]
        return {
            'id': row['id'],
            'user_id': row['user_id'],
            'filename': row['filename'],
            'file_path': row['file_path'],
            'thumbnail_path': row['thumbnail_path'],
            'file_size': row['file_size'],
            'duration': row['duration'],
            'mime_type': row['mime_type'],
            'created_at': row['created_at']
        }
    
    def get_video_stream(self, video_id: int) -> Optional[tuple]:
        """
        Get video file for streaming.
        
        Args:
            video_id: ID of the video to stream
            
        Returns:
            Tuple of (file_path, mime_type) or None if not found
        """
        video = self.get_video(video_id)
        if not video:
            return None
        
        file_path = video['file_path']
        
        # Verify file exists
        if not os.path.exists(file_path):
            return None
        
        return (file_path, video['mime_type'])
    
    def delete_video(self, video_id: int) -> bool:
        """
        Delete a video and its associated file.
        
        Args:
            video_id: ID of the video to delete
            
        Returns:
            True if deleted successfully, False if video not found
        """
        video = self.get_video(video_id)
        if not video:
            return False
        
        # Delete file from filesystem
        file_path = video['file_path']
        if os.path.exists(file_path):
            os.remove(file_path)
        
        # Delete thumbnail if exists
        if video['thumbnail_path'] and os.path.exists(video['thumbnail_path']):
            os.remove(video['thumbnail_path'])
        
        # Delete from database
        self.db.execute("DELETE FROM videos WHERE id = ?", (video_id,))
        
        return True
    
    def get_user_videos(self, user_id: int) -> list:
        """
        Get all videos uploaded by a specific user.
        
        Args:
            user_id: ID of the user
            
        Returns:
            List of video dictionaries
        """
        results = self.db.query(
            """
            SELECT id, user_id, filename, file_path, thumbnail_path,
                   file_size, duration, mime_type, created_at
            FROM videos
            WHERE user_id = ?
            ORDER BY created_at DESC
            """,
            (user_id,)
        )
        
        return [
            {
                'id': row['id'],
                'user_id': row['user_id'],
                'filename': row['filename'],
                'file_path': row['file_path'],
                'thumbnail_path': row['thumbnail_path'],
                'file_size': row['file_size'],
                'duration': row['duration'],
                'mime_type': row['mime_type'],
                'created_at': row['created_at']
            }
            for row in results
        ]
