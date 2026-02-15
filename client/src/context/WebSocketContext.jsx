import { createContext, useContext, useEffect, useState } from 'react';
import { useAuth } from './AuthContext';
import websocketService from '../services/websocket';

const WebSocketContext = createContext(null);

export const useWebSocket = () => {
  const context = useContext(WebSocketContext);
  if (!context) {
    throw new Error('useWebSocket must be used within WebSocketProvider');
  }
  return context;
};

export const WebSocketProvider = ({ children }) => {
  const { user, API_BASE_URL } = useAuth();
  const [connectionStatus, setConnectionStatus] = useState('disconnected');

  useEffect(() => {
    // Only connect if user is authenticated
    if (user && API_BASE_URL) {
      websocketService.connect(API_BASE_URL);

      // Subscribe to connection status changes
      const unsubscribe = websocketService.onConnectionStatus((status) => {
        setConnectionStatus(status);
      });

      return () => {
        unsubscribe();
      };
    } else {
      // Disconnect if user logs out
      websocketService.disconnect();
      setConnectionStatus('disconnected');
    }
  }, [user, API_BASE_URL]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      websocketService.disconnect();
    };
  }, []);

  const value = {
    connectionStatus,
    isConnected: websocketService.isConnected(),
    on: websocketService.on.bind(websocketService),
  };

  return (
    <WebSocketContext.Provider value={value}>
      {children}
    </WebSocketContext.Provider>
  );
};
