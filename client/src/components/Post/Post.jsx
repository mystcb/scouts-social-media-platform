import { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import { useWebSocket } from '../../context/WebSocketContext';
import { useNavigate } from 'react-router-dom';
import { fetchWithRetry, getUserFriendlyError } from '../../utils/api';
import './Post.css';

function Post({ post, onUpdate, isReply = false }) {
  const [liked, setLiked] = useState(post.liked || false);
  const [likeCount, setLikeCount] = useState(post.like_count || 0);
  const [showReplies, setShowReplies] = useState(false);
  const [showReplyInput, setShowReplyInput] = useState(false);
  const [replies, setReplies] = useState([]);
  const [loadingReplies, setLoadingReplies] = useState(false);
  const [replyCount, setReplyCount] = useState(post.reply_count || 0);
  const [replyContent, setReplyContent] = useState('');
  const [submittingReply, setSubmittingReply] = useState(false);
  const [replyError, setReplyError] = useState('');
  const [sortOrder, setSortOrder] = useState('newest'); // 'newest' or 'oldest'
  const { API_BASE_URL, user } = useAuth();
  const { on } = useWebSocket();
  const navigate = useNavigate();

  const MAX_CHARS = 280;

  // Subscribe to real-time updates for this post
  useEffect(() => {
    // Listen for new replies to this post
    const unsubscribeNewReply = on('new_reply', (data) => {
      if (data.reply && data.reply.parent_post_id === post.id) {
        console.log('Received new reply for post', post.id);
        
        // Update reply count
        setReplyCount(prev => prev + 1);
        
        // If replies are currently shown, add the new reply
        if (showReplies) {
          setReplies(prev => {
            // Check if reply already exists
            if (prev.some(r => r.id === data.reply.id)) {
              return prev;
            }
            // Add to beginning for newest first
            return [data.reply, ...prev];
          });
        }
      }
    });

    // Listen for like updates to this post
    const unsubscribeLikeUpdate = on('like_update', (data) => {
      if (data.post_id === post.id) {
        console.log('Received like update for post', post.id);
        setLikeCount(data.like_count);
        
        // Update liked state if it's for current user
        if (data.user_id === user?.id) {
          setLiked(data.liked);
        }
      }
    });

    return () => {
      unsubscribeNewReply();
      unsubscribeLikeUpdate();
    };
  }, [on, post.id, showReplies, user?.id]);

  const formatTimestamp = (timestamp) => {
    const date = new Date(timestamp * 1000);
    const now = new Date();
    const diffMs = now - date;
    const diffMins = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMs / 3600000);
    const diffDays = Math.floor(diffMs / 86400000);

    if (diffMins < 1) return 'Just now';
    if (diffMins < 60) return `${diffMins}m`;
    if (diffHours < 24) return `${diffHours}h`;
    if (diffDays < 7) return `${diffDays}d`;
    
    return date.toLocaleDateString();
  };

  const handleLike = async () => {
    const previousLiked = liked;
    const previousCount = likeCount;
    
    // Optimistic update
    setLiked(!liked);
    setLikeCount(prev => liked ? prev - 1 : prev + 1);
    
    try {
      const method = previousLiked ? 'DELETE' : 'POST';
      await fetchWithRetry(
        `${API_BASE_URL}/api/posts/${post.id}/like`,
        {
          method,
          credentials: 'include',
        },
        'mutation'
      );
    } catch (err) {
      // Revert on error
      setLiked(previousLiked);
      setLikeCount(previousCount);
      console.error('Failed to toggle like:', err);
    }
  };

  const loadReplies = async () => {
    // If already loaded, just toggle visibility
    if (replies.length > 0) {
      setShowReplies(!showReplies);
      return;
    }

    setLoadingReplies(true);
    try {
      const response = await fetchWithRetry(
        `${API_BASE_URL}/api/posts/${post.id}`,
        { credentials: 'include' },
        'fetch'
      );

      const data = await response.json();
      const loadedReplies = data.post?.replies || data.replies || [];
      setReplies(loadedReplies);
      setShowReplies(true);
    } catch (err) {
      console.error('Failed to load replies:', err);
    } finally {
      setLoadingReplies(false);
    }
  };

  const handleReplySubmit = async (e) => {
    e.preventDefault();
    
    if (!replyContent.trim()) {
      setReplyError('Reply cannot be empty');
      return;
    }

    if (replyContent.length > MAX_CHARS) {
      setReplyError(`Reply is too long (max ${MAX_CHARS} characters)`);
      return;
    }

    setSubmittingReply(true);
    setReplyError('');

    try {
      const response = await fetchWithRetry(
        `${API_BASE_URL}/api/posts/${post.id}/reply`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          credentials: 'include',
          body: JSON.stringify({ content: replyContent.trim() }),
        },
        'mutation'
      );

      const data = await response.json();
      const newReply = data.reply;

      // Add reply to the list
      setReplies(prev => [newReply, ...prev]);
      setReplyCount(prev => prev + 1);
      
      // Clear input and hide reply form
      setReplyContent('');
      setShowReplyInput(false);
      
      // Show replies if they weren't visible
      if (!showReplies) {
        setShowReplies(true);
      }
    } catch (err) {
      setReplyError(getUserFriendlyError(err));
    } finally {
      setSubmittingReply(false);
    }
  };

  const toggleSortOrder = () => {
    setSortOrder(prev => prev === 'newest' ? 'oldest' : 'newest');
  };

  // Render content with clickable hashtags and mentions
  const renderContentWithHashtags = (content) => {
    // Split by both hashtags and mentions
    const parts = content.split(/(#\w+|@\w+)/g);
    return parts.map((part, index) => {
      if (part.startsWith('#')) {
        const tag = part.substring(1);
        return (
          <span 
            key={index} 
            className="hashtag" 
            onClick={(e) => {
              e.stopPropagation();
              navigate(`/hashtag/${tag}`);
            }}
          >
            {part}
          </span>
        );
      } else if (part.startsWith('@')) {
        const username = part.substring(1);
        return (
          <span 
            key={index} 
            className="mention" 
            onClick={(e) => {
              e.stopPropagation();
              // Find user by username and navigate to their profile
              // For now, we'll need to search for the user
              handleMentionClick(username);
            }}
          >
            {part}
          </span>
        );
      }
      return part;
    });
  };

  // Handle mention click - search for user and navigate to profile
  const handleMentionClick = async (username) => {
    try {
      const response = await fetchWithRetry(
        `${API_BASE_URL}/api/users/search?q=${encodeURIComponent(username)}&limit=1`,
        { credentials: 'include' },
        'fetch'
      );
      const data = await response.json();
      if (data.users && data.users.length > 0) {
        const user = data.users[0];
        // Only navigate if exact match
        if (user.username.toLowerCase() === username.toLowerCase()) {
          navigate(`/user/${user.id}`);
        }
      }
    } catch (err) {
      console.error('Failed to find mentioned user:', err);
    }
  };

  // Sort replies based on current sort order
  const sortedReplies = [...replies].sort((a, b) => {
    if (sortOrder === 'newest') {
      return b.created_at - a.created_at;
    } else {
      return a.created_at - b.created_at;
    }
  });

  return (
    <div className="post">
      <div className="post-header">
        <div 
          className="post-avatar clickable" 
          onClick={() => navigate(`/user/${post.user_id}`)}
          role="button"
          tabIndex={0}
        >
          {post.avatar_path ? (
            <img 
              src={`${API_BASE_URL}${post.avatar_path.startsWith('/') ? post.avatar_path : `/${post.avatar_path}`}`} 
              alt={post.username}
            />
          ) : (
            <div className="avatar-placeholder">
              {post.username?.charAt(0).toUpperCase()}
            </div>
          )}
        </div>
        <div className="post-meta">
          <div className="post-username-container">
            <span 
              className="post-username clickable" 
              onClick={() => navigate(`/user/${post.user_id}`)}
              role="button"
              tabIndex={0}
            >
              {post.display_name || post.username}
              {post.display_name && <span className="username-handle"> @{post.username}</span>}
            </span>
            {post.role === 'leader' && (
              <span className="leader-badge" title="Leader">
                <svg width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg">
                  <path d="M8 0L10.472 5.528L16 8L10.472 10.472L8 16L5.528 10.472L0 8L5.528 5.528L8 0Z" fill="currentColor"/>
                </svg>
              </span>
            )}
            {post.patrol && (
              <span className="patrol-badge" title={`${post.patrol} Patrol`}>
                {post.patrol}
              </span>
            )}
          </div>
          <span className="post-timestamp">{formatTimestamp(post.created_at)}</span>
        </div>
      </div>

      <div className="post-content">
        <p>{renderContentWithHashtags(post.content)}</p>
        {post.video_id && (
          <div className="post-video">
            <video 
              controls 
              playsInline
              preload="metadata"
              controlsList="nodownload"
              webkit-playsinline="true"
              x-webkit-airplay="allow"
              src={`${API_BASE_URL}/api/media/video/${post.video_id}`}
              style={{ backgroundColor: '#000' }}
            >
              Your browser does not support video playback.
            </video>
          </div>
        )}
      </div>

      <div className="post-actions">
        <button 
          className={`like-button ${liked ? 'liked' : ''}`}
          onClick={handleLike}
        >
          <span className="like-icon">{liked ? '❤️' : '🤍'}</span>
          <span className="like-count">{likeCount}</span>
        </button>

        {!isReply && (
          <button 
            className="comment-button"
            onClick={() => setShowReplyInput(!showReplyInput)}
          >
            💬 Comment
          </button>
        )}

        {replyCount > 0 && (
          <button 
            className="reply-button"
            onClick={loadReplies}
          >
            {showReplies ? '▼' : '▶'} {replyCount} {replyCount === 1 ? 'reply' : 'replies'}
          </button>
        )}
      </div>

      {/* Reply input form */}
      {showReplyInput && !isReply && (
        <div className="reply-input-container">
          {replyError && <div className="error-message">{replyError}</div>}
          <form onSubmit={handleReplySubmit} className="reply-form">
            <textarea
              value={replyContent}
              onChange={(e) => setReplyContent(e.target.value)}
              placeholder="Write a reply..."
              maxLength={MAX_CHARS}
              disabled={submittingReply}
              rows={3}
            />
            <div className="reply-form-footer">
              <span className="char-counter" style={{ 
                color: (MAX_CHARS - replyContent.length) < 20 ? 'var(--error-color)' : 'var(--text-secondary)' 
              }}>
                {MAX_CHARS - replyContent.length} characters remaining
              </span>
              <div className="reply-form-actions">
                <button 
                  type="button"
                  className="secondary"
                  onClick={() => {
                    setShowReplyInput(false);
                    setReplyContent('');
                    setReplyError('');
                  }}
                  disabled={submittingReply}
                >
                  Cancel
                </button>
                <button 
                  type="submit"
                  className="primary"
                  disabled={submittingReply || !replyContent.trim()}
                >
                  {submittingReply ? 'Posting...' : 'Reply'}
                </button>
              </div>
            </div>
          </form>
        </div>
      )}

      {/* Replies section */}
      {showReplies && replies.length > 0 && (
        <div className="replies-section">
          <div className="replies-header">
            <span className="replies-count">{replyCount} {replyCount === 1 ? 'Reply' : 'Replies'}</span>
            <button 
              className="sort-button"
              onClick={toggleSortOrder}
            >
              {sortOrder === 'newest' ? '↓ Newest first' : '↑ Oldest first'}
            </button>
          </div>
          <div className="replies">
            {sortedReplies.map(reply => (
              <Post key={reply.id} post={reply} onUpdate={onUpdate} isReply={true} />
            ))}
          </div>
        </div>
      )}

      {loadingReplies && (
        <div className="loading-replies">
          <div className="spinner"></div>
        </div>
      )}
    </div>
  );
}

export default Post;
