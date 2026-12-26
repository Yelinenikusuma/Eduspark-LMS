import React from 'react';
import { X, Loader2, Inbox } from 'lucide-react';

export const Button = ({
  children,
  variant = 'primary',
  size = 'md',
  loading = false,
  className = '',
  disabled,
  ...props
}) => {
  const variants = {
    primary: 'bg-gradient-to-r from-blue-600 to-violet-600 hover:from-blue-500 hover:to-violet-500 text-white shadow-lg shadow-blue-950/20',
    accent: 'bg-gradient-to-r from-violet-600 to-blue-600 hover:from-violet-500 hover:to-blue-500 text-white shadow-lg',
    secondary: 'bg-slate-800 hover:bg-slate-700 text-slate-100 border border-slate-700',
    outline: 'border border-blue-500/50 text-blue-300 hover:bg-blue-500/10',
    danger: 'bg-rose-600 hover:bg-rose-700 text-white shadow-sm',
    success: 'bg-emerald-600 hover:bg-emerald-700 text-white shadow-sm',
    ghost: 'text-slate-400 hover:text-white hover:bg-slate-800',
  };
  const sizes = {
    sm: 'px-3 py-1.5 text-xs rounded-lg gap-1.5',
    md: 'px-4 py-2.5 text-sm rounded-xl gap-2',
    lg: 'px-6 py-3 text-base rounded-xl gap-2',
  };
  return (
    <button
      disabled={disabled || loading}
      className={`inline-flex items-center justify-center font-semibold transition-all focus:outline-none focus:ring-2 focus:ring-brand-orange/40 disabled:opacity-55 disabled:cursor-not-allowed ${variants[variant] || variants.primary} ${sizes[size] || sizes.md} ${className}`}
      {...props}
    >
      {loading && <Loader2 className="w-4 h-4 animate-spin" />}
      {children}
    </button>
  );
};

export const Card = ({ children, className = '', padding = 'p-5' }) => (
  <div
    className={`bg-[#111827] rounded-2xl border border-slate-800/90 shadow-[0_12px_35px_rgba(0,0,0,0.28)] ${padding} ${className}`}
  >
    {children}
  </div>
);

export const StatCard = ({ title, value, subtitle, icon: Icon, tone = 'navy', trend }) => {
  const tones = {
    navy: 'bg-brand-navy/10 text-brand-navy',
    orange: 'bg-brand-orange/15 text-brand-orange',
    green: 'bg-emerald-50 text-emerald-600',
    purple: 'bg-indigo-50 text-indigo-600',
    rose: 'bg-rose-50 text-rose-600',
    sky: 'bg-sky-50 text-sky-600',
  };
  return (
    <Card className="hover:shadow-elevated transition-shadow duration-200">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-brand-muted">
            {title}
          </p>
          <p className="text-2xl sm:text-3xl font-extrabold text-brand-text mt-1.5 tabular-nums">
            {value}
          </p>
          {(subtitle || trend) && (
            <p className="text-xs text-brand-muted mt-1">{subtitle || trend}</p>
          )}
        </div>
        {Icon && (
          <div className={`w-11 h-11 rounded-xl flex items-center justify-center shrink-0 ${tones[tone] || tones.navy}`}>
            <Icon className="w-5 h-5" />
          </div>
        )}
      </div>
    </Card>
  );
};

export const Badge = ({ children, color = 'slate', className = '' }) => {
  const map = {
    slate: 'bg-slate-800 text-slate-300',
    navy: 'bg-blue-500/10 text-blue-300 border border-blue-500/20',
    orange: 'bg-violet-500/10 text-violet-300 border border-violet-500/20',
    green: 'bg-emerald-500/10 text-emerald-300 border border-emerald-500/20',
    red: 'bg-rose-500/10 text-rose-300 border border-rose-500/20',
    purple: 'bg-purple-500/10 text-purple-300 border border-purple-500/20',
  };
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold capitalize ${map[color] || map.slate} ${className}`}
    >
      {children}
    </span>
  );
};

export const StatusBadge = ({ status }) => {
  const s = (status || '').toLowerCase();
  const color =
    ['approved', 'active', 'published', 'present', 'completed', 'graded', 'accepted', 'selected', 'pass'].includes(s)
      ? 'green'
      : ['pending', 'draft', 'scheduled', 'late', 'submitted', 'applied', 'shortlisted', 'interview', 'needs_review', 'upcoming'].includes(s)
      ? 'orange'
      : ['rejected', 'suspended', 'absent', 'dropped', 'closed', 'cancelled'].includes(s)
      ? 'red'
      : 'slate';
  return <Badge color={color}>{s.replace(/_/g, ' ') || 'unknown'}</Badge>;
};

export const PageHeader = ({ title, subtitle, actions }) => (
  <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
    <div>
      <h1 className="text-2xl font-extrabold text-brand-text tracking-tight">{title}</h1>
      {subtitle && <p className="text-sm text-brand-muted mt-0.5">{subtitle}</p>}
    </div>
    {actions && <div className="flex flex-wrap items-center gap-2.5">{actions}</div>}
  </div>
);

export const Input = ({ label, error, className = '', ...props }) => (
  <div className="space-y-1.5">
    {label && <label className="block text-xs font-semibold text-brand-text">{label}</label>}
    <input
      className={`w-full rounded-xl border border-slate-700 bg-slate-900 px-3.5 py-2.5 text-sm text-slate-100 placeholder:text-slate-500 focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 focus:outline-none transition ${error ? 'border-rose-400' : ''} ${className}`}
      {...props}
    />
    {error && <p className="text-xs text-rose-600">{error}</p>}
  </div>
);

export const Select = ({ label, children, className = '', ...props }) => (
  <div className="space-y-1.5">
    {label && <label className="block text-xs font-semibold text-brand-text">{label}</label>}
    <select
      className={`w-full rounded-xl border border-slate-700 bg-slate-900 px-3.5 py-2.5 text-sm text-slate-100 focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 focus:outline-none transition ${className}`}
      {...props}
    >
      {children}
    </select>
  </div>
);

export const Textarea = ({ label, className = '', ...props }) => (
  <div className="space-y-1.5">
    {label && <label className="block text-xs font-semibold text-brand-text">{label}</label>}
    <textarea
      className={`w-full rounded-xl border border-slate-700 bg-slate-900 px-3.5 py-2.5 text-sm text-slate-100 placeholder:text-slate-500 focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 focus:outline-none transition ${className}`}
      {...props}
    />
  </div>
);

export const Modal = ({ open, onClose, title, children, maxWidth = 'max-w-xl' }) => {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-sm">
      <div className={`w-full ${maxWidth} bg-[#111827] rounded-2xl shadow-elevated border border-slate-700 max-h-[90vh] flex flex-col`}>
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-800">
          <h3 className="text-lg font-bold text-brand-text">{title}</h3>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:bg-slate-100 hover:text-slate-700 transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>
        <div className="p-6 overflow-y-auto scrollbar-thin">{children}</div>
      </div>
    </div>
  );
};

export const EmptyState = ({ icon: Icon = Inbox, title = 'No records found', message = 'There is nothing to display here yet.', action }) => (
  <div className="flex flex-col items-center justify-center py-12 px-4 text-center">
    <div className="w-14 h-14 rounded-2xl bg-slate-100 text-slate-400 flex items-center justify-center mb-3">
      <Icon className="w-7 h-7" />
    </div>
    <h4 className="text-base font-bold text-brand-text">{title}</h4>
    <p className="text-sm text-brand-muted mt-1 max-w-sm">{message}</p>
    {action && <div className="mt-4">{action}</div>}
  </div>
);

export const SkeletonGrid = ({ count = 4 }) => (
  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
    {Array.from({ length: count }).map((_, i) => (
      <div key={i} className="bg-white rounded-2xl border border-slate-200 p-5 animate-pulse">
        <div className="h-3 w-24 bg-slate-200 rounded mb-3" />
        <div className="h-8 w-16 bg-slate-200 rounded mb-2" />
        <div className="h-2.5 w-32 bg-slate-100 rounded" />
      </div>
    ))}
  </div>
);

export const TableSkeleton = ({ rows = 5 }) => (
  <div className="space-y-2.5 p-4 animate-pulse">
    {Array.from({ length: rows }).map((_, i) => (
      <div key={i} className="h-11 bg-slate-100 rounded-xl" />
    ))}
  </div>
);
