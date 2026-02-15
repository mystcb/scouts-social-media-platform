"""
Hashtag Manager for Scouts Social Platform
Handles hashtag creation, retrieval, and association with posts
"""
import time
import re
from typing import List, Dict, Any, Optional
from server.database import DatabaseManager


class HashtagManager:
    """
    Manages hashtags and their associations with posts.
    """
    
    def __init__(self, db: DatabaseManager):
        """
        Initialize the HashtagManager.
        
        Args:
            db: DatabaseManager instance for database operations
        """
        self.db = db
    
    def extract_hashtags(self, content: str) -> List[str]:
        """
        Extract hashtags from post content.
        
        Args:
            content: Post content text
            
        Returns:
            List of unique hashtags (without # symbol, lowercase)
        """
        # Match hashtags: # followed by alphanumeric and underscores
        pattern = r'#(\w+)'
        hashtags = re.findall(pattern, content)
        # Return unique, lowercase hashtags
        return list(set(tag.lower() for tag in hashtags))
    
    def get_or_create_hashtag(self, tag: str) -> int:
        """
        Get existing hashtag ID or create new one.
        
        Args:
            tag: Hashtag text (without # symbol)
            
        Returns:
            Hashtag ID
        """
        tag = tag.lower().strip()
        
        # Check if hashtag exists
        results = self.db.query(
            "SELECT id FROM hashtags WHERE tag = ?",
            (tag,)
        )
        
        if results:
            return results[0]['id']
        
        # Create new hashtag
        created_at = int(time.time())
        result = self.db.execute(
            "INSERT INTO hashtags (tag, created_at, use_count) VALUES (?, ?, 0)",
            (tag, created_at)
        )
        
        return result['lastrowid']
    
    def associate_hashtags_with_post(self, post_id: int, hashtags: List[str]) -> None:
        """
        Associate hashtags with a post.
        
        Args:
            post_id: ID of the post
            hashtags: List of hashtag strings (without # symbol)
        """
        for tag in hashtags:
            hashtag_id = self.get_or_create_hashtag(tag)
            
            # Create association
            try:
                self.db.execute(
                    "INSERT INTO post_hashtags (post_id, hashtag_id) VALUES (?, ?)",
                    (post_id, hashtag_id)
                )
                
                # Increment use count
                self.db.execute(
                    "UPDATE hashtags SET use_count = use_count + 1 WHERE id = ?",
                    (hashtag_id,)
                )
            except Exception:
                # Ignore duplicate associations
                pass
    
    def get_post_hashtags(self, post_id: int) -> List[str]:
        """
        Get all hashtags for a post.
        
        Args:
            post_id: ID of the post
            
        Returns:
            List of hashtag strings (without # symbol)
        """
        results = self.db.query(
            """
            SELECT h.tag
            FROM hashtags h
            JOIN post_hashtags ph ON h.id = ph.hashtag_id
            WHERE ph.post_id = ?
            ORDER BY h.tag
            """,
            (post_id,)
        )
        
        return [row['tag'] for row in results]
    
    def search_hashtags(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Search for hashtags by prefix.
        
        Args:
            query: Search query (partial hashtag)
            limit: Maximum number of results
            
        Returns:
            List of hashtag dictionaries with tag and use_count
        """
        query = query.lower().strip()
        
        results = self.db.query(
            """
            SELECT tag, use_count
            FROM hashtags
            WHERE tag LIKE ?
            ORDER BY use_count DESC, tag ASC
            LIMIT ?
            """,
            (f"{query}%", limit)
        )
        
        return [
            {
                'tag': row['tag'],
                'use_count': row['use_count']
            }
            for row in results
        ]
    
    def get_trending_hashtags(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get trending hashtags by use count.
        
        Args:
            limit: Maximum number of results
            
        Returns:
            List of hashtag dictionaries with tag and use_count
        """
        results = self.db.query(
            """
            SELECT tag, use_count
            FROM hashtags
            WHERE use_count > 0
            ORDER BY use_count DESC, tag ASC
            LIMIT ?
            """,
            (limit,)
        )
        
        return [
            {
                'tag': row['tag'],
                'use_count': row['use_count']
            }
            for row in results
        ]
    
    def get_posts_by_hashtag(self, tag: str, limit: int = 50, offset: int = 0) -> List[int]:
        """
        Get post IDs that have a specific hashtag.
        
        Args:
            tag: Hashtag to search for (without # symbol)
            limit: Maximum number of results
            offset: Offset for pagination
            
        Returns:
            List of post IDs
        """
        tag = tag.lower().strip()
        
        results = self.db.query(
            """
            SELECT ph.post_id
            FROM post_hashtags ph
            JOIN hashtags h ON ph.hashtag_id = h.id
            WHERE h.tag = ?
            ORDER BY ph.post_id DESC
            LIMIT ? OFFSET ?
            """,
            (tag, limit, offset)
        )
        
        return [row['post_id'] for row in results]
