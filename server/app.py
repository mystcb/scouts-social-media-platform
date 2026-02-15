"""
Scouts Social Platform - Main Flask Application
"""
from flask import Flask, request, jsonify, session
from flask_socketio import SocketIO
from flask_cors import CORS
from functools import wraps
import os

from server.database import DatabaseManager
from server.auth_manager import AuthManager
from server.user_manager import UserManager
from server.post_manager import PostManager
from server.media_manager import MediaManager
from server.broadcast_manager import BroadcastManager
from server.hashtag_manager import HashtagManager

# Initialize Flask app
app = Flask(__name__)

# Configuration
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['UPLOAD_FOLDER_VIDEOS'] = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'uploads', 'videos')
app.config['UPLOAD_FOLDER_AVATARS'] = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'uploads', 'avatars')
app.config['DATABASE_PATH'] = os.path.join(os.path.dirname(__file__), 'scouts_social.db')
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max file size

# Initialize extensions
CORS(app, resources={r"/api/*": {"origins": "*"}}, supports_credentials=True)
socketio = SocketIO(app, cors_allowed_origins="*")

# Ensure upload directories exist
os.makedirs(app.config['UPLOAD_FOLDER_VIDEOS'], exist_ok=True)
os.makedirs(app.config['UPLOAD_FOLDER_AVATARS'], exist_ok=True)

# Initialize managers
db = DatabaseManager(app.config['DATABASE_PATH'])
db.initialize()
auth_manager = AuthManager(db)
user_manager = UserManager(db, app.config['UPLOAD_FOLDER_AVATARS'])
hashtag_manager = HashtagManager(db)
post_manager = PostManager(db, hashtag_manager)
media_manager = MediaManager(db, app.config['UPLOAD_FOLDER_VIDEOS'])
broadcast_manager = BroadcastManager(socketio, auth_manager, post_manager)

# Session middleware decorator
def require_auth(f):
    """Decorator to require authentication for protected routes"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        session_id = request.headers.get('Authorization')
        if not session_id:
            # Try to get from session cookie as fallback
            session_id = session.get('session_id')
        
        if not session_id:
            return jsonify({'error': {'code': 'UNAUTHORIZED', 'message': 'Authentication required'}}), 401
        
        # Remove 'Bearer ' prefix if present
        if session_id.startswith('Bearer '):
            session_id = session_id[7:]
        
        user_info = auth_manager.validate_session(session_id)
        if not user_info:
            return jsonify({'error': {'code': 'INVALID_SESSION', 'message': 'Invalid or expired session'}}), 401
        
        # Add user info to request context
        request.current_user = user_info
        return f(*args, **kwargs)
    
    return decorated_function


def require_leader(f):
    """Decorator to require leader role for admin routes"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        session_id = request.headers.get('Authorization')
        if not session_id:
            # Try to get from session cookie as fallback
            session_id = session.get('session_id')
        
        if not session_id:
            return jsonify({'error': {'code': 'UNAUTHORIZED', 'message': 'Authentication required'}}), 401
        
        # Remove 'Bearer ' prefix if present
        if session_id.startswith('Bearer '):
            session_id = session_id[7:]
        
        user_info = auth_manager.validate_session(session_id)
        if not user_info:
            return jsonify({'error': {'code': 'INVALID_SESSION', 'message': 'Invalid or expired session'}}), 401
        
        # Check if user has leader role
        if user_info.get('role') != 'leader':
            return jsonify({'error': {'code': 'FORBIDDEN', 'message': 'Access denied. Leader role required.'}}), 403
        
        # Add user info to request context
        request.current_user = user_info
        return f(*args, **kwargs)
    
    return decorated_function


@app.route('/')
def index():
    """Serve React frontend"""
    from flask import send_from_directory
    client_build_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'client', 'dist')
    
    # Check if build exists
    if os.path.exists(os.path.join(client_build_path, 'index.html')):
        return send_from_directory(client_build_path, 'index.html')
    else:
        # Fallback to API message if frontend not built
        return {'status': 'ok', 'message': 'Scouts Social Platform API - Frontend not built. Run: cd client && npm run build'}

@app.route('/<path:path>')
def serve_static(path):
    """Serve static files from React build"""
    from flask import send_from_directory
    client_build_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'client', 'dist')
    
    # Try to serve the requested file
    file_path = os.path.join(client_build_path, path)
    if os.path.exists(file_path) and os.path.isfile(file_path):
        return send_from_directory(client_build_path, path)
    
    # For client-side routing, return index.html
    if os.path.exists(os.path.join(client_build_path, 'index.html')):
        return send_from_directory(client_build_path, 'index.html')
    
    # If no build exists, return 404
    return {'error': 'Not found'}, 404

@app.route('/api/health')
def health():
    """API health check - no authentication required"""
    return {'status': 'healthy', 'timestamp': db.query('SELECT datetime("now") as now')[0]['now']}

# ============================================================================
# Authentication Endpoints
# ============================================================================

@app.route('/api/auth/register', methods=['POST'])
def register():
    """
    Register a new user account.
    
    Request body:
        {
            "username": "string",
            "password": "string"
        }
    
    Returns:
        201: User created successfully
        400: Invalid request data
        409: Username already exists
    """
    data = request.get_json()
    
    if not data:
        return jsonify({'error': {'code': 'INVALID_REQUEST', 'message': 'Request body is required'}}), 400
    
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({'error': {'code': 'MISSING_FIELDS', 'message': 'Username and password are required'}}), 400
    
    # Validate username length
    if len(username) < 3 or len(username) > 20:
        return jsonify({'error': {'code': 'INVALID_USERNAME', 'message': 'Username must be between 3 and 20 characters'}}), 400
    
    # Validate password length
    if len(password) < 6:
        return jsonify({'error': {'code': 'INVALID_PASSWORD', 'message': 'Password must be at least 6 characters'}}), 400
    
    try:
        # Hash password and create user
        password_hash = auth_manager.hash_password(password)
        user = user_manager.create_user(username, password_hash)
        
        return jsonify({
            'user': {
                'id': user['id'],
                'username': user['username'],
                'role': user.get('role', 'scout'),
                'created_at': user['created_at']
            }
        }), 201
    
    except ValueError as e:
        return jsonify({'error': {'code': 'USERNAME_EXISTS', 'message': str(e)}}), 409
    except Exception as e:
        return jsonify({'error': {'code': 'SERVER_ERROR', 'message': 'Failed to create user'}}), 500

@app.route('/api/auth/login', methods=['POST'])
def login():
    """
    Login with username and password.
    
    Request body:
        {
            "username": "string",
            "password": "string",
            "device_id": "string" (optional, defaults to IP address)
        }
    
    Returns:
        200: Login successful with session token
        400: Invalid request data
        401: Invalid credentials
    """
    data = request.get_json()
    
    if not data:
        return jsonify({'error': {'code': 'INVALID_REQUEST', 'message': 'Request body is required'}}), 400
    
    username = data.get('username')
    password = data.get('password')
    device_id = data.get('device_id', request.remote_addr)
    
    if not username or not password:
        return jsonify({'error': {'code': 'MISSING_FIELDS', 'message': 'Username and password are required'}}), 400
    
    try:
        session_data = auth_manager.login(username, password, device_id)
        
        if not session_data:
            return jsonify({'error': {'code': 'INVALID_CREDENTIALS', 'message': 'Invalid username or password'}}), 401
        
        # Store session in Flask session as well
        session['session_id'] = session_data['session_id']
        session['user_id'] = session_data['user_id']
        
        # Get user details including role
        user = user_manager.get_user(session_data['user_id'])
        
        return jsonify({
            'session_id': session_data['session_id'],
            'user': {
                'id': session_data['user_id'],
                'username': session_data['username'],
                'avatar_type': user.get('avatar_type'),
                'avatar_path': user.get('avatar_path'),
                'role': user.get('role', 'scout')
            },
            'expires_at': session_data['expires_at']
        }), 200
    
    except Exception as e:
        return jsonify({'error': {'code': 'SERVER_ERROR', 'message': 'Login failed'}}), 500

@app.route('/api/auth/logout', methods=['POST'])
@require_auth
def logout():
    """
    Logout current user and invalidate session.
    
    Requires: Authorization header with session token
    
    Returns:
        200: Logout successful
        401: Not authenticated
    """
    try:
        session_id = request.headers.get('Authorization', '').replace('Bearer ', '')
        if not session_id:
            session_id = session.get('session_id')
        
        if session_id:
            auth_manager.logout(session_id)
        
        # Clear Flask session
        session.clear()
        
        return jsonify({'message': 'Logout successful'}), 200
    
    except Exception as e:
        return jsonify({'error': {'code': 'SERVER_ERROR', 'message': 'Logout failed'}}), 500

@app.route('/api/auth/me', methods=['GET'])
@require_auth
def get_current_user():
    """
    Get current authenticated user information.
    
    Requires: Authorization header with session token
    
    Returns:
        200: User information
        401: Not authenticated
    """
    try:
        user_info = request.current_user
        
        return jsonify({
            'user': {
                'id': user_info['user_id'],
                'username': user_info['username'],
                'avatar_type': user_info['avatar_type'],
                'avatar_path': user_info['avatar_path'],
                'role': user_info.get('role', 'scout')
            }
        }), 200
    
    except Exception as e:
        return jsonify({'error': {'code': 'SERVER_ERROR', 'message': 'Failed to get user information'}}), 500

def get_local_ip():
    """
    Detect and return the local network IP address.
    
    Returns:
        str: Local network IP address
    """
    import socket
    try:
        # Create a socket to determine the local IP
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        # Connect to an external address (doesn't actually send data)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
        return local_ip
    except Exception:
        # Fallback to hostname resolution
        try:
            hostname = socket.gethostname()
            return socket.gethostbyname(hostname)
        except Exception:
            return "127.0.0.1"

def initialize_server():
    """
    Initialize the server on first run.
    Ensures database is set up and directories exist.
    """
    # Database is already initialized in the global scope
    # This function can be extended for additional initialization tasks
    print("✓ Database initialized")
    print("✓ Upload directories created")
    print("✓ CORS configured for local network access")

def start_server(host='0.0.0.0', port=5000, debug=True):
    """
    Start the Flask-SocketIO server.
    
    Args:
        host: Host to bind to (default: 0.0.0.0 for all interfaces)
        port: Port to listen on (default: 5000)
        debug: Enable debug mode (default: True)
    """
    # Get local network address
    local_ip = get_local_ip()
    
    # Display startup information
    print("\n" + "=" * 70)
    print("  Scouts Social Platform Server")
    print("=" * 70)
    print("\n📡 Server Configuration:")
    print(f"   • Binding to: {host}:{port}")
    print(f"   • Debug mode: {'Enabled' if debug else 'Disabled'}")
    print("\n🌐 Access URLs:")
    print(f"   • Local Network: http://{local_ip}:{port}")
    print(f"   • Localhost:     http://127.0.0.1:{port}")
    print(f"   • API Base:      http://{local_ip}:{port}/api")
    print("\n📱 Mobile Device Instructions:")
    print(f"   1. Connect your mobile device to the same WiFi network")
    print(f"   2. Open Safari and navigate to: http://{local_ip}:{port}")
    print(f"   3. Start using the Scouts Social Platform!")
    print("\n" + "=" * 70)
    print("Press CTRL+C to stop the server")
    print("=" * 70 + "\n")
    
    # Initialize server components
    initialize_server()
    
    # Run the server on all network interfaces
    socketio.run(app, host=host, port=port, debug=debug, allow_unsafe_werkzeug=True)

if __name__ == '__main__':
    start_server()


# ============================================================================
# User Profile Endpoints
# ============================================================================

@app.route('/api/users/<int:user_id>', methods=['GET'])
@require_auth
def get_user_profile(user_id):
    """
    Get user profile by ID.
    
    Args:
        user_id: ID of the user to retrieve
    
    Returns:
        200: User profile information
        404: User not found
        401: Not authenticated
    """
    try:
        user = user_manager.get_user(user_id)
        
        if not user:
            return jsonify({'error': {'code': 'USER_NOT_FOUND', 'message': f'User with ID {user_id} not found'}}), 404
        
        return jsonify({
            'user': {
                'id': user['id'],
                'username': user['username'],
                'avatar_type': user['avatar_type'],
                'avatar_path': user['avatar_path'],
                'display_name': user['display_name'],
                'hobbies': user['hobbies'],
                'patrol': user['patrol'],
                'created_at': user['created_at'],
                'updated_at': user['updated_at']
            }
        }), 200
    
    except Exception as e:
        return jsonify({'error': {'code': 'SERVER_ERROR', 'message': 'Failed to retrieve user profile'}}), 500

@app.route('/api/users/<int:user_id>/posts', methods=['GET'])
@require_auth
def get_user_posts(user_id):
    """
    Get all posts by a specific user.
    
    Args:
        user_id: ID of the user
    
    Query parameters:
        limit: Maximum number of posts to return (default: 50, max: 100)
        offset: Number of posts to skip for pagination (default: 0)
    
    Returns:
        200: List of user's posts
        400: Invalid query parameters
        404: User not found
    """
    try:
        # Check if user exists
        user = user_manager.get_user(user_id)
        if not user:
            return jsonify({'error': {'code': 'USER_NOT_FOUND', 'message': f'User with ID {user_id} not found'}}), 404
        
        limit = request.args.get('limit', 50, type=int)
        offset = request.args.get('offset', 0, type=int)
        
        # Validate parameters
        if limit < 1 or limit > 100:
            return jsonify({'error': {'code': 'INVALID_LIMIT', 'message': 'Limit must be between 1 and 100'}}), 400
        
        if offset < 0:
            return jsonify({'error': {'code': 'INVALID_OFFSET', 'message': 'Offset must be non-negative'}}), 400
        
        # Get user's posts (only top-level posts, not replies)
        posts_data = db.query(
            """
            SELECT 
                p.id, p.user_id, p.content, p.video_id, p.parent_post_id, 
                p.created_at, p.updated_at,
                u.username, u.avatar_type, u.avatar_path, u.role, u.display_name, u.patrol,
                (SELECT COUNT(*) FROM posts WHERE parent_post_id = p.id) as reply_count
            FROM posts p
            JOIN users u ON p.user_id = u.id
            WHERE p.user_id = ? AND p.parent_post_id IS NULL
            ORDER BY p.created_at DESC
            LIMIT ? OFFSET ?
            """,
            (user_id, limit, offset)
        )
        
        posts = []
        current_user_id = request.current_user['user_id']
        
        for post_data in posts_data:
            # Get like information
            likes_info = post_manager.get_likes(post_data['id'])
            liked = post_manager.has_user_liked(current_user_id, post_data['id'])
            
            posts.append({
                'id': post_data['id'],
                'user_id': post_data['user_id'],
                'username': post_data['username'],
                'avatar_type': post_data['avatar_type'],
                'avatar_path': post_data['avatar_path'],
                'role': post_data['role'],  # Add role for Post component
                'display_name': post_data['display_name'],
                'patrol': post_data['patrol'],
                'content': post_data['content'],
                'video_id': post_data['video_id'],
                'parent_post_id': post_data['parent_post_id'],
                'created_at': post_data['created_at'],
                'updated_at': post_data['updated_at'],
                'reply_count': post_data['reply_count'],
                'like_count': likes_info['count'],
                'liked': liked
            })
        
        return jsonify({
            'posts': posts,
            'user': {
                'id': user['id'],
                'username': user['username'],
                'avatar_type': user['avatar_type'],
                'avatar_path': user['avatar_path']
            },
            'limit': limit,
            'offset': offset,
            'count': len(posts)
        }), 200
    
    except Exception as e:
        return jsonify({'error': {'code': 'SERVER_ERROR', 'message': 'Failed to retrieve user posts'}}), 500

@app.route('/api/users/search', methods=['GET'])
@require_auth
def search_users():
    """
    Search for users by username.
    
    Query params:
        q: Search query (required)
        limit: Maximum results (default: 10)
    
    Returns:
        200: List of matching users
        400: Missing query parameter
    """
    try:
        query = request.args.get('q', '').strip()
        
        if not query:
            return jsonify({'error': {'code': 'MISSING_QUERY', 'message': 'Query parameter "q" is required'}}), 400
        
        # Remove @ if present
        if query.startswith('@'):
            query = query[1:]
        
        limit = int(request.args.get('limit', 10))
        
        # Search for users by username (case-insensitive, prefix match)
        users_data = db.query(
            """
            SELECT id, username, avatar_type, avatar_path, created_at
            FROM users
            WHERE LOWER(username) LIKE LOWER(?)
            ORDER BY username
            LIMIT ?
            """,
            (f"{query}%", limit)
        )
        
        users = [
            {
                'id': user['id'],
                'username': user['username'],
                'avatar_type': user['avatar_type'],
                'avatar_path': user['avatar_path']
            }
            for user in users_data
        ]
        
        return jsonify({'users': users}), 200
    
    except Exception as e:
        return jsonify({'error': {'code': 'SERVER_ERROR', 'message': 'Failed to search users'}}), 500

@app.route('/api/users/<int:user_id>', methods=['PUT'])
@require_auth
def update_user_profile(user_id):
    """
    Update user profile.
    
    Args:
        user_id: ID of the user to update
    
    Request body:
        {
            "username": "string" (optional),
            "avatar_type": "string" (optional),
            "avatar_path": "string" (optional),
            "display_name": "string" (optional),
            "hobbies": "string" (optional),
            "patrol": "string" (optional)
        }
    
    Returns:
        200: Profile updated successfully
        400: Invalid request data
        403: Not authorized to update this profile
        404: User not found
        409: Username already exists
    """
    try:
        # Check if user is updating their own profile or is a leader
        is_leader = request.current_user.get('role') == 'leader'
        is_own_profile = request.current_user['user_id'] == user_id
        
        if not is_own_profile and not is_leader:
            return jsonify({'error': {'code': 'FORBIDDEN', 'message': 'You can only update your own profile'}}), 403
        
        data = request.get_json()
        
        if not data:
            return jsonify({'error': {'code': 'INVALID_REQUEST', 'message': 'Request body is required'}}), 400
        
        username = data.get('username')
        avatar_type = data.get('avatar_type')
        avatar_path = data.get('avatar_path')
        display_name = data.get('display_name')
        hobbies = data.get('hobbies')
        patrol = data.get('patrol')
        
        # Validate username if provided
        if username and (len(username) < 3 or len(username) > 20):
            return jsonify({'error': {'code': 'INVALID_USERNAME', 'message': 'Username must be between 3 and 20 characters'}}), 400
        
        success = user_manager.update_profile(
            user_id, 
            username=username, 
            avatar_type=avatar_type, 
            avatar_path=avatar_path,
            display_name=display_name,
            hobbies=hobbies,
            patrol=patrol
        )
        
        if not success:
            return jsonify({'error': {'code': 'USER_NOT_FOUND', 'message': f'User with ID {user_id} not found'}}), 404
        
        # Get updated user info
        user = user_manager.get_user(user_id)
        
        return jsonify({
            'user': {
                'id': user['id'],
                'username': user['username'],
                'avatar_type': user['avatar_type'],
                'avatar_path': user['avatar_path'],
                'display_name': user['display_name'],
                'hobbies': user['hobbies'],
                'patrol': user['patrol'],
                'updated_at': user['updated_at']
            }
        }), 200
    
    except ValueError as e:
        return jsonify({'error': {'code': 'USERNAME_EXISTS', 'message': str(e)}}), 409
    except Exception as e:
        return jsonify({'error': {'code': 'SERVER_ERROR', 'message': 'Failed to update profile'}}), 500

@app.route('/api/users/<int:user_id>/avatar', methods=['POST'])
@require_auth
def upload_avatar(user_id):
    """
    Upload avatar image for user.
    
    Args:
        user_id: ID of the user
    
    Request:
        Multipart form data with 'avatar' file field
        Optional 'source' field: 'upload' or 'camera' (default: 'upload')
    
    Returns:
        200: Avatar uploaded successfully
        400: Invalid request or file
        403: Not authorized
        404: User not found
    """
    try:
        # Check if user is updating their own avatar
        if request.current_user['user_id'] != user_id:
            return jsonify({'error': {'code': 'FORBIDDEN', 'message': 'You can only update your own avatar'}}), 403
        
        # Check if file is present
        if 'avatar' not in request.files:
            return jsonify({'error': {'code': 'NO_FILE', 'message': 'No avatar file provided'}}), 400
        
        file = request.files['avatar']
        
        if file.filename == '':
            return jsonify({'error': {'code': 'NO_FILE', 'message': 'No file selected'}}), 400
        
        # Validate file extension
        allowed_extensions = {'jpg', 'jpeg', 'png', 'gif'}
        file_ext = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else ''
        
        if file_ext not in allowed_extensions:
            return jsonify({'error': {'code': 'INVALID_FORMAT', 'message': f'Invalid file format. Allowed: {", ".join(allowed_extensions)}'}}), 400
        
        # Get source type
        source = request.form.get('source', 'upload')
        
        # Read file data
        file_data = file.read()
        
        # Upload based on source
        if source == 'camera':
            avatar_path = user_manager.set_avatar_camera(user_id, file_data, file.filename)
        else:
            avatar_path = user_manager.set_avatar_upload(user_id, file_data, file.filename)
        
        if not avatar_path:
            return jsonify({'error': {'code': 'USER_NOT_FOUND', 'message': f'User with ID {user_id} not found'}}), 404
        
        return jsonify({
            'message': 'Avatar uploaded successfully',
            'avatar_path': avatar_path,
            'avatar_type': source if source == 'camera' else 'uploaded'
        }), 200
    
    except Exception as e:
        return jsonify({'error': {'code': 'SERVER_ERROR', 'message': 'Failed to upload avatar'}}), 500

@app.route('/uploads/avatars/<path:filename>')
def serve_avatar(filename):
    """
    Serve uploaded avatar files.
    
    Args:
        filename: Name of the avatar file
    
    Returns:
        The avatar image file
    """
    from flask import send_from_directory
    avatar_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'uploads', 'avatars')
    return send_from_directory(avatar_dir, filename)


# ============================================================================
# Post Endpoints
# ============================================================================

@app.route('/api/posts', methods=['GET'])
@require_auth
def get_posts():
    """
    Get paginated feed of posts in reverse chronological order.
    
    Query parameters:
        limit: Maximum number of posts to return (default: 50, max: 100)
        offset: Number of posts to skip for pagination (default: 0)
    
    Returns:
        200: List of posts
        400: Invalid query parameters
    """
    try:
        limit = request.args.get('limit', 50, type=int)
        offset = request.args.get('offset', 0, type=int)
        
        # Validate parameters
        if limit < 1 or limit > 100:
            return jsonify({'error': {'code': 'INVALID_LIMIT', 'message': 'Limit must be between 1 and 100'}}), 400
        
        if offset < 0:
            return jsonify({'error': {'code': 'INVALID_OFFSET', 'message': 'Offset must be non-negative'}}), 400
        
        posts = post_manager.get_posts(limit=limit, offset=offset)
        
        # Add like information for each post
        for post in posts:
            likes_info = post_manager.get_likes(post['id'])
            post['like_count'] = likes_info['count']
            post['liked'] = post_manager.has_user_liked(request.current_user['user_id'], post['id'])
        
        return jsonify({
            'posts': posts,
            'limit': limit,
            'offset': offset,
            'count': len(posts)
        }), 200
    
    except Exception as e:
        return jsonify({'error': {'code': 'SERVER_ERROR', 'message': 'Failed to retrieve posts'}}), 500

@app.route('/api/posts/<int:post_id>', methods=['GET'])
@require_auth
def get_post(post_id):
    """
    Get single post with replies.
    
    Args:
        post_id: ID of the post to retrieve
    
    Returns:
        200: Post with replies
        404: Post not found
    """
    try:
        post = post_manager.get_post(post_id)
        
        if not post:
            return jsonify({'error': {'code': 'POST_NOT_FOUND', 'message': f'Post with ID {post_id} not found'}}), 404
        
        # Add like information for the post
        likes_info = post_manager.get_likes(post['id'])
        post['like_count'] = likes_info['count']
        post['liked_by_current_user'] = post_manager.has_user_liked(request.current_user['user_id'], post['id'])
        
        # Add like information for each reply
        for reply in post.get('replies', []):
            reply_likes = post_manager.get_likes(reply['id'])
            reply['like_count'] = reply_likes['count']
            reply['liked_by_current_user'] = post_manager.has_user_liked(request.current_user['user_id'], reply['id'])
        
        return jsonify({'post': post}), 200
    
    except Exception as e:
        return jsonify({'error': {'code': 'SERVER_ERROR', 'message': 'Failed to retrieve post'}}), 500

@app.route('/api/posts', methods=['POST'])
@require_auth
def create_post():
    """
    Create a new post.
    
    Request body:
        {
            "content": "string",
            "video_id": integer (optional)
        }
    
    Returns:
        201: Post created successfully
        400: Invalid request data
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': {'code': 'INVALID_REQUEST', 'message': 'Request body is required'}}), 400
        
        content = data.get('content')
        video_id = data.get('video_id')
        
        if not content:
            return jsonify({'error': {'code': 'MISSING_CONTENT', 'message': 'Post content is required'}}), 400
        
        # Create post
        post = post_manager.create_post(request.current_user['user_id'], content, video_id)
        
        # Get full post with user info
        full_post = post_manager.get_post(post['id'])
        
        # Add like information
        full_post['like_count'] = 0
        full_post['liked_by_current_user'] = False
        
        # Broadcast new post to all connected clients
        broadcast_manager.broadcast_new_post(full_post)
        
        return jsonify({'post': full_post}), 201
    
    except ValueError as e:
        return jsonify({'error': {'code': 'VALIDATION_ERROR', 'message': str(e)}}), 400
    except Exception as e:
        return jsonify({'error': {'code': 'SERVER_ERROR', 'message': 'Failed to create post'}}), 500

@app.route('/api/posts/<int:post_id>/reply', methods=['POST'])
@require_auth
def create_reply(post_id):
    """
    Create a reply to a post.
    
    Args:
        post_id: ID of the parent post
    
    Request body:
        {
            "content": "string"
        }
    
    Returns:
        201: Reply created successfully
        400: Invalid request data
        404: Parent post not found
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': {'code': 'INVALID_REQUEST', 'message': 'Request body is required'}}), 400
        
        content = data.get('content')
        
        if not content:
            return jsonify({'error': {'code': 'MISSING_CONTENT', 'message': 'Reply content is required'}}), 400
        
        # Create reply
        reply = post_manager.create_reply(request.current_user['user_id'], post_id, content)
        
        # Get full post to return the reply with user info
        full_post = post_manager.get_post(post_id)
        
        # Find the created reply in the replies list
        created_reply = None
        for r in full_post.get('replies', []):
            if r['id'] == reply['id']:
                created_reply = r
                break
        
        if created_reply:
            created_reply['like_count'] = 0
            created_reply['liked_by_current_user'] = False
        
        # Broadcast new reply to all connected clients
        if created_reply:
            broadcast_manager.broadcast_new_reply(created_reply, post_id)
        
        return jsonify({'reply': created_reply or reply}), 201
    
    except ValueError as e:
        error_msg = str(e)
        if 'does not exist' in error_msg:
            return jsonify({'error': {'code': 'POST_NOT_FOUND', 'message': error_msg}}), 404
        return jsonify({'error': {'code': 'VALIDATION_ERROR', 'message': error_msg}}), 400
    except Exception as e:
        return jsonify({'error': {'code': 'SERVER_ERROR', 'message': 'Failed to create reply'}}), 500


# ============================================================================
# Like Endpoints
# ============================================================================

@app.route('/api/posts/<int:post_id>/like', methods=['POST'])
@require_auth
def like_post(post_id):
    """
    Like a post.
    
    Args:
        post_id: ID of the post to like
    
    Returns:
        200: Post liked successfully
        400: Validation error (already liked or post doesn't exist)
        404: Post not found
    """
    try:
        like = post_manager.like_post(request.current_user['user_id'], post_id)
        
        # Get updated like count
        likes_info = post_manager.get_likes(post_id)
        
        # Broadcast like update to all connected clients
        broadcast_manager.broadcast_like_update(
            post_id, 
            likes_info['count'], 
            request.current_user['user_id'], 
            'like'
        )
        
        return jsonify({
            'message': 'Post liked successfully',
            'like_count': likes_info['count'],
            'liked_at': like['created_at']
        }), 200
    
    except ValueError as e:
        error_msg = str(e)
        if 'does not exist' in error_msg:
            return jsonify({'error': {'code': 'POST_NOT_FOUND', 'message': error_msg}}), 404
        if 'already liked' in error_msg:
            return jsonify({'error': {'code': 'ALREADY_LIKED', 'message': error_msg}}), 400
        return jsonify({'error': {'code': 'VALIDATION_ERROR', 'message': error_msg}}), 400
    except Exception as e:
        return jsonify({'error': {'code': 'SERVER_ERROR', 'message': 'Failed to like post'}}), 500

@app.route('/api/posts/<int:post_id>/like', methods=['DELETE'])
@require_auth
def unlike_post(post_id):
    """
    Unlike a post.
    
    Args:
        post_id: ID of the post to unlike
    
    Returns:
        200: Post unliked successfully
        404: Like not found
    """
    try:
        success = post_manager.unlike_post(request.current_user['user_id'], post_id)
        
        if not success:
            return jsonify({'error': {'code': 'LIKE_NOT_FOUND', 'message': 'You have not liked this post'}}), 404
        
        # Get updated like count
        likes_info = post_manager.get_likes(post_id)
        
        # Broadcast like update to all connected clients
        broadcast_manager.broadcast_like_update(
            post_id, 
            likes_info['count'], 
            request.current_user['user_id'], 
            'unlike'
        )
        
        return jsonify({
            'message': 'Post unliked successfully',
            'like_count': likes_info['count']
        }), 200
    
    except Exception as e:
        return jsonify({'error': {'code': 'SERVER_ERROR', 'message': 'Failed to unlike post'}}), 500

@app.route('/api/posts/<int:post_id>/likes', methods=['GET'])
@require_auth
def get_post_likes(post_id):
    """
    Get like information for a post.
    
    Args:
        post_id: ID of the post
    
    Returns:
        200: Like information including count and user list
    """
    try:
        likes_info = post_manager.get_likes(post_id)
        
        # Check if current user has liked
        liked_by_current_user = post_manager.has_user_liked(request.current_user['user_id'], post_id)
        
        return jsonify({
            'post_id': post_id,
            'like_count': likes_info['count'],
            'liked_by_current_user': liked_by_current_user,
            'users': likes_info['users']
        }), 200
    
    except Exception as e:
        return jsonify({'error': {'code': 'SERVER_ERROR', 'message': 'Failed to retrieve likes'}}), 500


# ============================================================================
# Media Endpoints
# ============================================================================

@app.route('/api/media/video', methods=['POST'])
@require_auth
def upload_video():
    """
    Upload a video file.
    
    Request:
        Multipart form data with 'video' file field
    
    Returns:
        201: Video uploaded successfully
        400: Invalid request or file format
        415: Unsupported media type
    """
    try:
        # Check if file is present
        if 'video' not in request.files:
            return jsonify({'error': {'code': 'NO_FILE', 'message': 'No video file provided'}}), 400
        
        file = request.files['video']
        
        if file.filename == '':
            return jsonify({'error': {'code': 'NO_FILE', 'message': 'No file selected'}}), 400
        
        # Upload video
        video = media_manager.upload_video(file, request.current_user['user_id'])
        
        return jsonify({
            'message': 'Video uploaded successfully',
            'video_id': video['id'],
            'video': {
                'id': video['id'],
                'filename': video['filename'],
                'file_size': video['file_size'],
                'mime_type': video['mime_type'],
                'created_at': video['created_at']
            }
        }), 201
    
    except ValueError as e:
        error_msg = str(e)
        if 'Unsupported format' in error_msg:
            return jsonify({'error': {'code': 'UNSUPPORTED_FORMAT', 'message': error_msg}}), 415
        return jsonify({'error': {'code': 'VALIDATION_ERROR', 'message': error_msg}}), 400
    except Exception as e:
        return jsonify({'error': {'code': 'SERVER_ERROR', 'message': 'Failed to upload video'}}), 500

@app.route('/api/media/video/<int:video_id>', methods=['GET'])
@require_auth
def stream_video(video_id):
    """
    Stream a video file with range request support for iOS.
    
    Args:
        video_id: ID of the video to stream
    
    Returns:
        206: Partial content (range request)
        200: Full video file
        404: Video not found
    """
    try:
        from flask import send_file, make_response, Response
        import os
        
        video_stream = media_manager.get_video_stream(video_id)
        
        if not video_stream:
            return jsonify({'error': {'code': 'VIDEO_NOT_FOUND', 'message': f'Video with ID {video_id} not found'}}), 404
        
        file_path, mime_type = video_stream
        file_size = os.path.getsize(file_path)
        
        # Check if this is a range request (required for iOS video playback)
        range_header = request.headers.get('Range')
        
        if not range_header:
            # No range request - send full file
            response = make_response(send_file(file_path, mimetype=mime_type))
            response.headers['Accept-Ranges'] = 'bytes'
            response.headers['Content-Length'] = str(file_size)
            response.headers['Cache-Control'] = 'public, max-age=3600'
            return response
        
        # Parse range header
        byte_range = range_header.replace('bytes=', '').split('-')
        start = int(byte_range[0]) if byte_range[0] else 0
        end = int(byte_range[1]) if len(byte_range) > 1 and byte_range[1] else file_size - 1
        
        # Ensure valid range
        if start >= file_size or end >= file_size:
            return Response(status=416)  # Range Not Satisfiable
        
        length = end - start + 1
        
        # Read the requested chunk
        with open(file_path, 'rb') as f:
            f.seek(start)
            chunk = f.read(length)
        
        # Create response with partial content
        response = Response(
            chunk,
            206,  # Partial Content
            mimetype=mime_type,
            direct_passthrough=True
        )
        
        response.headers['Content-Range'] = f'bytes {start}-{end}/{file_size}'
        response.headers['Accept-Ranges'] = 'bytes'
        response.headers['Content-Length'] = str(length)
        response.headers['Cache-Control'] = 'public, max-age=3600'
        
        return response
    
    except Exception as e:
        print(f"Error streaming video: {e}")
        return jsonify({'error': {'code': 'SERVER_ERROR', 'message': 'Failed to stream video'}}), 500

@app.route('/api/media/thumbnail/<int:video_id>', methods=['GET'])
@require_auth
def get_thumbnail(video_id):
    """
    Get video thumbnail.
    
    Args:
        video_id: ID of the video
    
    Returns:
        200: Thumbnail image
        404: Video or thumbnail not found
        501: Thumbnail generation not implemented
    """
    try:
        from flask import send_file
        
        video = media_manager.get_video(video_id)
        
        if not video:
            return jsonify({'error': {'code': 'VIDEO_NOT_FOUND', 'message': f'Video with ID {video_id} not found'}}), 404
        
        # Check if thumbnail exists
        if video['thumbnail_path'] and os.path.exists(video['thumbnail_path']):
            return send_file(video['thumbnail_path'], mimetype='image/jpeg')
        
        # Thumbnail generation not implemented yet
        return jsonify({'error': {'code': 'NOT_IMPLEMENTED', 'message': 'Thumbnail generation not yet implemented'}}), 501
    
    except Exception as e:
        return jsonify({'error': {'code': 'SERVER_ERROR', 'message': 'Failed to retrieve thumbnail'}}), 500

# ============================================================================
# Hashtag Endpoints
# ============================================================================

@app.route('/api/hashtags/search', methods=['GET'])
@require_auth
def search_hashtags():
    """
    Search for hashtags by prefix.
    
    Query params:
        q: Search query (required)
        limit: Maximum results (default: 10)
    
    Returns:
        200: List of matching hashtags
        400: Missing query parameter
    """
    try:
        query = request.args.get('q', '').strip()
        
        if not query:
            return jsonify({'error': {'code': 'MISSING_QUERY', 'message': 'Query parameter "q" is required'}}), 400
        
        # Remove # if present
        if query.startswith('#'):
            query = query[1:]
        
        limit = int(request.args.get('limit', 10))
        
        hashtags = hashtag_manager.search_hashtags(query, limit)
        
        return jsonify({'hashtags': hashtags}), 200
    
    except Exception as e:
        return jsonify({'error': {'code': 'SERVER_ERROR', 'message': 'Failed to search hashtags'}}), 500

@app.route('/api/hashtags/trending', methods=['GET'])
@require_auth
def get_trending_hashtags():
    """
    Get trending hashtags.
    
    Query params:
        limit: Maximum results (default: 10)
    
    Returns:
        200: List of trending hashtags
    """
    try:
        limit = int(request.args.get('limit', 10))
        
        hashtags = hashtag_manager.get_trending_hashtags(limit)
        
        return jsonify({'hashtags': hashtags}), 200
    
    except Exception as e:
        return jsonify({'error': {'code': 'SERVER_ERROR', 'message': 'Failed to get trending hashtags'}}), 500

@app.route('/api/hashtags/<tag>/posts', methods=['GET'])
@require_auth
def get_posts_by_hashtag(tag):
    """
    Get posts with a specific hashtag.
    
    Args:
        tag: Hashtag to search for (without # symbol)
    
    Query params:
        limit: Maximum results (default: 50)
        offset: Offset for pagination (default: 0)
    
    Returns:
        200: List of posts with the hashtag
    """
    try:
        limit = int(request.args.get('limit', 50))
        offset = int(request.args.get('offset', 0))
        
        # Remove # if present
        if tag.startswith('#'):
            tag = tag[1:]
        
        post_ids = hashtag_manager.get_posts_by_hashtag(tag, limit, offset)
        
        # Get full post details with user info and like status
        posts = []
        user_id = request.current_user['user_id']
        
        for post_id in post_ids:
            # Get post with user details
            post_data = db.query(
                """
                SELECT 
                    p.id, p.user_id, p.content, p.video_id, p.parent_post_id, 
                    p.created_at, p.updated_at,
                    u.username, u.avatar_type, u.avatar_path, u.role, u.display_name, u.patrol,
                    (SELECT COUNT(*) FROM posts WHERE parent_post_id = p.id) as reply_count,
                    (SELECT COUNT(*) FROM likes WHERE post_id = p.id) as like_count
                FROM posts p
                JOIN users u ON p.user_id = u.id
                WHERE p.id = ?
                """,
                (post_id,)
            )
            
            if post_data:
                post = post_data[0]
                
                # Check if current user liked this post
                liked = post_manager.has_user_liked(user_id, post_id)
                
                posts.append({
                    'id': post['id'],
                    'user_id': post['user_id'],
                    'username': post['username'],
                    'avatar_type': post['avatar_type'],
                    'avatar_path': post['avatar_path'],
                    'role': post['role'],  # Add role for Post component
                    'display_name': post['display_name'],
                    'patrol': post['patrol'],
                    'content': post['content'],
                    'video_id': post['video_id'],
                    'parent_post_id': post['parent_post_id'],
                    'created_at': post['created_at'],
                    'updated_at': post['updated_at'],
                    'reply_count': post['reply_count'],
                    'like_count': post['like_count'],
                    'liked': liked
                })
        
        return jsonify({'posts': posts, 'tag': tag}), 200
    
    except Exception as e:
        return jsonify({'error': {'code': 'SERVER_ERROR', 'message': 'Failed to get posts by hashtag'}}), 500

# ============================================================================
# Admin Routes
# ============================================================================

@app.route('/api/admin/users', methods=['GET'])
@require_leader
def get_all_users():
    """
    Get all users with role information (Leaders only).
    
    Returns:
        200: List of all users with role information
        401: Unauthorized (no valid session)
        403: Forbidden (not a leader)
        500: Server error
    """
    try:
        users = user_manager.get_all_users_with_roles()
        return jsonify({'users': users}), 200
    
    except Exception as e:
        return jsonify({'error': {'code': 'SERVER_ERROR', 'message': 'Failed to retrieve users'}}), 500


@app.route('/api/admin/users/<int:user_id>/role', methods=['PUT'])
@require_leader
def update_user_role(user_id):
    """
    Update a user's role (Leaders only).
    
    Args:
        user_id: ID of the user to update
    
    Request body:
        role: New role value ('scout' or 'leader')
    
    Returns:
        200: Role updated successfully
        400: Bad request (invalid role value)
        401: Unauthorized (no valid session)
        403: Forbidden (not a leader)
        404: User not found
        500: Server error
    """
    try:
        data = request.get_json()
        
        if not data or 'role' not in data:
            return jsonify({'error': {'code': 'BAD_REQUEST', 'message': 'Role field is required'}}), 400
        
        new_role = data['role']
        
        # Attempt to update the role
        try:
            success = user_manager.update_user_role(user_id, new_role)
            
            if not success:
                return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'User not found'}}), 404
            
            return jsonify({
                'success': True,
                'user_id': user_id,
                'new_role': new_role
            }), 200
        
        except ValueError as e:
            return jsonify({'error': {'code': 'BAD_REQUEST', 'message': str(e)}}), 400
    
    except Exception as e:
        return jsonify({'error': {'code': 'SERVER_ERROR', 'message': 'Failed to update user role'}}), 500


@app.route('/api/admin/users/<int:user_id>', methods=['DELETE'])
@require_leader
def delete_user(user_id):
    """
    Delete a user from the system (Leaders only).
    Note: This will cascade delete all related data (posts, likes, sessions).
    
    Args:
        user_id: ID of the user to delete
    
    Returns:
        200: User deleted successfully
        400: Bad request (cannot delete yourself)
        401: Unauthorized (no valid session)
        403: Forbidden (not a leader)
        404: User not found
        500: Server error
    """
    try:
        # Prevent users from deleting themselves
        if request.current_user['user_id'] == user_id:
            return jsonify({'error': {'code': 'BAD_REQUEST', 'message': 'Cannot delete your own account'}}), 400
        
        # Delete the user
        success = user_manager.delete_user(user_id)
        
        if not success:
            return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'User not found'}}), 404
        
        return jsonify({
            'success': True,
            'user_id': user_id,
            'message': 'User deleted successfully'
        }), 200
    
    except Exception as e:
        return jsonify({'error': {'code': 'SERVER_ERROR', 'message': 'Failed to delete user'}}), 500
