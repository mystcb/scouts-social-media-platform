import { io } from 'socket.io-client';

class WebSocketService {
  constructor() {
    this.socket = null;
    this.connected = false;
    this.reconnectAttempts = 0;
    this.maxReconnectAttempts = 10;
    this.baseReconnectDelay = 1000; // 1 second
    this.listeners = new Map();
    this.connectionStatusListeners = new Set();
  }

  connect(apiBaseUrl) {
    if (this.socket) {
      return;
    }

    // Extract WebSocket URL from API base URL
    const wsUrl = apiBaseUrl.replace(/^http/, 'ws');

    this.socket = io(wsUrl, {
      withCredentials: true,
      transports: ['websocket', 'polling'],
      reconnection: true,
      reconnectionDelay: this.baseReconnectDelay,
      reconnectionDelayMax: 10000,
      reconnectionAttempts: this.maxReconnectAttempts,
    });

    this.setupEventHandlers();
  }

  setupEventHandlers() {
    // Connection events
    this.socket.on('connect', () => {
      console.log('WebSocket connected');
      this.connected = true;
      this.reconnectAttempts = 0;
      this.notifyConnectionStatus('connected');
      
      // Authenticate after connection
      this.authenticate();
    });

    this.socket.on('disconnect', (reason) => {
      console.log('WebSocket disconnected:', reason);
      this.connected = false;
      this.notifyConnectionStatus('disconnected');
    });

    this.socket.on('connect_error', (error) => {
      console.error('WebSocket connection error:', error);
      this.reconnectAttempts++;
      this.notifyConnectionStatus('error');
    });

    this.socket.on('reconnect', (attemptNumber) => {
      console.log('WebSocket reconnected after', attemptNumber, 'attempts');
      this.reconnectAttempts = 0;
      this.notifyConnectionStatus('reconnected');
      
      // Re-authenticate after reconnection
      this.authenticate();
    });

    this.socket.on('reconnect_attempt', (attemptNumber) => {
      console.log('WebSocket reconnection attempt', attemptNumber);
      this.notifyConnectionStatus('reconnecting');
    });

    this.socket.on('reconnect_failed', () => {
      console.error('WebSocket reconnection failed');
      this.notifyConnectionStatus('failed');
    });

    // Authentication events
    this.socket.on('authenticated', (data) => {
      console.log('WebSocket authenticated:', data);
      // Subscribe to feed after authentication
      this.socket.emit('subscribe_feed');
    });

    this.socket.on('subscribed', (data) => {
      console.log('Subscribed to:', data.room);
    });

    this.socket.on('auth_error', (data) => {
      console.error('WebSocket authentication error:', data.message);
    });

    // Real-time event listeners
    this.socket.on('new_post', (data) => {
      console.log('New post received:', data);
      this.notifyListeners('new_post', data);
    });

    this.socket.on('new_reply', (data) => {
      console.log('New reply received:', data);
      this.notifyListeners('new_reply', data);
    });

    this.socket.on('like_update', (data) => {
      console.log('Like update received:', data);
      this.notifyListeners('like_update', data);
    });
  }

  // Authenticate with the server using session cookie
  authenticate() {
    if (this.socket && this.socket.connected) {
      // Socket.IO automatically sends cookies with the connection
      // The Flask session cookie will be included
      // We just need to signal that we want to authenticate
      // The server will extract the session_id from the Flask session cookie
      this.socket.emit('authenticate', { session_id: 'session' });
    }
  }

  // Extract session ID from cookies (not used, kept for reference)
  getSessionIdFromCookie() {
    // The session is managed by Flask via HTTP-only cookies
    // Socket.IO will automatically send cookies with the connection
    return 'session';
  }

  // Subscribe to real-time events
  on(event, callback) {
    if (!this.listeners.has(event)) {
      this.listeners.set(event, new Set());
    }
    this.listeners.get(event).add(callback);

    // Return unsubscribe function
    return () => {
      const eventListeners = this.listeners.get(event);
      if (eventListeners) {
        eventListeners.delete(callback);
      }
    };
  }

  // Subscribe to connection status changes
  onConnectionStatus(callback) {
    this.connectionStatusListeners.add(callback);

    // Return unsubscribe function
    return () => {
      this.connectionStatusListeners.delete(callback);
    };
  }

  // Notify all listeners for a specific event
  notifyListeners(event, data) {
    const eventListeners = this.listeners.get(event);
    if (eventListeners) {
      eventListeners.forEach(callback => {
        try {
          callback(data);
        } catch (error) {
          console.error(`Error in ${event} listener:`, error);
        }
      });
    }
  }

  // Notify connection status listeners
  notifyConnectionStatus(status) {
    this.connectionStatusListeners.forEach(callback => {
      try {
        callback(status);
      } catch (error) {
        console.error('Error in connection status listener:', error);
      }
    });
  }

  // Disconnect and cleanup
  disconnect() {
    if (this.socket) {
      this.socket.disconnect();
      this.socket = null;
      this.connected = false;
      this.listeners.clear();
      this.connectionStatusListeners.clear();
    }
  }

  // Check if connected
  isConnected() {
    return this.connected && this.socket?.connected;
  }
}

// Export singleton instance
export const websocketService = new WebSocketService();
export default websocketService;
