"""
Onboarding Hub - Flask Application
OOP-based centralised onboarding portal
"""

import sqlite3
import os
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, g
from werkzeug.security import generate_password_hash, check_password_hash


# The DatabaseManager Class
class DatabaseManager:
    """Handles all SQLite database operations."""

    def __init__(self, db_path: str):
        self.db_path = db_path

    def get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self):
        """Create tables and seed default data."""
        with self.get_connection() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS users (
                    id        INTEGER PRIMARY KEY AUTOINCREMENT,
                    username  TEXT    NOT NULL UNIQUE,
                    email     TEXT    NOT NULL UNIQUE,
                    password  TEXT    NOT NULL,
                    full_name TEXT    NOT NULL,
                    role      TEXT    NOT NULL DEFAULT 'employee',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS modules (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    slug        TEXT NOT NULL UNIQUE,
                    title       TEXT NOT NULL,
                    description TEXT NOT NULL,
                    icon        TEXT NOT NULL,
                    color       TEXT NOT NULL,
                    category    TEXT NOT NULL DEFAULT 'tool'
                );

                CREATE TABLE IF NOT EXISTS module_sections (
                    id        INTEGER PRIMARY KEY AUTOINCREMENT,
                    module_id INTEGER NOT NULL,
                    title     TEXT NOT NULL,
                    content   TEXT NOT NULL,
                    image_url TEXT,
                    order_num INTEGER DEFAULT 0,
                    FOREIGN KEY (module_id) REFERENCES modules(id)
                );

                CREATE TABLE IF NOT EXISTS user_progress (
                    id        INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id   INTEGER NOT NULL,
                    module_id INTEGER NOT NULL,
                    completed INTEGER DEFAULT 0,
                    last_visited DATETIME DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(user_id, module_id),
                    FOREIGN KEY (user_id)   REFERENCES users(id),
                    FOREIGN KEY (module_id) REFERENCES modules(id)
                );
            """)
            self._seed_data(conn)

    def _seed_data(self, conn):
        """Insert default admin user and modules if not present."""
        # Default admin
        existing = conn.execute("SELECT id FROM users WHERE username='admin'").fetchone()
        if not existing:
            conn.execute(
                "INSERT INTO users (username, email, password, full_name, role) VALUES (?,?,?,?,?)",
                ('admin', 'admin@company.com',
                 generate_password_hash('admin123'),
                 'Administrator', 'admin')
            )
            conn.execute(
                "INSERT INTO users (username, email, password, full_name, role) VALUES (?,?,?,?,?)",
                ('demo', 'demo@company.com',
                 generate_password_hash('demo123'),
                 'Demo User', 'employee')
            )

        modules = [
            ('egencia',    'Egencia',      'Corporate travel booking & management platform',
             '✈️',  '#0052CC', 'travel'),
            ('hr',         'HR Portal',    'Human resources, policies, and employee management',
             '👥',  '#00875A', 'people'),
            ('getsuccess', 'GetSuccess',   'Performance goals, reviews & career development',
             '🎯',  '#FF5630', 'performance'),
            ('myexpenses', 'MyExpenses',   'Submit and track expense claims & reimbursements',
             '💳',  '#6554C0', 'finance'),
            ('studio',     'Studio',       'Creative workspace for design and content creation',
             '🎨',  '#FF8B00', 'creative'),
            ('upskilling', 'UpSkilling',   'Learning paths, courses & professional development',
             '📚',  '#00B8D9', 'learning'),
            ('projects',         'Projects',            'Project management, tasks & team collaboration',
             '📋',  '#36B37E', 'management'),
            ('mandatory-training', 'Mandatory Training',  'Required compliance courses every employee must complete',
             '🚨',  '#DC2626', 'compliance'),
            ('replicon',          'Replicon Timesheets',  'Log your hours, submit timesheets & track project time',
             '⏱️',  '#0891B2', 'finance'),
        ]

        for mod in modules:
            exists = conn.execute("SELECT id FROM modules WHERE slug=?", (mod[0],)).fetchone()
            if not exists:
                conn.execute(
                    "INSERT INTO modules (slug,title,description,icon,color,category) VALUES (?,?,?,?,?,?)",
                    mod
                )

        conn.commit()
        self._seed_sections(conn)

    def _seed_sections(self, conn):
        """Seed detailed guidance sections for each module."""
        sections_data = {
            'egencia': [
                ('Getting Started with Egencia',
                 'Egencia is our corporate travel management platform. Log in with your company SSO credentials at egencia.com. Your account is pre-configured with company travel policies and preferred vendors.',
                 'https://images.unsplash.com/photo-1436491865332-7a61a109cc05?w=800&q=80', 1),
                ('Booking Flights',
                 'Navigate to "Book Travel" and select "Flights". Enter your departure city, destination, and travel dates. The system automatically filters results to policy-compliant options highlighted in green. Always select refundable fares for trips over 2 weeks out.',
                 'https://images.unsplash.com/photo-1544620347-c4fd4a3d5957?w=800&q=80', 2),
                ('Hotel Bookings',
                 'Use the "Hotels" tab to find accommodation. Preferred partner hotels are marked with a star and offer negotiated corporate rates. Always book within your per-diem allowance — the system will flag out-of-policy selections before you confirm.',
                 'https://images.unsplash.com/photo-1566073771259-6a8506099945?w=800&q=80', 3),
                ('Managing Itineraries & Receipts',
                 'All bookings appear in "My Trips". Download e-receipts directly from here to submit via MyExpenses. Enable push notifications to receive real-time travel alerts and gate changes.',
                 'https://images.unsplash.com/photo-1488646953014-85cb44e25828?w=800&q=80', 4),
            ],
            'hr': [
                ('Welcome to the HR Portal',
                 'The HR Portal is your central hub for all people-related processes — from onboarding paperwork to payslips. Access it via the company intranet using your standard credentials.',
                 'https://images.unsplash.com/photo-1521737604893-d14cc237f11d?w=800&q=80', 1),
                ('Personal Information & Documents',
                 'Under "My Profile", keep your personal details up to date including your address, emergency contacts, and bank details for payroll. Upload any required compliance documents in the "Documents" section.',
                 'https://images.unsplash.com/photo-1568992687947-868a62a9f521?w=800&q=80', 2),
                ('Leave & Absence Management',
                 'Submit holiday requests, sick leave, and other absences through "Time & Attendance". You can view your remaining allowances, team calendar, and approval status all in one place.',
                 'https://images.unsplash.com/photo-1506784983877-45594efa4cbe?w=800&q=80', 3),
                ('Policies & Benefits',
                 'Find the full company handbook, benefit guides (health insurance, pension, cycle-to-work), and HR policies under the "Resources" section. Contact hr@company.com for any queries not answered here.',
                 'https://images.unsplash.com/photo-1450101499163-c8848c66ca85?w=800&q=80', 4),
            ],
            'getsuccess': [
                ('Introduction to GetSuccess',
                 'GetSuccess is our performance management platform where you set OKRs, receive feedback, and track career progression. Log in with your company email to access your personalised dashboard.',
                 'https://images.unsplash.com/photo-1552664730-d307ca884978?w=800&q=80', 1),
                ('Setting Your Goals (OKRs)',
                 'At the start of each quarter, work with your manager to define 3–5 Objectives with measurable Key Results. Navigate to "My Goals" > "Add Objective". Align your goals to your team and company objectives for visibility across the organisation.',
                 'https://images.unsplash.com/photo-1460925895917-afdab827c52f?w=800&q=80', 2),
                ('Check-ins & Progress Updates',
                 'Weekly check-ins keep your goals current. Update key result progress by clicking on any goal. Use the "Confidence" slider to flag if you\'re on track, at risk, or blocked — this surfaces early to your manager.',
                 'https://images.unsplash.com/photo-1556761175-b413da4baf72?w=800&q=80', 3),
                ('Performance Reviews',
                 'Bi-annual reviews are initiated by HR in GetSuccess. Complete your self-assessment under "Reviews" before the deadline. Peer feedback requests can be sent directly from the platform to nominated colleagues.',
                 'https://images.unsplash.com/photo-1573497019940-1c28c88b4f3e?w=800&q=80', 4),
            ],
            'myexpenses': [
                ('Getting Started with MyExpenses',
                 'MyExpenses is where you submit all work-related expense claims for reimbursement. Access it via the finance portal. Expenses must be submitted within 60 days of the spend date.',
                 'https://images.unsplash.com/photo-1554224155-6726b3ff858f?w=800&q=80', 1),
                ('Submitting an Expense',
                 'Click "New Claim" and select the expense category. Enter the amount, date, currency, and business purpose. Attach a photo or scan of your receipt — claims over £25 require a receipt. Use the mobile app to snap receipts on the go.',
                 'https://images.unsplash.com/photo-1556742049-0cfed4f6a45d?w=800&q=80', 2),
                ('Expense Categories & Limits',
                 'Common categories include Travel, Meals & Entertainment, Software, and Training. Each category has a per-transaction or daily limit. Out-of-policy amounts require a manager justification note before submission.',
                 'https://images.unsplash.com/photo-1579621970563-ebec7560ff3e?w=800&q=80', 3),
                ('Approvals & Payment Timeline',
                 'Submitted claims go to your line manager for approval. Approved claims are processed in the next weekly payroll run. Track status under "My Claims". Reimbursements appear in your salary as a separate line item.',
                 'https://images.unsplash.com/photo-1601597111158-2fceff292cdc?w=800&q=80', 4),
            ],
            'studio': [
                ('Welcome to Studio',
                 'Studio is our internal creative workspace for designing presentations, graphics, social content, and marketing materials. It uses a browser-based design tool — no software installation needed.',
                 'https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=800&q=80', 1),
                ('Using Templates',
                 'Start any project from a branded template. Under "Templates", filter by type: Presentation, Social Post, Document, or Banner. All templates use approved brand colours, fonts (Gilroy & GT Walsheim), and logo placements.',
                 'https://images.unsplash.com/photo-1561070791-2526d30994b5?w=800&q=80', 2),
                ('Brand Asset Library',
                 'Access logos, icons, photography, and approved illustrations in the "Brand Kit" panel on the left sidebar. Never use assets from outside the brand library in external-facing materials without sign-off from the Brand team.',
                 'https://images.unsplash.com/photo-1572044162444-ad60f128bdea?w=800&q=80', 3),
                ('Exporting & Sharing',
                 'Export finished designs as PNG, PDF, or MP4. Use "Share" to send a live preview link or collaborate in real-time with teammates. Request brand review via the "Submit for Approval" button before publishing externally.',
                 'https://images.unsplash.com/photo-1586717799252-bd134ad00e26?w=800&q=80', 4),
            ],
            'upskilling': [
                ('Your Learning Hub',
                 'UpSkilling is our L&D platform providing access to thousands of online courses, learning paths, certifications, and live webinars. Log in with your company SSO to access your personalised learning dashboard.',
                 'https://images.unsplash.com/photo-1513475382585-d06e58bcb0e0?w=800&q=80', 1),
                ('Exploring Courses & Paths',
                 'Browse by category (Tech, Leadership, Compliance, Soft Skills) or search for specific skills. "Learning Paths" are curated sequences that build towards a specific role or certification — great for structured progression.',
                 'https://images.unsplash.com/photo-1434030216411-0b793f4b4173?w=800&q=80', 2),
                ('Mandatory Training',
                 'All employees must complete mandatory compliance modules (Data Protection, Health & Safety, Code of Conduct) within their first 30 days. These appear highlighted in red on your dashboard with a completion deadline.',
                 'https://images.unsplash.com/photo-1516321318423-f06f85e504b3?w=800&q=80', 3),
                ('Learning Budget & Certifications',
                 'You have an annual learning budget of £1,000 for external courses and certifications. Request budget usage via the "External Training" form in HR. Completed certificates can be uploaded to your profile and synced to LinkedIn.',
                 'https://images.unsplash.com/photo-1523240795612-9a054b0db644?w=800&q=80', 4),
            ],
            'projects': [
                ('Introduction to Projects',
                 'Projects is our company-wide project management tool for tracking work, managing tasks, and collaborating across teams. All active projects should be managed here for full visibility.',
                 'https://images.unsplash.com/photo-1611532736597-de2d4265fba3?w=800&q=80', 1),
                ('Creating & Joining Projects',
                 'Click "New Project" to set up a project with a name, description, owner, and target date. Add team members by searching their name or email. Browse "Company Projects" to find existing initiatives you can request to join.',
                 'https://images.unsplash.com/photo-1542626991-cbc4e32524cc?w=800&q=80', 2),
                ('Managing Tasks & Boards',
                 'Each project has a Kanban board with columns: Backlog, In Progress, Review, and Done. Create tasks with descriptions, assignees, due dates, and priority levels. Use "@mentions" in comments to notify teammates.',
                 'https://images.unsplash.com/photo-1507925921958-8a62f3d1a50d?w=800&q=80', 3),
                ('Reporting & Milestones',
                 'Set project milestones to mark key deliverables. The "Reports" tab shows burn-down charts, task completion rates, and team velocity. Project leads receive automated weekly summary emails every Monday morning.',
                 'https://images.unsplash.com/photo-1551288049-bebda4e38f71?w=800&q=80', 4),
            ],
            'mandatory-training': [
                ('Why Mandatory Training Matters',
                 'All employees must complete a set of compliance modules within their first 30 days. These are a legal and company requirement — failure to complete them by the deadline may result in system access being suspended. Your progress is tracked automatically and reported to your line manager.',
                 'https://images.unsplash.com/photo-1516321318423-f06f85e504b3?w=800&q=80', 1),
                ('Data Protection & GDPR',
                 'This module covers your obligations under the UK GDPR and Data Protection Act 2018. You will learn how to handle personal data correctly, recognise a data breach, and report it within the required 72-hour window. Complete this at: learning.company.com/gdpr. Estimated time: 45 minutes.',
                 'https://images.unsplash.com/photo-1563013544-824ae1b704d3?w=800&q=80', 2),
                ('Health & Safety at Work',
                 'Covers your rights and responsibilities under the Health and Safety at Work Act. Topics include workstation setup (DSE assessment), fire evacuation procedures, incident reporting, and lone working policy. Complete this at: learning.company.com/health-safety. Estimated time: 30 minutes.',
                 'https://images.unsplash.com/photo-1584820927498-cfe5211fd8bf?w=800&q=80', 3),
                ('Code of Conduct & Anti-Bribery',
                 'This module outlines the standards of behaviour expected of all employees — covering conflicts of interest, gifts and hospitality, anti-bribery compliance (Bribery Act 2010), and how to raise a concern via our whistleblowing policy. Complete this at: learning.company.com/code-of-conduct. Estimated time: 30 minutes.',
                 'https://images.unsplash.com/photo-1450101499163-c8848c66ca85?w=800&q=80', 4),
                ('Cyber Security Awareness',
                 'Learn how to spot phishing emails, create strong passwords, use multi-factor authentication, and handle company devices securely. You will also cover the clean desk policy and rules around personal device use (BYOD). Complete this at: learning.company.com/cyber-security. Estimated time: 40 minutes.',
                 'https://images.unsplash.com/photo-1550751827-4bd374c3f58b?w=800&q=80', 5),
                ('Equality, Diversity & Inclusion',
                 'This module covers the Equality Act 2010, protected characteristics, unconscious bias, and your role in maintaining an inclusive workplace. It includes guidance on how to report discrimination or harassment. Complete this at: learning.company.com/edi. Estimated time: 35 minutes.',
                 'https://images.unsplash.com/photo-1521737604893-d14cc237f11d?w=800&q=80', 6),
            ],
            'replicon': [
                ('Introduction to Replicon',
                 'Replicon is our timesheet and time-tracking platform. All employees must log their hours weekly — timesheets must be submitted every Friday by 5pm. Access Replicon via the company intranet or directly at replicon.company.com using your SSO credentials.',
                 'https://images.unsplash.com/photo-1506784983877-45594efa4cbe?w=800&q=80', 1),
                ('Logging Your Time',
                 'Once logged in, select the current week from the timesheet view. Click on a day to add a time entry. Select the correct Project and Task from the dropdown — these are pre-assigned by your manager. Enter the hours spent and a brief description of the work completed. You can add multiple entries per day across different projects.',
                 'https://images.unsplash.com/photo-1611532736597-de2d4265fba3?w=800&q=80', 2),
                ('Project Codes & Task Types',
                 'Always use the correct project code for your work. "BAU" (Business as Usual) covers your day-to-day responsibilities. Named project codes (e.g. PRJ-2024-001) cover specific project work. "Training" covers time spent on courses and onboarding. "Leave" covers annual leave, sick days, and bank holidays. Using the wrong code affects client billing and project reporting.',
                 'https://images.unsplash.com/photo-1542626991-cbc4e32524cc?w=800&q=80', 3),
                ('Submitting & Getting Approval',
                 'Once you have logged all hours for the week, click "Submit for Approval". Your line manager will receive an automatic notification to review and approve your timesheet. Do not wait to be chased — late submissions affect payroll processing and project reporting. If you need to correct a submitted timesheet, contact your manager to reject it back to you.',
                 'https://images.unsplash.com/photo-1551288049-bebda4e38f71?w=800&q=80', 4),
                ('Viewing Reports & History',
                 'Under "My Reports" you can view your own timesheet history, total hours per project, and utilisation rate. If you are a project lead, the "Team Reports" section shows time logged by all team members against your project codes. Export reports as CSV or PDF for sharing with stakeholders.',
                 'https://images.unsplash.com/photo-1460925895917-afdab827c52f?w=800&q=80', 5),
            ],
        }

        for slug, secs in sections_data.items():
            mod = conn.execute("SELECT id FROM modules WHERE slug=?", (slug,)).fetchone()
            if not mod:
                continue
            existing = conn.execute(
                "SELECT id FROM module_sections WHERE module_id=?", (mod['id'],)
            ).fetchone()
            if not existing:
                for title, content, image_url, order_num in secs:
                    conn.execute(
                        "INSERT INTO module_sections (module_id,title,content,image_url,order_num) VALUES (?,?,?,?,?)",
                        (mod['id'], title, content, image_url, order_num)
                    )
        conn.commit()

# The User Class
class User:
    """Represents an authenticated user."""

    def __init__(self, row):
        self.id        = row['id']
        self.username  = row['username']
        self.email     = row['email']
        self.full_name = row['full_name']
        self.role      = row['role']

    @staticmethod
    def authenticate(db: DatabaseManager, username: str, password: str):
        with db.get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE username=?", (username,)
            ).fetchone()
        if row and check_password_hash(row['password'], password):
            return User(row)
        return None

    @staticmethod
    def get_by_id(db: DatabaseManager, user_id: int):
        with db.get_connection() as conn:
            row = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        return User(row) if row else None

    @staticmethod
    def register(db: DatabaseManager, username, email, password, full_name):
        try:
            with db.get_connection() as conn:
                conn.execute(
                    "INSERT INTO users (username,email,password,full_name) VALUES (?,?,?,?)",
                    (username, email, generate_password_hash(password), full_name)
                )
                conn.commit()
            return True, "Account created successfully."
        except sqlite3.IntegrityError:
            return False, "Username or email already exists."

# The Module Class
class Module:
    """Represents an onboarding module/tool."""

    def __init__(self, row):
        self.id          = row['id']
        self.slug        = row['slug']
        self.title       = row['title']
        self.description = row['description']
        self.icon        = row['icon']
        self.color       = row['color']
        self.category    = row['category']

    @staticmethod
    def get_all(db: DatabaseManager):
        with db.get_connection() as conn:
            rows = conn.execute("SELECT * FROM modules ORDER BY id").fetchall()
        return [Module(r) for r in rows]

    @staticmethod
    def get_by_slug(db: DatabaseManager, slug: str):
        with db.get_connection() as conn:
            row = conn.execute("SELECT * FROM modules WHERE slug=?", (slug,)).fetchone()
        return Module(row) if row else None

    def get_sections(self, db: DatabaseManager):
        with db.get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM module_sections WHERE module_id=? ORDER BY order_num",
                (self.id,)
            ).fetchall()
        return rows

    def mark_visited(self, db: DatabaseManager, user_id: int):
        with db.get_connection() as conn:
            conn.execute("""
                INSERT INTO user_progress (user_id, module_id, last_visited)
                VALUES (?,?, CURRENT_TIMESTAMP)
                ON CONFLICT(user_id, module_id) DO UPDATE SET last_visited=CURRENT_TIMESTAMP
            """, (user_id, self.id))
            conn.commit()

    def mark_complete(self, db: DatabaseManager, user_id: int):
        with db.get_connection() as conn:
            conn.execute("""
                INSERT INTO user_progress (user_id, module_id, completed, last_visited)
                VALUES (?,?,1, CURRENT_TIMESTAMP)
                ON CONFLICT(user_id, module_id) DO UPDATE SET completed=1, last_visited=CURRENT_TIMESTAMP
            """, (user_id, self.id))
            conn.commit()

    @staticmethod
    def get_user_progress(db: DatabaseManager, user_id: int):
        with db.get_connection() as conn:
            rows = conn.execute(
                "SELECT module_id, completed FROM user_progress WHERE user_id=?", (user_id,)
            ).fetchall()
        return {r['module_id']: r['completed'] for r in rows}


# The Main OnboardingApp Class
class OnboardingApp:
    """Main application class — wires Flask, DB, and routes."""
    def __init__(self):
        self.app = Flask(__name__, instance_relative_config=True)
        self.app.secret_key = os.environ.get('SECRET_KEY', 'onboarding-hub-secret-2024')
        os.makedirs(self.app.instance_path, exist_ok=True)
        db_path = os.path.join(self.app.instance_path, 'onboarding.db')
        self.db  = DatabaseManager(db_path)
        self.db.init_db()
        self._register_routes()
        self._register_context_processors()
    #helpers
    def _get_db(self):
        return self.db
    
    def _current_user(self):
        uid = session.get('user_id')
        if uid:
            return User.get_by_id(self.db, uid)
        return None

    def _login_required(self, f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if not session.get('user_id'):
                flash('Please log in to access this page.', 'warning')
                return redirect(url_for('login'))
            return f(*args, **kwargs)
        return decorated

    def _register_context_processors(self):
        @self.app.context_processor
        def inject_user():
            return {'current_user': self._current_user()}

    #routes
    def _register_routes(self):
        app = self.app
        db  = self.db

        #index
        @app.route('/')
        def index():
            if session.get('user_id'):
                return redirect(url_for('dashboard'))
            return redirect(url_for('login'))

        #login
        @app.route('/login', methods=['GET', 'POST'])
        def login():
            if session.get('user_id'):
                return redirect(url_for('dashboard'))
            if request.method == 'POST':
                username = request.form.get('username', '').strip()
                password = request.form.get('password', '')
                user = User.authenticate(db, username, password)
                if user:
                    session['user_id'] = user.id
                    flash(f'Welcome back, {user.full_name}! 👋', 'success')
                    return redirect(url_for('dashboard'))
                flash('Invalid username or password. Please try again.', 'error')
            return render_template('login.html')

        #register
        @app.route('/register', methods=['GET', 'POST'])
        def register():
            if session.get('user_id'):
                return redirect(url_for('dashboard'))
            if request.method == 'POST':
                full_name = request.form.get('full_name', '').strip()
                username  = request.form.get('username', '').strip()
                email     = request.form.get('email', '').strip()
                password  = request.form.get('password', '')
                confirm   = request.form.get('confirm_password', '')
                if not all([full_name, username, email, password]):
                    flash('All fields are required.', 'error')
                elif password != confirm:
                    flash('Passwords do not match.', 'error')
                elif len(password) < 6:
                    flash('Password must be at least 6 characters.', 'error')
                else:
                    ok, msg = User.register(db, username, email, password, full_name)
                    flash(msg, 'success' if ok else 'error')
                    if ok:
                        return redirect(url_for('login'))
            return render_template('register.html')

        #logout
        @app.route('/logout')
        def logout():
            session.clear()
            flash('You have been logged out.', 'info')
            return redirect(url_for('login'))

        #dashboard
        @app.route('/dashboard')
        @self._login_required
        def dashboard():
            modules  = Module.get_all(db)
            progress = Module.get_user_progress(db, session['user_id'])
            completed_count = sum(1 for v in progress.values() if v)
            return render_template('dashboard.html',
                                   modules=modules,
                                   progress=progress,
                                   completed_count=completed_count,
                                   total=len(modules))

        #module detail
        @app.route('/module/<slug>')
        @self._login_required
        def module_detail(slug):
            mod = Module.get_by_slug(db, slug)
            if not mod:
                flash('Module not found.', 'error')
                return redirect(url_for('dashboard'))
            mod.mark_visited(db, session['user_id'])
            sections = mod.get_sections(db)
            progress = Module.get_user_progress(db, session['user_id'])
            is_complete = progress.get(mod.id, 0)
            return render_template('module.html',
                                   mod=mod,
                                   sections=sections,
                                   is_complete=is_complete)

        #mark complete
        @app.route('/module/<slug>/complete', methods=['POST'])
        @self._login_required
        def mark_complete(slug):
            mod = Module.get_by_slug(db, slug)
            if mod:
                mod.mark_complete(db, session['user_id'])
                flash(f'✅ {mod.title} marked as complete!', 'success')
            return redirect(url_for('module_detail', slug=slug))

    def run(self, **kwargs):
        self.app.run(**kwargs)

# Entry Point
onboarding = OnboardingApp()
app = onboarding.app          # exposed for VS Code Flask extension

if __name__ == '__main__':
    app.run(debug=True, port=5000)
