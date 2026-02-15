"""
Unit tests for PostManager
Tests post creation, retrieval, pagination, and reply functionality
"""
import unittest
import os
import tempfile
from server.database import DatabaseManager
from server.post_manager import PostManager
from server.user_manager import UserManager
from server.auth_manager import AuthManager


class TestPostManager(unittest.TestCase):
    """Test cases for PostManager class"""
    
    def setUp(self):
        """Set up test database and managers before each test"""
        # Create temporary database
        self.db_fd, self.db_path = tempfile.mkstemp()
        self.db = DatabaseManager(self.db_path)
        self.db.initialize()
        
        # Create managers
        self.auth_manager = AuthManager(self.db)
        self.user_manager = UserManager(self.db, tempfile.mkdtemp())
        self.post_manager = PostManager(self.db)
        
        # Create test users
        password_hash = self.auth_manager.hash_password("password123")
        self.user1 = self.user_manager.create_user("testuser1", password_hash)
        self.user2 = self.user_manager.create_user("testuser2", password_hash)
    
    def tearDown(self):
        """Clean up test database after each test"""
        self.db.close()
        os.close(self.db_fd)
        os.unlink(self.db_path)
    
    def test_create_post_success(self):
        """Test creating a valid post"""
        post = self.post_manager.create_post(
            user_id=self.user1['id'],
            content="This is a test post"
        )
        
        self.assertIsNotNone(post['id'])
        self.assertEqual(post['user_id'], self.user1['id'])
        self.assertEqual(post['content'], "This is a test post")
        self.assertIsNone(post['parent_post_id'])
        self.assertIsNotNone(post['created_at'])
    
    def test_create_post_empty_content(self):
        """Test that empty content is rejected"""
        with self.assertRaises(ValueError) as context:
            self.post_manager.create_post(
                user_id=self.user1['id'],
                content=""
            )
        self.assertIn("cannot be empty", str(context.exception))
    
    def test_create_post_exceeds_character_limit(self):
        """Test that content exceeding 280 characters is rejected"""
        long_content = "a" * 281
        with self.assertRaises(ValueError) as context:
            self.post_manager.create_post(
                user_id=self.user1['id'],
                content=long_content
            )
        self.assertIn("exceeds maximum length", str(context.exception))
    
    def test_create_post_at_character_limit(self):
        """Test that content at exactly 280 characters is accepted"""
        content_280 = "a" * 280
        post = self.post_manager.create_post(
            user_id=self.user1['id'],
            content=content_280
        )
        self.assertEqual(len(post['content']), 280)
    
    def test_get_posts_chronological_order(self):
        """Test that posts are returned in reverse chronological order"""
        import time
        
        # Create multiple posts with slight delays to ensure different timestamps
        post1 = self.post_manager.create_post(self.user1['id'], "First post")
        time.sleep(0.01)
        post2 = self.post_manager.create_post(self.user2['id'], "Second post")
        time.sleep(0.01)
        post3 = self.post_manager.create_post(self.user1['id'], "Third post")
        
        # Retrieve posts
        posts = self.post_manager.get_posts()
        
        # Verify order (newest first) - check timestamps are descending
        self.assertEqual(len(posts), 3)
        self.assertGreaterEqual(posts[0]['created_at'], posts[1]['created_at'])
        self.assertGreaterEqual(posts[1]['created_at'], posts[2]['created_at'])
    
    def test_get_posts_pagination(self):
        """Test pagination with limit and offset"""
        # Create 5 posts
        for i in range(5):
            self.post_manager.create_post(self.user1['id'], f"Post {i}")
        
        # Get first 2 posts
        page1 = self.post_manager.get_posts(limit=2, offset=0)
        self.assertEqual(len(page1), 2)
        
        # Get next 2 posts
        page2 = self.post_manager.get_posts(limit=2, offset=2)
        self.assertEqual(len(page2), 2)
        
        # Verify no overlap
        self.assertNotEqual(page1[0]['id'], page2[0]['id'])
    
    def test_get_posts_includes_user_info(self):
        """Test that posts include user information"""
        self.post_manager.create_post(self.user1['id'], "Test post")
        
        posts = self.post_manager.get_posts()
        
        self.assertEqual(len(posts), 1)
        self.assertIn('user', posts[0])
        self.assertEqual(posts[0]['user']['username'], self.user1['username'])
    
    def test_get_post_single(self):
        """Test retrieving a single post by ID"""
        created_post = self.post_manager.create_post(self.user1['id'], "Single post")
        
        retrieved_post = self.post_manager.get_post(created_post['id'])
        
        self.assertIsNotNone(retrieved_post)
        self.assertEqual(retrieved_post['id'], created_post['id'])
        self.assertEqual(retrieved_post['content'], "Single post")
        self.assertIn('user', retrieved_post)
        self.assertIn('replies', retrieved_post)
    
    def test_get_post_not_found(self):
        """Test retrieving a non-existent post"""
        post = self.post_manager.get_post(99999)
        self.assertIsNone(post)
    
    def test_create_reply_success(self):
        """Test creating a reply to a post"""
        parent_post = self.post_manager.create_post(self.user1['id'], "Parent post")
        
        reply = self.post_manager.create_reply(
            user_id=self.user2['id'],
            parent_post_id=parent_post['id'],
            content="This is a reply"
        )
        
        self.assertIsNotNone(reply['id'])
        self.assertEqual(reply['user_id'], self.user2['id'])
        self.assertEqual(reply['content'], "This is a reply")
        self.assertEqual(reply['parent_post_id'], parent_post['id'])
    
    def test_create_reply_invalid_parent(self):
        """Test that reply to non-existent post is rejected"""
        with self.assertRaises(ValueError) as context:
            self.post_manager.create_reply(
                user_id=self.user1['id'],
                parent_post_id=99999,
                content="Reply to nothing"
            )
        self.assertIn("does not exist", str(context.exception))
    
    def test_create_reply_empty_content(self):
        """Test that empty reply content is rejected"""
        parent_post = self.post_manager.create_post(self.user1['id'], "Parent post")
        
        with self.assertRaises(ValueError) as context:
            self.post_manager.create_reply(
                user_id=self.user2['id'],
                parent_post_id=parent_post['id'],
                content=""
            )
        self.assertIn("cannot be empty", str(context.exception))
    
    def test_get_post_with_replies(self):
        """Test that get_post returns replies in hierarchical structure"""
        parent_post = self.post_manager.create_post(self.user1['id'], "Parent post")
        
        reply1 = self.post_manager.create_reply(self.user2['id'], parent_post['id'], "First reply")
        reply2 = self.post_manager.create_reply(self.user1['id'], parent_post['id'], "Second reply")
        
        retrieved = self.post_manager.get_post(parent_post['id'])
        
        self.assertEqual(len(retrieved['replies']), 2)
        self.assertEqual(retrieved['replies'][0]['id'], reply1['id'])
        self.assertEqual(retrieved['replies'][1]['id'], reply2['id'])
        
        # Verify replies have user info
        self.assertIn('user', retrieved['replies'][0])
        self.assertEqual(retrieved['replies'][0]['user']['username'], self.user2['username'])
    
    def test_get_posts_excludes_replies(self):
        """Test that get_posts only returns top-level posts, not replies"""
        parent_post = self.post_manager.create_post(self.user1['id'], "Parent post")
        self.post_manager.create_reply(self.user2['id'], parent_post['id'], "Reply")
        
        posts = self.post_manager.get_posts()
        
        # Should only return the parent post, not the reply
        self.assertEqual(len(posts), 1)
        self.assertEqual(posts[0]['id'], parent_post['id'])


    def test_like_post_success(self):
        """Test liking a post successfully"""
        post = self.post_manager.create_post(self.user1['id'], "Test post")

        like = self.post_manager.like_post(self.user2['id'], post['id'])

        self.assertIsNotNone(like['id'])
        self.assertEqual(like['user_id'], self.user2['id'])
        self.assertEqual(like['post_id'], post['id'])
        self.assertIsNotNone(like['created_at'])

    def test_like_post_duplicate_prevention(self):
        """Test that a user cannot like the same post twice"""
        post = self.post_manager.create_post(self.user1['id'], "Test post")

        # First like should succeed
        self.post_manager.like_post(self.user2['id'], post['id'])

        # Second like should fail
        with self.assertRaises(ValueError) as context:
            self.post_manager.like_post(self.user2['id'], post['id'])
        self.assertIn("already liked", str(context.exception))

    def test_like_post_invalid_post(self):
        """Test that liking a non-existent post is rejected"""
        with self.assertRaises(ValueError) as context:
            self.post_manager.like_post(self.user1['id'], 99999)
        self.assertIn("does not exist", str(context.exception))

    def test_unlike_post_success(self):
        """Test unliking a post successfully"""
        post = self.post_manager.create_post(self.user1['id'], "Test post")
        self.post_manager.like_post(self.user2['id'], post['id'])

        result = self.post_manager.unlike_post(self.user2['id'], post['id'])

        self.assertTrue(result)

    def test_unlike_post_not_liked(self):
        """Test unliking a post that was never liked"""
        post = self.post_manager.create_post(self.user1['id'], "Test post")

        result = self.post_manager.unlike_post(self.user2['id'], post['id'])

        self.assertFalse(result)

    def test_get_likes_count_and_users(self):
        """Test getting like count and user list for a post"""
        post = self.post_manager.create_post(self.user1['id'], "Test post")

        # Initially no likes
        likes = self.post_manager.get_likes(post['id'])
        self.assertEqual(likes['count'], 0)
        self.assertEqual(len(likes['users']), 0)

        # Add likes
        self.post_manager.like_post(self.user2['id'], post['id'])
        self.post_manager.like_post(self.user1['id'], post['id'])

        # Check likes
        likes = self.post_manager.get_likes(post['id'])
        self.assertEqual(likes['count'], 2)
        self.assertEqual(len(likes['users']), 2)

        # Verify user info is included
        self.assertIn('username', likes['users'][0])
        self.assertIn('liked_at', likes['users'][0])

    def test_has_user_liked_true(self):
        """Test checking if a user has liked a post (true case)"""
        post = self.post_manager.create_post(self.user1['id'], "Test post")
        self.post_manager.like_post(self.user2['id'], post['id'])

        has_liked = self.post_manager.has_user_liked(self.user2['id'], post['id'])

        self.assertTrue(has_liked)

    def test_has_user_liked_false(self):
        """Test checking if a user has liked a post (false case)"""
        post = self.post_manager.create_post(self.user1['id'], "Test post")

        has_liked = self.post_manager.has_user_liked(self.user2['id'], post['id'])

        self.assertFalse(has_liked)

    def test_unlike_removes_from_has_user_liked(self):
        """Test that unliking a post updates the has_user_liked check"""
        post = self.post_manager.create_post(self.user1['id'], "Test post")
        self.post_manager.like_post(self.user2['id'], post['id'])

        # Verify liked
        self.assertTrue(self.post_manager.has_user_liked(self.user2['id'], post['id']))

        # Unlike
        self.post_manager.unlike_post(self.user2['id'], post['id'])

        # Verify not liked anymore
        self.assertFalse(self.post_manager.has_user_liked(self.user2['id'], post['id']))



if __name__ == '__main__':
    unittest.main()
