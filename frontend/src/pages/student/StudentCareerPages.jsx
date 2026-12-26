import React, { useEffect, useState } from 'react';
import {
  Award,
  Briefcase,
  CheckCircle2,
  Download,
  Mic,
  Trophy,
  Code2,
  BookMarked,
  Play,
  Save,
} from 'lucide-react';
import {
  Badge,
  Button,
  Card,
  Input,
  Modal,
  PageHeader,
  Select,
  SkeletonGrid,
  StatusBadge,
  TableSkeleton,
  Textarea,
} from '../../components/ui';
import api, { downloadBlob, extractError } from '../../services/api';
import { useToast } from '../../context/ToastContext';

const loadPage = (promise, setData, setLoading, toast) =>
  promise
    .then((response) => setData(response.data))
    .catch((error) => toast.error(extractError(error)))
    .finally(() => setLoading(false));

export const StudentResumePage = () => {
  const toast = useToast();
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [form, setForm] = useState({
    title: 'My Resume',
    template: 'executive',
    summary: '',
    skills: '',
    education: '',
    experience: '',
    projects: '',
  });

  useEffect(() => {
    api.get('/student/resume')
      .then((response) => {
        setItems(response.data);
        if (response.data[0]?.data_json) setForm((current) => ({ ...current, ...response.data[0].data_json }));
      })
      .catch((error) => toast.error(extractError(error)))
      .finally(() => setLoading(false));
  }, []);

  const save = async (event) => {
    event.preventDefault();
    setSaving(true);
    try {
      const dataJson = {
        summary: form.summary,
        skills: form.skills,
        education: form.education,
        experience: form.experience,
        projects: form.projects,
      };
      await api.post('/student/resume', { title: form.title, template: form.template, data_json: dataJson });
      toast.success('Resume saved.');
    } catch (error) {
      toast.error(extractError(error));
    } finally {
      setSaving(false);
    }
  };

  const downloadResume = async (resume) => {
    try {
      await downloadBlob(`/student/resume/${resume.id}/pdf`, 'EduSpark-Resume.pdf');
    } catch (error) {
      toast.error(extractError(error));
    }
  };

  if (loading) return <TableSkeleton />;

  return (
    <div className="space-y-6">
      <PageHeader title="Resume Builder" subtitle="Create and download your EduSpark resume" />
      <Card>
        <form onSubmit={save} className="grid sm:grid-cols-2 gap-4">
          <Input label="Resume title" value={form.title} onChange={(event) => setForm({ ...form, title: event.target.value })} />
          <Select label="Template" value={form.template} onChange={(event) => setForm({ ...form, template: event.target.value })}>
            <option value="executive">Executive</option>
            <option value="modern">Modern</option>
            <option value="classic">Classic</option>
          </Select>
          <div className="sm:col-span-2"><Textarea label="Professional summary" rows={3} value={form.summary} onChange={(event) => setForm({ ...form, summary: event.target.value })} /></div>
          <Textarea label="Skills" rows={3} value={form.skills} onChange={(event) => setForm({ ...form, skills: event.target.value })} />
          <Textarea label="Education" rows={3} value={form.education} onChange={(event) => setForm({ ...form, education: event.target.value })} />
          <Textarea label="Experience" rows={4} value={form.experience} onChange={(event) => setForm({ ...form, experience: event.target.value })} />
          <Textarea label="Projects" rows={4} value={form.projects} onChange={(event) => setForm({ ...form, projects: event.target.value })} />
          <div className="sm:col-span-2"><Button type="submit" loading={saving}><Save className="w-4 h-4" /> Save Resume</Button></div>
        </form>
      </Card>
      {items.length > 0 && (
        <Card>
          {items.map((item) => (
            <div key={item.id} className="flex items-center justify-between">
              <div><p className="text-sm font-bold">{item.title}</p><p className="text-xs text-brand-muted">{item.template}</p></div>
              <Button size="sm" variant="outline" onClick={() => downloadResume(item)}><Download className="w-4 h-4" /> PDF</Button>
            </div>
          ))}
        </Card>
      )}
    </div>
  );
};

export const StudentInterviewKitPage = () => {
  const toast = useToast();
  const [data, setData] = useState({ categories: [], items: [] });
  const [category, setCategory] = useState('All');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);

  const load = () => loadPage(api.get('/career/interview-kit', { params: { category, search } }), setData, setLoading, toast);
  useEffect(() => { load(); }, [category]);

  return (
    <div className="space-y-6">
      <PageHeader title="Interview Kit" subtitle="Review real preparation questions and answers" />
      <Card padding="p-4">
        <div className="flex flex-wrap gap-2">
          <Select value={category} onChange={(event) => setCategory(event.target.value)} className="w-48">
            <option value="All">All categories</option>
            {data.categories.map((item) => <option key={item} value={item}>{item}</option>)}
          </Select>
          <Input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search questions" className="w-64" />
          <Button variant="secondary" onClick={load}>Search</Button>
        </div>
      </Card>
      {loading ? <TableSkeleton /> : (
        <div className="space-y-3">
          {data.items.map((item) => (
            <Card key={item.id}>
              <div className="flex items-start justify-between gap-3">
                <div><p className="text-sm font-bold text-brand-text">{item.question}</p><p className="text-sm text-brand-muted mt-2">{item.answer}</p></div>
                <Badge color="navy">{item.difficulty}</Badge>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
};

export const StudentJobDrivesPage = () => {
  const toast = useToast();
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);

  const load = () => loadPage(api.get('/student/job-drives'), setItems, setLoading, toast);
  useEffect(() => { load(); }, []);

  const apply = async (drive) => {
    if (!drive.eligible) return;
    try {
      await api.post('/student/job-applications', { job_drive_id: drive.id });
      toast.success('Application submitted.');
      load();
    } catch (error) {
      toast.error(extractError(error));
    }
  };

  if (loading) return <SkeletonGrid count={6} />;

  return (
    <div className="space-y-6">
      <PageHeader title="Job Drives" subtitle="Apply to published EduSpark placement opportunities" />
      <div className="grid md:grid-cols-2 gap-4">
        {items.map((drive) => (
          <Card key={drive.id}>
            <div className="flex items-start justify-between gap-3">
              <div><h3 className="text-base font-bold">{drive.role_title}</h3><p className="text-sm text-brand-navy font-semibold">{drive.company_name}</p></div>
              {drive.application ? <StatusBadge status={drive.application.status} /> : <StatusBadge status={drive.eligible ? 'active' : 'absent'} />}
            </div>
            <p className="text-xs text-brand-muted mt-3">{drive.location} • {drive.package_ctc || 'Package not specified'} • {drive.job_type}</p>
            {drive.description && <p className="text-sm text-brand-muted mt-3">{drive.description}</p>}
            {!drive.eligible && drive.ineligibility_reasons.map((reason) => <p key={reason} className="text-xs text-rose-600 mt-2">{reason}</p>)}
            {!drive.application && <Button size="sm" className="mt-4" disabled={!drive.eligible} onClick={() => apply(drive)}>Apply</Button>}
          </Card>
        ))}
      </div>
    </div>
  );
};

export const StudentMockInterviewPage = () => {
  const toast = useToast();
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [active, setActive] = useState(null);
  const [answers, setAnswers] = useState({});

  const load = () => loadPage(api.get('/career/mock-interviews'), setItems, setLoading, toast);
  useEffect(() => { load(); }, []);

  const start = async () => {
    try {
      const { data } = await api.post('/career/mock-interviews/start', { interview_type: 'technical', subject: 'Python', duration_minutes: 20, question_count: 5 });
      setActive(data);
      setAnswers({});
    } catch (error) {
      toast.error(extractError(error));
    }
  };

  const submit = async () => {
    try {
      const payload = { answers: active.questions_json.map((question) => ({ question: question.question, answer: answers[question.id] || '' })) };
      await api.post(`/career/mock-interviews/${active.id}/submit`, payload);
      toast.success('Mock interview submitted.');
      setActive(null);
      load();
    } catch (error) {
      toast.error(extractError(error));
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader title="Mock Interview" subtitle="Start a timed practice interview" actions={<Button onClick={start}><Mic className="w-4 h-4" /> Start Interview</Button>} />
      {loading ? <TableSkeleton /> : (
        <div className="grid md:grid-cols-2 gap-4">
          {items.map((item) => (
            <Card key={item.id}><div className="flex items-center justify-between"><div><p className="text-sm font-bold">{item.subject} • {item.interview_type}</p><p className="text-xs text-brand-muted">{item.status}</p></div>{item.score !== null && <Badge color="green">{item.score}%</Badge>}</div>{item.feedback && <p className="text-sm text-brand-muted mt-3">{item.feedback}</p>}</Card>
          ))}
        </div>
      )}
      <Modal open={Boolean(active)} onClose={() => setActive(null)} title="Practice Interview" maxWidth="max-w-3xl">
        <div className="space-y-4">
          {active?.questions_json.map((question, index) => (
            <Textarea key={question.id} label={`${index + 1}. ${question.question}`} rows={3} value={answers[question.id] || ''} onChange={(event) => setAnswers({ ...answers, [question.id]: event.target.value })} />
          ))}
          <Button className="w-full" onClick={submit}>Submit Answers</Button>
        </div>
      </Modal>
    </div>
  );
};
