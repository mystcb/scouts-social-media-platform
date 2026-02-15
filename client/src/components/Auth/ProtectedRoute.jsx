import { Navigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import './Auth.css';

function ProtectedRoute({ children, requireLeader }) {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="loading">
        <div className="spinner"></div>
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/auth" replace />;
  }

  // Debug logging
  console.log('ProtectedRoute - requireLeader:', requireLeader);
  console.log('ProtectedRoute - requireLeader type:', typeof requireLeader);
  console.log('ProtectedRoute - user:', user);
  console.log('ProtectedRoute - user.role:', user.role);

  if (requireLeader === true && user.role !== 'leader') {
    return (
      <div className="access-denied">
        <h2>Access Denied</h2>
        <p>You do not have permission to access this page. Leader role is required.</p>
        <p>Your current role: {user.role || 'undefined'}</p>
      </div>
    );
  }

  return children;
}

export default ProtectedRoute;
