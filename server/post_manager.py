"""
Post Manager for Scouts Social Platform
Handles post and reply creation, retrieval, and management
"""
import time
from typing import Optional, Dict, Any, List
from server.database import DatabaseManager


class PostManager:
    """
    Manages posts and replies including creation, retrieval, and hierarchical structure.
    Handles content validation, character limits, and chronological ordering.
    """
    
    def __init__(self, db: DatabaseManager, hashtag_manager=None):
        """
        Initialize the PostManager with a database connection.
        
        Args:
            db: DatabaseManager instance for database operations
            hashtag_manager: Optional HashtagManager instance for hashtag support
        """
        self.db = db
        self.hashtag_manager = hashtag_manager
        self.max_content_length = 280
    
    def create_post(self, user_id: int, content: str, video_id: Optional[int] = None) -> Dict[str, Any]:
        """
        Create a new top-level post with content validation.
        
        Args:
            user_id: ID of the user creating the post
            content: Text content of the post
            video_id: Optional ID of attached video
            
        Returns:
            Dictionary containing the created post's information
            
        Raises:
            ValueError: If content is empty or exceeds character limit
        """
        # Validate content
        if not content or not content.strip():
            raise ValueError("Post content cannot be empty")
        
        if len(content) > self.max_content_length:
            raise ValueError(f"Post content exceeds maximum length of {self.max_content_length} characters")
        
        # Create post
        current_time = int(time.time())
        result = self.db.execute(
            """
            INSERT INTO posts (user_id, content, video_id, parent_post_id, created_at, updated_at)
            VALUES (?, ?, ?, NULL, ?, ?)
            """,
            (user_id, content, video_id, current_time, current_time)
        )
        
        post_id = result['lastrowid']
        
        # Extract and associate hashtags
        if self.hashtag_manager:
            hashtags = self.hashtag_manager.extract_hashtags(content)
            if hashtags:
                self.hashtag_manager.associate_hashtags_with_post(post_id, hashtags)
        
        return {
            'id': post_id,
            'user_id': user_id,
            'content': content,
            'video_id': video_id,
            'parent_post_id': None,
            'created_at': current_time,
            'updated_at': current_time
        }

    def create_reply(self, user_id: int, parent_post_id: int, content: str) -> Dict[str, Any]:
        """
        Create a reply to an existing post with parent validation.
        
        Args:
            user_id: ID of the user creating the reply
            parent_post_id: ID of the parent post being replied to
            content: Text content of the reply
            
        Returns:
            Dictionary containing the created reply's information
            
        Raises:
            ValueError: If content is empty, exceeds character limit, or parent post doesn't exist
        """
        # Validate content
        if not content or not content.strip():
            raise ValueError("Reply content cannot be empty")
        
        if len(content) > self.max_content_length:
            raise ValueError(f"Reply content exceeds maximum length of {self.max_content_length} characters")
        
        # Validate parent post exists
        parent_posts = self.db.query(
            "SELECT id FROM posts WHERE id = ?",
            (parent_post_id,)
        )
        
        if not parent_posts:
            raise ValueError(f"Parent post with ID {parent_post_id} does not exist")
        
        # Create reply
        current_time = int(time.time())
        result = self.db.execute(
            """
            INSERT INTO posts (user_id, content, video_id, parent_post_id, created_at, updated_at)
            VALUES (?, ?, NULL, ?, ?, ?)
            """,
            (user_id, content, parent_post_id, current_time, current_time)
        )
        
        reply_id = result['lastrowid']
        
        # Extract and associate hashtags
        if self.hashtag_manager:
            hashtags = self.hashtag_manager.extract_hashtags(content)
            if hashtags:
                self.hashtag_manager.associate_hashtags_with_post(reply_id, hashtags)
        
        return {
            'id': reply_id,
            'user_id': user_id,
            'content': content,
            'video_id': None,
            'parent_post_id': parent_post_id,
            'created_at': current_time,
            'updated_at': current_time
        }

    def get_posts(self, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        """
        Retrieve paginated feed of top-level posts in reverse chronological order.
        
        Args:
            limit: Maximum number of posts to return (default: 50)
            offset: Number of posts to skip for pagination (default: 0)
            
        Returns:
            List of dictionaries containing post information with user details
        """
        posts = self.db.query(
            """
            SELECT 
                p.id, p.user_id, p.content, p.video_id, p.parent_post_id, 
                p.created_at, p.updated_at,
                u.username, u.avatar_type, u.avatar_path, u.role, u.display_name, u.patrol,
                (SELECT COUNT(*) FROM posts WHERE parent_post_id = p.id) as reply_count
            FROM posts p
            JOIN users u ON p.user_id = u.id
            WHERE p.parent_post_id IS NULL
            ORDER BY p.created_at DESC
            LIMIT ? OFFSET ?
            """,
            (limit, offset)
        )
        
        return [
            {
                'id': post['id'],
                'user_id': post['user_id'],
                'user': {
                    'id': post['user_id'],
                    'username': post['username'],
                    'avatar_type': post['avatar_type'],
                    'avatar_path': post['avatar_path'],
                    'role': post['role'],
                    'display_name': post['display_name'],
                    'patrol': post['patrol'],
                },
                'username': post['username'],
                'avatar_type': post['avatar_type'],
                'avatar_path': post['avatar_path'],
                'role': post['role'],  # Add role at top level for Post component
                'display_name': post['display_name'],
                'patrol': post['patrol'],
                'content': post['content'],
                'video_id': post['video_id'],
                'parent_post_id': post['parent_post_id'],
                'created_at': post['created_at'],
                'updated_at': post['updated_at'],
                'reply_count': post['reply_count'],
            }
            for post in posts
        ]

    def get_post(self, post_id: int) -> Optional[Dict[str, Any]]:
        """
        Retrieve a single post with its replies in hierarchical structure.
        
        Args:
            post_id: ID of the post to retrieve
            
        Returns:
            Dictionary containing post information with nested replies, or None if not found
        """
        # Get the main post
        posts = self.db.query(
            """
            SELECT 
                p.id, p.user_id, p.content, p.video_id, p.parent_post_id, 
                p.created_at, p.updated_at,
                u.username, u.avatar_type, u.avatar_path, u.role, u.display_name, u.patrol
            FROM posts p
            JOIN users u ON p.user_id = u.id
            WHERE p.id = ?
            """,
            (post_id,)
        )
        
        if not posts:
            return None
        
        post = posts[0]
        
        # Get all replies for this post
        replies = self.db.query(
            """
            SELECT 
                p.id, p.user_id, p.content, p.video_id, p.parent_post_id, 
                p.created_at, p.updated_at,
                u.username, u.avatar_type, u.avatar_path, u.role, u.display_name, u.patrol
            FROM posts p
            JOIN users u ON p.user_id = u.id
            WHERE p.parent_post_id = ?
            ORDER BY p.created_at ASC
            """,
            (post_id,)
        )
        
        return {
            'id': post['id'],
            'user_id': post['user_id'],
            'user': {
                'id': post['user_id'],
                'username': post['username'],
                'avatar_type': post['avatar_type'],
                'avatar_path': post['avatar_path'],
                'role': post['role'],
                'display_name': post['display_name'],
                'patrol': post['patrol'],
            },
            'username': post['username'],
            'avatar_type': post['avatar_type'],
            'avatar_path': post['avatar_path'],
            'role': post['role'],  # Add role at top level for Post component
            'display_name': post['display_name'],
            'patrol': post['patrol'],
            'content': post['content'],
            'video_id': post['video_id'],
            'parent_post_id': post['parent_post_id'],
            'created_at': post['created_at'],
            'updated_at': post['updated_at'],
            'reply_count': len(replies),
            'replies': [
                {
                    'id': reply['id'],
                    'user_id': reply['user_id'],
                    'user': {
                        'id': reply['user_id'],
                        'username': reply['username'],
                        'avatar_type': reply['avatar_type'],
                        'avatar_path': reply['avatar_path'],
                        'role': reply['role'],
                        'display_name': reply['display_name'],
                        'patrol': reply['patrol'],
                    },
                    'username': reply['username'],
                    'avatar_type': reply['avatar_type'],
                    'avatar_path': reply['avatar_path'],
                    'role': reply['role'],  # Add role at top level for Post component
                    'display_name': reply['display_name'],
                    'patrol': reply['patrol'],
                    'content': reply['content'],
                    'video_id': reply['video_id'],
                    'parent_post_id': reply['parent_post_id'],
                    'created_at': reply['created_at'],
                    'updated_at': reply['updated_at'],
                    'reply_count': 0,
                }
                for reply in replies
            ]
        }


    def like_post(self, user_id: int, post_id: int) -> Dict[str, Any]:
        """
        Like a post with duplicate prevention.

        Args:
            user_id: ID of the user liking the post
            post_id: ID of the post to like

        Returns:
            Dictionary containing the like information

        Raises:
            ValueError: If post doesn't exist or user has already liked the post
        """
        # Validate post exists
        posts = self.db.query(
            "SELECT id FROM posts WHERE id = ?",
            (post_id,)
        )

        if not posts:
            raise ValueError(f"Post with ID {post_id} does not exist")

        # Check if user has already liked this post
        existing_likes = self.db.query(
            "SELECT id FROM likes WHERE user_id = ? AND post_id = ?",
            (user_id, post_id)
        )

        if existing_likes:
            raise ValueError(f"User {user_id} has already liked post {post_id}")

        # Create like
        current_time = int(time.time())
        result = self.db.execute(
            """
            INSERT INTO likes (user_id, post_id, created_at)
            VALUES (?, ?, ?)
            """,
            (user_id, post_id, current_time)
        )

        like_id = result['lastrowid']

        return {
            'id': like_id,
            'user_id': user_id,
            'post_id': post_id,
            'created_at': current_time
        }

    def unlike_post(self, user_id: int, post_id: int) -> bool:
        """
        Remove a like from a post.

        Args:
            user_id: ID of the user unliking the post
            post_id: ID of the post to unlike

        Returns:
            True if like was removed, False if no like existed
        """
        result = self.db.execute(
            "DELETE FROM likes WHERE user_id = ? AND post_id = ?",
            (user_id, post_id)
        )

        return result['rowcount'] > 0

    def get_likes(self, post_id: int) -> Dict[str, Any]:
        """
        Get like count and user list for a post.

        Args:
            post_id: ID of the post to get likes for

        Returns:
            Dictionary containing like count and list of users who liked the post
        """
        likes = self.db.query(
            """
            SELECT
                l.id, l.user_id, l.created_at,
                u.username, u.avatar_type, u.avatar_path, u.role
            FROM likes l
            JOIN users u ON l.user_id = u.id
            WHERE l.post_id = ?
            ORDER BY l.created_at DESC
            """,
            (post_id,)
        )

        return {
            'count': len(likes),
            'users': [
                {
                    'id': like['user_id'],
                    'username': like['username'],
                    'avatar_type': like['avatar_type'],
                    'avatar_path': like['avatar_path'],
                    'role': like['role'],
                    'liked_at': like['created_at']
                }
                for like in likes
            ]
        }

    def has_user_liked(self, user_id: int, post_id: int) -> bool:
        """
        Check if a specific user has liked a post.

        Args:
            user_id: ID of the user to check
            post_id: ID of the post to check

        Returns:
            True if user has liked the post, False otherwise
        """
        likes = self.db.query(
            "SELECT id FROM likes WHERE user_id = ? AND post_id = ?",
            (user_id, post_id)
        )

        return len(likes) > 0

