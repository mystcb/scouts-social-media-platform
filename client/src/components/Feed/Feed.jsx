import { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import { useWebSocket } from '../../context/WebSocketContext';
import { fetchWithRetry, getUserFriendlyError } from '../../utils/api';
import Post from '../Post/Post';
import './Feed.css';

function Feed() {
  const [posts, setPosts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [page, setPage] = useState(0);
  const [hasMore, setHasMore] = useState(true);
  const [pullToRefresh, setPullToRefresh] = useState({
    startY: 0,
    currentY: 0,
    isPulling: false,
    isRefreshing: false
  });
  const { API_BASE_URL } = useAuth();
  const { on } = useWebSocket();

  const POSTS_PER_PAGE = 20;
  const PULL_THRESHOLD = 80; // pixels to trigger refresh

  useEffect(() => {
    loadPosts();
  }, []);

  // Subscribe to real-time updates
  useEffect(() => {
    // Listen for new posts
    const unsubscribeNewPost = on('new_post', (data) => {
      console.log('Received new post:', data);
      if (data.post && !data.post.parent_post_id) {
        // Only add top-level posts to feed
        setPosts(prev => {
          // Check if post already exists
          if (prev.some(p => p.id === data.post.id)) {
            return prev;
          }
          return [data.post, ...prev];
        });
      }
    });

    // Listen for like updates
    const unsubscribeLikeUpdate = on('like_update', (data) => {
      console.log('Received like update:', data);
      if (data.post_id !== undefined) {
        setPosts(prev =>
          prev.map(post =>
            post.id === data.post_id
              ? { ...post, like_count: data.like_count, liked: data.liked }
              : post
          )
        );
      }
    });

    return () => {
      unsubscribeNewPost();
      unsubscribeLikeUpdate();
    };
  }, [on]);

  const loadPosts = async (pageNum = 0) => {
    try {
      setLoading(true);
      const offset = pageNum * POSTS_PER_PAGE;
      
      const response = await fetchWithRetry(
        `${API_BASE_URL}/api/posts?limit=${POSTS_PER_PAGE}&offset=${offset}`,
        { credentials: 'include' },
        'fetch'
      );

      const data = await response.json();
      
      if (pageNum === 0) {
        setPosts(data.posts || []);
      } else {
        setPosts(prev => [...prev, ...(data.posts || [])]);
      }
      
      setHasMore((data.posts || []).length === POSTS_PER_PAGE);
      setPage(pageNum);
      setError(null);
    } catch (err) {
      setError(getUserFriendlyError(err));
    } finally {
      setLoading(false);
    }
  };

  const loadMore = () => {
    if (!loading && hasMore) {
      loadPosts(page + 1);
    }
  };

  const handlePostUpdate = (updatedPost) => {
    setPosts(prev => 
      prev.map(post => post.id === updatedPost.id ? updatedPost : post)
    );
  };

  const handleNewPost = (newPost) => {
    setPosts(prev => [newPost, ...prev]);
  };

  // Touch gesture handlers for pull-to-refresh
  const handleTouchStart = (e) => {
    // Only enable pull-to-refresh if at top of page
    if (window.scrollY === 0) {
      setPullToRefresh(prev => ({
        ...prev,
        startY: e.touches[0].clientY,
        isPulling: true
      }));
    }
  };

  const handleTouchMove = (e) => {
    if (!pullToRefresh.isPulling || pullToRefresh.isRefreshing) return;

    const currentY = e.touches[0].clientY;
    const pullDistance = currentY - pullToRefresh.startY;

    // Only track downward pulls
    if (pullDistance > 0 && window.scrollY === 0) {
      setPullToRefresh(prev => ({
        ...prev,
        currentY: pullDistance
      }));
    }
  };

  const handleTouchEnd = () => {
    if (!pullToRefresh.isPulling || pullToRefresh.isRefreshing) return;

    const pullDistance = pullToRefresh.currentY;

    if (pullDistance > PULL_THRESHOLD) {
      // Trigger refresh
      setPullToRefresh(prev => ({
        ...prev,
        isRefreshing: true,
        isPulling: false
      }));
      
      loadPosts(0).then(() => {
        setPullToRefresh({
          startY: 0,
          currentY: 0,
          isPulling: false,
          isRefreshing: false
        });
      });
    } else {
      // Reset
      setPullToRefresh({
        startY: 0,
        currentY: 0,
        isPulling: false,
        isRefreshing: false
      });
    }
  };

  if (loading && posts.length === 0) {
    return (
      <div className="feed-container">
        <div className="loading">
          <div className="spinner"></div>
        </div>
      </div>
    );
  }

  if (error && posts.length === 0) {
    return (
      <div className="feed-container">
        <div className="error-message">{error}</div>
      </div>
    );
  }

  return (
    <div 
      className="feed-container"
      onTouchStart={handleTouchStart}
      onTouchMove={handleTouchMove}
      onTouchEnd={handleTouchEnd}
    >
      {/* Pull-to-refresh indicator */}
      {(pullToRefresh.isPulling || pullToRefresh.isRefreshing) && (
        <div 
          className="pull-to-refresh-indicator"
          style={{
            transform: `translateY(${Math.min(pullToRefresh.currentY, PULL_THRESHOLD)}px)`,
            opacity: Math.min(pullToRefresh.currentY / PULL_THRESHOLD, 1)
          }}
        >
          {pullToRefresh.isRefreshing ? (
            <div className="spinner"></div>
          ) : (
            <span>↓ Pull to refresh</span>
          )}
        </div>
      )}
      
      {posts.length === 0 ? (
        <div className="empty-feed">
          <p>No posts yet. Be the first to post!</p>
        </div>
      ) : (
        <>
          <div className="posts-list">
            {posts.map(post => (
              <Post 
                key={post.id} 
                post={post} 
                onUpdate={handlePostUpdate}
              />
            ))}
          </div>
          
          {hasMore && (
            <div className="load-more">
              <button 
                onClick={loadMore} 
                disabled={loading}
                className="secondary"
              >
                {loading ? 'Loading...' : 'Load More'}
              </button>
            </div>
          )}
        </>
      )}
    </div>
  );
}

export default Feed;
