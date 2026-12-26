import React, { useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  Bell,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  LogOut,
  Menu,
  Search,
  UserCircle2,
  X,
  CheckCheck,
} from 'lucide-react';
import BrandLogo from '../components/BrandLogo';
import { useAuth } from '../context/AuthContext';
import { useNotifications } from '../context/NotificationContext';

/**
 * Reusable, role-themed dashboard shell with collapsible sidebar,
 * global search, live WebSocket notification dropdown, and profile dropdown.
 */
export const PortalShell = ({
  navItems,
  roleLabel,
  theme = 'admin', // admin | teacher | student
  profilePath,
  notificationsPath,
}) => {
  const { user, logout } = useAuth();
  const { items: notifs, unreadCount, markRead, markAllRead } = useNotifications();
  const navigate = useNavigate();

  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');

  const themeClasses = {
    admin: {
      sidebar: 'bg-[#0B1020] border-r border-slate-800 text-slate-100',
      active: 'bg-gradient-to-r from-[#2563EB] to-[#7C3AED] text-white shadow-md',
      idle: 'text-slate-400 hover:bg-slate-800 hover:text-white',
      badge: 'bg-indigo-50 text-indigo-700',
      accentBar: 'from-[#2563EB] via-[#4F46E5] to-[#7C3AED]',
    },
    teacher: {
      sidebar: 'bg-[#0B1020] border-r border-slate-800 text-slate-100',
      active: 'bg-gradient-to-r from-[#2563EB] to-[#7C3AED] text-white shadow-md',
      idle: 'text-slate-400 hover:bg-slate-800 hover:text-white',
      badge: 'bg-blue-50 text-brand-navy',
      accentBar: 'from-[#123B78] via-[#2563EB] to-[#F59A00]',
    },
    student: {
      sidebar: 'bg-[#0B1020] border-r border-slate-800 text-slate-100',
      active: 'bg-gradient-to-r from-[#2563EB] to-[#7C3AED] text-white shadow-md',
      idle: 'text-slate-400 hover:bg-slate-800 hover:text-white',
      badge: 'bg-indigo-50 text-indigo-700',
      accentBar: 'from-[#2563EB] via-[#6366F1] to-[#7C3AED]',
    },
  }[theme];

  const handleSearch = (e) => {
    e.preventDefault();
    if (!searchQuery.trim()) return;
    const match = navItems.find((item) =>
      item.label.toLowerCase().includes(searchQuery.trim().toLowerCase())
    );
    if (match) {
      navigate(match.to);
      setSearchQuery('');
    }
  };

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const renderNav = (onSelect) => (
    <nav className="flex-1 overflow-y-auto scrollbar-thin px-3 py-3 space-y-1">
      {navItems.map((item) => {
        const Icon = item.icon;
        return (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.end}
            onClick={onSelect}
            title={collapsed ? item.label : undefined}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all ${
                isActive ? themeClasses.active : themeClasses.idle
              } ${collapsed ? 'justify-center px-2' : ''}`
            }
          >
            <Icon className="w-[18px] h-[18px] shrink-0" />
            {!collapsed && <span className="truncate">{item.label}</span>}
          </NavLink>
        );
      })}
    </nav>
  );

  return (
    <div className="min-h-screen flex bg-brand-bg">
      {/* Desktop Sidebar */}
      <aside
        className={`hidden lg:flex flex-col shrink-0 transition-all duration-200 sticky top-0 h-screen z-30 ${
          themeClasses.sidebar
        } ${collapsed ? 'w-[76px]' : 'w-64'}`}
      >
        <div className={`px-4 py-4 flex items-center ${collapsed ? 'justify-center' : 'justify-between'} border-b ${theme === 'teacher' ? 'border-slate-100' : 'border-white/10'}`}>
          {!collapsed ? (
            <BrandLogo size="sm" lightBg={theme === 'teacher'} />
          ) : (
            <div className="w-9 h-9 rounded-xl bg-brand-orange text-white font-extrabold flex items-center justify-center text-sm shadow">
              ES
            </div>
          )}
          <button
            onClick={() => setCollapsed((c) => !c)}
            className={`hidden lg:flex p-1.5 rounded-lg transition ${
              theme === 'teacher'
                ? 'text-slate-400 hover:bg-slate-100'
                : 'text-blue-200 hover:bg-white/10'
            }`}
            aria-label="Toggle sidebar"
          >
            {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
          </button>
        </div>

        {!collapsed && (
          <div className="px-4 pt-3 pb-1">
            <span className={`inline-block text-[11px] font-bold uppercase tracking-wider px-2.5 py-1 rounded-full ${themeClasses.badge}`}>
              {roleLabel}
            </span>
          </div>
        )}

        {renderNav()}

        {!collapsed && (
          <div className={`px-4 py-3 border-t text-[11px] ${theme === 'teacher' ? 'border-slate-100 text-slate-400' : 'border-white/10 text-blue-200/75'}`}>
            <p className="font-semibold">EduSpark Platform</p>
            <p>Learn. Grow. Shine.</p>
          </div>
        )}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-brand-dark/50" onClick={() => setMobileOpen(false)} />
          <aside className={`relative w-72 max-w-[85vw] flex flex-col h-full shadow-2xl ${themeClasses.sidebar}`}>
            <div className="px-4 py-4 flex items-center justify-between border-b border-white/10">
              <BrandLogo size="sm" lightBg={theme === 'teacher'} />
              <button onClick={() => setMobileOpen(false)} className="p-1.5 rounded-lg hover:bg-white/10">
                <X className="w-5 h-5" />
              </button>
            </div>
            {renderNav(() => setMobileOpen(false))}
          </aside>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        <div className={`h-1 w-full bg-gradient-to-r ${themeClasses.accentBar}`} />

        {/* Topbar */}
        <header className="sticky top-0 z-20 bg-[#0B1020]/95 backdrop-blur border-b border-slate-800 px-4 sm:px-6 h-16 flex items-center justify-between gap-4 no-print">
          <div className="flex items-center gap-3 flex-1 min-w-0">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-2 rounded-xl text-slate-600 hover:bg-slate-100"
              aria-label="Open menu"
            >
              <Menu className="w-5 h-5" />
            </button>

            <form onSubmit={handleSearch} className="hidden sm:flex items-center relative max-w-md w-full">
              <Search className="w-4 h-4 text-slate-400 absolute left-3.5" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Quick jump to any module..."
                className="w-full pl-10 pr-4 py-2 rounded-xl bg-slate-100/90 border border-transparent focus:bg-white focus:border-brand-navy/30 focus:ring-2 focus:ring-brand-navy/10 text-sm focus:outline-none transition"
              />
            </form>
          </div>

          <div className="flex items-center gap-2 sm:gap-3">
            {/* Notification Bell */}
            <div className="relative">
              <button
                onClick={() => {
                  setNotifOpen((o) => !o);
                  setProfileOpen(false);
                }}
                className="relative p-2 rounded-xl text-slate-600 hover:bg-slate-100 transition"
                aria-label="Notifications"
              >
                <Bell className="w-5 h-5" />
                {unreadCount > 0 && (
                  <span className="absolute -top-0.5 -right-0.5 min-w-[18px] h-[18px] px-1 rounded-full bg-brand-orange text-white text-[10px] font-bold flex items-center justify-center shadow">
                    {unreadCount > 9 ? '9+' : unreadCount}
                  </span>
                )}
              </button>

              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 sm:w-96 bg-white rounded-2xl border border-slate-200 shadow-elevated z-40 overflow-hidden">
                  <div className="px-4 py-3 border-b border-slate-100 flex items-center justify-between">
                    <span className="font-bold text-sm text-brand-text">Notifications</span>
                    {unreadCount > 0 && (
                      <button
                        onClick={markAllRead}
                        className="text-xs font-semibold text-brand-navy hover:underline inline-flex items-center gap-1"
                      >
                        <CheckCheck className="w-3.5 h-3.5" /> Mark all read
                      </button>
                    )}
                  </div>
                  <div className="max-h-80 overflow-y-auto divide-y divide-slate-100">
                    {notifs.length === 0 ? (
                      <p className="py-8 text-center text-sm text-brand-muted">You're all caught up!</p>
                    ) : (
                      notifs.slice(0, 8).map((n) => (
                        <button
                          key={n.id}
                          onClick={() => {
                            if (!n.is_read) markRead(n.id);
                            setNotifOpen(false);
                            if (n.link_url) navigate(n.link_url);
                          }}
                          className={`w-full text-left px-4 py-3 hover:bg-slate-50 transition ${!n.is_read ? 'bg-blue-50/40' : ''}`}
                        >
                          <div className="flex items-start justify-between gap-2">
                            <p className="text-xs font-bold text-brand-text">{n.title}</p>
                            {!n.is_read && <span className="w-2 h-2 rounded-full bg-brand-orange shrink-0 mt-1" />}
                          </div>
                          <p className="text-xs text-brand-muted mt-0.5 line-clamp-2">{n.message}</p>
                        </button>
                      ))
                    )}
                  </div>
                  {notificationsPath && (
                    <button
                      onClick={() => {
                        setNotifOpen(false);
                        navigate(notificationsPath);
                      }}
                      className="w-full py-2.5 text-center text-xs font-semibold text-brand-navy bg-slate-50 hover:bg-slate-100 border-t border-slate-100"
                    >
                      View all notifications
                    </button>
                  )}
                </div>
              )}
            </div>

            {/* Profile Dropdown */}
            <div className="relative">
              <button
                onClick={() => {
                  setProfileOpen((o) => !o);
                  setNotifOpen(false);
                }}
                className="flex items-center gap-2.5 pl-1.5 pr-3 py-1 rounded-xl hover:bg-slate-100 transition"
              >
                <div className="w-8 h-8 rounded-full bg-brand-navy text-white font-bold text-sm flex items-center justify-center">
                  {(user?.full_name || 'U').charAt(0).toUpperCase()}
                </div>
                <div className="hidden md:block text-left">
                  <p className="text-xs font-bold text-brand-text leading-tight">{user?.full_name}</p>
                  <p className="text-[11px] text-brand-muted leading-tight">{roleLabel}</p>
                </div>
                <ChevronDown className="w-4 h-4 text-slate-400" />
              </button>

              {profileOpen && (
                <div className="absolute right-0 mt-2 w-56 bg-white rounded-2xl border border-slate-200 shadow-elevated z-40 p-2">
                  <div className="px-3 py-2 border-b border-slate-100 mb-1">
                    <p className="text-sm font-bold text-brand-text truncate">{user?.full_name}</p>
                    <p className="text-xs text-brand-muted truncate">{user?.email}</p>
                  </div>
                  {profilePath && (
                    <button
                      onClick={() => {
                        setProfileOpen(false);
                        navigate(profilePath);
                      }}
                      className="w-full flex items-center gap-2.5 px-3 py-2 rounded-xl text-sm text-brand-text hover:bg-slate-100 transition"
                    >
                      <UserCircle2 className="w-4 h-4" /> My Profile
                    </button>
                  )}
                  <button
                    onClick={handleLogout}
                    className="w-full flex items-center gap-2.5 px-3 py-2 rounded-xl text-sm text-rose-600 hover:bg-rose-50 transition"
                  >
                    <LogOut className="w-4 h-4" /> Sign Out
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        {/* Page Content */}
        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-[1440px] w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
