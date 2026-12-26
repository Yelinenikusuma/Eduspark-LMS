import React, { useEffect, useState } from 'react';
import { Award, Code2, Trophy } from 'lucide-react';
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
import { useAuth } from '../../context/AuthContext';

const loadPage = (promise, setData, setLoading, toast) =>
  promise
    .then((response) => setData(response.data))
    .catch((error) => toast.error(extractError(error)))
    .finally(() => setLoading(false));

export const StudentCodingProblemsPage = () => {
  const toast = useToast();
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [target, setTarget] = useState(null);
  const [code, setCode] = useState('');
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    loadPage(api.get('/career/coding-problems'), setItems, setLoading, toast);
  }, []);

  const openProblem = (problem) => {
    setTarget(problem);
    setCode(problem.starter_code || '');
  };

  const submit = async () => {
    if (!target) return;
    setSubmitting(true);
    try {
      const { data } = await api.post('/career/coding-problems/submit', {
        problem_id: target.id,
        language: target.language,
        code,
      });
      toast[data.status === 'accepted' ? 'success' : 'info'](data.feedback);
      setTarget(null);
      loadPage(api.get('/career/coding-problems'), setItems, setLoading, toast);
    } catch (error) {
      toast.error(extractError(error));
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) return <SkeletonGrid count={6} />;

  return (
    <div className="space-y-6">
      <PageHeader title="Coding Problems" subtitle="Solve problems and earn EduSpark points" />
      <div className="grid md:grid-cols-2 gap-4">
        {items.map((problem) => (
          <Card key={problem.id}>
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="flex items-center gap-2"><Code2 className="w-4 h-4 text-brand-navy" /><h3 className="text-sm font-bold">{problem.title}</h3></div>
                <p className="text-xs text-brand-muted mt-2">{problem.description}</p>
              </div>
              {problem.solved ? <Badge color="green">Solved</Badge> : <Badge color="orange">{problem.difficulty}</Badge>}
            </div>
            <div className="flex items-center justify-between mt-4">
              <span className="text-xs text-brand-muted">{problem.language} • {problem.points} points</span>
              <Button size="sm" onClick={() => openProblem(problem)}>Open</Button>
            </div>
          </Card>
        ))}
      </div>
      <Modal open={Boolean(target)} onClose={() => setTarget(null)} title={target?.title || 'Coding Problem'} maxWidth="max-w-4xl">
        <div className="space-y-4">
          <p className="text-sm text-brand-muted">{target?.description}</p>
          <Textarea rows={16} value={code} onChange={(event) => setCode(event.target.value)} className="font-mono text-xs" />
          <Button className="w-full" loading={submitting} onClick={submit}>Submit Solution</Button>
        </div>
      </Modal>
    </div>
  );
};

export const StudentChallengesPage = () => {
  const toast = useToast();
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [target, setTarget] = useState(null);
  const [solution, setSolution] = useState('');
  const [url, setUrl] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const load = () => loadPage(api.get('/career/challenges'), setItems, setLoading, toast);
  useEffect(() => { load(); }, []);

  const submit = async () => {
    setSubmitting(true);
    try {
      const { data } = await api.post(`/career/challenges/${target.id}/submit`, {
        solution_text: solution,
        solution_url: url || null,
      });
      toast.success(data.message);
      setTarget(null);
      setSolution('');
      setUrl('');
      load();
    } catch (error) {
      toast.error(extractError(error));
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) return <SkeletonGrid count={6} />;

  return (
    <div className="space-y-6">
      <PageHeader title="Challenges" subtitle="Complete active learning challenges and earn points" />
      <div className="grid md:grid-cols-2 gap-4">
        {items.map((challenge) => (
          <Card key={challenge.id}>
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="flex items-center gap-2"><Trophy className="w-4 h-4 text-brand-orange" /><h3 className="text-sm font-bold">{challenge.title}</h3></div>
                <p className="text-xs text-brand-muted mt-2">{challenge.description}</p>
              </div>
              {challenge.submission ? <StatusBadge status={challenge.submission.status} /> : <Badge color="orange">{challenge.difficulty}</Badge>}
            </div>
            <div className="flex items-center justify-between mt-4">
              <span className="text-xs text-brand-muted">{challenge.points} points • {challenge.subject}</span>
              <Button size="sm" onClick={() => setTarget(challenge)}>{challenge.submission ? 'Update' : 'Submit'}</Button>
            </div>
          </Card>
        ))}
      </div>
      <Modal open={Boolean(target)} onClose={() => setTarget(null)} title={target?.title || 'Challenge'}>
        <div className="space-y-4">
          <Textarea label="Solution" rows={7} value={solution} onChange={(event) => setSolution(event.target.value)} />
          <Input label="Solution URL (optional)" value={url} onChange={(event) => setUrl(event.target.value)} />
          <Button className="w-full" loading={submitting} onClick={submit}>Submit Challenge</Button>
        </div>
      </Modal>
    </div>
  );
};

export const StudentCertificatesPage = () => {
  const toast = useToast();
  const { user } = useAuth();
  const [data, setData] = useState({ certificates: [], eligible_for_certificate: false, current_course_id: null });
  const [loading, setLoading] = useState(true);
  const [issuing, setIssuing] = useState(false);

  const load = () => loadPage(api.get('/student/certificates'), setData, setLoading, toast);
  useEffect(() => { load(); }, []);

  const issue = async () => {
    setIssuing(true);
    try {
      await api.post('/certificates/issue', {
        student_id: user.id,
        course_id: data.current_course_id,
        grade: 'Pass',
      });
    } catch (error) {
      toast.error(extractError(error));
    } finally {
      setIssuing(false);
      load();
    }
  };

  if (loading) return <SkeletonGrid count={4} />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Certificates"
        subtitle="Download certificates for completed EduSpark courses"
      />
      {data.eligible_for_certificate && data.current_course_id && (
        <Card>
          <div className="flex items-center justify-between gap-4">
            <div><p className="text-sm font-bold">Course completed</p><p className="text-xs text-brand-muted">Current progress: {data.current_progress}%</p></div>
            <Button loading={issuing} onClick={issue}><Award className="w-4 h-4" /> Generate Certificate</Button>
          </div>
        </Card>
      )}
      {data.certificates.length === 0 ? (
        <Card><p className="text-sm text-brand-muted py-8 text-center">No certificates issued yet.</p></Card>
      ) : (
        <div className="grid md:grid-cols-2 gap-4">
          {data.certificates.map((certificate) => (
            <Card key={certificate.id}>
              <div className="flex items-start justify-between gap-3">
                <div><div className="flex items-center gap-2"><Award className="w-4 h-4 text-brand-orange" /><h3 className="text-sm font-bold">{certificate.course_title}</h3></div><p className="text-xs text-brand-muted mt-2">{certificate.certificate_code} • {certificate.grade}</p></div>
                <StatusBadge status="completed" />
              </div>
              <Button
                size="sm"
                variant="outline"
                className="mt-4"
                onClick={() => downloadBlob(`/certificates/${certificate.id}/pdf`, `${certificate.certificate_code}.pdf`)}
              >
                Download PDF
              </Button>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
};
