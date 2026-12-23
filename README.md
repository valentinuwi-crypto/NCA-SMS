# NCA-School-Management-System (Django MVP)

A production-oriented MVP for the **NCA-School-Management-System** built with **Django**, **Django authentication**, **role-based access control (RBAC)**, and **Django ORM** (SQLite by default).

## Features
- Secure authentication using Django's built-in auth (hashed passwords, sessions, CSRF protection)
- Role-based access control with **Admin** and **Teacher** roles (different permissions)
- **SDMS-style navigation**: School, Academic Setup, Academics, Marks & Reports, and Administration
  - School tabs: **Students & Classes**, **Registration**, and **Registration Records**
  - Parent/guardian details are captured during registration and shown on the records table; there is no separate Parents table to maintain
  - Create and manage **classes** (grade level, section, class teacher, capacity). Classes are permanent and no longer carry a year
  - Register **learners** with gender, date of birth, class, academic year, and full address
    (province, district, sector, cell, village)
  - A class and academic year are **required** at registration so every child has a dated class placement; a standard class list (Nursery, Primary 1-6, Secondary 1-6) is seeded and editable
  - A **Registration Records** table lists every learner with their current class, placement year, parents, and admission date
  - Record father and mother details (name, phone number, ID number); parent records are created/updated automatically during registration
- **Academic structure** (Admin only): academic years, terms, subjects, class-subject/teacher assignments, and learner placements
  - Terms belong to an academic year; academic year start/end dates stay editable so a past year can be revisited
  - Subjects are reusable across classes; class-subject records can be assigned to a teacher and term
  - **Promotions & Repeats** records one class placement per learner per academic year, with `Active`, `Promoted`, `Repeated`, `Transferred` and `Completed` decisions
  - End-of-year decisions can promote or repeat a whole class into the next academic year while keeping the old placement for history
  - Academic years remain independent from classes, so promotion never renames or recreates a class
- **Class-based attendance register**: pick a class and date, then mark every learner at once
  - Existing rows are updated instead of duplicated (one record per learner per date)
  - The term is derived automatically from the selected date, falling back to the active term
- **Marks workflow**: pick a class, subject, term, and assessment, then score every learner on one screen
  - Scores are validated against the maximum; grades are calculated automatically
  - A unique constraint prevents duplicate marks for the same learner/subject/term/assessment
  - **Check Student Marks** shows one learner's assessment-by-assessment breakdown, average, grade, and position
  - Class dropdowns are scoped to classes the teacher leads or teaches; admins see all classes
- **Class gradebook**: matrix of every learner against all subjects for one term or across all terms
  - Shows per-subject averages/grades, overall average, and class position
  - CSV export and print-friendly layout with a NCA-School-Management-System letterhead
- **Printable report cards**: term cards with subject breakdown, average, class position, and attendance summary
  - Class roster view links to each learner's card
  - **Generate All Cards** produces one printable card per learner in the class, with automatic page breaks
  - Browser print/save-as-PDF is supported
- **Linked academic records**: attendance, marks, exams, notes, payments, and reports reference real learners, classes, subjects, and terms instead of free text
- Dashboards and feature pages for:
  - Notes / learning materials
  - Exams
  - Attendance and the Attendance Register
  - Marks, Enter Marks, Check Student Marks, and Gradebook
  - Payments (Admin only)
  - Academic reports and printable Report Cards (single or whole class)
- Data persistence via Django ORM models and migrations
- Automated tests covering RBAC, school management, academic setup, bulk attendance, marks workflows, and report cards
- Improved UX: active user info, breadcrumbs, Django messages, form validation feedback, loading states, and empty states
- Restructured assets: `static/css/`, `static/js/`, Django templates

## Prerequisites
- Python 3.10+ (recommended 3.11+)
- pip

## Setup (local)
1. **Create and activate a virtual environment** (recommended):
   ```bash
   python -m venv .venv
   # Windows (PowerShell)
   .venv\Scripts\Activate.ps1
   # Windows (cmd)
   .venv\Scripts\activate.bat
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment (production-oriented)**:
   - Set `DJANGO_SECRET_KEY` to a strong secret value.
   - Set `DJANGO_DEBUG=False` in production.
   - Set `DJANGO_ALLOWED_HOSTS` (comma-separated) for your domain/host.

   For local development, defaults in `nca_project/settings.py` allow running with DEBUG enabled if env vars are not set.

4. **Apply migrations**:
   ```bash
   python manage.py migrate
   ```

5. **Create seed users (Admin and Teacher)**:
   ```bash
   python manage.py seed_roles
   ```
   Default seeded accounts (change immediately):
   - Admin: `admin` / `NcaAdmin2026`
   - Teacher: `teacher` / `NcaTeacher2026`

   Usernames are **not case-sensitive** (`admin`, `Admin`, and `ADMIN` all work). Passwords **are** case-sensitive.

   To reset a password later:
   ```bash
   python manage.py reset_password admin NewPasswordHere
   python manage.py reset_password teacher NewPasswordHere
   ```

6. **Run the development server**:
   ```bash
   python manage.py runserver
   ```
   Open: http://127.0.0.1:8000/

   **Windows shortcut:** double-click `start.bat`. It creates the virtual environment (if missing), installs dependencies, applies migrations, seeds the default accounts, and starts the server.

## Important: do not use VS Code Live Server

This is a **Django** application, not a static HTML website. **VS Code Live Server (or any static file server) cannot run it.** Live Server only serves raw files; it does not execute Python or render Django template tags.

Symptoms of using the wrong server:
- Opening `http://127.0.0.1:5500/` shows **“Cannot GET /”**, a directory listing, or a blank page
- Pages show raw `{% ... %}` template tags
- No CSS/JS is applied (the `{% static %}` paths are not resolved)
- Login and dashboard pages do not work

Correct way to run it:
```bash
python manage.py runserver
```
Then open **http://127.0.0.1:8000/** (not port 5500).

If accessing from another device on your network or a domain, add the host to `DJANGO_ALLOWED_HOSTS`, for example:
```powershell
$env:DJANGO_ALLOWED_HOSTS = "127.0.0.1,localhost,192.168.1.50"
python manage.py runserver 0.0.0.0:8000
```

## Academic setup and attendance workflow
1. Sign in as **Admin** and open **Academic Setup** in the sidebar.
2. Create an **Academic Year** (for example, `2026-2027`), set its start/end dates, and mark it active.
3. Create **Terms** under that year with start/end dates and mark the current term active.
4. Create **Subjects** (for example, Mathematics) and optionally assign codes.
5. Use **Class Subjects** to attach subjects to classes, assign a teacher, and scope them to a term.
6. Register learners under **Registration** and select their class and academic year (both required). Use **Registration Records** to review current assignments, or **Classes** to rename/add classes without affecting past years.
7. Open **Attendance Register** as Admin or Teacher, select a class and date, mark each learner, and save. Reopening the same class/date shows the saved statuses for editing.

## End-of-year promotion and repetition workflow
1. As **Admin**, create the next **Academic Year** and its terms (or select an existing one).
2. Open **Academic Setup → Promotions & Repeats** (or **Students → Promotions & Repeats**) and choose the year you are closing.
3. For each learner, choose **Promote**, **Repeat**, **Transfer** or **Complete**. For promotion/repetition select the **Next academic year**; promotion also needs a target class.
4. Apply decisions. The old placement keeps its status and decision date, and promoted/repeated learners get a new active placement in the next year. Past years and their dates remain available for reference.
5. Use **All Placements** to edit or review any year's placement, including years revisited later.

## Marks and report card workflow
1. As the class teacher, open **Enter Marks**, choose your class, subject, term, assessment name, and maximum score.
2. Enter scores for the learners you want to save; leave a score blank to skip that learner.
3. Save. Reopening the same selection shows existing scores for editing, and grades are recalculated from each score/maximum pair.
4. Use **Check Student Marks** to inspect one learner's assessments, or **Gradebook** to compare all subjects for one term or across all terms. Gradebook also exports CSV.
5. Open **Report Cards**, select a class and term, then either choose a learner or click **Generate All Cards**.
6. Use **Print** (or your browser's print dialog) to print the card(s) or save as PDF. Navigation and print controls are hidden, and bulk cards get one page per learner.

Notes, exams, marks, payments, and reports use dropdowns backed by the real learners, classes, subjects, and terms created above. The `school.0002_seed_default_classes` migration adds the standard class list; edit or remove unused classes in **Classes**. Legacy free-text values were converted during the `0002_academic_structure` migration; the `0003_unique_mark_assessment` migration deduplicated any repeated marks before adding a uniqueness constraint. The `school.0003_separate_academic_year_from_classes` migration removed the class-level year field, created dated learner placements, and mapped the old class-year labels onto the matching (or active) academic year. The generated placeholder records (year `2026`, term `Term 1`, learner `MANZI NTAGANDA Shallome`) were removed from the live database.

## Roles and permissions
- **Admin**
  - Access to dashboard and admin management areas
  - Manages academic setup: years, terms, subjects, class-subject assignments, and learner placements/promotion decisions
  - Can manage users/roles via Django admin (`/dj-admin/`) and access payment/report management features
  - Full CRUD on academic records (notes, exams, attendance, marks, payments, reports)
- **Teacher**
  - Access to dashboard and teaching features
  - Can manage notes, exams, attendance (including the bulk register), marks (including entry, checking, and gradebook), and view/create relevant reports and printable report cards
  - Class dropdowns in marks/attendance/report-card screens are limited to classes the teacher leads or teaches
  - **No access** to academic setup, learner placements/promotion decisions, payment management, or Django admin (unless explicitly granted)

RBAC is enforced server-side using login requirements, role checks, and permission-aware views.

## Running the tests
```bash
python manage.py test
```

The test suite uses Django's isolated test database, so it does not change your existing data. It covers login/role access, class creation, required-class and required-year registration, parent linking, registration records, seeded classes, class display, year-by-year placements, promotion/repeat decisions and admin-only access, academic setup CRUD, bulk attendance updates, bulk marks validation and updates, checking student marks, teacher class scoping, gradebook aggregation and CSV export, single and bulk report card generation, and foreign-key links on academic records.

## Project structure
- `nca_project/` – Django project settings and root URLs
- `accounts/` – custom user model, roles, authentication/RBAC helpers, seed command
- `academics/` – academic structure (years, terms, subjects, class subjects), CRUD views, bulk attendance/marks registers, check-student-marks screen, gradebook with CSV export, single and bulk printable report cards; includes `tests.py`
- `school/` – permanent classes, learners, parent records captured at registration, year-by-year enrollments/promotion decisions, and registration models/forms/views; includes `tests.py` (no standalone Parents module)
- `templates/` – base layout and page templates (including `templates/school/` and `templates/academics/`)
- `static/css/`, `static/js/` – application assets
- `db.sqlite3` – SQLite database (created after migrations)

## Production notes (next hardening steps)
This is a production-oriented MVP. For a fully production-ready deployment, also:
- Use a production WSGI/ASGI server (e.g. gunicorn/uvicorn) behind a reverse proxy
- Configure HTTPS, secure cookies, HSTS, and proper `ALLOWED_HOSTS`/`CSRF_TRUSTED_ORIGINS`
- Use a managed database (PostgreSQL/MySQL) for multi-user production environments
- Configure static/media file serving and backups
- Add audit logging, password reset/email flows, and stronger monitoring
