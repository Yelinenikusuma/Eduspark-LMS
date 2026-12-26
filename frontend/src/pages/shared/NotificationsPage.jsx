import React from 'react';
import { Bell, CheckCheck } from 'lucide-react';
import { Button, Card, EmptyState, PageHeader } from '../../components/ui';
import { useNotifications } from '../../context/NotificationContext';

export const NotificationsPage = () => {
  const { items, unreadCount, markRead, markAllRead } = useNotifications();
  return (
    <div>
      <PageHeader
        title="Notifications"
        subtitle={`${unreadCount} unread real-time alert${unreadCount === 1 ? '' : 's'}`}
        actions={
          unreadCount > 0 && (
            <Button variant="outline" size="sm" onClick={markAllRead}>
              <CheckCheck className="w-4 h-4" /> Mark All Read
            </Button>
          )
        }
      />
      <Card padding="p-0" className="overflow-hidden">
        {items.length === 0 ? (
          <EmptyState icon={Bell} title="No notifications yet" message="Real-time updates about classes, approvals, grades, and drives will appear here." />
        ) : (
          <div className="divide-y divide-slate-100">
            {items.map((n) => (
              <div
                key={n.id}
                onClick={() => !n.is_read && markRead(n.id)}
                className={`px-6 py-4 flex items-start justify-between gap-4 cursor-pointer hover:bg-slate-50 transition ${!n.is_read ? 'bg-blue-50/40' : ''}`}
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    {!n.is_read && <span className="w-2 h-2 rounded-full bg-brand-orange" />}
                    <h4 className="text-sm font-bold text-brand-text">{n.title}</h4>
                    <span className="text-[10px] font-semibold uppercase px-2 py-0.5 rounded-full bg-slate-100 text-slate-600">{n.category}</span>
                  </div>
                  <p className="text-sm text-brand-muted">{n.message}</p>
                </div>
                <span className="text-xs text-slate-400 shrink-0">
                  {n.created_at ? new Date(n.created_at).toLocaleString() : ''}
                </span>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
};
