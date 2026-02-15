import { useState, useEffect, useRef } from 'react';
import { useAuth } from '../../context/AuthContext';
import { fetchWithRetry, getUserFriendlyError } from '../../utils/api';
import './Profile.css';

function Profile() {
  const { user, API_BASE_URL } = useAuth();
  const [profile, setProfile] = useState({
    display_name: '',
    hobbies: '',
    patrol: '',
    avatar_path: ''
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [uploadingAvatar, setUploadingAvatar] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(false);
  const fileInputRef = useRef(null);
  const cameraInputRef = useRef(null);

  const patrols = ['Panther', 'Cobra', 'Buffalo', 'Wolves', 'Young Leader', 'Leader'];

  useEffect(() => {
    if (user) {
      fetchProfile();
    }
  }, [user]);

  const fetchProfile = async () => {
    try {
      setLoading(true);
      const response = await fetchWithRetry(
        `${API_BASE_URL}/api/users/${user.id}`,
        { credentials: 'include' },
        'fetch'
      );

      const data = await response.json();
      if (data.user) {
        setProfile({
          display_name: data.user.display_name || '',
          hobbies: data.user.hobbies || '',
          patrol: data.user.patrol || '',
          avatar_path: data.user.avatar_path || ''
        });
      }
    } catch (err) {
      setError(getUserFriendlyError(err));
    } finally {
      setLoading(false);
    }
  };

  const handleAvatarUpload = async (file, source) => {
    if (!file) return;

    setUploadingAvatar(true);
    setError(null);

    try {
      const formData = new FormData();
      formData.append('avatar', file);
      formData.append('source', source);

      const response = await fetch(`${API_BASE_URL}/api/users/${user.id}/avatar`, {
        method: 'POST',
        credentials: 'include',
        body: formData,
      });

      const data = await response.json();

      if (response.ok && data.avatar_path) {
        setProfile(prev => ({ ...prev, avatar_path: data.avatar_path }));
        setSuccess(true);
        setTimeout(() => setSuccess(false), 3000);
        // Reload to update avatar in header
        window.location.reload();
      } else {
        setError(data.error?.message || 'Failed to upload avatar');
      }
    } catch (err) {
      setError(getUserFriendlyError(err));
    } finally {
      setUploadingAvatar(false);
    }
  };

  const handleFileSelect = (e) => {
    const file = e.target.files[0];
    if (file) {
      handleAvatarUpload(file, 'upload');
    }
  };

  const handleCameraCapture = (e) => {
    const file = e.target.files[0];
    if (file) {
      handleAvatarUpload(file, 'camera');
    }
  };

  const getAvatarUrl = () => {
    if (profile.avatar_path) {
      const path = profile.avatar_path.startsWith('/') ? profile.avatar_path : `/${profile.avatar_path}`;
      return `${API_BASE_URL}${path}`;
    }
    return null;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    setSuccess(false);

    try {
      const response = await fetchWithRetry(
        `${API_BASE_URL}/api/users/${user.id}`,
        {
          method: 'PUT',
          credentials: 'include',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify(profile),
        },
        'mutation'
      );

      const data = await response.json();
      
      if (data.user) {
        setSuccess(true);
        setTimeout(() => setSuccess(false), 3000);
      } else {
        setError(data.error || 'Failed to update profile');
      }
    } catch (err) {
      setError(getUserFriendlyError(err));
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="profile-container">
        <div className="loading">
          <div className="spinner"></div>
        </div>
      </div>
    );
  }

  return (
    <div className="profile-container">
      <header className="profile-header">
        <h1>Edit Profile</h1>
        <p className="profile-subtitle">Customize your profile information</p>
      </header>

      {error && (
        <div className="error-message">
          {error}
          <button onClick={() => setError(null)} className="dismiss-error">×</button>
        </div>
      )}

      {success && (
        <div className="success-message">
          Profile updated successfully!
        </div>
      )}

      <form onSubmit={handleSubmit} className="profile-form">
        <div className="form-section">
          <h2>Avatar</h2>
          
          <div className="avatar-section">
            <div className="current-avatar">
              {getAvatarUrl() ? (
                <img src={getAvatarUrl()} alt={user.username} />
              ) : (
                <div className="avatar-placeholder-profile">
                  {user.username?.charAt(0).toUpperCase()}
                </div>
              )}
            </div>
            
            <div className="avatar-actions">
              <input
                ref={fileInputRef}
                type="file"
                accept="image/*"
                onChange={handleFileSelect}
                style={{ display: 'none' }}
              />
              <input
                ref={cameraInputRef}
                type="file"
                accept="image/*"
                capture="environment"
                onChange={handleCameraCapture}
                style={{ display: 'none' }}
              />
              
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                disabled={uploadingAvatar}
                className="avatar-btn"
              >
                📁 Upload Photo
              </button>
              
              <button
                type="button"
                onClick={() => cameraInputRef.current?.click()}
                disabled={uploadingAvatar}
                className="avatar-btn"
              >
                📷 Take Photo
              </button>
              
              {uploadingAvatar && <span className="uploading-text">Uploading...</span>}
            </div>
          </div>
        </div>

        <div className="form-section">
          <h2>Basic Information</h2>
          
          <div className="form-field">
            <label htmlFor="username">Username</label>
            <input
              id="username"
              type="text"
              value={user.username}
              disabled
              className="disabled-input"
            />
            <span className="field-hint">Your username cannot be changed</span>
          </div>

          <div className="form-field">
            <label htmlFor="display_name">Display Name</label>
            <input
              id="display_name"
              type="text"
              value={profile.display_name}
              onChange={(e) => setProfile({...profile, display_name: e.target.value})}
              placeholder={user.username}
              maxLength={50}
            />
            <span className="field-hint">This will be shown on your posts alongside your username</span>
          </div>
        </div>

        <div className="form-section">
          <h2>Scout Information</h2>
          
          <div className="form-field">
            <label htmlFor="patrol">Patrol</label>
            <select
              id="patrol"
              value={profile.patrol}
              onChange={(e) => setProfile({...profile, patrol: e.target.value})}
            >
              <option value="">Select a patrol...</option>
              {patrols.map(p => (
                <option key={p} value={p}>{p}</option>
              ))}
            </select>
            <span className="field-hint">Your patrol will be displayed on your posts</span>
          </div>

          <div className="form-field">
            <label htmlFor="hobbies">Hobbies & Interests</label>
            <textarea
              id="hobbies"
              value={profile.hobbies}
              onChange={(e) => setProfile({...profile, hobbies: e.target.value})}
              placeholder="Tell us about your hobbies and interests..."
              rows={4}
              maxLength={500}
            />
            <span className="field-hint">{500 - profile.hobbies.length} characters remaining</span>
          </div>
        </div>

        <div className="form-actions">
          <button 
            type="submit" 
            className="save-button"
            disabled={saving}
          >
            {saving ? 'Saving...' : 'Save Changes'}
          </button>
        </div>
      </form>
    </div>
  );
}

export default Profile;
