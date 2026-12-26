import React, { useEffect, useState } from 'react';
import { Check, Search, X, Layers } from 'lucide-react';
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

export const AdminUsersPage = () => {
  const toast = useToast();
  const [users, setUsers] = useState([]);
  const [total, setTotal] = useState(0);
  const [batches, setBatches] = useState([]);
  const [loading, setLoading] = useState(true);
  const [role, setRole] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [search, setSearch] = useState('');
  const [assignModal, setAssignModal] = useState(null);
  const [selectedBatch, setSelectedBatch] = useState('');

  const load = async () => {
    setLoading(true);
    try {
      const params = { page: 1, page_size: 50 };
      if (role) params.role = role;
      if (statusFilter) params.status = statusFilter;
      if (search) params.search = search;
      const [uRes, bRes] = await Promise.all([
        api.get('/admin/users', { params }),
        api.get('/admin/batches'),
      ]);
      setUsers(uRes.data.items);
      setTotal(uRes.data.total);
      setBatches(bRes.data);
    } catch (err) {
      toast.error(extractError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [role, statusFilter]);

  const updateUserStatus = async (u, changes) => {
    try {
      await api.put(`/admin/users/${u.id}`, changes);
      toast.success(`Updated ${u.full_name}`);
      load();
    } catch (err) {
      toast.error(extractError(err));
    }
  };

  const assignBatch = async (e) => {
    e.preventDefault();
    try {
      await api.put(`/admin/students/${assignModal.id}/assign`, {
        batch_id: Number(selectedBatch),
      });
      toast.success(`Assigned ${assignModal.full_name} to batch.`);
      setAssignModal(null);
      load();
    } catch (err) {
      toast.error(extractError(err));
    }
  };

  return (
    <div>
      <PageHeader title="User Management" subtitle={`${total} total platform accounts`} />
      <Card className="mb-4">
        <div className="grid sm:grid-cols-4 gap-3">
          <div className="sm:col-span-2 flex gap-2">
            <Input
              placeholder="Search by name, email, or phone..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
            <Button onClick={load}><Search className="w-4 h-4" /></Button>
          </div>
          <Select value={role} onChange={(e) => setRole(e.target.value)}>
            <option value="">All Roles</option>
            <option value="student">Students</option>
            <option value="teacher">Teachers</option>
            <option value="super_admin">Super Admin</option>
          </Select>
          <Select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="">All Statuses</option>
            <option value="approved">Approved</option>
            <option value="pending">Pending</option>
            <option value="rejected">Rejected</option>
            <option value="suspended">Suspended</option>
          </Select>
        </div>
      </Card>

      <Card padding="p-0" className="overflow-hidden">
        {loading ? (
          <TableSkeleton />
        ) : users.length === 0 ? (
          <EmptyState title="No users matched" />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 border-b border-slate-200 text-left text-xs font-bold uppercase text-brand-muted">
                <tr>
                  <th className="px-5 py-3">User</th>
                  <th className="px-5 py-3">Role</th>
                  <th className="px-5 py-3">ID / Assignment</th>
                  <th className="px-5 py-3">Status</th>
                  <th className="px-5 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {users.map((u) => (
                  <tr key={u.id} className="hover:bg-slate-50/70">
                    <td className="px-5 py-3.5">
                      <p className="font-bold text-brand-text">{u.full_name}</p>
                      <p className="text-xs text-brand-muted">{u.email} • {u.phone || '—'}</p>
                    </td>
                    <td className="px-5 py-3.5"><Badge color={u.role === 'super_admin' ? 'orange' : u.role === 'teacher' ? 'purple' : 'navy'}>{u.role.replace('_', ' ')}</Badge></td>
                    <td className="px-5 py-3.5 text-xs">
                      {u.role === 'student' ? (
                        <div>
                          <p className="font-semibold text-brand-text">{u.student_profile?.student_code || 'No ID yet'}</p>
                          <p className="text-brand-muted">{u.student_profile?.batch?.batch_number || 'Unassigned'}</p>
                        </div>
                      ) : u.role === 'teacher' ? (
                        <p className="font-semibold text-brand-text">{u.teacher_profile?.employee_code || '—'}</p>
                      ) : (
                        'Super Admin'
                      )}
                    </td>
                    <td className="px-5 py-3.5">
                      <StatusBadge status={u.is_active ? u.status : 'suspended'} />
                    </td>
                    <td className="px-5 py-3.5">
                      <div className="flex items-center justify-end gap-1.5">
                        {u.role === 'student' && u.status === 'approved' && (
                          <Button size="sm" variant="outline" onClick={() => { setAssignModal(u); setSelectedBatch(u.student_profile?.batch?.id || ''); }}>
                            <Layers className="w-3.5 h-3.5" /> Batch
                          </Button>
                        )}
                        {u.role !== 'super_admin' && u.status === 'approved' && (
                          <Button size="sm" variant="secondary" onClick={() => updateUserStatus(u, { status: 'suspended' })}>
                            Suspend
                          </Button>
                        )}
                        {u.role !== 'super_admin' && u.status === 'suspended' && (
                          <Button size="sm" variant="success" onClick={() => updateUserStatus(u, { status: 'approved', is_active: true })}>
                            Activate
                          </Button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Modal open={Boolean(assignModal)} onClose={() => setAssignModal(null)} title={`Assign Batch — ${assignModal?.full_name}`}>
        <form onSubmit={assignBatch} className="space-y-4">
          <p className="text-xs text-brand-muted bg-blue-50 border border-blue-100 rounded-xl p-3">
            EduSpark enforces <strong>one active batch and one active course</strong> per student. Prior assignments are preserved in history.
          </p>
          <Select label="Select Active Batch *" required value={selectedBatch} onChange={(e) => setSelectedBatch(e.target.value)}>
            <option value="">Choose a batch...</option>
            {batches.map((b) => (
              <option key={b.id} value={b.id}>
                {b.batch_number} – {b.name} ({b.course_title})
              </option>
            ))}
          </Select>
          <div className="flex justify-end gap-2">
            <Button variant="secondary" type="button" onClick={() => setAssignModal(null)}>Cancel</Button>
            <Button type="submit">Assign Batch & Course</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

export const TeacherApprovalsPage = () => {
  const toast = useToast();
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [rejectTarget, setRejectTarget] = useState(null);
  const [reason, setReason] = useState('');

  const load = async () => {
    setLoading(true);
    try {
      const { data } = await api.get('/admin/teachers/pending');
      setItems(data);
    } catch (err) {
      toast.error(extractError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const approve = async (id) => {
    try {
      await api.put(`/admin/teachers/${id}/approve`, { reason: 'Approved by Kusuma' });
      toast.success('Teacher approved & notified!');
      load();
    } catch (err) {
      toast.error(extractError(err));
    }
  };

  const reject = async (e) => {
    e.preventDefault();
    try {
      await api.put(`/admin/teachers/${rejectTarget.id}/reject`, { reason });
      toast.success('Teacher registration rejected.');
      setRejectTarget(null);
      setReason('');
      load();
    } catch (err) {
      toast.error(extractError(err));
    }
  };

  return (
    <div>
      <PageHeader title="Teacher Approvals" subtitle="Review faculty registrations before granting dashboard access" />
      <Card padding="p-0" className="overflow-hidden">
        {loading ? (
          <TableSkeleton />
        ) : items.length === 0 ? (
          <EmptyState title="No pending teacher requests" message="All teacher applications have been reviewed." />
        ) : (
          <div className="divide-y divide-slate-100">
            {items.map((t) => (
              <div key={t.id} className="p-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <h3 className="font-bold text-base text-brand-text">{t.full_name}</h3>
                    <StatusBadge status={t.status} />
                  </div>
                  <p className="text-sm text-brand-muted">{t.email} • {t.phone}</p>
                  <p className="text-xs text-brand-navy font-semibold">
                    {t.teacher_profile?.qualification} • {t.teacher_profile?.years_of_experience} yrs exp • {t.teacher_profile?.specialization}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <Button variant="success" size="sm" onClick={() => approve(t.id)}><Check className="w-4 h-4" /> Approve</Button>
                  <Button variant="danger" size="sm" onClick={() => setRejectTarget(t)}><X className="w-4 h-4" /> Reject</Button>
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>

      <Modal open={Boolean(rejectTarget)} onClose={() => setRejectTarget(null)} title={`Reject ${rejectTarget?.full_name}`}>
        <form onSubmit={reject} className="space-y-4">
          <Textarea label="Rejection Reason *" required rows={3} value={reason} onChange={(e) => setReason(e.target.value)} placeholder="Explain why this application is rejected..." />
          <div className="flex justify-end gap-2">
            <Button variant="secondary" type="button" onClick={() => setRejectTarget(null)}>Cancel</Button>
            <Button variant="danger" type="submit">Confirm Rejection</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

export const StudentApprovalsPage = () => {
  const toast = useToast();
  const [items, setItems] = useState([]);
  const [batches, setBatches] = useState([]);
  const [loading, setLoading] = useState(true);
  const [approveTarget, setApproveTarget] = useState(null);
  const [batchId, setBatchId] = useState('');
  const [rejectTarget, setRejectTarget] = useState(null);
  const [reason, setReason] = useState('');

  const load = async () => {
    setLoading(true);
    try {
      const [sRes, bRes] = await Promise.all([
        api.get('/admin/students/pending'),
        api.get('/admin/batches'),
      ]);
      setItems(sRes.data);
      setBatches(bRes.data);
    } catch (err) {
      toast.error(extractError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const approve = async (e) => {
    e.preventDefault();
    try {
      await api.put(`/admin/students/${approveTarget.id}/approve`, {
        batch_id: batchId ? Number(batchId) : null,
        reason: 'Approved by Kusuma',
      });
      toast.success(`Approved ${approveTarget.full_name} & generated Student ID!`);
      setApproveTarget(null);
      setBatchId('');
      load();
    } catch (err) {
      toast.error(extractError(err));
    }
  };

  const reject = async (e) => {
    e.preventDefault();
    try {
      await api.put(`/admin/students/${rejectTarget.id}/reject`, { reason });
      toast.success('Student registration rejected.');
      setRejectTarget(null);
      setReason('');
      load();
    } catch (err) {
      toast.error(extractError(err));
    }
  };

  return (
    <div>
      <PageHeader title="Student Approvals" subtitle="Verify student registrations, generate Student IDs, and assign a single batch & course" />
      <Card padding="p-0" className="overflow-hidden">
        {loading ? (
          <TableSkeleton />
        ) : items.length === 0 ? (
          <EmptyState title="No pending student approvals" message="All student registrations have been processed." />
        ) : (
          <div className="divide-y divide-slate-100">
            {items.map((s) => (
              <div key={s.id} className="p-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <h3 className="font-bold text-base text-brand-text">{s.full_name}</h3>
                    <StatusBadge status={s.status} />
                  </div>
                  <p className="text-sm text-brand-muted">{s.email} • {s.phone}</p>
                  <p className="text-xs text-brand-navy font-semibold">
                    {s.student_profile?.college_name} • {s.student_profile?.qualification} ({s.student_profile?.graduation_year}) • {s.student_profile?.technical_background || 'Fresher'}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <Button variant="success" size="sm" onClick={() => setApproveTarget(s)}><Check className="w-4 h-4" /> Approve & Assign</Button>
                  <Button variant="danger" size="sm" onClick={() => setRejectTarget(s)}><X className="w-4 h-4" /> Reject</Button>
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>

      <Modal open={Boolean(approveTarget)} onClose={() => setApproveTarget(null)} title={`Approve ${approveTarget?.full_name}`}>
        <form onSubmit={approve} className="space-y-4">
          <p className="text-sm text-brand-muted">
            A unique Student ID (<code>ES-YYYY-XXXX</code>) will be automatically generated upon approval.
          </p>
          <Select label="Assign Batch & Course (recommended)" value={batchId} onChange={(e) => setBatchId(e.target.value)}>
            <option value="">Assign later</option>
            {batches.map((b) => (
              <option key={b.id} value={b.id}>
                {b.batch_number} – {b.name} ({b.course_title})
              </option>
            ))}
          </Select>
          <div className="flex justify-end gap-2">
            <Button variant="secondary" type="button" onClick={() => setApproveTarget(null)}>Cancel</Button>
            <Button variant="success" type="submit">Approve Student</Button>
          </div>
        </form>
      </Modal>

      <Modal open={Boolean(rejectTarget)} onClose={() => setRejectTarget(null)} title={`Reject ${rejectTarget?.full_name}`}>
        <form onSubmit={reject} className="space-y-4">
          <Textarea label="Rejection Reason *" required rows={3} value={reason} onChange={(e) => setReason(e.target.value)} />
          <div className="flex justify-end gap-2">
            <Button variant="secondary" type="button" onClick={() => setRejectTarget(null)}>Cancel</Button>
            <Button variant="danger" type="submit">Confirm Rejection</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
