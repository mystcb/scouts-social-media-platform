import { Routes, Route, Navigate, useNavigate } from 'react-router-dom';
import { useState, useEffect } from 'react';
import { AuthProvider, useAuth } from './context/AuthContext';
import { WebSocketProvider, useWebSocket } from './context/WebSocketContext';
import AuthView from './components/Auth/AuthView';
import ProtectedRoute from './components/Auth/ProtectedRoute';
import Feed from './components/Feed/Feed';
import Profile from './components/Profile/Profile';
import UserProfile from './components/UserProfile/UserProfile';
import Compose from './components/Compose/Compose';
import HashtagFeed from './components/HashtagFeed/HashtagFeed';
import AdminInterface from './components/AdminInterface/AdminInterface';
import ThemeToggle from './components/ThemeToggle/ThemeToggle';
import './App.css';

// Admin interface with role-based access control
function AppContent() {
  const { user, logout, loading } = useAuth();
  const { connectionStatus } = useWebSocket();
  const navigate = useNavigate();
  const [showCompose, setShowCompose] = useState(false);
  const [isServerOnline, setIsServerOnline] = useState(true);
  const [checkingServer, setCheckingServer] = useState(false);
  const [orientation, setOrientation] = useState(
    window.innerWidth > window.innerHeight ? 'landscape' : 'portrait'
  );
  const [theme, setTheme] = useState(() => {
    return localStorage.getItem('theme') || 'light';
  });

  // Debug: Log current path
  useEffect(() => {
    console.log('Current window.location.pathname:', window.location.pathname);
  }, []);

  // Listen for theme changes
  useEffect(() => {
    const handleThemeChange = () => {
      setTheme(localStorage.getItem('theme') || 'light');
    };
    
    // Check theme on mount and when storage changes
    handleThemeChange();
    window.addEventListener('storage', handleThemeChange);
    
    // Also check periodically in case theme changes in same window
    const interval = setInterval(handleThemeChange, 100);
    
    return () => {
      window.removeEventListener('storage', handleThemeChange);
      clearInterval(interval);
    };
  }, []);

  // Handle orientation changes globally
  useEffect(() => {
    const handleOrientationChange = () => {
      const newOrientation = window.innerWidth > window.innerHeight ? 'landscape' : 'portrait';
      setOrientation(newOrientation);
      
      // Add orientation class to body for global styling
      document.body.classList.remove('portrait', 'landscape');
      document.body.classList.add(newOrientation);
    };

    // Set initial orientation
    handleOrientationChange();

    window.addEventListener('resize', handleOrientationChange);
    window.addEventListener('orientationchange', handleOrientationChange);

    return () => {
      window.removeEventListener('resize', handleOrientationChange);
      window.removeEventListener('orientationchange', handleOrientationChange);
    };
  }, []);

  // Monitor server availability
  useEffect(() => {
    if (!user) return; // Only check when user is logged in

    const checkServerHealth = async () => {
      try {
        setCheckingServer(true);
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 10000); // 10 second timeout for mobile

        // Use simple health endpoint that doesn't require auth
        const response = await fetch(`${import.meta.env.VITE_API_URL || `${window.location.protocol}//${window.location.host}`}/api/health`, {
          signal: controller.signal,
        });

        clearTimeout(timeoutId);
        setIsServerOnline(response.ok);
      } catch (error) {
        // Don't immediately mark as offline on first error - could be temporary
        console.warn('Health check failed:', error.message);
        // Only mark offline if it's not a timeout
        if (error.name !== 'AbortError') {
          setIsServerOnline(false);
        }
      } finally {
        setCheckingServer(false);
      }
    };

    // Initial check with delay to allow page to settle
    const initialTimeout = setTimeout(checkServerHealth, 1000);

    // Check every 30 seconds
    const intervalId = setInterval(checkServerHealth, 30000);

    return () => {
      clearTimeout(initialTimeout);
      clearInterval(intervalId);
    };
  }, [user]);

  // Monitor WebSocket connection status for offline detection
  useEffect(() => {
    if (!user) return;

    // Only mark as offline if WebSocket has completely failed after multiple attempts
    if (connectionStatus === 'failed') {
      setIsServerOnline(false);
    } else if (connectionStatus === 'connected' || connectionStatus === 'reconnected') {
      setIsServerOnline(true);
    }
    // Don't immediately mark offline on 'error' or 'reconnecting' - give it time
  }, [connectionStatus, user]);

  // Handle online/offline events
  useEffect(() => {
    const handleOnline = () => {
      console.log('Browser detected online');
      setIsServerOnline(true);
    };

    const handleOffline = () => {
      console.log('Browser detected offline');
      setIsServerOnline(false);
    };

    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);

    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, []);

  const handleLogout = async () => {
    await logout();
    navigate('/auth');
  };

  const handlePostCreated = () => {
    setShowCompose(false);
    window.location.reload(); // Refresh to show new post
  };

  const getConnectionStatusIcon = () => {
    switch (connectionStatus) {
      case 'connected':
      case 'reconnected':
        return '🟢';
      case 'reconnecting':
        return '🟡';
      case 'disconnected':
      case 'error':
      case 'failed':
        return '🔴';
      default:
        return '⚪';
    }
  };

  const getConnectionStatusText = () => {
    switch (connectionStatus) {
      case 'connected':
        return 'Connected';
      case 'reconnected':
        return 'Reconnected';
      case 'reconnecting':
        return 'Reconnecting...';
      case 'disconnected':
        return 'Disconnected';
      case 'error':
        return 'Connection Error';
      case 'failed':
        return 'Connection Failed';
      default:
        return 'Unknown';
    }
  };

  if (loading) {
    return (
      <div className="loading">
        <div className="spinner"></div>
      </div>
    );
  }

  if (!user) {
    return (
      <Routes>
        <Route path="/auth" element={<AuthView />} />
        <Route path="*" element={<Navigate to="/auth" replace />} />
      </Routes>
    );
  }

  return (
    <>
      <div className={`app ${orientation}`}>
        {/* Offline banner */}
        {!isServerOnline && user && (
          <div className="offline-banner">
            <span className="offline-icon">⚠️</span>
            <span className="offline-text">
              {checkingServer ? 'Checking connection...' : 'Server unavailable. Reconnecting...'}
            </span>
          </div>
        )}

        <header className="header">
          <div className="header-logo">
            <img src="/scouts-logo.svg" alt="Scouts" className="logo" />
          </div>
          <div className="connection-status" title={getConnectionStatusText()}>
            {getConnectionStatusIcon()}
          </div>
          <nav className="nav">
            <button onClick={() => navigate('/')} className="secondary" aria-label="Feed">
              🏠
            </button>
            <button onClick={() => navigate('/profile')} className="secondary" aria-label="Profile">
              👤
            </button>
            <ThemeToggle inline={true} />
            <button onClick={handleLogout} className="secondary" aria-label="Logout">
              🚪
            </button>
          </nav>
        </header>

        <main className="main-content">
          <Routes>
            <Route
              path="/admin"
              element={
                <ProtectedRoute requireLeader={true}>
                  <AdminInterface />
                </ProtectedRoute>
              }
            />
            <Route
              path="/"
              element={
                <ProtectedRoute>
                  <Feed />
                </ProtectedRoute>
              }
            />
            <Route
              path="/profile"
              element={
                <ProtectedRoute>
                  <Profile />
                </ProtectedRoute>
              }
            />
            <Route
              path="/user/:userId"
              element={
                <ProtectedRoute>
                  <UserProfile />
                </ProtectedRoute>
              }
            />
            <Route
              path="/hashtag/:tag"
              element={
                <ProtectedRoute>
                  <HashtagFeed />
                </ProtectedRoute>
              }
            />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>

        {/* Floating compose button */}
        <button
          className="compose-fab"
          onClick={() => setShowCompose(true)}
          aria-label="Create post"
        >
          ✏️
        </button>
      </div>

      {/* Compose modal */}
      {showCompose && (
        <div className="compose-modal" onClick={() => setShowCompose(false)}>
          <div onClick={(e) => e.stopPropagation()}>
            <Compose
              onPostCreated={handlePostCreated}
              onClose={() => setShowCompose(false)}
            />
          </div>
        </div>
      )}
    </>
  );
}

function App() {
  return (
    <AuthProvider>
      <WebSocketProvider>
        <AppContent />
      </WebSocketProvider>
    </AuthProvider>
  );
}

export default App;
