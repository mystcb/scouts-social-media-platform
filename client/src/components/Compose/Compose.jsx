import { useState, useRef, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import { uploadFile, fetchWithRetry, getUserFriendlyError } from '../../utils/api';
import './Compose.css';

function Compose({ onPostCreated, onClose }) {
  const [content, setContent] = useState('');
  const [video, setVideo] = useState(null);
  const [videoPreview, setVideoPreview] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState('');
  const [error, setError] = useState('');
  const [hashtagSuggestions, setHashtagSuggestions] = useState([]);
  const [mentionSuggestions, setMentionSuggestions] = useState([]);
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [suggestionType, setSuggestionType] = useState(''); // 'hashtag' or 'mention'
  const [currentQuery, setCurrentQuery] = useState('');
  const fileInputRef = useRef(null);
  const textareaRef = useRef(null);
  const { API_BASE_URL } = useAuth();

  const MAX_CHARS = 280;
  const remainingChars = MAX_CHARS - content.length;

  // Handle content change and detect hashtag or mention typing
  const handleContentChange = (e) => {
    const newContent = e.target.value;
    setContent(newContent);

    // Check if user is typing a hashtag or mention
    const cursorPos = e.target.selectionStart;
    const textBeforeCursor = newContent.substring(0, cursorPos);
    
    // Check for mention (@username)
    const mentionMatch = textBeforeCursor.match(/@(\w*)$/);
    if (mentionMatch) {
      const query = mentionMatch[1];
      setCurrentQuery(query);
      setSuggestionType('mention');
      if (query.length > 0) {
        fetchMentionSuggestions(query);
      } else {
        setShowSuggestions(false);
      }
      return;
    }
    
    // Check for hashtag (#tag)
    const hashtagMatch = textBeforeCursor.match(/#(\w*)$/);
    if (hashtagMatch) {
      const query = hashtagMatch[1];
      setCurrentQuery(query);
      setSuggestionType('hashtag');
      if (query.length > 0) {
        fetchHashtagSuggestions(query);
      } else {
        setShowSuggestions(false);
      }
      return;
    }
    
    // No match found
    setShowSuggestions(false);
    setCurrentQuery('');
    setSuggestionType('');
  };

  // Fetch hashtag suggestions
  const fetchHashtagSuggestions = async (query) => {
    try {
      const response = await fetchWithRetry(
        `${API_BASE_URL}/api/hashtags/search?q=${encodeURIComponent(query)}&limit=5`,
        { credentials: 'include' },
        'fetch'
      );
      const data = await response.json();
      setHashtagSuggestions(data.hashtags || []);
      setShowSuggestions(data.hashtags && data.hashtags.length > 0);
    } catch (err) {
      console.error('Failed to fetch hashtag suggestions:', err);
      setShowSuggestions(false);
    }
  };

  // Fetch mention suggestions
  const fetchMentionSuggestions = async (query) => {
    try {
      const response = await fetchWithRetry(
        `${API_BASE_URL}/api/users/search?q=${encodeURIComponent(query)}&limit=5`,
        { credentials: 'include' },
        'fetch'
      );
      const data = await response.json();
      setMentionSuggestions(data.users || []);
      setShowSuggestions(data.users && data.users.length > 0);
    } catch (err) {
      console.error('Failed to fetch mention suggestions:', err);
      setShowSuggestions(false);
    }
  };

  // Insert selected hashtag
  const insertHashtag = (tag) => {
    const cursorPos = textareaRef.current.selectionStart;
    const textBeforeCursor = content.substring(0, cursorPos);
    const textAfterCursor = content.substring(cursorPos);
    
    // Find the start of the current hashtag
    const hashtagStart = textBeforeCursor.lastIndexOf('#');
    const newContent = 
      content.substring(0, hashtagStart) + 
      `#${tag} ` + 
      textAfterCursor;
    
    setContent(newContent);
    setShowSuggestions(false);
    setCurrentQuery('');
    setSuggestionType('');
    
    // Focus back on textarea
    setTimeout(() => {
      textareaRef.current.focus();
      const newCursorPos = hashtagStart + tag.length + 2;
      textareaRef.current.setSelectionRange(newCursorPos, newCursorPos);
    }, 0);
  };

  // Insert selected mention
  const insertMention = (username) => {
    const cursorPos = textareaRef.current.selectionStart;
    const textBeforeCursor = content.substring(0, cursorPos);
    const textAfterCursor = content.substring(cursorPos);
    
    // Find the start of the current mention
    const mentionStart = textBeforeCursor.lastIndexOf('@');
    const newContent = 
      content.substring(0, mentionStart) + 
      `@${username} ` + 
      textAfterCursor;
    
    setContent(newContent);
    setShowSuggestions(false);
    setCurrentQuery('');
    setSuggestionType('');
    
    // Focus back on textarea
    setTimeout(() => {
      textareaRef.current.focus();
      const newCursorPos = mentionStart + username.length + 2;
      textareaRef.current.setSelectionRange(newCursorPos, newCursorPos);
    }, 0);
  };

  const handleVideoSelect = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    // Validate file type
    const validTypes = ['video/mp4', 'video/quicktime', 'video/webm'];
    if (!validTypes.includes(file.type)) {
      setError('Please select a valid video file (MP4, MOV, or WebM)');
      return;
    }

    // Validate file size (max 100MB)
    const maxSize = 100 * 1024 * 1024;
    if (file.size > maxSize) {
      setError('Video file is too large (max 100MB)');
      return;
    }

    setVideo(file);
    setVideoPreview(URL.createObjectURL(file));
    setError('');
  };

  const handleRemoveVideo = () => {
    if (videoPreview) {
      URL.revokeObjectURL(videoPreview);
    }
    setVideo(null);
    setVideoPreview(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!content.trim() && !video) {
      setError('Please enter some text or select a video');
      return;
    }

    if (content.length > MAX_CHARS) {
      setError(`Post is too long (max ${MAX_CHARS} characters)`);
      return;
    }

    setUploading(true);
    setError('');
    setUploadProgress('');

    try {
      let videoId = null;

      // Upload video first if present
      if (video) {
        setUploadProgress('Uploading video...');
        
        const videoResponse = await uploadFile(
          `${API_BASE_URL}/api/media/video`,
          video,
          { fieldName: 'video' },
          null,
          (attempt, maxRetries) => {
            setUploadProgress(`Upload failed. Retrying (${attempt}/${maxRetries})...`);
          }
        );

        const videoData = await videoResponse.json();
        videoId = videoData.video_id;
        setUploadProgress('Video uploaded successfully');
      }

      // Create post
      setUploadProgress('Creating post...');
      const postData = {
        content: content.trim(),
      };
      
      if (videoId) {
        postData.video_id = videoId;
      }

      const response = await fetchWithRetry(
        `${API_BASE_URL}/api/posts`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          credentials: 'include',
          body: JSON.stringify(postData),
        },
        'mutation',
        (attempt, maxRetries) => {
          setUploadProgress(`Post creation failed. Retrying (${attempt}/${maxRetries})...`);
        }
      );

      const newPost = await response.json();
      
      // Reset form
      setContent('');
      handleRemoveVideo();
      setUploadProgress('');
      
      if (onPostCreated) {
        onPostCreated(newPost);
      }
      
      if (onClose) {
        onClose();
      }
    } catch (err) {
      setError(getUserFriendlyError(err));
      setUploadProgress('');
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="compose-container">
      <div className="compose-header">
        <h2>Create Post</h2>
        {onClose && (
          <button className="close-button" onClick={onClose}>✕</button>
        )}
      </div>

      {error && <div className="error-message">{error}</div>}
      {uploadProgress && <div className="upload-progress">{uploadProgress}</div>}

      <form onSubmit={handleSubmit} className="compose-form">
        <div className="textarea-container">
          <textarea
            ref={textareaRef}
            value={content}
            onChange={handleContentChange}
            placeholder="What's happening? Use #hashtags and @mentions"
            maxLength={MAX_CHARS}
            disabled={uploading}
          />
          
          {showSuggestions && suggestionType === 'hashtag' && hashtagSuggestions.length > 0 && (
            <div className="autocomplete-suggestions">
              {hashtagSuggestions.map((hashtag) => (
                <button
                  key={hashtag.tag}
                  type="button"
                  className="suggestion-item"
                  onClick={() => insertHashtag(hashtag.tag)}
                >
                  <span className="suggestion-icon">#</span>
                  <span className="suggestion-text">{hashtag.tag}</span>
                  {hashtag.use_count > 0 && (
                    <span className="suggestion-count">{hashtag.use_count}</span>
                  )}
                </button>
              ))}
            </div>
          )}
          
          {showSuggestions && suggestionType === 'mention' && mentionSuggestions.length > 0 && (
            <div className="autocomplete-suggestions">
              {mentionSuggestions.map((user) => (
                <button
                  key={user.id}
                  type="button"
                  className="suggestion-item"
                  onClick={() => insertMention(user.username)}
                >
                  <span className="suggestion-icon">@</span>
                  <span className="suggestion-text">{user.username}</span>
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="char-counter" style={{ 
          color: remainingChars < 20 ? 'var(--error-color)' : 'var(--text-secondary)' 
        }}>
          {remainingChars} characters remaining
        </div>

        {videoPreview && (
          <div className="video-preview">
            <video src={videoPreview} controls />
            <button 
              type="button"
              className="remove-video"
              onClick={handleRemoveVideo}
              disabled={uploading}
            >
              Remove video
            </button>
          </div>
        )}

        <div className="compose-actions">
          <input
            ref={fileInputRef}
            type="file"
            accept="video/mp4,video/quicktime,video/webm"
            onChange={handleVideoSelect}
            style={{ display: 'none' }}
            disabled={uploading}
          />
          
          <button
            type="button"
            className="secondary"
            onClick={() => fileInputRef.current?.click()}
            disabled={uploading || !!video}
          >
            📹 {video ? 'Video selected' : 'Add video'}
          </button>

          <button 
            type="submit" 
            className="primary"
            disabled={uploading || (!content.trim() && !video)}
          >
            {uploading ? 'Posting...' : 'Post'}
          </button>
        </div>
      </form>
    </div>
  );
}

export default Compose;
