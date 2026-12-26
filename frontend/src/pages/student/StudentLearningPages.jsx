import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  CalendarCheck,
  CheckCircle2,
  Download,
  FileText,
  PlayCircle,
  Upload,
} from 'lucide-react';
import {
  Button,
  Card,
  Input,
  Modal,
  PageHeader,
  SkeletonGrid,
  StatusBadge,
  TableSkeleton,
  Textarea,
} from '../../components/ui';
import api, { downloadBlob, extractError, uploadFile } from '../../services/api';
import { useToast } from '../../context/ToastContext';

const loadPage = (promise, setData, setLoading, toast) =>
  promise
    .then((response) => setData(response.data))
    .catch((error) => toast.error(extractError(error)))
    .finally(() => setLoading(false));

export const StudentClassesPage = () => {
  const toast = useToast();
  const [data, setData] = useState({ classes: [], schedules: [] });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadPage(api.get('/student/classes'), setData, setLoading, toast);
  }, []);

  if (loading) return <SkeletonGrid count={4} />;

  return (
    <div className="space-y-6">
      <PageHeader title="Classes" subtitle="Your assigned batch and course sessions" />
      <Card>
        <h3 className="text-base font-bold text-brand-text mb-4">Weekly Schedule</h3>
        {data.schedules.length === 0 ? (
          <p className="text-sm text-brand-muted py-4 text-center">No schedule published.</p>
        ) : (
          <div className="divide-y divide-slate-100">
            {data.schedules.map((item) => (
              <div key={item.id} className="py-3 flex items-center justify-between gap-3">
                <div>
                  <p className="text-sm font-bold text-brand-text">{item.title}</p>
                  <p className="text-xs text-brand-muted">{item.day_of_week} • {item.start_time}–{item.end_time} • {item.room_or_mode}</p>
                </div>
                {item.meeting_link && <a className="text-xs font-semibold text-brand-navy" href={item.meeting_link} target="_blank" rel="noreferrer">Join</a>}
              </div>
            ))}
          </div>
        )}
      </Card>
      <div className="grid md:grid-cols-2 gap-4">
        {data.classes.map((item) => (
          <Card key={item.id}>
            <div className="flex items-start justify-between gap-3">
              <div>
                <h3 className="text-sm font-bold text-brand-text">{item.title}</h3>
                <p className="text-xs text-brand-muted mt-1">{item.description}</p>
              </div>
              <StatusBadge status={item.status} />
            </div>
            {item.meeting_link || item.video_url ? (
              <a href={item.meeting_link || item.video_url} target="_blank" rel="noreferrer" className="mt-4 inline-flex items-center gap-2 text-xs font-semibold text-brand-navy">
                <PlayCircle className="w-4 h-4" /> Open session
              </a>
            ) : null}
          </Card>
        ))}
      </div>
    </div>
  );
};

export const StudentNotesPage = () => {
  const toast = useToast();
  const [items, setItems] = useState([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);

  const load = (searchValue = '') =>
    loadPage(api.get('/student/notes', { params: searchValue ? { search: searchValue } : {} }), setItems, setLoading, toast);

  useEffect(() => { load(); }, []);

  const openNote = async (item) => {
    try {
      const { data } = await api.post(`/student/notes/${item.id}/download`);
      downloadBlob(data.file_url, item.file_name || `${item.title}.pdf`);
    } catch (error) {
      toast.error(extractError(error));
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader title="Notes & Resources" subtitle="Study materials from your assigned course" />
      <Card padding="p-4">
        <form onSubmit={(event) => { event.preventDefault(); load(search); }} className="flex gap-2">
          <Input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search notes..." className="max-w-md" />
          <Button type="submit" variant="secondary">Search</Button>
        </form>
      </Card>
      {loading ? <TableSkeleton /> : (
        <div className="grid md:grid-cols-2 gap-4">
          {items.map((item) => (
            <Card key={item.id}>
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <div className="flex items-center gap-2"><FileText className="w-4 h-4 text-brand-navy" /><h3 className="text-sm font-bold truncate">{item.title}</h3></div>
                  <p className="text-xs text-brand-muted mt-1">{item.subject} • {item.file_type}</p>
                  {item.description && <p className="text-xs text-brand-muted mt-2">{item.description}</p>}
                </div>
                <Button size="sm" variant="outline" onClick={() => openNote(item)}><Download className="w-3.5 h-3.5" /> Download</Button>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
};

export const StudentAssignmentsPage = () => {
  const toast = useToast();
  const [items, setItems] = useState([]);
  const [target, setTarget] = useState(null);
  const [text, setText] = useState('');
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const load = () => loadPage(api.get('/student/assignments'), setItems, setLoading, toast);
  useEffect(() => { load(); }, []);

  const submit = async (event) => {
    event.preventDefault();
    setSaving(true);
    try {
      let uploaded = null;
      if (file) uploaded = await uploadFile(file, 'assignments');
      await api.post('/student/submissions', {
        assignment_id: target.id,
        submission_text: text,
        file_url: uploaded?.file_url || null,
        file_name: uploaded?.file_name || null,
      });
      toast.success('Assignment submitted successfully.');
      setTarget(null);
      setText('');
      setFile(null);
      load();
    } catch (error) {
      toast.error(extractError(error));
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <TableSkeleton />;

  return (
    <div className="space-y-6">
      <PageHeader title="Assignments" subtitle="Submit work for your assigned course and batch" />
      <div className="space-y-4">
        {items.map((item) => (
          <Card key={item.id}>
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div>
                <h3 className="text-sm font-bold text-brand-text">{item.title}</h3>
                <p className="text-xs text-brand-muted mt-1">{item.description}</p>
                <p className="text-xs text-brand-muted mt-2">Due: {item.due_date || 'No due date'} • {item.max_marks} marks</p>
              </div>
              <div className="flex items-center gap-2">
                {item.submission && <StatusBadge status={item.submission.status} />}
                <Button size="sm" onClick={() => { setTarget(item); setText(item.submission?.submission_text || ''); }}>
                  {item.submission ? 'Update' : 'Submit'}
                </Button>
              </div>
            </div>
          </Card>
        ))}
      </div>
      <Modal open={Boolean(target)} onClose={() => setTarget(null)} title={target?.title || 'Assignment'}>
        <form onSubmit={submit} className="space-y-4">
          <Textarea label="Submission text" rows={5} value={text} onChange={(event) => setText(event.target.value)} />
          <Input label="Attachment" type="file" onChange={(event) => setFile(event.target.files?.[0] || null)} />
          <Button type="submit" loading={saving} className="w-full"><Upload className="w-4 h-4" /> Submit Assignment</Button>
        </form>
      </Modal>
    </div>
  );
};

export const StudentAttendancePage = () => {
  const toast = useToast();
  const [data, setData] = useState({ summary: {}, records: [] });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadPage(api.get('/student/attendance'), setData, setLoading, toast);
  }, []);

  if (loading) return <SkeletonGrid count={5} />;

  const summary = data.summary;
  return (
    <div className="space-y-6">
      <PageHeader title="Attendance" subtitle="Attendance recorded for your active batch" />
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
        {[
          ['Percentage', `${summary.percentage}%`],
          ['Total', summary.total_days],
          ['Present', summary.present],
          ['Late', summary.late],
          ['Absent', summary.absent],
        ].map(([label, value]) => (
          <Card key={label}><p className="text-xs text-brand-muted">{label}</p><p className="text-2xl font-extrabold text-brand-text mt-1">{value}</p></Card>
        ))}
      </div>
      <Card>
        <div className="divide-y divide-slate-100">
          {data.records.map((record) => (
            <div key={record.id} className="py-3 flex items-center justify-between">
              <div className="flex items-center gap-2"><CalendarCheck className="w-4 h-4 text-brand-navy" /><span className="text-sm font-semibold">{record.attendance_date}</span></div>
              <StatusBadge status={record.status} />
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
};
