import { useState } from 'react';
import './UserCard.css';

function UserCard({ user, onRoleToggle, onDelete, onProfileUpdate, formatDate, getAvatarUrl, currentUserId }) {
  const [isEditing, setIsEditing] = useState(false);
  const [editForm, setEditForm] = useState({
    display_name: user.display_name || '',
    hobbies: user.hobbies || '',
    patrol: user.patrol || ''
  });
  const [saving, setSaving] = useState(false);

  const avatarUrl = getAvatarUrl(user);
  const isCurrentUser = user.id === currentUserId;

  const patrols = ['Panther', 'Cobra', 'Buffalo', 'Wolves', 'Young Leader', 'Leader'];

  const handleSave = async () => {
    setSaving(true);
    await onProfileUpdate(user.id, editForm);
    setSaving(false);
    setIsEditing(false);
  };

  const handleCancel = () => {
    setEditForm({
      display_name: user.display_name || '',
      hobbies: user.hobbies || '',
      patrol: user.patrol || ''
    });
    setIsEditing(false);
  };
  
  return (
    <div className="user-card">
      {avatarUrl ? (
        <img 
          src={avatarUrl} 
          alt={user.username} 
          className="user-avatar" 
        />
      ) : (
        <div className="user-avatar avatar-placeholder">
          {user.username?.charAt(0).toUpperCase()}
        </div>
      )}
      
      <div className="user-info">
        <h3>{user.display_name || user.username}</h3>
        {user.display_name && <p className="username-handle">@{user.username}</p>}
        <p className="join-date">Joined: {formatDate(user.created_at)}</p>
        {!isEditing && (
          <>
            {user.patrol && <p className="user-detail"><strong>Patrol:</strong> {user.patrol}</p>}
            {user.hobbies && <p className="user-detail"><strong>Hobbies:</strong> {user.hobbies}</p>}
          </>
        )}
        {isEditing && (
          <div className="edit-form">
            <div className="form-field">
              <label>Display Name:</label>
              <input
                type="text"
                value={editForm.display_name}
                onChange={(e) => setEditForm({...editForm, display_name: e.target.value})}
                placeholder={user.username}
              />
            </div>
            <div className="form-field">
              <label>Patrol:</label>
              <select
                value={editForm.patrol}
                onChange={(e) => setEditForm({...editForm, patrol: e.target.value})}
              >
                <option value="">None</option>
                {patrols.map(p => (
                  <option key={p} value={p}>{p}</option>
                ))}
              </select>
            </div>
            <div className="form-field">
              <label>Hobbies:</label>
              <textarea
                value={editForm.hobbies}
                onChange={(e) => setEditForm({...editForm, hobbies: e.target.value})}
                placeholder="Enter hobbies..."
                rows={2}
              />
            </div>
          </div>
        )}
      </div>
      
      <div className="user-role">
        <span className={`role-badge ${user.role}`}>{user.role}</span>
        <div className="user-actions">
          {isEditing ? (
            <>
              <button 
                onClick={handleSave} 
                className="save-btn"
                disabled={saving}
              >
                {saving ? 'Saving...' : 'Save'}
              </button>
              <button 
                onClick={handleCancel} 
                className="cancel-btn"
                disabled={saving}
              >
                Cancel
              </button>
            </>
          ) : (
            <>
              <button 
                onClick={() => setIsEditing(true)} 
                className="edit-btn"
              >
                Edit Profile
              </button>
              <button 
                onClick={() => onRoleToggle(user.id, user.role)} 
                className="role-toggle-btn"
              >
                Toggle Role
              </button>
              {!isCurrentUser && (
                <button 
                  onClick={() => onDelete(user.id, user.username)} 
                  className="delete-btn"
                  title="Delete user"
                >
                  Delete
                </button>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}

export default UserCard;
