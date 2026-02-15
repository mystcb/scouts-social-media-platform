import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { fetchWithRetry, getUserFriendlyError } from '../../utils/api';
import Post from '../Post/Post';
import './UserProfile.css';

function UserProfile() {
  const { userId } = useParams();
  const navigate = useNavigate();
  const { user: currentUser, API_BASE_URL } = useAuth();
  const [profileUser, setProfileUser] = useState(null);
  const [posts, setPosts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [page, setPage] = useState(0);
  const [hasMore, setHasMore] = useState(true);

  const POSTS_PER_PAGE = 20;

  useEffect(() => {
    loadUserProfile();
    loadUserPosts();
  }, [userId]);

  const loadUserProfile = async () => {
    try {
      const response = await fetchWithRetry(
        `${API_BASE_URL}/api/users/${userId}`,
        { credentials: 'include' },
        'fetch'
      );

      const data = await response.json();
      setProfileUser(data.user);
    } catch (err) {
      setError(getUserFriendlyError(err));
    }
  };

  const loadUserPosts = async (pageNum = 0) => {
    try {
      setLoading(true);
      const offset = pageNum * POSTS_PER_PAGE;
      
      const response = await fetchWithRetry(
        `${API_BASE_URL}/api/users/${userId}/posts?limit=${POSTS_PER_PAGE}&offset=${offset}`,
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
      loadUserPosts(page + 1);
    }
  };

  const handlePostUpdate = (updatedPost) => {
    setPosts(prev => 
      prev.map(post => post.id === updatedPost.id ? updatedPost : post)
    );
  };

  const getAvatarUrl = () => {
    if (profileUser?.avatar_path) {
      const path = profileUser.avatar_path.startsWith('/') ? profileUser.avatar_path : `/${profileUser.avatar_path}`;
      return `${API_BASE_URL}${path}`;
    }
    return null;
  };

  if (loading && !profileUser) {
    return (
      <div className="user-profile-container">
        <div className="loading">
          <div className="spinner"></div>
        </div>
      </div>
    );
  }

  if (error && !profileUser) {
    return (
      <div className="user-profile-container">
        <div className="error-message">{error}</div>
        <button onClick={() => navigate(-1)} className="secondary">
          Go Back
        </button>
      </div>
    );
  }

  return (
    <div className="user-profile-container">
      {/* Profile Header */}
      <div className="user-profile-header">
        <button onClick={() => navigate(-1)} className="back-button" aria-label="Go back">
          ← Back
        </button>
        
        <div className="user-profile-info">
          <div className="user-profile-avatar">
            {getAvatarUrl() ? (
              <img src={getAvatarUrl()} alt={profileUser?.username} />
            ) : (
              <div className="avatar-placeholder-large">
                {profileUser?.username?.charAt(0).toUpperCase()}
              </div>
            )}
          </div>
          
          <div className="user-profile-details">
            <div className="username-section">
              <h2 className="user-profile-username">
                {profileUser?.display_name || profileUser?.username}
              </h2>
              {profileUser?.display_name && (
                <span className="username-handle">@{profileUser?.username}</span>
              )}
              {profileUser?.role === 'leader' && (
                <span className="leader-badge" title="Leader">
                  <svg width="20" height="20" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <path d="M8 0L10.472 5.528L16 8L10.472 10.472L8 16L5.528 10.472L0 8L5.528 5.528L8 0Z" fill="currentColor"/>
                  </svg>
                </span>
              )}
            </div>
            
            {profileUser?.patrol && (
              <p className="user-profile-patrol">
                <strong>Patrol:</strong> {profileUser.patrol}
              </p>
            )}
            
            {profileUser?.hobbies && (
              <p className="user-profile-hobbies">
                <strong>Hobbies:</strong> {profileUser.hobbies}
              </p>
            )}
            
            <p className="user-profile-stats">
              {posts.length} {posts.length === 1 ? 'post' : 'posts'}
            </p>
          </div>
        </div>

        {/* Placeholder for future profile elements */}
        <div className="user-profile-actions">
          {currentUser && parseInt(userId) === currentUser.id && (
            <button 
              className="primary" 
              onClick={() => navigate('/profile')}
            >
              Edit Profile
            </button>
          )}
          {/* Future: Follow button, message button, etc. */}
        </div>
      </div>

      {/* Posts Section */}
      <div className="user-profile-posts">
        <h3 className="posts-section-title">Posts</h3>
        
        {posts.length === 0 && !loading ? (
          <div className="empty-posts">
            <p>No posts yet.</p>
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
    </div>
  );
}

export default UserProfile;
