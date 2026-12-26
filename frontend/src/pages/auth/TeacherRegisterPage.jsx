import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { CheckCircle2, ArrowLeft } from 'lucide-react';
import BrandLogo from '../../components/BrandLogo';
import { Button, Input } from '../../components/ui';
import api, { extractError } from '../../services/api';
import { useToast } from '../../context/ToastContext';

export const TeacherRegisterPage = () => {
  const toast = useToast();
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    phone: '',
    qualification: '',
    years_of_experience: 2,
    specialization: '',
    password: '',
    confirm_password: '',
  });
  const [loading, setLoading] = useState(false);
  const [submittedMsg, setSubmittedMsg] = useState('');
  const [error, setError] = useState('');

  const update = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    if (form.password !== form.confirm_password) {
      setError('Passwords do not match.');
      return;
    }
    setLoading(true);
    try {
      const { data } = await api.post('/auth/register/teacher', {
        ...form,
        years_of_experience: Number(form.years_of_experience),
      });
      setSubmittedMsg(data.message);
      toast.success('Teacher application submitted!');
    } catch (err) {
      const msg = extractError(err);
      setError(msg);
      toast.error(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#090D18] py-10 px-4 flex flex-col items-center justify-center">
      <div className="w-full max-w-2xl">
        <div className="flex flex-col items-center mb-6">
          <BrandLogo size="lg" showTagline />
        </div>

        <div className="bg-[#111827] rounded-3xl border border-slate-800 shadow-elevated p-8">
          {submittedMsg ? (
            <div className="text-center py-8 space-y-4">
              <div className="w-16 h-16 mx-auto rounded-full bg-emerald-50 text-emerald-600 flex items-center justify-center">
                <CheckCircle2 className="w-9 h-9" />
              </div>
              <h2 className="text-2xl font-extrabold text-brand-text">Application Submitted</h2>
              <p className="text-sm text-brand-muted max-w-md mx-auto leading-relaxed">
                {submittedMsg}
              </p>
              <Link to="/login">
                <Button className="mt-2">Return to Sign In</Button>
              </Link>
            </div>
          ) : (
            <>
              <div className="mb-6 flex items-center justify-between gap-4">
                <div>
                  <h1 className="text-2xl font-extrabold text-brand-text">Teacher Registration</h1>
                  <p className="text-sm text-brand-muted mt-0.5">
                    Join EduSpark faculty. Kusuma (Super Admin) reviews and approves every mentor.
                  </p>
                </div>
                <Link to="/login" className="text-xs font-semibold text-brand-navy hover:underline inline-flex items-center gap-1 shrink-0">
                  <ArrowLeft className="w-3.5 h-3.5" /> Sign In
                </Link>
              </div>

              {error && (
                <div className="mb-4 rounded-xl bg-rose-50 border border-rose-200 px-4 py-3 text-sm text-rose-800">
                  {error}
                </div>
              )}

              <form onSubmit={handleSubmit} className="grid sm:grid-cols-2 gap-4">
                <Input label="Full Name *" required value={form.full_name} onChange={update('full_name')} placeholder="Arjun Reddy" />
                <Input label="Email Address *" type="email" required value={form.email} onChange={update('email')} placeholder="arjun@example.com" />
                <Input label="Phone Number *" required value={form.phone} onChange={update('phone')} placeholder="+91 9848011223" />
                <Input label="Qualification *" required value={form.qualification} onChange={update('qualification')} placeholder="M.Tech CS" />
                <Input label="Years of Experience *" type="number" step="0.5" min="0" max="60" required value={form.years_of_experience} onChange={update('years_of_experience')} />
                <Input label="Specialization *" required value={form.specialization} onChange={update('specialization')} placeholder="Python, FastAPI & React" />
                <Input label="Password *" type="password" required minLength={6} value={form.password} onChange={update('password')} placeholder="Min 6 characters" />
                <Input label="Confirm Password *" type="password" required minLength={6} value={form.confirm_password} onChange={update('confirm_password')} placeholder="Re-enter password" />
                <div className="sm:col-span-2 pt-2">
                  <Button type="submit" loading={loading} size="lg" className="w-full">
                    Submit Teacher Application
                  </Button>
                </div>
              </form>
            </>
          )}
        </div>
      </div>
    </div>
  );
};
