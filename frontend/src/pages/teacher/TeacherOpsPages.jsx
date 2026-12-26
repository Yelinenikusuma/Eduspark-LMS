import React, { useEffect, useState } from 'react';
import { Plus, Trash2, CheckCircle2 } from 'lucide-react';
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

export const TeacherClassesPage = () => {
  const toast = useToast();
  const [classes, setClasses] = useState([]);
  const [courses, setCourses] = useState([]);
  const [batches, setBatches] = useState([]);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({
    course_id: '', batch_id: '', title: '', description: '', class_type: 'live',
    video_url: '', meeting_link: '', scheduled_at: '', duration_minutes: 60, status: 'scheduled',
  });

  const load = async () => {
    const [cl, c, b] = await Promise.all([api.get('/teacher/classes'), api.get('/teacher/courses'), api.get('/teacher/batches')]);
    setClasses(cl.data); setCourses(c.data); setBatches(b.data);
  };
  useEffect(() => { load(); }, []);

  const save = async (e) => {
    e.preventDefault();
    try {
      await api.post('/teacher/classes', {
        ...form,
        course_id: Number(form.course_id),
        batch_id: form.batch_id ? Number(form.batch_id) : null,
        duration_minutes: Number(form.duration_minutes),
        scheduled_at: form.scheduled_at ? new Date(form.scheduled_at).toISOString() : null,
      });
      toast.success('Class added & students notified!');
      setOpen(false);
      load();
    } catch (err) { toast.error(extractError(err)); }
  };

  const remove = async (id) => {
    await api.delete(`/teacher/classes/${id}`);
    toast.success('Class deleted.');
    load();
  };

  return (
    <div>
      <PageHeader title="Video & Live Classes" subtitle="Upload recorded sessions or schedule live classes" actions={<Button onClick={() => setOpen(true)}><Plus className="w-4 h-4" /> Add Class</Button>} />
      <div className="grid md:grid-cols-2 gap-4">
        {classes.map((cl) => (
          <Card key={cl.id} className="space-y-2">
            <div className="flex items-center justify-between">
              <div className="flex gap-2"><Badge color={cl.class_type === 'live' ? 'orange' : 'navy'}>{cl.class_type}</Badge><StatusBadge status={cl.status} /></div>
              <button onClick={() => remove(cl.id)} className="text-rose-500 hover:text-rose-700"><Trash2 className="w-4 h-4" /></button>
            </div>
            <h3 className="font-bold text-brand-text">{cl.title}</h3>
            <p className="text-xs text-brand-muted">{cl.course_title} {cl.batch_number ? `• ${cl.batch_number}` : ''} • {cl.duration_minutes} mins</p>
            {cl.meeting_link && <a href={cl.meeting_link} target="_blank" rel="noreferrer" className="text-xs font-semibold text-brand-navy hover:underline block">Meeting Link →</a>}
          </Card>
        ))}
      </div>
      <Modal open={open} onClose={() => setOpen(false)} title="Schedule Live or Recorded Class">
        <form onSubmit={save} className="space-y-4">
          <Select label="Course *" required value={form.course_id} onChange={(e) => setForm({ ...form, course_id: e.target.value })}>
            <option value="">Select course...</option>
            {courses.map((c) => <option key={c.id} value={c.id}>{c.title}</option>)}
          </Select>
          <Select label="Batch" value={form.batch_id} onChange={(e) => setForm({ ...form, batch_id: e.target.value })}>
            <option value="">All batches for course</option>
            {batches.map((b) => <option key={b.id} value={b.id}>{b.batch_number} – {b.name}</option>)}
          </Select>
          <Input label="Title *" required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
          <div className="grid grid-cols-2 gap-3">
            <Select label="Type" value={form.class_type} onChange={(e) => setForm({ ...form, class_type: e.target.value })}>
              <option value="live">Live Class</option>
              <option value="recorded">Recorded Video</option>
            </Select>
            <Input label="Duration (min)" type="number" value={form.duration_minutes} onChange={(e) => setForm({ ...form, duration_minutes: e.target.value })} />
          </div>
          {form.class_type === 'live' ? (
            <>
              <Input label="Meeting Link" placeholder="https://meet.google.com/..." value={form.meeting_link} onChange={(e) => setForm({ ...form, meeting_link: e.target.value })} />
              <Input label="Scheduled At" type="datetime-local" value={form.scheduled_at} onChange={(e) => setForm({ ...form, scheduled_at: e.target.value })} />
            </>
          ) : (
            <Input label="Video URL" placeholder="https://..." value={form.video_url} onChange={(e) => setForm({ ...form, video_url: e.target.value })} />
          )}
          <Textarea label="Description" rows={2} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          <div className="flex justify-end gap-2">
            <Button variant="secondary" type="button" onClick={() => setOpen(false)}>Cancel</Button>
            <Button type="submit">Save Class</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

export const TeacherSchedulePage = () => {
  const toast = useToast();
  const [items, setItems] = useState([]);
  const [batches, setBatches] = useState([]);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ batch_id: '', title: '', day_of_week: 'Monday', start_time: '09:30', end_time: '11:00', meeting_link: '', room_or_mode: 'Online Live' });
  const load = async () => {
    const [s, b] = await Promise.all([api.get('/teacher/schedules'), api.get('/teacher/batches')]);
    setItems(s.data); setBatches(b.data);
  };
  useEffect(() => { load(); }, []);
  const save = async (e) => {
    e.preventDefault();
    try {
      await api.post('/teacher/schedules', { ...form, batch_id: Number(form.batch_id) });
      toast.success('Weekly slot added!');
      setOpen(false);
      load();
    } catch (err) { toast.error(extractError(err)); }
  };
  return (
    <div>
      <PageHeader title="Class Schedule" subtitle="Weekly recurring timetable for your assigned batches" actions={<Button onClick={() => setOpen(true)}><Plus className="w-4 h-4" /> Add Slot</Button>} />
      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {items.map((s) => (
          <Card key={s.id} className="space-y-1.5">
            <Badge color="orange">{s.day_of_week}</Badge>
            <h3 className="font-bold text-brand-text">{s.title}</h3>
            <p className="text-xs font-semibold text-brand-navy">{s.batch_number} • {s.start_time} – {s.end_time}</p>
            <p className="text-xs text-brand-muted">{s.room_or_mode}</p>
          </Card>
        ))}
      </div>
      <Modal open={open} onClose={() => setOpen(false)} title="Add Weekly Schedule Slot">
        <form onSubmit={save} className="space-y-4">
          <Select label="Batch *" required value={form.batch_id} onChange={(e) => setForm({ ...form, batch_id: e.target.value })}>
            <option value="">Choose batch...</option>
            {batches.map((b) => <option key={b.id} value={b.id}>{b.batch_number} – {b.name}</option>)}
          </Select>
          <Input label="Session Title *" required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
          <Select label="Day" value={form.day_of_week} onChange={(e) => setForm({ ...form, day_of_week: e.target.value })}>
            {['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'].map((d) => <option key={d} value={d}>{d}</option>)}
          </Select>
          <div className="grid grid-cols-2 gap-3">
            <Input label="Start Time" type="time" value={form.start_time} onChange={(e) => setForm({ ...form, start_time: e.target.value })} />
            <Input label="End Time" type="time" value={form.end_time} onChange={(e) => setForm({ ...form, end_time: e.target.value })} />
          </div>
          <Input label="Meeting Link" value={form.meeting_link} onChange={(e) => setForm({ ...form, meeting_link: e.target.value })} />
          <div className="flex justify-end gap-2"><Button variant="secondary" type="button" onClick={() => setOpen(false)}>Cancel</Button><Button type="submit">Add Slot</Button></div>
        </form>
      </Modal>
    </div>
  );
};

export const TeacherBatchesPage = () => {
  const [batches, setBatches] = useState([]);
  useEffect(() => { api.get('/teacher/batches').then((r) => setBatches(r.data)); }, []);
  return (
    <div>
      <PageHeader title="My Batches" subtitle="Cohorts assigned to you by Kusuma" />
      <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-5">
        {batches.map((b) => (
          <Card key={b.id} className="space-y-2">
            <div className="flex justify-between"><Badge color="navy">{b.batch_number}</Badge><StatusBadge status={b.status} /></div>
            <h3 className="text-lg font-extrabold text-brand-text">{b.name}</h3>
            <p className="text-sm font-semibold text-brand-navy">{b.course_title}</p>
            <p className="text-xs text-brand-muted">{b.students_count} / {b.max_students} students enrolled</p>
          </Card>
        ))}
      </div>
    </div>
  );
};

export const TeacherStudentsPage = () => {
  const [students, setStudents] = useState([]);
  useEffect(() => { api.get('/teacher/students').then((r) => setStudents(r.data)); }, []);
  return (
    <div>
      <PageHeader title="My Students" subtitle="Learners in your authorized batches" />
      <Card padding="p-0" className="overflow-hidden">
        {students.length === 0 ? <EmptyState title="No students yet" /> : (
          <table className="w-full text-sm">
            <thead className="bg-slate-50 border-b border-slate-200 text-left text-xs uppercase font-bold text-brand-muted">
              <tr><th className="px-5 py-3">Student</th><th className="px-5 py-3">ID</th><th className="px-5 py-3">Batch</th><th className="px-5 py-3">Progress</th><th className="px-5 py-3">Attendance</th></tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {students.map((s) => (
                <tr key={`${s.id}-${s.batch_id}`}>
                  <td className="px-5 py-3"><p className="font-bold">{s.full_name}</p><p className="text-xs text-brand-muted">{s.email}</p></td>
                  <td className="px-5 py-3 font-mono text-xs">{s.student_code}</td>
                  <td className="px-5 py-3"><Badge color="navy">{s.batch_number}</Badge></td>
                  <td className="px-5 py-3 font-semibold">{s.progress_percent}%</td>
                  <td className="px-5 py-3 font-semibold">{s.attendance_percent}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
    </div>
  );
};

export const TeacherAttendancePage = () => {
  const toast = useToast();
  const [batches, setBatches] = useState([]);
  const [batchId, setBatchId] = useState('');
  const [attDate, setAttDate] = useState(new Date().toISOString().slice(0, 10));
  const [students, setStudents] = useState([]);
  const [marks, setMarks] = useState({});
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    api.get('/teacher/batches').then((r) => {
      setBatches(r.data);
      if (r.data[0]) setBatchId(String(r.data[0].id));
    });
  }, []);

  useEffect(() => {
    if (!batchId) return;
    api.get(`/teacher/students?batch_id=${batchId}`).then((r) => {
      setStudents(r.data);
      const init = {};
      r.data.forEach((s) => { init[s.id] = 'present'; });
      setMarks(init);
    });
  }, [batchId]);

  const submit = async () => {
    setSaving(true);
    try {
      const records = students.map((s) => ({ student_id: s.id, status: marks[s.id] || 'present' }));
      const { data } = await api.post('/teacher/attendance', {
        batch_id: Number(batchId),
        attendance_date: attDate,
        records,
      });
      toast.success(data.message);
    } catch (err) { toast.error(extractError(err)); } finally { setSaving(false); }
  };

  return (
    <div className="space-y-4">
      <PageHeader title="Mark Attendance" subtitle="Daily batch attendance tracking" />
      <Card>
        <div className="flex flex-wrap gap-4 items-end">
          <Select label="Batch" value={batchId} onChange={(e) => setBatchId(e.target.value)} className="w-64">
            {batches.map((b) => <option key={b.id} value={b.id}>{b.batch_number} – {b.name}</option>)}
          </Select>
          <Input label="Date" type="date" value={attDate} onChange={(e) => setAttDate(e.target.value)} />
          <Button onClick={submit} loading={saving} disabled={!students.length}><CheckCircle2 className="w-4 h-4" /> Save Attendance</Button>
        </div>
      </Card>
      <Card padding="p-0" className="overflow-hidden">
        {students.length === 0 ? <EmptyState title="No students in batch" /> : (
          <table className="w-full text-sm">
            <thead className="bg-slate-50 border-b border-slate-200 text-left text-xs uppercase font-bold text-brand-muted">
              <tr><th className="px-5 py-3">Student</th><th className="px-5 py-3">ID</th><th className="px-5 py-3">Status</th></tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {students.map((s) => (
                <tr key={s.id}>
                  <td className="px-5 py-3 font-bold">{s.full_name}</td>
                  <td className="px-5 py-3 font-mono text-xs">{s.student_code}</td>
                  <td className="px-5 py-3">
                    <div className="flex gap-2">
                      {['present', 'absent', 'late', 'excused'].map((st) => (
                        <button
                          key={st}
                          onClick={() => setMarks((m) => ({ ...m, [s.id]: st }))}
                          className={`px-3 py-1 rounded-lg text-xs font-bold capitalize transition ${
                            marks[s.id] === st
                              ? st === 'present' ? 'bg-emerald-600 text-white' : st === 'absent' ? 'bg-rose-600 text-white' : 'bg-brand-orange text-white'
                              : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                          }`}
                        >
                          {st}
                        </button>
                      ))}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
    </div>
  );
};

export const TeacherAssignmentsPage = () => {
  const toast = useToast();
  const [items, setItems] = useState([]);
  const [courses, setCourses] = useState([]);
  const [batches, setBatches] = useState([]);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ course_id: '', batch_id: '', title: '', description: '', due_date: new Date(Date.now() + 7 * 86400000).toISOString().slice(0, 16), max_marks: 100 });

  const load = async () => {
    const [a, c, b] = await Promise.all([api.get('/teacher/assignments'), api.get('/teacher/courses'), api.get('/teacher/batches')]);
    setItems(a.data); setCourses(c.data); setBatches(b.data);
  };
  useEffect(() => { load(); }, []);

  const save = async (e) => {
    e.preventDefault();
    try {
      await api.post('/teacher/assignments', {
        ...form,
        course_id: Number(form.course_id),
        batch_id: form.batch_id ? Number(form.batch_id) : null,
        max_marks: Number(form.max_marks),
        due_date: new Date(form.due_date).toISOString(),
      });
      toast.success('Assignment published!');
      setOpen(false);
      load();
    } catch (err) { toast.error(extractError(err)); }
  };

  return (
    <div>
      <PageHeader title="Assignments" subtitle="Create coursework and track submissions" actions={<Button onClick={() => setOpen(true)}><Plus className="w-4 h-4" /> Create Assignment</Button>} />
      <div className="grid md:grid-cols-2 gap-4">
        {items.map((a) => (
          <Card key={a.id} className="space-y-2">
            <div className="flex justify-between"><Badge color="navy">{a.batch_number || 'All Batches'}</Badge><StatusBadge status={a.status} /></div>
            <h3 className="font-bold text-brand-text">{a.title}</h3>
            <p className="text-xs text-brand-muted line-clamp-2">{a.description}</p>
            <div className="flex justify-between text-xs font-semibold pt-2 border-t border-slate-100">
              <span>Due: {a.due_date ? new Date(a.due_date).toLocaleDateString() : '—'}</span>
              <span className="text-brand-navy">{a.graded_count}/{a.submissions_count} graded • Max {a.max_marks}</span>
            </div>
          </Card>
        ))}
      </div>
      <Modal open={open} onClose={() => setOpen(false)} title="Create Assignment">
        <form onSubmit={save} className="space-y-4">
          <Select label="Course *" required value={form.course_id} onChange={(e) => setForm({ ...form, course_id: e.target.value })}>
            <option value="">Select course...</option>
            {courses.map((c) => <option key={c.id} value={c.id}>{c.title}</option>)}
          </Select>
          <Select label="Batch" value={form.batch_id} onChange={(e) => setForm({ ...form, batch_id: e.target.value })}>
            <option value="">All batches</option>
            {batches.map((b) => <option key={b.id} value={b.id}>{b.batch_number}</option>)}
          </Select>
          <Input label="Title *" required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
          <Textarea label="Instructions *" required rows={3} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          <div className="grid grid-cols-2 gap-3">
            <Input label="Due Date *" type="datetime-local" required value={form.due_date} onChange={(e) => setForm({ ...form, due_date: e.target.value })} />
            <Input label="Max Marks" type="number" value={form.max_marks} onChange={(e) => setForm({ ...form, max_marks: e.target.value })} />
          </div>
          <div className="flex justify-end gap-2"><Button variant="secondary" type="button" onClick={() => setOpen(false)}>Cancel</Button><Button type="submit">Publish</Button></div>
        </form>
      </Modal>
    </div>
  );
};

export const TeacherSubmissionsPage = () => {
  const toast = useToast();
  const [subs, setSubs] = useState([]);
  const [target, setTarget] = useState(null);
  const [marks, setMarks] = useState('');
  const [feedback, setFeedback] = useState('');

  const load = () => api.get('/teacher/submissions').then((r) => setSubs(r.data));
  useEffect(() => { load(); }, []);

  const grade = async (e) => {
    e.preventDefault();
    try {
      await api.put(`/teacher/submissions/${target.id}/grade`, { marks: Number(marks), feedback, status: 'graded' });
      toast.success('Submission graded & student notified!');
      setTarget(null);
      load();
    } catch (err) { toast.error(extractError(err)); }
  };

  return (
    <div>
      <PageHeader title="Student Submissions" subtitle="Review, download files, award marks, and give feedback" />
      <Card padding="p-0" className="overflow-hidden">
        {subs.length === 0 ? <EmptyState title="No submissions received yet" /> : (
          <table className="w-full text-sm">
            <thead className="bg-slate-50 border-b border-slate-200 text-left text-xs uppercase font-bold text-brand-muted">
              <tr><th className="px-5 py-3">Student</th><th className="px-5 py-3">Assignment</th><th className="px-5 py-3">Status</th><th className="px-5 py-3">Marks</th><th className="px-5 py-3 text-right">Action</th></tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {subs.map((s) => (
                <tr key={s.id}>
                  <td className="px-5 py-3 font-bold">{s.student_name}</td>
                  <td className="px-5 py-3">{s.assignment_title}</td>
                  <td className="px-5 py-3"><StatusBadge status={s.status} /></td>
                  <td className="px-5 py-3 font-semibold">{s.marks !== null ? `${s.marks}/${s.max_marks}` : '—'}</td>
                  <td className="px-5 py-3 text-right">
                    <Button size="sm" variant="outline" onClick={() => { setTarget(s); setMarks(s.marks ?? ''); setFeedback(s.feedback || ''); }}>
                      Evaluate
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
      <Modal open={Boolean(target)} onClose={() => setTarget(null)} title={`Evaluate — ${target?.student_name}`}>
        <form onSubmit={grade} className="space-y-4">
          <div className="rounded-xl bg-slate-50 p-3 text-sm">
            <p className="font-bold">{target?.assignment_title}</p>
            <p className="text-brand-muted mt-1 whitespace-pre-wrap">{target?.submission_text || 'No written notes.'}</p>
            {target?.file_url && <a href={target.file_url} target="_blank" rel="noreferrer" className="text-xs font-semibold text-brand-navy hover:underline mt-2 inline-block">Download: {target.file_name}</a>}
          </div>
          <Input label={`Marks (Max ${target?.max_marks}) *`} type="number" required max={target?.max_marks} min="0" value={marks} onChange={(e) => setMarks(e.target.value)} />
          <Textarea label="Feedback" rows={3} value={feedback} onChange={(e) => setFeedback(e.target.value)} />
          <div className="flex justify-end gap-2"><Button variant="secondary" type="button" onClick={() => setTarget(null)}>Cancel</Button><Button type="submit">Save Grade</Button></div>
        </form>
      </Modal>
    </div>
  );
};

export const TeacherQuizzesPage = () => {
  const toast = useToast();
  const [quizzes, setQuizzes] = useState([]);
  const [courses, setCourses] = useState([]);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ course_id: '', title: '', quiz_type: 'quiz', duration_minutes: 20, passing_marks: 10 });
  const [qText, setQText] = useState('');
  const [qCorrect, setQCorrect] = useState('');

  const load = async () => {
    const [q, c] = await Promise.all([api.get('/quizzes/teacher'), api.get('/teacher/courses')]);
    setQuizzes(q.data); setCourses(c.data);
  };
  useEffect(() => { load(); }, []);

  const create = async (e) => {
    e.preventDefault();
    try {
      await api.post('/quizzes/teacher', {
        ...form,
        course_id: Number(form.course_id),
        duration_minutes: Number(form.duration_minutes),
        passing_marks: Number(form.passing_marks),
        questions: qText ? [{ question_text: qText, question_type: 'mcq', options_json: ['Option A', 'Option B', 'Option C', 'Option D'], correct_answer: qCorrect || 'Option A', marks: 10 }] : [],
      });
      toast.success('Quiz published!');
      setOpen(false);
      load();
    } catch (err) { toast.error(extractError(err)); }
  };

  return (
    <div>
      <PageHeader title="Quizzes & Examinations" subtitle="Create assessments with MCQ, True/False, and Short Answer questions" actions={<Button onClick={() => setOpen(true)}><Plus className="w-4 h-4" /> New Quiz</Button>} />
      <div className="grid md:grid-cols-2 gap-4">
        {quizzes.map((q) => (
          <Card key={q.id} className="space-y-2">
            <div className="flex justify-between"><Badge color="navy">{q.quiz_type}</Badge><span className="text-xs font-semibold text-brand-muted">{q.duration_minutes} mins</span></div>
            <h3 className="font-bold text-brand-text">{q.title}</h3>
            <p className="text-xs text-brand-muted">{q.course_title} • {q.questions_count} questions • {q.total_marks} marks • {q.attempts_count} attempts</p>
          </Card>
        ))}
      </div>
      <Modal open={open} onClose={() => setOpen(false)} title="Create Quiz / Exam">
        <form onSubmit={create} className="space-y-4">
          <Select label="Course *" required value={form.course_id} onChange={(e) => setForm({ ...form, course_id: e.target.value })}>
            <option value="">Select course...</option>
            {courses.map((c) => <option key={c.id} value={c.id}>{c.title}</option>)}
          </Select>
          <Input label="Title *" required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
          <div className="grid grid-cols-3 gap-2">
            <Select label="Type" value={form.quiz_type} onChange={(e) => setForm({ ...form, quiz_type: e.target.value })}>
              <option value="quiz">Quiz</option><option value="exam">Exam</option>
            </Select>
            <Input label="Minutes" type="number" value={form.duration_minutes} onChange={(e) => setForm({ ...form, duration_minutes: e.target.value })} />
            <Input label="Pass Marks" type="number" value={form.passing_marks} onChange={(e) => setForm({ ...form, passing_marks: e.target.value })} />
          </div>
          <Input label="Initial Question (optional)" value={qText} onChange={(e) => setQText(e.target.value)} placeholder="Enter question prompt..." />
          <Input label="Correct Answer" value={qCorrect} onChange={(e) => setQCorrect(e.target.value)} placeholder="Option A" />
          <div className="flex justify-end gap-2"><Button variant="secondary" type="button" onClick={() => setOpen(false)}>Cancel</Button><Button type="submit">Create Quiz</Button></div>
        </form>
      </Modal>
    </div>
  );
};

export const TeacherPerformancePage = () => {
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);
  useEffect(() => { api.get('/teacher/performance').then((r) => setRows(r.data)).finally(() => setLoading(false)); }, []);
  return (
    <div>
      <PageHeader title="Student Performance" subtitle="Progress, attendance, assignments, quiz scores, and leaderboard points" />
      <Card padding="p-0" className="overflow-hidden">
        {loading ? <TableSkeleton /> : rows.length === 0 ? <EmptyState /> : (
          <table className="w-full text-sm">
            <thead className="bg-slate-50 border-b border-slate-200 text-left text-xs uppercase font-bold text-brand-muted">
              <tr><th className="px-5 py-3">Student</th><th className="px-5 py-3">Batch</th><th className="px-5 py-3">Progress</th><th className="px-5 py-3">Attendance</th><th className="px-5 py-3">Avg Assignment</th><th className="px-5 py-3">Avg Quiz</th><th className="px-5 py-3">Points</th></tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {rows.map((r) => (
                <tr key={r.student_id}>
                  <td className="px-5 py-3 font-bold">{r.student_name}</td>
                  <td className="px-5 py-3"><Badge color="navy">{r.batch_number}</Badge></td>
                  <td className="px-5 py-3">{r.progress_percent}%</td>
                  <td className="px-5 py-3">{r.attendance_percent}%</td>
                  <td className="px-5 py-3">{r.avg_assignment_marks ?? '—'}</td>
                  <td className="px-5 py-3">{r.avg_quiz_score ?? '—'}</td>
                  <td className="px-5 py-3 font-bold text-brand-orange">{r.total_points}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
    </div>
  );
};
