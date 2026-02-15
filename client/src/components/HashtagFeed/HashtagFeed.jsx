import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { fetchWithRetry, getUserFriendlyError } from '../../utils/api';
import Post from '../Post/Post';
import './HashtagFeed.css';

function HashtagFeed() {
  const { tag } = useParams();
  const navigate = useNavigate();
  const { API_BASE_URL } = useAuth();
  const [posts, setPosts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    loadHashtagPosts();
  }, [tag]);

  const loadHashtagPosts = async () => {
    setLoading(true);
    setError('');
    
    try {
      const response = await fetchWithRetry(
        `${API_BASE_URL}/api/hashtags/${encodeURIComponent(tag)}/posts`,
        { credentials: 'include' },
        'fetch'
      );

      const data = await response.json();
      setPosts(data.posts || []);
    } catch (err) {
      setError(getUserFriendlyError(err));
    } finally {
      setLoading(false);
    }
  };

  const handlePostUpdate = (updatedPost) => {
    setPosts(prevPosts =>
      prevPosts.map(post =>
        post.id === updatedPost.id ? { ...post, ...updatedPost } : post
      )
    );
  };

  return (
    <div className="hashtag-feed-container">
      <div className="hashtag-header">
        <button 
          className="back-button secondary"
          onClick={() => navigate('/')}
          aria-label="Back to feed"
        >
          ← Back
        </button>
        <h2 className="hashtag-title">#{tag}</h2>
        <div className="hashtag-info">
          {!loading && (
            <span className="post-count">
              {posts.length} {posts.length === 1 ? 'post' : 'posts'}
            </span>
          )}
        </div>
      </div>

      {error && <div className="error-message">{error}</div>}

      {loading ? (
        <div className="loading-container">
          <div className="spinner"></div>
          <p>Loading posts...</p>
        </div>
      ) : posts.length === 0 ? (
        <div className="empty-state">
          <p className="empty-icon">🔍</p>
          <p className="empty-text">No posts found with #{tag}</p>
          <p className="empty-subtext">Be the first to use this hashtag!</p>
        </div>
      ) : (
        <div className="posts-list">
          {posts.map(post => (
            <Post
              key={post.id}
              post={post}
              onUpdate={handlePostUpdate}
            />
          ))}
        </div>
      )}
    </div>
  );
}

export default HashtagFeed;
