"""
Configuration settings for Scouts Social Platform
"""
import os

class Config:
    """Base configuration"""
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
    
    # Database
    DATABASE_PATH = os.path.join(os.path.dirname(__file__), 'scouts_social.db')
    
    # Upload folders
    BASE_DIR = os.path.dirname(os.path.dirname(__file__))
    UPLOAD_FOLDER_VIDEOS = os.path.join(BASE_DIR, 'uploads', 'videos')
    UPLOAD_FOLDER_AVATARS = os.path.join(BASE_DIR, 'uploads', 'avatars')
    
    # File upload limits
    MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 100MB
    MAX_VIDEO_SIZE = 100 * 1024 * 1024  # 100MB
    MAX_AVATAR_SIZE = 5 * 1024 * 1024  # 5MB
    
    # Supported formats
    ALLOWED_VIDEO_EXTENSIONS = {'mp4', 'mov', 'webm'}
    ALLOWED_IMAGE_EXTENSIONS = {'jpg', 'jpeg', 'png', 'gif'}
    
    # Post limits
    MAX_POST_LENGTH = 280
    
    # Session configuration
    SESSION_COOKIE_SECURE = False  # Set to True in production with HTTPS
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    PERMANENT_SESSION_LIFETIME = 86400  # 24 hours

class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True

class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    SESSION_COOKIE_SECURE = True

# Configuration dictionary
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}
