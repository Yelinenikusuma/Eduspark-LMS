import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import api from '../services/api';

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
  const [token, setToken] = useState(() => localStorage.getItem('eduspark_token'));
  const [user, setUser] = useState(() => {
    try {
      const raw = localStorage.getItem('eduspark_user');
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  });
  const [loading, setLoading] = useState(Boolean(localStorage.getItem('eduspark_token')));

  const refreshUser = useCallback(async () => {
    const t = localStorage.getItem('eduspark_token');
    if (!t) {
      setUser(null);
      setLoading(false);
      return null;
    }
    try {
      const { data } = await api.get('/auth/me');
      setUser(data);
      localStorage.setItem('eduspark_user', JSON.stringify(data));
      return data;
    } catch {
      localStorage.removeItem('eduspark_token');
      localStorage.removeItem('eduspark_user');
      setToken(null);
      setUser(null);
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  const login = async (email, password) => {
    const { data } = await api.post('/auth/login', { email, password });
    localStorage.setItem('eduspark_token', data.access_token);
    localStorage.setItem('eduspark_user', JSON.stringify(data.user));
    setToken(data.access_token);
    setUser(data.user);
    return data.user;
  };

  const logout = async () => {
    try {
      if (localStorage.getItem('eduspark_token')) {
        await api.post('/auth/logout');
      }
    } catch {
      // Ignore logout network error and clear local session
    } finally {
      localStorage.removeItem('eduspark_token');
      localStorage.removeItem('eduspark_user');
      setToken(null);
      setUser(null);
    }
  };

  const homePathForRole = (role) => {
    if (role === 'super_admin') return '/admin';
    if (role === 'teacher') return '/teacher';
    if (role === 'student') return '/student';
    return '/login';
  };

  return (
    <AuthContext.Provider
      value={{
        token,
        user,
        loading,
        isAuthenticated: Boolean(token && user),
        login,
        logout,
        refreshUser,
        homePathForRole,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
