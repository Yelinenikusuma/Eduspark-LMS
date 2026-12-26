import React, { useEffect, useState } from 'react';
import { BookOpen, CheckCircle2, Clock, PlayCircle } from 'lucide-react';
import { Button, Card, Modal, PageHeader, SkeletonGrid, StatusBadge } from '../../components/ui';
import api, { extractError } from '../../services/api';
import { useToast } from '../../context/ToastContext';

export const StudentCoursePage = () => {
  const toast = useToast();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [activeLesson, setActiveLesson] = useState(null);
  const [activeVideoUrl, setActiveVideoUrl] = useState('');

  useEffect(() => {
    api
      .get('/student/my-course')
      .then((response) => setData(response.data))
      .catch((error) => toast.error(extractError(error)))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!activeLesson?.video_url?.startsWith('/api/uploads/videos/')) {
      setActiveVideoUrl('');
      return undefined;
    }
    let objectUrl = '';
    api
      .get(activeLesson.video_url, { responseType: 'blob' })
      .then((response) => {
        objectUrl = window.URL.createObjectURL(response.data);
        setActiveVideoUrl(objectUrl);
      })
      .catch((error) => toast.error(extractError(error)));
    return () => {
      if (objectUrl) window.URL.revokeObjectURL(objectUrl);
    };
  }, [activeLesson]);

  const updateProgress = async (lesson, isCompleted) => {
    try {
      const { data: result } = await api.post('/student/lessons/progress', {
        lesson_id: lesson.id,
        is_completed: isCompleted,
        watched_seconds: lesson.watched_seconds || 0,
      });
      toast.success(`Progress updated: ${result.progress_percent}%`);
      const { data: refreshed } = await api.get('/student/my-course');
      setData(refreshed);
    } catch (error) {
      toast.error(extractError(error));
    }
  };

  if (loading) {
    return (
      <div className="space-y-6">
        <PageHeader title="My Course" subtitle="Loading assigned course..." />
        <SkeletonGrid count={4} />
      </div>
    );
  }

  if (!data?.enrolled) {
    return (
      <div className="space-y-6">
        <PageHeader title="My Course" subtitle="View the one course assigned to your batch" />
        <Card>
          <div className="py-10 text-center">
            <BookOpen className="w-10 h-10 mx-auto text-slate-300 mb-3" />
            <h3 className="text-base font-bold text-brand-text">No course assigned</h3>
            <p className="text-sm text-brand-muted mt-1">
              {data?.message || 'Your batch and course will appear after Kusuma approves your account.'}
            </p>
          </div>
        </Card>
      </div>
    );
  }

  const course = data.course;

  return (
    <div className="space-y-6">
      <PageHeader
        title={course.title}
        subtitle={`${data.batch?.batch_number || 'Batch'} • ${data.batch?.name || ''} • ${course.level}`}
      />

      <Card>
        <div className="grid sm:grid-cols-3 gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-brand-muted">Batch</p>
            <p className="text-sm font-bold text-brand-text mt-1">{data.batch?.name || 'Not assigned'}</p>
          </div>
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-brand-muted">Teacher</p>
            <p className="text-sm font-bold text-brand-text mt-1">{data.teacher?.full_name || 'Not assigned'}</p>
          </div>
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-brand-muted">Progress</p>
            <p className="text-sm font-bold text-brand-navy mt-1">{course.progress_percent}%</p>
          </div>
        </div>
        {course.description && <p className="text-sm text-brand-muted mt-4">{course.description}</p>}
      </Card>

      {course.modules?.length === 0 ? (
        <Card>
          <p className="text-sm text-brand-muted py-6 text-center">Course modules are not available yet.</p>
        </Card>
      ) : (
        course.modules.map((module) => (
          <Card key={module.id}>
            <div className="flex items-start justify-between gap-3 mb-4">
              <div>
                <h3 className="text-base font-bold text-brand-text">{module.title}</h3>
                {module.description && <p className="text-sm text-brand-muted mt-1">{module.description}</p>}
              </div>
              <StatusBadge status={module.lessons?.every((lesson) => lesson.is_completed) ? 'completed' : 'active'} />
            </div>

            <div className="divide-y divide-slate-100">
              {module.lessons?.map((lesson) => (
                <div key={lesson.id} className="py-3 flex items-center justify-between gap-3">
                  <div className="flex items-center gap-3">
                    {lesson.is_completed ? (
                      <CheckCircle2 className="w-5 h-5 text-emerald-600 shrink-0" />
                    ) : (
                      <PlayCircle className="w-5 h-5 text-brand-navy shrink-0" />
                    )}
                    <div>
                      <p className="text-sm font-bold text-brand-text">{lesson.title}</p>
                      <p className="text-xs text-brand-muted capitalize">{lesson.lesson_type}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    {lesson.video_url && (
                      <Button size="sm" variant="outline" onClick={() => setActiveLesson(lesson)}>
                        Watch
                      </Button>
                    )}
                    {lesson.duration_minutes ? (
                      <span className="inline-flex items-center gap-1 text-xs text-brand-muted">
                        <Clock className="w-3.5 h-3.5" />
                        {lesson.duration_minutes} min
                      </span>
                    ) : null}
                    <Button
                      size="sm"
                      variant={lesson.is_completed ? 'secondary' : 'primary'}
                      onClick={() => updateProgress(lesson, !lesson.is_completed)}
                    >
                      {lesson.is_completed ? 'Mark incomplete' : 'Mark complete'}
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          </Card>
        ))
      )}
      <Modal open={Boolean(activeLesson)} onClose={() => setActiveLesson(null)} title={activeLesson?.title || 'Lesson Video'} maxWidth="max-w-4xl">
        {activeLesson?.video_url ? (
          <div className="space-y-4">
            {activeLesson.video_url.includes('youtube.com') || activeLesson.video_url.includes('youtu.be') ? (
              <div className="aspect-video rounded-xl overflow-hidden bg-slate-950">
                <iframe
                  className="w-full h-full"
                  src={activeLesson.video_url.replace('watch?v=', 'embed/')}
                  title={activeLesson.title}
                  allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                  allowFullScreen
                />
              </div>
            ) : (
              <video
                className="w-full max-h-[65vh] rounded-xl bg-slate-950"
                controls
                preload="metadata"
                src={
                  activeLesson.video_url.startsWith('/api/uploads/videos/')
                    ? activeVideoUrl
                    : activeLesson.video_url
                }
              >
                Your browser does not support video playback.
              </video>
            )}
            <div className="flex justify-end">
              <Button
                onClick={() => {
                  updateProgress(activeLesson, true);
                  setActiveLesson(null);
                }}
              >
                Mark Lesson Complete
              </Button>
            </div>
          </div>
        ) : (
          <p className="text-sm text-brand-muted">No video URL is available for this lesson.</p>
        )}
      </Modal>
    </div>
  );
};
