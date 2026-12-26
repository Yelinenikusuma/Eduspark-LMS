import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowRight, CheckCircle2, Lock, Mail, ShieldCheck, GraduationCap, Briefcase } from 'lucide-react';
import BrandLogo from '../../components/BrandLogo';
import { Button, Input } from '../../components/ui';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import { extractError } from '../../services/api';

export const LoginPage = () => {
  const { login, homePathForRole } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setErrorMsg('');
    setLoading(true);
    try {
      const user = await login(email, password);
      toast.success(`Welcome back, ${user.full_name}!`);
      navigate(homePathForRole(user.role), { replace: true });
    } catch (err) {
      const msg = extractError(err, 'Invalid credentials.');
      setErrorMsg(msg);
      toast.error(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen grid lg:grid-cols-2 bg-brand-bg">
      {/* Left Brand Showcase */}
      <div className="hidden lg:flex flex-col justify-between p-12 bg-gradient-to-br from-[#2563EB] via-[#4F46E5] to-[#7C3AED] text-white relative overflow-hidden">
        <div className="absolute -top-24 -right-24 w-80 h-80 rounded-full bg-white/10" />
        <div className="absolute -bottom-24 -left-24 w-80 h-80 rounded-full bg-white/10" />

        <div className="relative z-10">
          <BrandLogo size="lg" lightBg={false} />
        </div>

        <div className="relative z-10 space-y-6 max-w-lg">
          <span className="inline-block px-3.5 py-1 rounded-full bg-brand-orange/20 text-brand-amber text-xs font-bold uppercase tracking-widest border border-brand-amber/30">
            Learn. Grow. Shine.
          </span>
          <h1 className="text-4xl font-extrabold leading-tight">
            Launch Your Tech Career with Real-World Training
          </h1>
          <p className="text-blue-100/90 text-base leading-relaxed">
            A unified institute platform connecting Super Admin Kusuma, faculty mentors, and learners across batches, live classes, coding labs, mock interviews, and placement drives.
          </p>
          <div className="space-y-3 pt-2">
            {[
              { icon: ShieldCheck, text: 'Admin-approved faculty & verified student batches' },
              { icon: GraduationCap, text: 'Structured courses, attendance, exams & certificates' },
              { icon: Briefcase, text: 'Resume builder, coding practice & live job drives' },
            ].map(({ icon: Icon, text }) => (
              <div key={text} className="flex items-center gap-3 text-sm text-blue-50">
                <span className="w-8 h-8 rounded-lg bg-white/10 flex items-center justify-center shrink-0">
                  <Icon className="w-4 h-4 text-brand-amber" />
                </span>
                <span>{text}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="relative z-10 flex items-center justify-between text-xs text-blue-200/80">
          <span>© {new Date().getFullYear()} EduSpark Institute Platform</span>
          <Link to="/verify-certificate" className="text-brand-amber hover:underline font-semibold">
            Verify a Certificate →
          </Link>
        </div>
      </div>

      {/* Right Login Form */}
      <div className="flex items-center justify-center p-6 sm:p-10 bg-[#090D18]">
        <div className="w-full max-w-md space-y-6">
          <div className="lg:hidden flex justify-center mb-4">
            <BrandLogo size="lg" showTagline />
          </div>

          <div className="bg-[#111827] rounded-3xl border border-slate-800 shadow-elevated p-8">
            <div className="mb-6">
              <h2 className="text-2xl font-extrabold text-brand-text">Sign in to EduSpark</h2>
              <p className="text-sm text-brand-muted mt-1">
                Enter your credentials to access your dashboard.
              </p>
            </div>

            {errorMsg && (
              <div className="mb-4 rounded-xl bg-rose-50 border border-rose-200 px-4 py-3 text-sm text-rose-800 font-medium">
                {errorMsg}
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="relative">
                <Input
                  label="Email Address"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@eduspark.edu"
                  className="pl-10"
                />
                <Mail className="w-4 h-4 text-slate-400 absolute left-3.5 top-[34px]" />
              </div>

              <div className="relative">
                <Input
                  label="Password"
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter your password"
                  className="pl-10"
                />
                <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-[34px]" />
              </div>

              <Button type="submit" loading={loading} className="w-full mt-2" size="lg">
                Sign In <ArrowRight className="w-4 h-4" />
              </Button>
            </form>

            <div className="mt-6 pt-6 border-t border-slate-100 space-y-3">
              <p className="text-xs font-semibold uppercase tracking-wider text-center text-brand-muted">
                New to EduSpark? Create an Account
              </p>
              <div className="grid grid-cols-2 gap-3">
                <Link
                  to="/register/student"
                  className="flex items-center justify-center gap-1.5 rounded-xl border border-brand-navy/25 py-2.5 px-3 text-xs font-bold text-brand-navy hover:bg-blue-50 transition"
                >
                  <GraduationCap className="w-4 h-4" /> Student Signup
                </Link>
                <Link
                  to="/register/teacher"
                  className="flex items-center justify-center gap-1.5 rounded-xl border border-brand-orange/40 py-2.5 px-3 text-xs font-bold text-amber-700 hover:bg-amber-50 transition"
                >
                  <CheckCircle2 className="w-4 h-4" /> Teacher Signup
                </Link>
              </div>
              <p className="text-center text-xs text-brand-muted pt-1 lg:hidden">
                <Link to="/verify" className="text-blue-300 font-semibold hover:underline">
                  Verify a Certificate
                </Link>
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
