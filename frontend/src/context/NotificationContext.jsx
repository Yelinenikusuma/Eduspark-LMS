import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react';
import api, { getWsUrl } from '../services/api';
import { useAuth } from './AuthContext';
import { useToast } from './ToastContext';

const NotificationContext = createContext(null);

export const NotificationProvider = ({ children }) => {
  const { token, isAuthenticated } = useAuth();
  const toast = useToast();
  const [items, setItems] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const wsRef = useRef(null);

  const fetchNotifications = useCallback(async () => {
    if (!isAuthenticated) return;
    try {
      const { data } = await api.get('/notifications');
      setItems(data.items || []);
      setUnreadCount(data.unread_count || 0);
    } catch {
      // Silently ignore during initial transitions
    }
  }, [isAuthenticated]);

  useEffect(() => {
    if (!isAuthenticated || !token) {
      setItems([]);
      setUnreadCount(0);
      return;
    }
    fetchNotifications();

    let ws;
    try {
      ws = new WebSocket(getWsUrl(token));
      wsRef.current = ws;
      ws.onmessage = (evt) => {
        try {
          const msg = JSON.parse(evt.data);
          if (msg.type === 'notification' && msg.data) {
            setItems((prev) => [msg.data, ...prev]);
            setUnreadCount((c) => c + 1);
            toast?.info(`${msg.data.title}: ${msg.data.message}`);
          }
        } catch {
          // ignore malformed frames
        }
      };
    } catch {
      // WebSocket fallback to polling on refresh
    }

    const interval = setInterval(fetchNotifications, 45000);
    return () => {
      clearInterval(interval);
      if (ws && ws.readyState <= 1) ws.close();
    };
  }, [isAuthenticated, token, fetchNotifications]);

  const markRead = async (id) => {
    try {
      await api.put(`/notifications/${id}/read`);
      setItems((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
      setUnreadCount((c) => Math.max(0, c - 1));
    } catch {
      // ignore
    }
  };

  const markAllRead = async () => {
    try {
      await api.put('/notifications/read-all');
      setItems((prev) => prev.map((n) => ({ ...n, is_read: true })));
      setUnreadCount(0);
    } catch {
      // ignore
    }
  };

  return (
    <NotificationContext.Provider
      value={{ items, unreadCount, fetchNotifications, markRead, markAllRead }}
    >
      {children}
    </NotificationContext.Provider>
  );
};

export const useNotifications = () => useContext(NotificationContext);
