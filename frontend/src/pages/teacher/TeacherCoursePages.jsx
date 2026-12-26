import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Plus, Send, FolderPlus, PlayCircle, Trash2, Upload } from 'lucide-react';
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
  Textarea,
} from '../../components/ui';
import api, { extractError, uploadFile } from '../../services/api';
import { useToast } from '../../context/ToastContext';

export const TeacherCoursesPage = () => {
  const toast = useToast();
  const [courses, setCourses] = useState([]);
  const [modModal, setModModal] = useState(null);
  const [modForm, setModForm] = useState({ title: '', description: '' });
  const [lessonModal, setLessonModal] = useState(null);
  const [lessonUploading, setLessonUploading] = useState(false);
  const [lessonUploadProgress, setLessonUploadProgress] = useState(0);
  const [lessonForm, setLessonForm] = useState({ title: '', lesson_type: 'video', video_url: '', duration_minutes: 45, content: '' });

  const load = () => api.get('/teacher/courses').then((r) => setCourses(r.data));
  useEffect(() => { load(); }, []);

  const submitForApproval = async (id) => {
    try {
      await api.post(`/teacher/courses/${id}/submit`);
      toast.success('Submitted to Kusuma for approval!');
      load();
    } catch (err) { toast.error(extractError(err)); }
  };

  const addModule = async (e) => {
    e.preventDefault();
    try {
      await api.post(`/teacher/courses/${modModal.id}/modules`, {
        ...modForm,
        sort_order: (modModal.modules?.length || 0) + 1,
      });
      toast.success('Module added!');
      setModModal(null);
      setModForm({ title: '', description: '' });
      load();
    } catch (err) { toast.error(extractError(err)); }
  };

  const addLesson = async (e) => {
    e.preventDefault();
    try {
      const payload = {
        course_id: lessonModal.courseId,
        module_id: lessonModal.moduleId,
        ...lessonForm,
        duration_minutes: Number(lessonForm.duration_minutes),
      };
      if (lessonModal.lessonId) {
        await api.put(`/teacher/lessons/${lessonModal.lessonId}`, payload);
        toast.success('Lesson updated!');
      } else {
        await api.post('/teacher/lessons', payload);
        toast.success('Lesson added!');
      }
      setLessonModal(null);
      setLessonForm({ title: '', lesson_type: 'video', video_url: '', duration_minutes: 45, content: '' });
      load();
    } catch (err) { toast.error(extractError(err)); }
  };

  return (
    <div>
      <PageHeader title="My Courses" subtitle="Build modules, add lessons, and submit courses to Kusuma for approval" />
      {courses.length === 0 ? (
        <Card><EmptyState title="No courses created yet" message="Create your first course to get started." /></Card>
      ) : (
        <div className="space-y-5">
          {courses.map((c) => (
            <Card key={c.id} className="space-y-4">
              <div className="flex flex-col md:flex-row md:items-start justify-between gap-4">
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="text-lg font-extrabold text-brand-text">{c.title}</h3>
                    <StatusBadge status={c.approval_status} />
                    {c.is_published && <Badge color="navy">Published</Badge>}
                  </div>
                  <p className="text-sm text-brand-muted">{c.description}</p>
                  {c.rejection_reason && (
                    <p className="text-xs text-rose-700 bg-rose-50 border border-rose-200 rounded-lg px-3 py-1.5">
                      Admin feedback: {c.rejection_reason}
                    </p>
                  )}
                </div>
                <div className="flex flex-wrap gap-2 shrink-0">
                  <Button size="sm" variant="outline" onClick={() => setModModal(c)}>
                    <FolderPlus className="w-3.5 h-3.5" /> Add Module
                  </Button>
                  {(c.approval_status === 'draft' || c.approval_status === 'rejected') && (
                    <Button size="sm" variant="accent" onClick={() => submitForApproval(c.id)}>
                      <Send className="w-3.5 h-3.5" /> Submit for Approval
                    </Button>
                  )}
                </div>
              </div>

              <div className="space-y-3 pt-3 border-t border-slate-100">
                {c.modules?.length === 0 ? (
                  <p className="text-xs text-brand-muted">No modules yet. Add your first module above.</p>
                ) : (
                  c.modules.map((m) => (
                    <div key={m.id} className="rounded-xl bg-slate-50 border border-slate-200/70 p-4 space-y-2">
                      <div className="flex items-center justify-between gap-2">
                        <h4 className="font-bold text-sm text-brand-text">{m.title}</h4>
                        <Button size="sm" variant="ghost" onClick={() => setLessonModal({ courseId: c.id, moduleId: m.id, moduleTitle: m.title })}>
                          <Plus className="w-3.5 h-3.5" /> Lesson
                        </Button>
                      </div>
                      <div className="space-y-1.5">
                        {m.lessons?.map((ls) => (
                          <div key={ls.id} className="flex items-center justify-between bg-white px-3 py-2 rounded-lg text-xs border border-slate-100">
                            <span className="flex items-center gap-2 font-medium"><PlayCircle className="w-3.5 h-3.5 text-brand-orange" /> {ls.title}</span>
                            <div className="flex items-center gap-3">
                              <span className="text-brand-muted capitalize">{ls.lesson_type} • {ls.duration_minutes}m</span>
                              <button
                                type="button"
                                className="text-brand-navy font-semibold"
                                onClick={() => {
                                  setLessonModal({ courseId: c.id, moduleId: m.id, moduleTitle: m.title, lessonId: ls.id });
                                  setLessonForm({
                                    title: ls.title,
                                    lesson_type: ls.lesson_type,
                                    video_url: ls.video_url || '',
                                    duration_minutes: ls.duration_minutes,
                                    content: ls.content || '',
                                  });
                                }}
                              >
                                Edit
                              </button>
                              <button
                                type="button"
                                className="text-rose-600 font-semibold"
                                onClick={async () => {
                                  if (!window.confirm(`Delete lesson "${ls.title}"?`)) return;
                                  try {
                                    await api.delete(`/teacher/lessons/${ls.id}`);
                                    toast.success('Lesson deleted.');
                                    load();
                                  } catch (err) { toast.error(extractError(err)); }
                                }}
                              >
                                Delete
                              </button>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  ))
                )}
              </div>
            </Card>
          ))}
        </div>
      )}

      <Modal open={Boolean(modModal)} onClose={() => setModModal(null)} title={`Add Module — ${modModal?.title}`}>
        <form onSubmit={addModule} className="space-y-4">
          <Input label="Module Title *" required value={modForm.title} onChange={(e) => setModForm({ ...modForm, title: e.target.value })} />
          <Textarea label="Description" rows={3} value={modForm.description} onChange={(e) => setModForm({ ...modForm, description: e.target.value })} />
          <div className="flex justify-end gap-2">
            <Button variant="secondary" type="button" onClick={() => setModModal(null)}>Cancel</Button>
            <Button type="submit">Add Module</Button>
          </div>
        </form>
      </Modal>

      <Modal open={Boolean(lessonModal)} onClose={() => setLessonModal(null)} title={`Add Lesson — ${lessonModal?.moduleTitle}`}>
        <form onSubmit={addLesson} className="space-y-4">
          <Input label="Lesson Title *" required value={lessonForm.title} onChange={(e) => setLessonForm({ ...lessonForm, title: e.target.value })} />
          <div className="grid grid-cols-2 gap-3">
            <Select label="Type" value={lessonForm.lesson_type} onChange={(e) => setLessonForm({ ...lessonForm, lesson_type: e.target.value })}>
              <option value="video">Video</option>
              <option value="live">Live Class</option>
              <option value="reading">Reading</option>
              <option value="lab">Lab</option>
            </Select>
            <Input label="Duration (min)" type="number" value={lessonForm.duration_minutes} onChange={(e) => setLessonForm({ ...lessonForm, duration_minutes: e.target.value })} />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1.5">Upload Video (MP4/WebM/MOV, max 100 MB)</label>
            <input
              type="file"
              accept=".mp4,.webm,.mov,.mkv"
              className="text-sm"
              onChange={async (event) => {
                const file = event.target.files?.[0];
                if (!file) return;
                if (file.size > 100 * 1024 * 1024) {
                  toast.error('Video exceeds the 100 MB limit.');
                  event.target.value = '';
                  return;
                }
                setLessonUploading(true);
                setLessonUploadProgress(0);
                try {
                  const uploaded = await uploadFile(file, 'videos', setLessonUploadProgress);
                  setLessonForm((current) => ({ ...current, video_url: uploaded.file_url }));
                  toast.success('Video uploaded!');
                } catch (err) {
                  toast.error(extractError(err));
                } finally {
                  setLessonUploading(false);
                }
              }}
            />
            {lessonUploading && (
              <div className="mt-2">
                <div className="h-2 bg-slate-100 rounded-full overflow-hidden"><div className="h-full bg-brand-navy transition-all" style={{ width: `${lessonUploadProgress}%` }} /></div>
                <p className="text-xs text-brand-navy mt-1">Uploading... {lessonUploadProgress}%</p>
              </div>
            )}
          </div>
          <Input label="Video URL" placeholder="https://..." value={lessonForm.video_url} onChange={(e) => setLessonForm({ ...lessonForm, video_url: e.target.value })} />
          <Textarea label="Lesson Notes / Content" rows={3} value={lessonForm.content} onChange={(e) => setLessonForm({ ...lessonForm, content: e.target.value })} />
          <div className="flex justify-end gap-2">
            <Button variant="secondary" type="button" onClick={() => setLessonModal(null)}>Cancel</Button>
            <Button type="submit">Save Lesson</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

export const TeacherCreateCoursePage = () => {
  const toast = useToast();
  const navigate = useNavigate();
  const [categories, setCategories] = useState([]);
  const [categoriesLoading, setCategoriesLoading] = useState(true);
  const [categoriesError, setCategoriesError] = useState('');
  const [saving, setSaving] = useState(false);
  const [form, setForm] = useState({
    title: '', description: '', category_id: '', level: 'beginner', language: 'English',
    duration_weeks: 12, duration_hours: 120, learning_objectives: '', prerequisites: '',
    is_free: true, price: 0,
  });

  useEffect(() => {
    setCategoriesLoading(true);
    setCategoriesError('');
    api.get('/admin/categories')
      .then((r) => setCategories(r.data))
      .catch((err) => {
        const message = extractError(err, 'Could not load course categories.');
        setCategoriesError(message);
        toast.error(message);
      })
      .finally(() => setCategoriesLoading(false));
  }, []);

  const submit = async (e) => {
    e.preventDefault();
    if (form.title.trim().length < 3) {
      toast.error('Course title must be at least 3 characters.');
      return;
    }
    if (form.description.trim().length < 10) {
      toast.error('Course description must be at least 10 characters.');
      return;
    }
    setSaving(true);
    try {
      await api.post('/teacher/courses', {
        ...form,
        category_id: form.category_id ? Number(form.category_id) : null,
        duration_weeks: Number(form.duration_weeks),
        duration_hours: Number(form.duration_hours),
        price: Number(form.price || 0),
      });
      toast.success('Draft course created! Add modules and submit for approval.');
      navigate('/teacher/courses');
    } catch (err) { toast.error(extractError(err)); } finally { setSaving(false); }
  };

  return (
    <div>
      <PageHeader title="Create New Course" subtitle="Courses are saved as draft until you submit them for Kusuma's approval" />
      <Card className="max-w-3xl">
        <form onSubmit={submit} className="grid sm:grid-cols-2 gap-4">
          <div className="sm:col-span-2"><Input label="Course Title *" required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="e.g., Full Stack React & FastAPI" /></div>
          <div className="sm:col-span-2"><Textarea label="Course Description *" required rows={4} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></div>
          <Select label="Category" value={form.category_id} onChange={(e) => setForm({ ...form, category_id: e.target.value })}>
            <option value="">
              {categoriesLoading ? 'Loading categories...' : categoriesError ? 'Categories unavailable' : 'Select category...'}
            </option>
            {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </Select>
          {categoriesError && <p className="sm:col-span-2 text-xs text-rose-400">{categoriesError}</p>}
          <Select label="Level" value={form.level} onChange={(e) => setForm({ ...form, level: e.target.value })}>
            <option value="beginner">Beginner</option>
            <option value="intermediate">Intermediate</option>
            <option value="advanced">Advanced</option>
          </Select>
          <Input label="Language" value={form.language} onChange={(e) => setForm({ ...form, language: e.target.value })} />
          <div className="grid grid-cols-2 gap-2">
            <Input label="Weeks" type="number" value={form.duration_weeks} onChange={(e) => setForm({ ...form, duration_weeks: e.target.value })} />
            <Input label="Hours" type="number" value={form.duration_hours} onChange={(e) => setForm({ ...form, duration_hours: e.target.value })} />
          </div>
          <div className="sm:col-span-2"><Textarea label="Learning Objectives" rows={2} value={form.learning_objectives} onChange={(e) => setForm({ ...form, learning_objectives: e.target.value })} /></div>
          <div className="sm:col-span-2"><Textarea label="Prerequisites" rows={2} value={form.prerequisites} onChange={(e) => setForm({ ...form, prerequisites: e.target.value })} /></div>
          <div className="sm:col-span-2 flex justify-end gap-3 pt-2">
            <Button variant="secondary" type="button" onClick={() => navigate('/teacher/courses')}>Cancel</Button>
            <Button type="submit" loading={saving}>Save Draft Course</Button>
          </div>
        </form>
      </Card>
    </div>
  );
};

export const TeacherMaterialsPage = () => {
  const toast = useToast();
  const [items, setItems] = useState([]);
  const [courses, setCourses] = useState([]);
  const [batches, setBatches] = useState([]);
  const [open, setOpen] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [courseLoading, setCourseLoading] = useState(true);
  const [courseError, setCourseError] = useState('');
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState({ course_id: '', batch_id: '', title: '', subject: 'General', description: '', file_url: '', file_name: '', file_type: 'PDF', file_size_bytes: 0 });

  const load = async () => {
    setCourseLoading(true);
    setCourseError('');
    try {
      const [m, c, b] = await Promise.all([
        api.get('/teacher/materials'),
        api.get('/teacher/courses'),
        api.get('/teacher/batches'),
      ]);
      setItems(m.data);
      setCourses(c.data);
      setBatches(b.data);
    } catch (err) {
      const message = extractError(err, 'Could not load course and batch data.');
      setCourseError(message);
      toast.error(message);
    } finally {
      setCourseLoading(false);
    }
  };
  useEffect(() => { load(); }, []);

  const handleFile = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const ext = file.name.split('.').pop()?.toLowerCase();
    const isVideo = ['mp4', 'webm', 'mov', 'mkv'].includes(ext);
    if (file.size > (isVideo ? 100 : 25) * 1024 * 1024) {
      toast.error(`File exceeds the ${isVideo ? 100 : 25} MB limit.`);
      e.target.value = '';
      return;
    }
    setUploading(true);
    setUploadProgress(0);
    try {
      const up = await uploadFile(file, isVideo ? 'videos' : 'materials', setUploadProgress);
      setForm((f) => ({ ...f, file_url: up.file_url, file_name: up.file_name, file_type: up.file_type, file_size_bytes: up.file_size_bytes }));
      toast.success(isVideo ? 'Video uploaded!' : 'File uploaded!');
    } catch (err) { toast.error(extractError(err)); } finally { setUploading(false); }
  };

  const save = async (e) => {
    e.preventDefault();
    try {
      const payload = {
        ...form,
        course_id: Number(form.course_id),
        batch_id: form.batch_id ? Number(form.batch_id) : null,
      };
      if (editing) {
        await api.put(`/teacher/materials/${editing.id}`, payload);
        toast.success('Learning material updated.');
      } else {
        await api.post('/teacher/materials', payload);
        toast.success('Material shared with students!');
      }
      setOpen(false);
      setEditing(null);
      load();
    } catch (err) { toast.error(extractError(err)); }
  };

  const remove = async (id) => {
    await api.delete(`/teacher/materials/${id}`);
    toast.success('Deleted.');
    load();
  };

  const openEdit = (material) => {
    setEditing(material);
    setForm({
      course_id: String(material.course_id),
      batch_id: material.batch_id ? String(material.batch_id) : '',
      title: material.title,
      subject: material.subject,
      description: material.description || '',
      file_url: material.file_url,
      file_name: material.file_name,
      file_type: material.file_type,
      file_size_bytes: material.file_size_bytes,
    });
    setOpen(true);
  };

  const openCreate = () => {
    setEditing(null);
    setForm({ course_id: '', batch_id: '', title: '', subject: 'General', description: '', file_url: '', file_name: '', file_type: 'PDF', file_size_bytes: 0 });
    setUploadProgress(0);
    setOpen(true);
  };

  return (
    <div>
      <PageHeader title="Course Materials & Notes" subtitle="Upload documents or learning videos for assigned batches" actions={<Button onClick={openCreate}><Upload className="w-4 h-4" /> Upload Material</Button>} />
      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {items.map((m) => (
          <Card key={m.id} className="space-y-2">
            <div className="flex items-center justify-between">
              <Badge color="navy">{m.file_type}</Badge>
              <Badge color="orange">{m.subject}</Badge>
            </div>
            <h3 className="font-bold text-brand-text">{m.title}</h3>
            <p className="text-xs text-brand-muted">{m.file_name}</p>
            <div className="flex items-center justify-between pt-2 border-t border-slate-100 text-xs">
              <span className="text-brand-muted">{m.download_count} downloads</span>
              <div className="flex items-center gap-3">
                <button onClick={() => openEdit(m)} className="text-brand-navy hover:underline font-semibold">Edit</button>
                <button onClick={() => remove(m.id)} className="text-rose-600 hover:underline inline-flex items-center gap-1"><Trash2 className="w-3.5 h-3.5" /> Delete</button>
              </div>
            </div>
          </Card>
        ))}
      </div>

      <Modal open={open} onClose={() => setOpen(false)} title="Upload Study Material">
        <form onSubmit={save} className="space-y-4">
          <Select label="Course *" required value={form.course_id} onChange={(e) => setForm({ ...form, course_id: e.target.value })}>
            <option value="">
              {courseLoading ? 'Loading courses...' : courseError ? 'Courses unavailable' : 'Select course...'}
            </option>
            {courses.map((c) => <option key={c.id} value={c.id}>{c.title}</option>)}
          </Select>
          {courseError && <p className="text-xs text-rose-400">{courseError}</p>}
          <Select label="Batch *" required value={form.batch_id} onChange={(e) => setForm({ ...form, batch_id: e.target.value })}>
            <option value="">Select assigned batch...</option>
            {batches.map((b) => <option key={b.id} value={b.id}>{b.batch_number} – {b.name}</option>)}
          </Select>
          <Input label="Title *" required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
          <Input label="Subject *" required value={form.subject} onChange={(e) => setForm({ ...form, subject: e.target.value })} />
          <Input label="Description" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          <div>
            <label className="block text-xs font-semibold mb-1.5">Upload File (PDF, DOC, PPT or MP4/WebM/MOV)</label>
            <input type="file" accept=".pdf,.ppt,.pptx,.doc,.docx,.xls,.xlsx,.txt,.csv,.zip,.mp4,.webm,.mov,.mkv" onChange={handleFile} className="text-sm" />
            {uploading && (
              <div className="mt-2">
                <div className="h-2 bg-slate-100 rounded-full overflow-hidden"><div className="h-full bg-brand-navy transition-all" style={{ width: `${uploadProgress}%` }} /></div>
                <p className="text-xs text-brand-navy mt-1">Uploading... {uploadProgress}%</p>
              </div>
            )}
            {form.file_name && <p className="text-xs text-emerald-700 mt-1">Ready: {form.file_name}</p>}
          </div>
          <Input label="Or External Video/Document URL" placeholder="https://..." value={form.file_url} onChange={(e) => setForm({ ...form, file_url: e.target.value, file_name: e.target.value ? form.file_name || 'external-resource' : '' })} />
          <div className="flex justify-end gap-2">
            <Button variant="secondary" type="button" onClick={() => setOpen(false)}>Cancel</Button>
            <Button type="submit" disabled={!form.file_url}>Publish Notes</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
