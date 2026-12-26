-- =====================================================================
-- EduSpark – Learning Management & Career Development Platform
-- Tagline: Learn. Grow. Shine.
-- Database: MySQL 8.0+ (InnoDB, utf8mb4_unicode_ci)
-- Enforces: One active batch & one active course enrollment per student
-- =====================================================================

CREATE DATABASE IF NOT EXISTS eduspark
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE eduspark;

SET FOREIGN_KEY_CHECKS = 0;

-- ---------------------------------------------------------------------
-- 1. AUTHENTICATION & PROFILES
-- ---------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS roles (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(50) NOT NULL UNIQUE,
  description VARCHAR(255) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  role_id INT NOT NULL,
  full_name VARCHAR(150) NOT NULL,
  email VARCHAR(190) NOT NULL UNIQUE,
  phone VARCHAR(30) NULL,
  password_hash VARCHAR(255) NOT NULL,
  avatar_url VARCHAR(500) NULL,
  status ENUM('pending', 'approved', 'rejected', 'suspended') NOT NULL DEFAULT 'pending',
  is_active TINYINT(1) NOT NULL DEFAULT 1,
  rejection_reason TEXT NULL,
  last_login_at DATETIME NULL,
  token_version INT NOT NULL DEFAULT 1,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_users_role FOREIGN KEY (role_id) REFERENCES roles(id),
  INDEX idx_users_role_status (role_id, status),
  INDEX idx_users_created_at (created_at)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS teacher_profiles (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL UNIQUE,
  employee_code VARCHAR(50) NULL UNIQUE,
  qualification VARCHAR(200) NOT NULL,
  years_of_experience DECIMAL(4,1) NOT NULL DEFAULT 0.0,
  specialization VARCHAR(200) NOT NULL,
  bio TEXT NULL,
  linkedin_url VARCHAR(300) NULL,
  approved_by INT NULL,
  approved_at DATETIME NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_tp_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_tp_approved_by FOREIGN KEY (approved_by) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS student_profiles (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL UNIQUE,
  student_code VARCHAR(50) NULL UNIQUE,
  college_name VARCHAR(250) NOT NULL,
  qualification VARCHAR(200) NOT NULL,
  graduation_year INT NOT NULL,
  technical_background VARCHAR(255) NULL,
  city VARCHAR(120) NULL,
  bio TEXT NULL,
  github_url VARCHAR(300) NULL,
  linkedin_url VARCHAR(300) NULL,
  enrollment_date DATE NULL,
  total_points INT NOT NULL DEFAULT 0,
  approved_by INT NULL,
  approved_at DATETIME NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_sp_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_sp_approved_by FOREIGN KEY (approved_by) REFERENCES users(id) ON DELETE SET NULL,
  INDEX idx_sp_grad_year (graduation_year)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS teacher_approval_history (
  id INT AUTO_INCREMENT PRIMARY KEY,
  teacher_user_id INT NOT NULL,
  action ENUM('submitted', 'approved', 'rejected', 'suspended', 'reactivated') NOT NULL,
  reason TEXT NULL,
  acted_by INT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_tah_teacher FOREIGN KEY (teacher_user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_tah_actor FOREIGN KEY (acted_by) REFERENCES users(id) ON DELETE SET NULL,
  INDEX idx_tah_teacher (teacher_user_id, created_at)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS student_approval_history (
  id INT AUTO_INCREMENT PRIMARY KEY,
  student_user_id INT NOT NULL,
  action ENUM('submitted', 'approved', 'rejected', 'suspended', 'reactivated', 'assigned') NOT NULL,
  reason TEXT NULL,
  batch_id INT NULL,
  course_id INT NULL,
  acted_by INT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_sah_student FOREIGN KEY (student_user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_sah_actor FOREIGN KEY (acted_by) REFERENCES users(id) ON DELETE SET NULL,
  INDEX idx_sah_student (student_user_id, created_at)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 2. CATEGORIES, COURSES, MODULES, LESSONS
-- ---------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS categories (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(120) NOT NULL UNIQUE,
  slug VARCHAR(140) NOT NULL UNIQUE,
  description TEXT NULL,
  is_active TINYINT(1) NOT NULL DEFAULT 1,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS courses (
  id INT AUTO_INCREMENT PRIMARY KEY,
  category_id INT NULL,
  teacher_id INT NOT NULL,
  title VARCHAR(200) NOT NULL,
  slug VARCHAR(220) NOT NULL UNIQUE,
  description TEXT NOT NULL,
  thumbnail_url VARCHAR(500) NULL,
  level ENUM('beginner', 'intermediate', 'advanced') NOT NULL DEFAULT 'beginner',
  language VARCHAR(60) NOT NULL DEFAULT 'English',
  duration_weeks INT NOT NULL DEFAULT 12,
  duration_hours INT NOT NULL DEFAULT 120,
  learning_objectives TEXT NULL,
  prerequisites TEXT NULL,
  is_free TINYINT(1) NOT NULL DEFAULT 1,
  price DECIMAL(10,2) NOT NULL DEFAULT 0.00,
  approval_status ENUM('draft', 'pending', 'approved', 'rejected') NOT NULL DEFAULT 'draft',
  rejection_reason TEXT NULL,
  is_published TINYINT(1) NOT NULL DEFAULT 0,
  approved_by INT NULL,
  approved_at DATETIME NULL,
  submitted_at DATETIME NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_courses_category FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL,
  CONSTRAINT fk_courses_teacher FOREIGN KEY (teacher_id) REFERENCES users(id),
  CONSTRAINT fk_courses_approved_by FOREIGN KEY (approved_by) REFERENCES users(id) ON DELETE SET NULL,
  INDEX idx_courses_status (approval_status, is_published),
  INDEX idx_courses_teacher (teacher_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS course_modules (
  id INT AUTO_INCREMENT PRIMARY KEY,
  course_id INT NOT NULL,
  title VARCHAR(200) NOT NULL,
  description TEXT NULL,
  sort_order INT NOT NULL DEFAULT 1,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_cm_course FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
  INDEX idx_cm_course_order (course_id, sort_order)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS lessons (
  id INT AUTO_INCREMENT PRIMARY KEY,
  module_id INT NOT NULL,
  course_id INT NOT NULL,
  title VARCHAR(220) NOT NULL,
  description TEXT NULL,
  lesson_type ENUM('video', 'reading', 'live', 'lab') NOT NULL DEFAULT 'video',
  video_url VARCHAR(600) NULL,
  duration_minutes INT NOT NULL DEFAULT 45,
  content TEXT NULL,
  sort_order INT NOT NULL DEFAULT 1,
  is_preview TINYINT(1) NOT NULL DEFAULT 0,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_lessons_module FOREIGN KEY (module_id) REFERENCES course_modules(id) ON DELETE CASCADE,
  CONSTRAINT fk_lessons_course FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
  INDEX idx_lessons_module_order (module_id, sort_order)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 3. BATCH MANAGEMENT (WITH ONE ACTIVE BATCH / COURSE CONSTRAINT)
-- ---------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS batches (
  id INT AUTO_INCREMENT PRIMARY KEY,
  batch_number VARCHAR(50) NOT NULL UNIQUE,
  name VARCHAR(180) NOT NULL,
  course_id INT NOT NULL,
  teacher_id INT NOT NULL,
  start_date DATE NOT NULL,
  end_date DATE NULL,
  max_students INT NOT NULL DEFAULT 60,
  status ENUM('upcoming', 'active', 'completed', 'archived') NOT NULL DEFAULT 'active',
  description TEXT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_batches_course FOREIGN KEY (course_id) REFERENCES courses(id),
  CONSTRAINT fk_batches_teacher FOREIGN KEY (teacher_id) REFERENCES users(id),
  INDEX idx_batches_status (status),
  INDEX idx_batches_teacher (teacher_id),
  INDEX idx_batches_course (course_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS batch_teachers (
  id INT AUTO_INCREMENT PRIMARY KEY,
  batch_id INT NOT NULL,
  teacher_id INT NOT NULL,
  is_primary TINYINT(1) NOT NULL DEFAULT 1,
  assigned_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_batch_teacher (batch_id, teacher_id),
  CONSTRAINT fk_bt_batch FOREIGN KEY (batch_id) REFERENCES batches(id) ON DELETE CASCADE,
  CONSTRAINT fk_bt_teacher FOREIGN KEY (teacher_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS batch_students (
  id INT AUTO_INCREMENT PRIMARY KEY,
  batch_id INT NOT NULL,
  student_id INT NOT NULL,
  is_active TINYINT(1) NOT NULL DEFAULT 1,
  -- Generated column enforces at most ONE active batch per student in MySQL 8.0
  active_student_key INT GENERATED ALWAYS AS (IF(is_active = 1, student_id, NULL)) STORED,
  assigned_by INT NULL,
  assigned_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  removed_at DATETIME NULL,
  notes TEXT NULL,
  UNIQUE KEY uq_one_active_batch_per_student (active_student_key),
  CONSTRAINT fk_bs_batch FOREIGN KEY (batch_id) REFERENCES batches(id),
  CONSTRAINT fk_bs_student FOREIGN KEY (student_id) REFERENCES users(id),
  CONSTRAINT fk_bs_assigned_by FOREIGN KEY (assigned_by) REFERENCES users(id) ON DELETE SET NULL,
  INDEX idx_bs_batch_active (batch_id, is_active),
  INDEX idx_bs_student (student_id, is_active)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS course_enrollments (
  id INT AUTO_INCREMENT PRIMARY KEY,
  student_id INT NOT NULL,
  course_id INT NOT NULL,
  batch_id INT NOT NULL,
  status ENUM('active', 'completed', 'transferred', 'dropped') NOT NULL DEFAULT 'active',
  is_active TINYINT(1) NOT NULL DEFAULT 1,
  -- Generated column enforces at most ONE active course enrollment per student in MySQL 8.0
  active_student_key INT GENERATED ALWAYS AS (IF(is_active = 1, student_id, NULL)) STORED,
  progress_percent DECIMAL(5,2) NOT NULL DEFAULT 0.00,
  enrolled_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  completed_at DATETIME NULL,
  ended_at DATETIME NULL,
  assigned_by INT NULL,
  UNIQUE KEY uq_one_active_course_per_student (active_student_key),
  CONSTRAINT fk_ce_student FOREIGN KEY (student_id) REFERENCES users(id),
  CONSTRAINT fk_ce_course FOREIGN KEY (course_id) REFERENCES courses(id),
  CONSTRAINT fk_ce_batch FOREIGN KEY (batch_id) REFERENCES batches(id),
  CONSTRAINT fk_ce_assigned_by FOREIGN KEY (assigned_by) REFERENCES users(id) ON DELETE SET NULL,
  INDEX idx_ce_course_status (course_id, status),
  INDEX idx_ce_batch_status (batch_id, status)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS lesson_progress (
  id INT AUTO_INCREMENT PRIMARY KEY,
  student_id INT NOT NULL,
  course_id INT NOT NULL,
  lesson_id INT NOT NULL,
  is_completed TINYINT(1) NOT NULL DEFAULT 0,
  watched_seconds INT NOT NULL DEFAULT 0,
  last_watched_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  completed_at DATETIME NULL,
  UNIQUE KEY uq_student_lesson (student_id, lesson_id),
  CONSTRAINT fk_lp_student FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_lp_course FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
  CONSTRAINT fk_lp_lesson FOREIGN KEY (lesson_id) REFERENCES lessons(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 4. CLASSES, SCHEDULES, STUDY MATERIALS, ASSIGNMENTS, QUIZZES, ATTENDANCE
-- ---------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS classes (
  id INT AUTO_INCREMENT PRIMARY KEY,
  course_id INT NOT NULL,
  module_id INT NULL,
  lesson_id INT NULL,
  batch_id INT NULL,
  teacher_id INT NOT NULL,
  title VARCHAR(220) NOT NULL,
  description TEXT NULL,
  class_type ENUM('recorded', 'live') NOT NULL DEFAULT 'recorded',
  video_url VARCHAR(600) NULL,
  meeting_link VARCHAR(600) NULL,
  scheduled_at DATETIME NULL,
  duration_minutes INT NOT NULL DEFAULT 60,
  status ENUM('scheduled', 'live', 'completed', 'cancelled') NOT NULL DEFAULT 'scheduled',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_classes_course FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
  CONSTRAINT fk_classes_module FOREIGN KEY (module_id) REFERENCES course_modules(id) ON DELETE SET NULL,
  CONSTRAINT fk_classes_lesson FOREIGN KEY (lesson_id) REFERENCES lessons(id) ON DELETE SET NULL,
  CONSTRAINT fk_classes_batch FOREIGN KEY (batch_id) REFERENCES batches(id) ON DELETE SET NULL,
  CONSTRAINT fk_classes_teacher FOREIGN KEY (teacher_id) REFERENCES users(id),
  INDEX idx_classes_batch_sched (batch_id, scheduled_at),
  INDEX idx_classes_course (course_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS class_schedules (
  id INT AUTO_INCREMENT PRIMARY KEY,
  batch_id INT NOT NULL,
  course_id INT NOT NULL,
  teacher_id INT NOT NULL,
  title VARCHAR(200) NOT NULL,
  day_of_week ENUM('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday') NOT NULL,
  start_time TIME NOT NULL,
  end_time TIME NOT NULL,
  meeting_link VARCHAR(600) NULL,
  room_or_mode VARCHAR(120) NOT NULL DEFAULT 'Online Live',
  is_active TINYINT(1) NOT NULL DEFAULT 1,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_cs_batch FOREIGN KEY (batch_id) REFERENCES batches(id) ON DELETE CASCADE,
  CONSTRAINT fk_cs_course FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
  CONSTRAINT fk_cs_teacher FOREIGN KEY (teacher_id) REFERENCES users(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS study_materials (
  id INT AUTO_INCREMENT PRIMARY KEY,
  course_id INT NOT NULL,
  module_id INT NULL,
  batch_id INT NULL,
  teacher_id INT NOT NULL,
  title VARCHAR(220) NOT NULL,
  subject VARCHAR(120) NOT NULL DEFAULT 'General',
  description TEXT NULL,
  file_url VARCHAR(600) NOT NULL,
  file_name VARCHAR(255) NOT NULL,
  file_type VARCHAR(40) NOT NULL,
  file_size_bytes BIGINT NOT NULL DEFAULT 0,
  download_count INT NOT NULL DEFAULT 0,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_sm_course FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
  CONSTRAINT fk_sm_module FOREIGN KEY (module_id) REFERENCES course_modules(id) ON DELETE SET NULL,
  CONSTRAINT fk_sm_batch FOREIGN KEY (batch_id) REFERENCES batches(id) ON DELETE SET NULL,
  CONSTRAINT fk_sm_teacher FOREIGN KEY (teacher_id) REFERENCES users(id),
  INDEX idx_sm_course_subject (course_id, subject)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS assignments (
  id INT AUTO_INCREMENT PRIMARY KEY,
  course_id INT NOT NULL,
  module_id INT NULL,
  batch_id INT NULL,
  teacher_id INT NOT NULL,
  title VARCHAR(220) NOT NULL,
  description TEXT NOT NULL,
  due_date DATETIME NOT NULL,
  max_marks INT NOT NULL DEFAULT 100,
  attachment_url VARCHAR(600) NULL,
  attachment_name VARCHAR(255) NULL,
  status ENUM('active', 'closed', 'draft') NOT NULL DEFAULT 'active',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_asg_course FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
  CONSTRAINT fk_asg_module FOREIGN KEY (module_id) REFERENCES course_modules(id) ON DELETE SET NULL,
  CONSTRAINT fk_asg_batch FOREIGN KEY (batch_id) REFERENCES batches(id) ON DELETE SET NULL,
  CONSTRAINT fk_asg_teacher FOREIGN KEY (teacher_id) REFERENCES users(id),
  INDEX idx_asg_batch_due (batch_id, due_date)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS assignment_submissions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  assignment_id INT NOT NULL,
  student_id INT NOT NULL,
  submission_text TEXT NULL,
  file_url VARCHAR(600) NULL,
  file_name VARCHAR(255) NULL,
  status ENUM('submitted', 'graded', 'resubmit_requested') NOT NULL DEFAULT 'submitted',
  marks DECIMAL(6,2) NULL,
  feedback TEXT NULL,
  graded_by INT NULL,
  submitted_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  graded_at DATETIME NULL,
  UNIQUE KEY uq_assignment_student (assignment_id, student_id),
  CONSTRAINT fk_sub_assignment FOREIGN KEY (assignment_id) REFERENCES assignments(id) ON DELETE CASCADE,
  CONSTRAINT fk_sub_student FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_sub_grader FOREIGN KEY (graded_by) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS quizzes (
  id INT AUTO_INCREMENT PRIMARY KEY,
  course_id INT NOT NULL,
  module_id INT NULL,
  batch_id INT NULL,
  teacher_id INT NOT NULL,
  title VARCHAR(220) NOT NULL,
  description TEXT NULL,
  quiz_type ENUM('quiz', 'exam') NOT NULL DEFAULT 'quiz',
  duration_minutes INT NOT NULL DEFAULT 30,
  total_marks INT NOT NULL DEFAULT 100,
  passing_marks INT NOT NULL DEFAULT 40,
  scheduled_at DATETIME NULL,
  is_published TINYINT(1) NOT NULL DEFAULT 1,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_quiz_course FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
  CONSTRAINT fk_quiz_module FOREIGN KEY (module_id) REFERENCES course_modules(id) ON DELETE SET NULL,
  CONSTRAINT fk_quiz_batch FOREIGN KEY (batch_id) REFERENCES batches(id) ON DELETE SET NULL,
  CONSTRAINT fk_quiz_teacher FOREIGN KEY (teacher_id) REFERENCES users(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS quiz_questions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  quiz_id INT NOT NULL,
  question_text TEXT NOT NULL,
  question_type ENUM('mcq', 'true_false', 'short_answer') NOT NULL DEFAULT 'mcq',
  options_json JSON NULL,
  correct_answer TEXT NULL,
  marks INT NOT NULL DEFAULT 5,
  sort_order INT NOT NULL DEFAULT 1,
  CONSTRAINT fk_qq_quiz FOREIGN KEY (quiz_id) REFERENCES quizzes(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS quiz_attempts (
  id INT AUTO_INCREMENT PRIMARY KEY,
  quiz_id INT NOT NULL,
  student_id INT NOT NULL,
  status ENUM('in_progress', 'submitted', 'graded') NOT NULL DEFAULT 'submitted',
  score DECIMAL(6,2) NOT NULL DEFAULT 0.00,
  max_score INT NOT NULL DEFAULT 0,
  passed TINYINT(1) NOT NULL DEFAULT 0,
  started_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  submitted_at DATETIME NULL,
  graded_by INT NULL,
  CONSTRAINT fk_qa_quiz FOREIGN KEY (quiz_id) REFERENCES quizzes(id) ON DELETE CASCADE,
  CONSTRAINT fk_qa_student FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_qa_grader FOREIGN KEY (graded_by) REFERENCES users(id) ON DELETE SET NULL,
  INDEX idx_qa_quiz_student (quiz_id, student_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS quiz_answers (
  id INT AUTO_INCREMENT PRIMARY KEY,
  attempt_id INT NOT NULL,
  question_id INT NOT NULL,
  answer_text TEXT NULL,
  is_correct TINYINT(1) NULL,
  marks_awarded DECIMAL(6,2) NOT NULL DEFAULT 0.00,
  feedback TEXT NULL,
  CONSTRAINT fk_qans_attempt FOREIGN KEY (attempt_id) REFERENCES quiz_attempts(id) ON DELETE CASCADE,
  CONSTRAINT fk_qans_question FOREIGN KEY (question_id) REFERENCES quiz_questions(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS attendance (
  id INT AUTO_INCREMENT PRIMARY KEY,
  batch_id INT NOT NULL,
  course_id INT NOT NULL,
  student_id INT NOT NULL,
  attendance_date DATE NOT NULL,
  status ENUM('present', 'absent', 'late', 'excused') NOT NULL DEFAULT 'present',
  remarks VARCHAR(255) NULL,
  marked_by INT NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_batch_student_date (batch_id, student_id, attendance_date),
  CONSTRAINT fk_att_batch FOREIGN KEY (batch_id) REFERENCES batches(id) ON DELETE CASCADE,
  CONSTRAINT fk_att_course FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
  CONSTRAINT fk_att_student FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_att_marker FOREIGN KEY (marked_by) REFERENCES users(id),
  INDEX idx_att_student_date (student_id, attendance_date)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 5. CAREER DEVELOPMENT
-- ---------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS resumes (
  id INT AUTO_INCREMENT PRIMARY KEY,
  student_id INT NOT NULL,
  title VARCHAR(180) NOT NULL DEFAULT 'My Resume',
  template VARCHAR(60) NOT NULL DEFAULT 'executive',
  data_json JSON NOT NULL,
  is_primary TINYINT(1) NOT NULL DEFAULT 1,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_res_student FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS job_drives (
  id INT AUTO_INCREMENT PRIMARY KEY,
  company_name VARCHAR(180) NOT NULL,
  role_title VARCHAR(180) NOT NULL,
  location VARCHAR(150) NOT NULL DEFAULT 'Hyderabad / Hybrid',
  package_ctc VARCHAR(100) NULL,
  job_type ENUM('full_time', 'internship', 'contract') NOT NULL DEFAULT 'full_time',
  description TEXT NOT NULL,
  required_skills TEXT NULL,
  eligibility_criteria TEXT NULL,
  min_attendance_percent DECIMAL(5,2) NOT NULL DEFAULT 0.00,
  min_graduation_year INT NULL,
  deadline DATE NOT NULL,
  apply_link VARCHAR(500) NULL,
  status ENUM('draft', 'published', 'closed') NOT NULL DEFAULT 'published',
  created_by INT NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_jd_creator FOREIGN KEY (created_by) REFERENCES users(id),
  INDEX idx_jd_status_deadline (status, deadline)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS job_applications (
  id INT AUTO_INCREMENT PRIMARY KEY,
  job_drive_id INT NOT NULL,
  student_id INT NOT NULL,
  resume_id INT NULL,
  resume_url VARCHAR(600) NULL,
  cover_note TEXT NULL,
  status ENUM('applied', 'shortlisted', 'interview', 'selected', 'rejected') NOT NULL DEFAULT 'applied',
  admin_notes TEXT NULL,
  applied_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_job_student (job_drive_id, student_id),
  CONSTRAINT fk_ja_job FOREIGN KEY (job_drive_id) REFERENCES job_drives(id) ON DELETE CASCADE,
  CONSTRAINT fk_ja_student FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_ja_resume FOREIGN KEY (resume_id) REFERENCES resumes(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS interview_questions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  category VARCHAR(80) NOT NULL,
  difficulty ENUM('easy', 'medium', 'hard') NOT NULL DEFAULT 'medium',
  question TEXT NOT NULL,
  answer TEXT NOT NULL,
  tags VARCHAR(255) NULL,
  created_by INT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_iq_creator FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL,
  INDEX idx_iq_cat_diff (category, difficulty)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS mock_interviews (
  id INT AUTO_INCREMENT PRIMARY KEY,
  student_id INT NOT NULL,
  interview_type ENUM('technical', 'hr', 'mixed') NOT NULL DEFAULT 'technical',
  subject VARCHAR(100) NOT NULL,
  duration_minutes INT NOT NULL DEFAULT 20,
  questions_json JSON NOT NULL,
  answers_json JSON NULL,
  score DECIMAL(5,2) NULL,
  feedback TEXT NULL,
  status ENUM('in_progress', 'completed') NOT NULL DEFAULT 'in_progress',
  started_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  completed_at DATETIME NULL,
  CONSTRAINT fk_mi_student FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS coding_problems (
  id INT AUTO_INCREMENT PRIMARY KEY,
  title VARCHAR(200) NOT NULL,
  slug VARCHAR(220) NOT NULL UNIQUE,
  language VARCHAR(60) NOT NULL,
  difficulty ENUM('easy', 'medium', 'hard') NOT NULL DEFAULT 'easy',
  description TEXT NOT NULL,
  input_format TEXT NULL,
  output_format TEXT NULL,
  starter_code TEXT NULL,
  test_cases_json JSON NOT NULL,
  expected_keywords_json JSON NULL,
  points INT NOT NULL DEFAULT 10,
  created_by INT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_cp_creator FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL,
  INDEX idx_cp_lang_diff (language, difficulty)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS coding_submissions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  problem_id INT NOT NULL,
  student_id INT NOT NULL,
  language VARCHAR(60) NOT NULL,
  code TEXT NOT NULL,
  status ENUM('accepted', 'needs_review', 'attempted') NOT NULL DEFAULT 'attempted',
  passed_cases INT NOT NULL DEFAULT 0,
  total_cases INT NOT NULL DEFAULT 0,
  points_awarded INT NOT NULL DEFAULT 0,
  feedback TEXT NULL,
  submitted_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_csub_problem FOREIGN KEY (problem_id) REFERENCES coding_problems(id) ON DELETE CASCADE,
  CONSTRAINT fk_csub_student FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE,
  INDEX idx_csub_student_problem (student_id, problem_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS challenges (
  id INT AUTO_INCREMENT PRIMARY KEY,
  title VARCHAR(220) NOT NULL,
  description TEXT NOT NULL,
  challenge_type ENUM('daily', 'weekly', 'subject') NOT NULL DEFAULT 'daily',
  subject VARCHAR(100) NOT NULL DEFAULT 'Python',
  difficulty ENUM('easy', 'medium', 'hard') NOT NULL DEFAULT 'easy',
  points INT NOT NULL DEFAULT 25,
  deadline DATETIME NOT NULL,
  badge_name VARCHAR(120) NULL,
  is_active TINYINT(1) NOT NULL DEFAULT 1,
  created_by INT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_ch_creator FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS challenge_submissions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  challenge_id INT NOT NULL,
  student_id INT NOT NULL,
  solution_text TEXT NOT NULL,
  solution_url VARCHAR(500) NULL,
  status ENUM('submitted', 'approved', 'rejected') NOT NULL DEFAULT 'submitted',
  points_awarded INT NOT NULL DEFAULT 0,
  feedback TEXT NULL,
  submitted_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_challenge_student (challenge_id, student_id),
  CONSTRAINT fk_chs_challenge FOREIGN KEY (challenge_id) REFERENCES challenges(id) ON DELETE CASCADE,
  CONSTRAINT fk_chs_student FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 6. CERTIFICATES, ANNOUNCEMENTS, NOTIFICATIONS, AUDIT, SETTINGS
-- ---------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS certificates (
  id INT AUTO_INCREMENT PRIMARY KEY,
  certificate_code VARCHAR(80) NOT NULL UNIQUE,
  student_id INT NOT NULL,
  course_id INT NOT NULL,
  batch_id INT NULL,
  grade VARCHAR(20) NOT NULL DEFAULT 'Pass',
  completion_percent DECIMAL(5,2) NOT NULL DEFAULT 100.00,
  issued_by INT NULL,
  issued_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_cert_student_course (student_id, course_id),
  CONSTRAINT fk_cert_student FOREIGN KEY (student_id) REFERENCES users(id),
  CONSTRAINT fk_cert_course FOREIGN KEY (course_id) REFERENCES courses(id),
  CONSTRAINT fk_cert_batch FOREIGN KEY (batch_id) REFERENCES batches(id) ON DELETE SET NULL,
  CONSTRAINT fk_cert_issuer FOREIGN KEY (issued_by) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS announcements (
  id INT AUTO_INCREMENT PRIMARY KEY,
  title VARCHAR(220) NOT NULL,
  message TEXT NOT NULL,
  audience ENUM('all', 'teachers', 'students', 'batch') NOT NULL DEFAULT 'all',
  batch_id INT NULL,
  course_id INT NULL,
  priority ENUM('normal', 'important', 'urgent') NOT NULL DEFAULT 'normal',
  created_by INT NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_ann_batch FOREIGN KEY (batch_id) REFERENCES batches(id) ON DELETE SET NULL,
  CONSTRAINT fk_ann_course FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE SET NULL,
  CONSTRAINT fk_ann_creator FOREIGN KEY (created_by) REFERENCES users(id),
  INDEX idx_ann_audience (audience, created_at)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS notifications (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  title VARCHAR(200) NOT NULL,
  message TEXT NOT NULL,
  category VARCHAR(60) NOT NULL DEFAULT 'general',
  link_url VARCHAR(300) NULL,
  is_read TINYINT(1) NOT NULL DEFAULT 0,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_notif_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  INDEX idx_notif_user_read (user_id, is_read, created_at)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS activity_logs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NULL,
  action VARCHAR(120) NOT NULL,
  entity_type VARCHAR(80) NOT NULL,
  entity_id INT NULL,
  details TEXT NULL,
  ip_address VARCHAR(64) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_al_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
  INDEX idx_al_created (created_at),
  INDEX idx_al_entity (entity_type, entity_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS system_settings (
  id INT AUTO_INCREMENT PRIMARY KEY,
  setting_key VARCHAR(120) NOT NULL UNIQUE,
  setting_value TEXT NULL,
  description VARCHAR(255) NULL,
  updated_by INT NULL,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_set_updater FOREIGN KEY (updated_by) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB;

SET FOREIGN_KEY_CHECKS = 1;
