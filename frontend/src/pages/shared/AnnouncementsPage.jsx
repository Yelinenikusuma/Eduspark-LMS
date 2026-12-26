import React, { useEffect, useState } from 'react';
import { Megaphone, Plus } from 'lucide-react';
import { Badge, Button, Card, EmptyState, Input, Modal, PageHeader, Select, Textarea } from '../../components/ui';
import api, { extractError } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';

export const AnnouncementsPage = () => {
  const { user } = useAuth();
  const toast = useToast();
  const isAdmin = user?.role === 'super_admin';
  const isTeacher = user?.role === 'teacher';

  const [items, setItems] = useState([]);
  const [batches, setBatches] = useState([]);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ title: '', message: '', audience: isTeacher ? 'batch' : 'all', batch_id: '', priority: 'normal' });
  const [saving, setSaving] = useState(false);

  const load = async () => {
    try {
      const { data } = await api.get('/announcements');
      setItems(data);
      if (isAdmin) {
        const b = await api.get('/admin/batches');
        setBatches(b.data);
      } else if (isTeacher) {
        const b = await api.get('/teacher/batches');
        setBatches(b.data);
      }
    } catch (err) {
      toast.error(extractError(err));
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const payload = {
        ...form,
        batch_id: form.audience === 'batch' && form.batch_id ? Number(form.batch_id) : null,
      };
      await api.post('/announcements', payload);
      toast.success('Announcement broadcasted!');
      setOpen(false);
      setForm({ title: '', message: '', audience: isTeacher ? 'batch' : 'all', batch_id: '', priority: 'normal' });
      load();
    } catch (err) {
      toast.error(extractError(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div>
      <PageHeader
        title="Announcements"
        subtitle="Institute-wide and batch-specific announcements"
        actions={
          (isAdmin || isTeacher) && (
            <Button onClick={() => setOpen(true)}>
              <Plus className="w-4 h-4" /> New Announcement
            </Button>
          )
        }
      />

      <div className="space-y-4">
        {items.length === 0 ? (
          <Card><EmptyState icon={Megaphone} title="No announcements" /></Card>
        ) : (
          items.map((a) => (
            <Card key={a.id} className="space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Badge color={a.priority === 'urgent' ? 'red' : a.priority === 'important' ? 'orange' : 'navy'}>
                    {a.priority}
                  </Badge>
                  <Badge color="slate">{a.batch_number ? a.batch_number : a.audience}</Badge>
                </div>
                <span className="text-xs text-brand-muted">
                  {a.created_by_name} • {a.created_at ? new Date(a.created_at).toLocaleString() : ''}
                </span>
              </div>
              <h3 className="text-base font-bold text-brand-text">{a.title}</h3>
              <p className="text-sm text-brand-muted whitespace-pre-wrap">{a.message}</p>
            </Card>
          ))
        )}
      </div>

      <Modal open={open} onClose={() => setOpen(false)} title="Publish Announcement">
        <form onSubmit={handleSubmit} className="space-y-4">
          <Input label="Title *" required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
          <Textarea label="Message *" rows={4} required value={form.message} onChange={(e) => setForm({ ...form, message: e.target.value })} />
          <div className="grid grid-cols-2 gap-3">
            <Select label="Audience" value={form.audience} onChange={(e) => setForm({ ...form, audience: e.target.value })}>
              {isAdmin && <option value="all">Everyone</option>}
              {isAdmin && <option value="teachers">All Teachers</option>}
              {isAdmin && <option value="students">All Students</option>}
              <option value="batch">Specific Batch</option>
            </Select>
            <Select label="Priority" value={form.priority} onChange={(e) => setForm({ ...form, priority: e.target.value })}>
              <option value="normal">Normal</option>
              <option value="important">Important</option>
              <option value="urgent">Urgent</option>
            </Select>
          </div>
          {form.audience === 'batch' && (
            <Select label="Select Batch *" required value={form.batch_id} onChange={(e) => setForm({ ...form, batch_id: e.target.value })}>
              <option value="">Choose batch...</option>
              {batches.map((b) => (
                <option key={b.id} value={b.id}>{b.batch_number} – {b.name}</option>
              ))}
            </Select>
          )}
          <div className="flex justify-end gap-2 pt-2">
            <Button variant="secondary" type="button" onClick={() => setOpen(false)}>Cancel</Button>
            <Button type="submit" loading={saving}>Publish</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
