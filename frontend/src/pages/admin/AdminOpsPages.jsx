import React, { useEffect, useState } from 'react';
import { Download, Plus, Award, Save } from 'lucide-react';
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
import api, { downloadBlob, extractError } from '../../services/api';
import { useToast } from '../../context/ToastContext';

const SimpleTablePage = ({ title, subtitle, endpoint, columns }) => {
  const toast = useToast();
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    api.get(endpoint).then((r) => setRows(r.data)).catch((e) => toast.error(extractError(e))).finally(() => setLoading(false));
  }, [endpoint]);
  return (
    <div>
      <PageHeader title={title} subtitle={subtitle} />
      <Card padding="p-0" className="overflow-hidden">
        {loading ? <TableSkeleton /> : rows.length === 0 ? <EmptyState /> : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 border-b border-slate-200 text-left text-xs font-bold uppercase text-brand-muted">
                <tr>{columns.map((c) => <th key={c.label} className="px-5 py-3">{c.label}</th>)}</tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {rows.map((row, idx) => (
                  <tr key={row.id || idx} className="hover:bg-slate-50">
                    {columns.map((c) => <td key={c.label} className="px-5 py-3">{c.render ? c.render(row) : row[c.key] ?? '—'}</td>)}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
};

export const AdminClassesPage = () => (
  <SimpleTablePage
    title="Class Management"
    subtitle="All live and recorded classes across batches"
    endpoint="/admin/classes"
    columns={[
      { label: 'Class', key: 'title' },
      { label: 'Course', key: 'course_title' },
      { label: 'Batch', key: 'batch_number' },
      { label: 'Teacher', key: 'teacher_name' },
      { label: 'Type', render: (r) => <Badge color={r.class_type === 'live' ? 'orange' : 'navy'}>{r.class_type}</Badge> },
      { label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
    ]}
  />
);

export const AdminAttendancePage = () => (
  <SimpleTablePage
    title="Attendance Records"
    subtitle="Institute-wide daily attendance overview"
    endpoint="/admin/attendance"
    columns={[
      { label: 'Date', key: 'attendance_date' },
      { label: 'Student', key: 'student_name' },
      { label: 'ID', key: 'student_code' },
      { label: 'Batch', key: 'batch_number' },
      { label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
      { label: 'Remarks', key: 'remarks' },
    ]}
  />
);

export const AdminAssignmentsPage = () => (
  <SimpleTablePage
    title="Assignments"
    subtitle="Monitor coursework and submissions across cohorts"
    endpoint="/admin/assignments"
    columns={[
      { label: 'Title', key: 'title' },
      { label: 'Course', key: 'course_title' },
      { label: 'Batch', key: 'batch_number' },
      { label: 'Teacher', key: 'teacher_name' },
      { label: 'Marks', key: 'max_marks' },
      { label: 'Submissions', key: 'submissions_count' },
      { label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
    ]}
  />
);

export const AdminExaminationsPage = () => (
  <SimpleTablePage
    title="Examinations & Quizzes"
    subtitle="Overview of assessments and student attempts"
    endpoint="/admin/examinations"
    columns={[
      { label: 'Title', key: 'title' },
      { label: 'Type', render: (r) => <Badge color="navy">{r.quiz_type}</Badge> },
      { label: 'Course', key: 'course_title' },
      { label: 'Teacher', key: 'teacher_name' },
      { label: 'Marks', key: 'total_marks' },
      { label: 'Attempts', key: 'attempts_count' },
    ]}
  />
);

export const AdminActivityLogsPage = () => (
  <SimpleTablePage
    title="Activity Logs"
    subtitle="Complete audit trail of platform actions"
    endpoint="/admin/activity-logs"
    columns={[
      { label: 'Action', render: (r) => <span className="font-semibold capitalize">{r.action.replace(/_/g, ' ')}</span> },
      { label: 'User', key: 'user_name' },
      { label: 'Entity', key: 'entity_type' },
      { label: 'Details', key: 'details' },
      { label: 'Time', render: (r) => r.created_at ? new Date(r.created_at).toLocaleString() : '—' },
    ]}
  />
);

export const AdminJobDrivesPage = () => {
  const toast = useToast();
  const [drives, setDrives] = useState([]);
  const [open, setOpen] = useState(false);
  const [appsModal, setAppsModal] = useState(null);
  const [form, setForm] = useState({
    company_name: '', role_title: '', location: 'Hyderabad / Hybrid', package_ctc: '',
    job_type: 'full_time', description: '', required_skills: '', eligibility_criteria: '',
    min_attendance_percent: 60, deadline: new Date(Date.now() + 14 * 86400000).toISOString().slice(0, 10),
    status: 'published',
  });

  const load = () => api.get('/admin/job-drives').then((r) => setDrives(r.data));
  useEffect(() => { load(); }, []);

  const create = async (e) => {
    e.preventDefault();
    try {
      await api.post('/admin/job-drives', { ...form, min_attendance_percent: Number(form.min_attendance_percent) });
      toast.success('Job drive published!');
      setOpen(false);
      load();
    } catch (err) { toast.error(extractError(err)); }
  };

  const viewApps = async (drive) => {
    const { data } = await api.get(`/admin/job-drives/${drive.id}/applications`);
    setAppsModal({ drive, apps: data });
  };

  const updateAppStatus = async (appId, status) => {
    await api.put(`/admin/job-applications/${appId}`, { status });
    toast.success(`Application marked ${status}`);
    viewApps(appsModal.drive);
  };

  return (
    <div>
      <PageHeader title="Job Drives & Placements" subtitle="Publish hiring drives and shortlist EduSpark candidates" actions={<Button onClick={() => setOpen(true)}><Plus className="w-4 h-4" /> New Job Drive</Button>} />
      <div className="grid md:grid-cols-2 gap-5">
        {drives.map((d) => (
          <Card key={d.id} className="space-y-3">
            <div className="flex items-start justify-between gap-2">
              <div>
                <h3 className="font-extrabold text-lg text-brand-text">{d.company_name}</h3>
                <p className="text-sm font-semibold text-brand-navy">{d.role_title}</p>
              </div>
              <StatusBadge status={d.status} />
            </div>
            <p className="text-xs text-brand-muted">{d.location} • {d.package_ctc || 'Competitive'} • Deadline: {d.deadline}</p>
            <p className="text-sm text-brand-text line-clamp-2">{d.description}</p>
            <div className="flex items-center justify-between pt-3 border-t border-slate-100">
              <Badge color="orange">{d.applications_count} applications</Badge>
              <Button size="sm" variant="outline" onClick={() => viewApps(d)}>View Applicants</Button>
            </div>
          </Card>
        ))}
      </div>

      <Modal open={open} onClose={() => setOpen(false)} title="Publish Job Drive" maxWidth="max-w-2xl">
        <form onSubmit={create} className="grid sm:grid-cols-2 gap-4">
          <Input label="Company Name *" required value={form.company_name} onChange={(e) => setForm({ ...form, company_name: e.target.value })} />
          <Input label="Role Title *" required value={form.role_title} onChange={(e) => setForm({ ...form, role_title: e.target.value })} />
          <Input label="Location" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} />
          <Input label="Package / CTC" placeholder="6.5 – 8.5 LPA" value={form.package_ctc} onChange={(e) => setForm({ ...form, package_ctc: e.target.value })} />
          <Input label="Min Attendance (%)" type="number" value={form.min_attendance_percent} onChange={(e) => setForm({ ...form, min_attendance_percent: e.target.value })} />
          <Input label="Deadline *" type="date" required value={form.deadline} onChange={(e) => setForm({ ...form, deadline: e.target.value })} />
          <div className="sm:col-span-2"><Input label="Required Skills" placeholder="Python, FastAPI, SQL, React" value={form.required_skills} onChange={(e) => setForm({ ...form, required_skills: e.target.value })} /></div>
          <div className="sm:col-span-2"><Textarea label="Job Description *" required rows={3} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></div>
          <div className="sm:col-span-2 flex justify-end gap-2">
            <Button variant="secondary" type="button" onClick={() => setOpen(false)}>Cancel</Button>
            <Button type="submit">Publish Drive</Button>
          </div>
        </form>
      </Modal>

      <Modal open={Boolean(appsModal)} onClose={() => setAppsModal(null)} title={`Applicants — ${appsModal?.drive?.company_name}`} maxWidth="max-w-2xl">
        {appsModal?.apps?.length === 0 ? <EmptyState title="No applications yet" /> : (
          <div className="divide-y divide-slate-100">
            {appsModal?.apps?.map((a) => (
              <div key={a.id} className="py-3 flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="font-bold text-sm">{a.student_name} <span className="text-xs text-brand-muted">({a.student_code})</span></p>
                  <p className="text-xs text-brand-muted">{a.student_email}</p>
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge status={a.status} />
                  <Select value={a.status} onChange={(e) => updateAppStatus(a.id, e.target.value)} className="w-32 py-1 text-xs">
                    <option value="applied">Applied</option>
                    <option value="shortlisted">Shortlisted</option>
                    <option value="interview">Interview</option>
                    <option value="selected">Selected</option>
                    <option value="rejected">Rejected</option>
                  </Select>
                </div>
              </div>
            ))}
          </div>
        )}
      </Modal>
    </div>
  );
};

export const AdminReportsPage = () => {
  const toast = useToast();
  const [data, setData] = useState(null);
  const [active, setActive] = useState('users');

  useEffect(() => {
    api.get('/admin/reports').then((r) => setData(r.data)).catch((e) => toast.error(extractError(e)));
  }, []);

  const exportFile = async (fmt) => {
    try {
      await downloadBlob(`/admin/reports/export?report_type=${active}&fmt=${fmt}`, `EduSpark_${active}.${fmt === 'pdf' ? 'pdf' : 'xlsx'}`);
      toast.success(`Exported ${fmt.toUpperCase()} report!`);
    } catch (err) { toast.error(extractError(err)); }
  };

  if (!data) return <Card><TableSkeleton /></Card>;
  const ds = data.datasets[active];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Reports & Analytics"
        subtitle="Export verified institute data as Excel or PDF"
        actions={
          <>
            <Button variant="outline" size="sm" onClick={() => exportFile('excel')}><Download className="w-4 h-4" /> Excel</Button>
            <Button size="sm" onClick={() => exportFile('pdf')}><Download className="w-4 h-4" /> PDF</Button>
          </>
        }
      />

      <div className="flex flex-wrap gap-2">
        {Object.keys(data.datasets).map((k) => (
          <Button key={k} size="sm" variant={active === k ? 'primary' : 'secondary'} onClick={() => setActive(k)} className="capitalize">
            {k}
          </Button>
        ))}
      </div>

      <Card padding="p-0" className="overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-100 font-bold text-brand-text">{ds.title}</div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-left text-xs uppercase font-bold text-brand-muted">
              <tr>{ds.headers.map((h) => <th key={h} className="px-5 py-3">{h}</th>)}</tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {ds.rows.map((row, idx) => (
                <tr key={idx}>{row.map((val, cIdx) => <td key={cIdx} className="px-5 py-3">{String(val ?? '—')}</td>)}</tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
};

export const AdminCertificatesPage = () => {
  const toast = useToast();
  const [certs, setCerts] = useState([]);
  const [students, setStudents] = useState([]);
  const [courses, setCourses] = useState([]);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ student_id: '', course_id: '', grade: 'Distinction' });

  const load = async () => {
    const [c, s, cr] = await Promise.all([
      api.get('/certificates'),
      api.get('/admin/users?role=student&status=approved&page_size=100'),
      api.get('/admin/courses'),
    ]);
    setCerts(c.data);
    setStudents(s.data.items);
    setCourses(cr.data);
  };
  useEffect(() => { load(); }, []);

  const issue = async (e) => {
    e.preventDefault();
    try {
      await api.post('/certificates/issue', {
        student_id: Number(form.student_id),
        course_id: Number(form.course_id),
        grade: form.grade,
      });
      toast.success('Certificate issued!');
      setOpen(false);
      load();
    } catch (err) { toast.error(extractError(err)); }
  };

  return (
    <div>
      <PageHeader title="Certificates" subtitle="Issue and download verified PDF certificates" actions={<Button onClick={() => setOpen(true)}><Award className="w-4 h-4" /> Issue Certificate</Button>} />
      <Card padding="p-0" className="overflow-hidden">
        {certs.length === 0 ? <EmptyState icon={Award} title="No certificates issued yet" /> : (
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-left text-xs uppercase font-bold text-brand-muted">
              <tr><th className="px-5 py-3">Certificate ID</th><th className="px-5 py-3">Student</th><th className="px-5 py-3">Course</th><th className="px-5 py-3">Grade</th><th className="px-5 py-3 text-right">PDF</th></tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {certs.map((c) => (
                <tr key={c.id}>
                  <td className="px-5 py-3 font-mono font-bold text-brand-navy">{c.certificate_code}</td>
                  <td className="px-5 py-3">{c.student_name}</td>
                  <td className="px-5 py-3">{c.course_title}</td>
                  <td className="px-5 py-3"><Badge color="green">{c.grade}</Badge></td>
                  <td className="px-5 py-3 text-right">
                    <Button size="sm" variant="outline" onClick={() => downloadBlob(`/certificates/${c.id}/pdf`, `${c.certificate_code}.pdf`)}>
                      <Download className="w-3.5 h-3.5" /> PDF
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
      <Modal open={open} onClose={() => setOpen(false)} title="Issue Certificate">
        <form onSubmit={issue} className="space-y-4">
          <Select label="Student *" required value={form.student_id} onChange={(e) => setForm({ ...form, student_id: e.target.value })}>
            <option value="">Select student...</option>
            {students.map((s) => <option key={s.id} value={s.id}>{s.full_name} ({s.student_profile?.student_code})</option>)}
          </Select>
          <Select label="Course *" required value={form.course_id} onChange={(e) => setForm({ ...form, course_id: e.target.value })}>
            <option value="">Select course...</option>
            {courses.map((c) => <option key={c.id} value={c.id}>{c.title}</option>)}
          </Select>
          <Select label="Grade" value={form.grade} onChange={(e) => setForm({ ...form, grade: e.target.value })}>
            <option value="Distinction">Distinction</option>
            <option value="First Class">First Class</option>
            <option value="Pass">Pass</option>
          </Select>
          <div className="flex justify-end gap-2">
            <Button variant="secondary" type="button" onClick={() => setOpen(false)}>Cancel</Button>
            <Button type="submit">Issue PDF Certificate</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

export const AdminSettingsPage = () => {
  const toast = useToast();
  const [settings, setSettings] = useState({});
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    api.get('/admin/settings').then((r) => {
      const map = {};
      r.data.forEach((row) => { map[row.key] = row.value || ''; });
      setSettings(map);
    });
  }, []);

  const save = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.put('/admin/settings', { settings });
      toast.success('Platform settings saved.');
    } catch (err) { toast.error(extractError(err)); } finally { setSaving(false); }
  };

  return (
    <div>
      <PageHeader title="System Settings" subtitle="Configure EduSpark institute parameters" />
      <Card className="max-w-2xl">
        <form onSubmit={save} className="space-y-4">
          {Object.entries(settings).map(([k, v]) => (
            <Input
              key={k}
              label={k.replace(/_/g, ' ').toUpperCase()}
              value={v}
              onChange={(e) => setSettings((s) => ({ ...s, [k]: e.target.value }))}
            />
          ))}
          <div className="pt-2 flex justify-end">
            <Button type="submit" loading={saving}><Save className="w-4 h-4" /> Save Settings</Button>
          </div>
        </form>
      </Card>
    </div>
  );
};
