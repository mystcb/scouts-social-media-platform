import { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import { fetchWithRetry, getUserFriendlyError } from '../../utils/api';
import UserCard from './UserCard';
import './AdminInterface.css';

function AdminInterface() {
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const { API_BASE_URL, user } = useAuth();

  useEffect(() => {
    fetchUsers();
  }, []);

  const fetchUsers = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const response = await fetchWithRetry(
        `${API_BASE_URL}/api/admin/users`,
        { credentials: 'include' },
        'fetch'
      );

      const data = await response.json();
      setUsers(data.users || []);
    } catch (err) {
      setError(getUserFriendlyError(err));
    } finally {
      setLoading(false);
    }
  };

  const handleRoleToggle = async (userId, currentRole) => {
    const newRole = currentRole === 'scout' ? 'leader' : 'scout';
    
    try {
      const response = await fetchWithRetry(
        `${API_BASE_URL}/api/admin/users/${userId}/role`,
        {
          method: 'PUT',
          credentials: 'include',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({ role: newRole }),
        },
        'mutation'
      );

      const data = await response.json();
      
      if (data.success) {
        // Update local state
        setUsers(prev =>
          prev.map(u =>
            u.id === userId ? { ...u, role: newRole } : u
          )
        );
      } else {
        setError(data.error || 'Failed to update role');
      }
    } catch (err) {
      setError(getUserFriendlyError(err));
    }
  };

  const handleDeleteUser = async (userId, username) => {
    // Confirmation dialog
    const confirmed = window.confirm(
      `Are you sure you want to delete user "${username}"?\n\n` +
      `This will permanently delete:\n` +
      `• The user account\n` +
      `• All their posts\n` +
      `• All their likes\n` +
      `• All their sessions\n\n` +
      `This action cannot be undone.`
    );

    if (!confirmed) {
      return;
    }

    try {
      const response = await fetchWithRetry(
        `${API_BASE_URL}/api/admin/users/${userId}`,
        {
          method: 'DELETE',
          credentials: 'include',
        },
        'mutation'
      );

      const data = await response.json();
      
      if (data.success) {
        // Remove user from local state
        setUsers(prev => prev.filter(u => u.id !== userId));
      } else {
        setError(data.error || 'Failed to delete user');
      }
    } catch (err) {
      setError(getUserFriendlyError(err));
    }
  };

  const handleProfileUpdate = async (userId, profileData) => {
    try {
      const response = await fetchWithRetry(
        `${API_BASE_URL}/api/users/${userId}`,
        {
          method: 'PUT',
          credentials: 'include',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify(profileData),
        },
        'mutation'
      );

      const data = await response.json();
      
      if (data.user) {
        // Update local state
        setUsers(prev =>
          prev.map(u =>
            u.id === userId ? { ...u, ...profileData } : u
          )
        );
      } else {
        setError(data.error || 'Failed to update profile');
      }
    } catch (err) {
      setError(getUserFriendlyError(err));
    }
  };

  const formatDate = (timestamp) => {
    const date = new Date(timestamp * 1000);
    return date.toLocaleDateString('en-GB', {
      day: 'numeric',
      month: 'short',
      year: 'numeric'
    });
  };

  const getAvatarUrl = (user) => {
    if (user.avatar_path) {
      // Avatar path already includes the full path from the server
      return `${API_BASE_URL}${user.avatar_path.startsWith('/') ? user.avatar_path : `/${user.avatar_path}`}`;
    }
    // Return null for placeholder rendering
    return null;
  };

  if (loading) {
    return (
      <div className="admin-interface">
        <div className="loading">
          <div className="spinner"></div>
        </div>
      </div>
    );
  }

  return (
    <div className="admin-interface">
      <header className="admin-header">
        <h1>User Management</h1>
      </header>

      {error && (
        <div className="error-message">
          {error}
          <button onClick={() => setError(null)} className="dismiss-error">×</button>
        </div>
      )}

      <div className="user-list">
        {users.map(u => (
          <UserCard
            key={u.id}
            user={u}
            onRoleToggle={handleRoleToggle}
            onDelete={handleDeleteUser}
            onProfileUpdate={handleProfileUpdate}
            formatDate={formatDate}
            getAvatarUrl={getAvatarUrl}
            currentUserId={user?.id}
          />
        ))}
      </div>
    </div>
  );
}

export default AdminInterface;
