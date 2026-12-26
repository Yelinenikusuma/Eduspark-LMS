import React, { useEffect, useState } from 'react';
import { Plus, Check, X, Users, Trash2 } from 'lucide-react';
import {
  Badge,
  Button,
  Card,
  EmptyState,
  Input,
  Modal,
  PageHeader,
  Select,
  StatusBadge,
  TableSkeleton,
  Textarea,
} from '../../components/ui';
import api, { extractError } from '../../services/api';
import { useToast } from '../../context/ToastContext';

export const AdminBatchesPage = () => {
  const toast = useToast();
  const [batches, setBatches] = useState([]);
  const [courses, setCourses] = useState([]);
  const [teachers, setTeachers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [open, setOpen] = useState(false);
  const [rosterModal, setRosterModal] = useState(null);
  const [editingBatch, setEditingBatch] = useState(null);
  const [form, setForm] = useState({
    batch_number: '',
    name: '',
    course_id: '',
    teacher_id: '',
    start_date: new Date().toISOString().slice(0, 10),
    end_date: '',
    max_students: 50,
    status: 'active',
    description: '',
  });

  const load = async () => {
    setLoading(true);
    try {
      const [b, c, t] = await Promise.all([
        api.get('/admin/batches'),
        api.get('/admin/courses'),
        api.get('/admin/teachers?status=approved'),
      ]);
      setBatches(b.data);
      setCourses(c.data);
      setTeachers(t.data);
    } catch (err) {
      toast.error(extractError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const createBatch = async (e) => {
    e.preventDefault();
    try {
      await api.post('/admin/batches', {
        ...form,
        course_id: Number(form.course_id),
        teacher_id: Number(form.teacher_id),
        max_students: Number(form.max_students),
        end_date: form.end_date || null,
      });
      toast.success('Batch created successfully!');
      setOpen(false);
      load();
    } catch (err) {
      toast.error(extractError(err));
    }
  };

  const viewRoster = async (batch) => {
    try {
      const { data } = await api.get(`/admin/batches/${batch.id}/students`);
      setRosterModal(data);
    } catch (err) {
      toast.error(extractError(err));
    }
  };

  const removeStudent = async (batchId, studentId) => {
    try {
      await api.delete(`/admin/batches/${batchId}/students/${studentId}`);
      toast.success('Student removed; history retained.');
      viewRoster({ id: batchId });
      load();
    } catch (err) {
      toast.error(extractError(err));
    }
  };

  const openEdit = (batch) => {
    setEditingBatch(batch);
    setForm({
      batch_number: batch.batch_number,
      name: batch.name,
      course_id: String(batch.course_id),
      teacher_id: String(batch.teacher_id),
      start_date: batch.start_date || new Date().toISOString().slice(0, 10),
      end_date: batch.end_date || '',
      max_students: batch.max_students,
      status: batch.status,
      description: batch.description || '',
    });
  };

  const saveEdit = async (event) => {
    event.preventDefault();
    try {
      await api.put(`/admin/batches/${editingBatch.id}`, {
        ...form,
        course_id: Number(form.course_id),
        teacher_id: Number(form.teacher_id),
        max_students: Number(form.max_students),
        end_date: form.end_date || null,
      });
      toast.success('Batch updated successfully.');
      setEditingBatch(null);
      load();
    } catch (err) {
      toast.error(extractError(err));
    }
  };

  const deleteBatch = async (batch) => {
    if (!window.confirm(`Delete batch ${batch.batch_number}?`)) return;
    try {
      await api.delete(`/admin/batches/${batch.id}`);
      toast.success('Batch deleted.');
      load();
    } catch (err) {
      toast.error(extractError(err));
    }
  };

  return (
    <div>
      <PageHeader
        title="Batch Management"
        subtitle="Create cohorts, assign approved courses & mentors, and manage student rosters"
        actions={<Button onClick={() => setOpen(true)}><Plus className="w-4 h-4" /> Create Batch</Button>}
      />

      {loading ? (
        <Card><TableSkeleton /></Card>
      ) : batches.length === 0 ? (
        <Card><EmptyState title="No batches yet" /></Card>
      ) : (
        <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-5">
          {batches.map((b) => (
            <Card key={b.id} className="flex flex-col justify-between space-y-4">
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <Badge color="navy">{b.batch_number}</Badge>
                  <StatusBadge status={b.status} />
                </div>
                <h3 className="text-lg font-extrabold text-brand-text">{b.name}</h3>
                <p className="text-sm font-semibold text-brand-navy">{b.course_title}</p>
                <p className="text-xs text-brand-muted">Mentor: {b.teacher_name}</p>
                <div className="pt-2">
                  <div className="flex justify-between text-xs font-semibold mb-1">
                    <span>Seats Filled</span>
                    <span>{b.students_count} / {b.max_students}</span>
                  </div>
                  <div className="h-2 rounded-full bg-slate-100 overflow-hidden">
                    <div
                      className="h-full bg-brand-orange rounded-full"
                      style={{ width: `${Math.min(100, (b.students_count / Math.max(1, b.max_students)) * 100)}%` }}
                    />
                  </div>
                </div>
              </div>
              <div className="flex items-center justify-between pt-3 border-t border-slate-100">
                <span className="text-xs text-brand-muted">Started {b.start_date}</span>
                <div className="flex items-center gap-2">
                  <Button size="sm" variant="outline" onClick={() => openEdit(b)}>Edit</Button>
                  <Button size="sm" variant="outline" onClick={() => viewRoster(b)}>
                    <Users className="w-3.5 h-3.5" /> Students ({b.students_count})
                  </Button>
                  <Button size="sm" variant="danger" onClick={() => deleteBatch(b)}>Delete</Button>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}

      <Modal open={open} onClose={() => setOpen(false)} title="Create New Batch">
        <form onSubmit={createBatch} className="space-y-4">
          <div className="grid sm:grid-cols-2 gap-3">
            <Input label="Batch Number *" required placeholder="Batch 103" value={form.batch_number} onChange={(e) => setForm({ ...form, batch_number: e.target.value })} />
            <Input label="Max Students" type="number" min="1" value={form.max_students} onChange={(e) => setForm({ ...form, max_students: e.target.value })} />
          </div>
          <Input label="Batch Name *" required placeholder="Data Science – Weekend" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          <Select label="Course *" required value={form.course_id} onChange={(e) => setForm({ ...form, course_id: e.target.value })}>
            <option value="">Select approved course...</option>
            {courses.filter((c) => c.approval_status === 'approved').map((c) => (
              <option key={c.id} value={c.id}>{c.title}</option>
            ))}
          </Select>
          <Select label="Teacher *" required value={form.teacher_id} onChange={(e) => setForm({ ...form, teacher_id: e.target.value })}>
            <option value="">Select approved teacher...</option>
            {teachers.map((t) => (
              <option key={t.id} value={t.id}>{t.full_name} ({t.teacher_profile?.specialization})</option>
            ))}
          </Select>
          <div className="grid sm:grid-cols-2 gap-3">
            <Input label="Start Date *" type="date" required value={form.start_date} onChange={(e) => setForm({ ...form, start_date: e.target.value })} />
            <Input label="End Date" type="date" value={form.end_date} onChange={(e) => setForm({ ...form, end_date: e.target.value })} />
          </div>
          <Textarea label="Description" rows={2} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          <div className="flex justify-end gap-2">
            <Button variant="secondary" type="button" onClick={() => setOpen(false)}>Cancel</Button>
            <Button type="submit">Create Batch</Button>
          </div>
        </form>
      </Modal>

      <Modal open={Boolean(editingBatch)} onClose={() => setEditingBatch(null)} title="Edit Batch">
        <form onSubmit={saveEdit} className="space-y-4">
          <div className="grid sm:grid-cols-2 gap-3">
            <Input label="Batch Number *" required value={form.batch_number} onChange={(e) => setForm({ ...form, batch_number: e.target.value })} />
            <Input label="Max Students" type="number" min="1" value={form.max_students} onChange={(e) => setForm({ ...form, max_students: e.target.value })} />
          </div>
          <Input label="Batch Name *" required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          <Select label="Course *" required value={form.course_id} onChange={(e) => setForm({ ...form, course_id: e.target.value })}>
            {courses.filter((c) => c.approval_status === 'approved').map((c) => (
              <option key={c.id} value={c.id}>{c.title}</option>
            ))}
          </Select>
          <Select label="Teacher *" required value={form.teacher_id} onChange={(e) => setForm({ ...form, teacher_id: e.target.value })}>
            {teachers.map((t) => (
              <option key={t.id} value={t.id}>{t.full_name} ({t.teacher_profile?.specialization})</option>
            ))}
          </Select>
          <Select label="Status" value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
            <option value="upcoming">Upcoming</option>
            <option value="active">Active</option>
            <option value="completed">Completed</option>
            <option value="archived">Archived</option>
          </Select>
          <div className="grid sm:grid-cols-2 gap-3">
            <Input label="Start Date *" type="date" required value={form.start_date} onChange={(e) => setForm({ ...form, start_date: e.target.value })} />
            <Input label="End Date" type="date" value={form.end_date} onChange={(e) => setForm({ ...form, end_date: e.target.value })} />
          </div>
          <Textarea label="Description" rows={2} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          <div className="flex justify-end gap-2">
            <Button variant="secondary" type="button" onClick={() => setEditingBatch(null)}>Cancel</Button>
            <Button type="submit">Save Changes</Button>
          </div>
        </form>
      </Modal>

      <Modal open={Boolean(rosterModal)} onClose={() => setRosterModal(null)} title={`${rosterModal?.batch?.batch_number} – Student Roster`} maxWidth="max-w-2xl">
        {rosterModal?.students?.length === 0 ? (
          <EmptyState title="No students assigned yet" />
        ) : (
          <div className="divide-y divide-slate-100">
            {rosterModal?.students?.map((st) => (
              <div key={st.id} className="py-3 flex items-center justify-between gap-3">
                <div>
                  <p className="font-bold text-sm text-brand-text">{st.full_name}</p>
                  <p className="text-xs text-brand-muted">{st.student_profile?.student_code} • {st.email}</p>
                </div>
                <Button size="sm" variant="danger" onClick={() => removeStudent(rosterModal.batch.id, st.id)}>
                  <Trash2 className="w-3.5 h-3.5" /> Remove
                </Button>
              </div>
            ))}
          </div>
        )}
      </Modal>
    </div>
  );
};

export const AdminCoursesPage = () => {
  const toast = useToast();
  const [courses, setCourses] = useState([]);
  const [filter, setFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [rejectTarget, setRejectTarget] = useState(null);
  const [reason, setReason] = useState('');

  const load = async () => {
    setLoading(true);
    try {
      const { data } = await api.get('/admin/courses', {
        params: filter ? { approval_status: filter } : {},
      });
      setCourses(data);
    } catch (err) {
      toast.error(extractError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [filter]);

  const approve = async (id) => {
    try {
      await api.put(`/admin/courses/${id}/approve`);
      toast.success('Course approved and published!');
      load();
    } catch (err) {
      toast.error(extractError(err));
    }
  };

  const reject = async (e) => {
    e.preventDefault();
    try {
      await api.put(`/admin/courses/${rejectTarget.id}/reject`, { reason });
      toast.success('Course rejected with feedback.');
      setRejectTarget(null);
      setReason('');
      load();
    } catch (err) {
      toast.error(extractError(err));
    }
  };

  return (
    <div>
      <PageHeader
        title="Course Management & Approvals"
        subtitle="Review teacher-submitted courses and publish approved curriculum"
        actions={
          <Select value={filter} onChange={(e) => setFilter(e.target.value)} className="w-44">
            <option value="">All Courses</option>
            <option value="pending">Pending Approval</option>
            <option value="approved">Approved</option>
            <option value="draft">Draft</option>
            <option value="rejected">Rejected</option>
          </Select>
        }
      />

      {loading ? (
        <Card><TableSkeleton /></Card>
      ) : courses.length === 0 ? (
        <Card><EmptyState title="No courses found" /></Card>
      ) : (
        <div className="space-y-4">
          {courses.map((c) => (
            <Card key={c.id} className="flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div className="space-y-1.5 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <h3 className="text-base font-extrabold text-brand-text">{c.title}</h3>
                  <StatusBadge status={c.approval_status} />
                  {c.is_published && <Badge color="navy">Published</Badge>}
                </div>
                <p className="text-sm text-brand-muted line-clamp-2">{c.description}</p>
                <p className="text-xs text-brand-navy font-semibold">
                  Mentor: {c.teacher_name} • {c.category_name || 'General'} • {c.modules_count} modules • {c.lessons_count} lessons • {c.enrollments_count} students
                </p>
              </div>
              {c.approval_status === 'pending' && (
                <div className="flex items-center gap-2 shrink-0">
                  <Button variant="success" size="sm" onClick={() => approve(c.id)}><Check className="w-4 h-4" /> Approve & Publish</Button>
                  <Button variant="danger" size="sm" onClick={() => setRejectTarget(c)}><X className="w-4 h-4" /> Reject</Button>
                </div>
              )}
            </Card>
          ))}
        </div>
      )}

      <Modal open={Boolean(rejectTarget)} onClose={() => setRejectTarget(null)} title={`Reject Course: ${rejectTarget?.title}`}>
        <form onSubmit={reject} className="space-y-4">
          <Textarea label="Feedback / Reason *" required rows={3} value={reason} onChange={(e) => setReason(e.target.value)} />
          <div className="flex justify-end gap-2">
            <Button variant="secondary" type="button" onClick={() => setRejectTarget(null)}>Cancel</Button>
            <Button variant="danger" type="submit">Send Rejection</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

export const AdminCategoriesPage = () => {
  const toast = useToast();
  const [items, setItems] = useState([]);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ name: '', description: '' });

  const load = async () => {
    const { data } = await api.get('/admin/categories');
    setItems(data);
  };
  useEffect(() => { load(); }, []);

  const create = async (e) => {
    e.preventDefault();
    try {
      await api.post('/admin/categories', form);
      toast.success('Category added.');
      setForm({ name: '', description: '' });
      setOpen(false);
      load();
    } catch (err) {
      toast.error(extractError(err));
    }
  };

  const remove = async (id) => {
    try {
      await api.delete(`/admin/categories/${id}`);
      toast.success('Category removed.');
      load();
    } catch (err) {
      toast.error(extractError(err));
    }
  };

  return (
    <div>
      <PageHeader title="Categories" subtitle="Organize courses into technical tracks" actions={<Button onClick={() => setOpen(true)}><Plus className="w-4 h-4" /> Add Category</Button>} />
      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {items.map((c) => (
          <Card key={c.id} className="flex flex-col justify-between gap-3">
            <div>
              <h3 className="font-bold text-brand-text">{c.name}</h3>
              <p className="text-xs text-brand-muted mt-1">{c.description || 'No description'}</p>
            </div>
            <div className="flex items-center justify-between pt-2 border-t border-slate-100">
              <Badge color="navy">{c.course_count} courses</Badge>
              <button onClick={() => remove(c.id)} className="text-xs text-rose-600 font-semibold hover:underline">Delete</button>
            </div>
          </Card>
        ))}
      </div>
      <Modal open={open} onClose={() => setOpen(false)} title="Add Category">
        <form onSubmit={create} className="space-y-4">
          <Input label="Category Name *" required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          <Textarea label="Description" rows={3} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          <div className="flex justify-end gap-2">
            <Button variant="secondary" type="button" onClick={() => setOpen(false)}>Cancel</Button>
            <Button type="submit">Save</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
