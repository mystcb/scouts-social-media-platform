"""
Broadcast Manager for Scouts Social Platform
Handles WebSocket connections and real-time event broadcasting
"""
from typing import Dict, Any, Set, Optional
from flask import request, session
from flask_socketio import SocketIO, emit, join_room, leave_room
import logging

logger = logging.getLogger(__name__)


class BroadcastManager:
    """
    Manages WebSocket connections and broadcasts real-time events to connected clients.
    Handles client registration, tracking, and reconnection synchronization.
    """
    
    def __init__(self, socketio: SocketIO, auth_manager, post_manager):
        """
        Initialize the BroadcastManager with SocketIO instance and managers.
        
        Args:
            socketio: Flask-SocketIO instance for WebSocket communication
            auth_manager: AuthManager instance for session validation
            post_manager: PostManager instance for retrieving post data
        """
        self.socketio = socketio
        self.auth_manager = auth_manager
        self.post_manager = post_manager
        
        # Track connected clients: {session_id: {socket_id, user_id, username}}
        self.connected_clients: Dict[str, Dict[str, Any]] = {}
        
        # Track socket to session mapping for quick lookup
        self.socket_to_session: Dict[str, str] = {}
        
        # Register event handlers
        self._register_handlers()
    
    def _register_handlers(self):
        """Register WebSocket event handlers"""
        
        @self.socketio.on('connect')
        def handle_connect():
            """Handle client connection"""
            logger.info(f"Client attempting to connect: {request.sid}")
            # Connection is established, but client needs to authenticate
            emit('connection_status', {'status': 'connected', 'message': 'Please authenticate'})
        
        @self.socketio.on('disconnect')
        def handle_disconnect():
            """Handle client disconnection"""
            socket_id = request.sid
            logger.info(f"Client disconnected: {socket_id}")
            
            # Remove client from tracking
            if socket_id in self.socket_to_session:
                session_id = self.socket_to_session[socket_id]
                if session_id in self.connected_clients:
                    del self.connected_clients[session_id]
                del self.socket_to_session[socket_id]
        
        @self.socketio.on('authenticate')
        def handle_authenticate(data):
            """
            Handle client authentication.
            
            Expected data:
                {
                    "session_id": "string" (optional, will use Flask session if not provided)
                }
            """
            socket_id = request.sid
            
            # Try to get session_id from data first, then from Flask session
            session_id = None
            if data and 'session_id' in data and data['session_id'] != 'session':
                session_id = data['session_id']
                # Remove 'Bearer ' prefix if present
                if session_id.startswith('Bearer '):
                    session_id = session_id[7:]
            else:
                # Get from Flask session cookie
                session_id = session.get('session_id')
            
            if not session_id:
                emit('auth_error', {'message': 'Session ID required'})
                return
            
            # Validate session
            user_info = self.auth_manager.validate_session(session_id)
            
            if not user_info:
                emit('auth_error', {'message': 'Invalid or expired session'})
                return
            
            # Register client
            self.register_client(socket_id, session_id, user_info['user_id'], user_info['username'])
            
            # Send authentication success
            emit('authenticated', {
                'user_id': user_info['user_id'],
                'username': user_info['username']
            })
            
            logger.info(f"Client authenticated: {user_info['username']} (socket: {socket_id})")
        
        @self.socketio.on('subscribe_feed')
        def handle_subscribe_feed():
            """Handle client subscription to feed updates"""
            socket_id = request.sid
            
            # Check if client is authenticated
            if socket_id not in self.socket_to_session:
                emit('error', {'message': 'Not authenticated'})
                return
            
            # Join the feed room for broadcasts
            join_room('feed')
            emit('subscribed', {'room': 'feed'})
            
            logger.info(f"Client subscribed to feed: {socket_id}")
        
        @self.socketio.on('request_sync')
        def handle_request_sync(data):
            """
            Handle client request for state synchronization after reconnection.
            
            Expected data:
                {
                    "last_post_id": integer (optional),
                    "limit": integer (optional, default: 50)
                }
            """
            socket_id = request.sid
            
            # Check if client is authenticated
            if socket_id not in self.socket_to_session:
                emit('error', {'message': 'Not authenticated'})
                return
            
            session_id = self.socket_to_session[socket_id]
            user_id = self.connected_clients[session_id]['user_id']
            
            # Get recent posts for synchronization
            limit = data.get('limit', 50) if data else 50
            posts = self.post_manager.get_posts(limit=limit, offset=0)
            
            # Add like information for each post
            for post in posts:
                likes_info = self.post_manager.get_likes(post['id'])
                post['like_count'] = likes_info['count']
                post['liked_by_current_user'] = self.post_manager.has_user_liked(user_id, post['id'])
            
            # Send synchronized state
            emit('sync_state', {
                'posts': posts,
                'timestamp': int(__import__('time').time())
            })
            
            logger.info(f"Sent sync state to client: {socket_id}")
    
    def register_client(self, socket_id: str, session_id: str, user_id: int, username: str):
        """
        Register a connected and authenticated client.
        
        Args:
            socket_id: Socket.IO session ID
            session_id: Application session ID
            user_id: User ID
            username: Username
        """
        self.connected_clients[session_id] = {
            'socket_id': socket_id,
            'user_id': user_id,
            'username': username
        }
        self.socket_to_session[socket_id] = session_id
        
        logger.info(f"Registered client: {username} (user_id: {user_id}, socket: {socket_id})")
    
    def unregister_client(self, socket_id: str):
        """
        Unregister a disconnected client.
        
        Args:
            socket_id: Socket.IO session ID
        """
        if socket_id in self.socket_to_session:
            session_id = self.socket_to_session[socket_id]
            if session_id in self.connected_clients:
                username = self.connected_clients[session_id]['username']
                del self.connected_clients[session_id]
                logger.info(f"Unregistered client: {username} (socket: {socket_id})")
            del self.socket_to_session[socket_id]
    
    def broadcast_new_post(self, post: Dict[str, Any]):
        """
        Broadcast a new post to all connected clients.
        
        Args:
            post: Dictionary containing post information
        """
        self.socketio.emit('new_post', {'post': post}, room='feed')
        logger.info(f"Broadcasted new post: {post['id']}")
    
    def broadcast_new_reply(self, reply: Dict[str, Any], parent_post_id: int):
        """
        Broadcast a new reply to all connected clients.
        
        Args:
            reply: Dictionary containing reply information
            parent_post_id: ID of the parent post
        """
        self.socketio.emit('new_reply', {
            'reply': reply,
            'parent_post_id': parent_post_id
        }, room='feed')
        logger.info(f"Broadcasted new reply: {reply['id']} to post {parent_post_id}")
    
    def broadcast_like_update(self, post_id: int, like_count: int, user_id: int, action: str):
        """
        Broadcast a like update to all connected clients.
        
        Args:
            post_id: ID of the post that was liked/unliked
            like_count: Updated like count
            user_id: ID of the user who liked/unliked
            action: 'like' or 'unlike'
        """
        self.socketio.emit('like_update', {
            'post_id': post_id,
            'like_count': like_count,
            'user_id': user_id,
            'action': action
        }, room='feed')
        logger.info(f"Broadcasted like update: post {post_id}, action {action}, count {like_count}")
    
    def get_connected_count(self) -> int:
        """
        Get the number of connected clients.
        
        Returns:
            Number of connected clients
        """
        return len(self.connected_clients)
    
    def is_user_connected(self, user_id: int) -> bool:
        """
        Check if a specific user is connected.
        
        Args:
            user_id: ID of the user to check
            
        Returns:
            True if user is connected, False otherwise
        """
        for client in self.connected_clients.values():
            if client['user_id'] == user_id:
                return True
        return False
