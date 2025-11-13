"""
پروژه سایت شخصی برای مدیریت برنامه مطالعه
Personal Study Planner Website
"""

from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta, timezone
import os
import json
from functools import wraps
from dotenv import load_dotenv

# بارگذاری متغیرهای محیطی
load_dotenv()

# تنظیم اپلیکیشن Flask
app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-key-change-in-production')
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///study_planner.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SESSION_COOKIE_SECURE'] = os.getenv('ENV', 'development') == 'production'
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=7)

# مقدار دهی اولیه دیتابیس
db = SQLAlchemy(app)

# =====================================================================
# مدل‌های دیتابیس
# =====================================================================

class User(db.Model):
    """مدل کاربر"""
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # ارتباطات
    subjects = db.relationship('Subject', backref='user', lazy=True, cascade='all, delete-orphan')
    study_sessions = db.relationship('StudySession', backref='user', lazy=True, cascade='all, delete-orphan')
    daily_stats = db.relationship('DailyStats', backref='user', lazy=True, cascade='all, delete-orphan')
    
    def set_password(self, password):
        """تنظیم رمز عبور"""
        self.password = generate_password_hash(password)
    
    def check_password(self, password):
        """بررسی رمز عبور"""
        return check_password_hash(self.password, password)
    
    def get_total_study_hours(self, days=7):
        """محاسبه کل ساعات مطالعه در N روز اخیر"""
        since = datetime.now(timezone.utc) - timedelta(days=days)
        sessions = StudySession.query.filter(
            StudySession.user_id == self.id,
            StudySession.created_at >= since
        ).all()
        return sum(s.duration_minutes for s in sessions) / 60
    
    def get_today_study_hours(self):
        """محاسبه ساعات مطالعه امروز"""
        today = datetime.now(timezone.utc).date()
        sessions = StudySession.query.filter(
            StudySession.user_id == self.id,
            db.func.date(StudySession.created_at) == today
        ).all()
        return sum(s.duration_minutes for s in sessions) / 60


class Subject(db.Model):
    """مدل درس/موضوع مطالعه"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    color = db.Column(db.String(7), default='#3498db')  # رنگ برای نمایش
    description = db.Column(db.Text)
    target_hours_per_week = db.Column(db.Float, default=10.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # ارتباطات
    study_sessions = db.relationship('StudySession', backref='subject', lazy=True, cascade='all, delete-orphan')
    
    def get_total_hours(self, days=7):
        """محاسبه کل ساعات مطالعه این درس"""
        since = datetime.now(timezone.utc) - timedelta(days=days)
        sessions = StudySession.query.filter(
            StudySession.subject_id == self.id,
            StudySession.created_at >= since
        ).all()
        return sum(s.duration_minutes for s in sessions) / 60
    
    def get_today_hours(self):
        """محاسبه ساعات مطالعه این درس امروز"""
        today = datetime.now(timezone.utc).date()
        sessions = StudySession.query.filter(
            StudySession.subject_id == self.id,
            db.func.date(StudySession.created_at) == today
        ).all()
        return sum(s.duration_minutes for s in sessions) / 60


class StudySession(db.Model):
    """مدل یک جلسه مطالعه"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subject.id'), nullable=False)
    duration_minutes = db.Column(db.Integer, nullable=False)  # مدت زمان بر حسب دقیقه
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    notes = db.Column(db.Text)  # یادداشت‌های جلسه
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """تبدیل به دیکشنری برای JSON"""
        return {
            'id': self.id,
            'subject_id': self.subject_id,
            'subject_name': self.subject.name,
            'duration_minutes': self.duration_minutes,
            'duration_hours': self.duration_minutes / 60,
            'start_time': self.start_time.strftime('%Y-%m-%d %H:%M'),
            'end_time': self.end_time.strftime('%Y-%m-%d %H:%M'),
            'notes': self.notes,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'date': self.created_at.strftime('%Y-%m-%d')
        }


class DailyStats(db.Model):
    """مدل آمار روزانه"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    total_hours = db.Column(db.Float, default=0)
    num_sessions = db.Column(db.Integer, default=0)
    mood = db.Column(db.String(20))  # احساس امروز
    notes = db.Column(db.Text)  # یادداشت‌های روز
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (db.UniqueConstraint('user_id', 'date', name='unique_user_date'),)


class DailySchedule(db.Model):
    """مدل برنامه روزانه (صفحه‌ای از برنامه روز)"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    schedule_date = db.Column(db.Date, nullable=False)  # تاریخ برنامه

    # روابط
    schedule_items = db.relationship('ScheduleItem', backref='schedule', lazy=True, cascade='all, delete-orphan')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (db.UniqueConstraint('user_id', 'schedule_date', name='unique_user_schedule'),)


class ScheduleItem(db.Model):
    """مدل یک بخش از برنامه روزانه"""
    id = db.Column(db.Integer, primary_key=True)
    schedule_id = db.Column(db.Integer, db.ForeignKey('daily_schedule.id'), nullable=False)
    
    # زمان و نام
    start_time = db.Column(db.Time, nullable=False)  # ساعت شروع
    end_time = db.Column(db.Time, nullable=False)    # ساعت پایان
    title = db.Column(db.String(200), nullable=False)  # نام فعالیت
    
    # موضوع (درس)
    subject_id = db.Column(db.Integer, db.ForeignKey('subject.id'), nullable=True)
    subject = db.relationship('Subject')
    
    # توضیحات
    description = db.Column(db.Text)
    color = db.Column(db.String(7), default='#3498db')
    
    # وضعیت
    is_completed = db.Column(db.Boolean, default=False)
    
    # ارتباط با جلسات مطالعه
    linked_sessions = db.relationship('SessionScheduleLink', backref='schedule_item', lazy=True, cascade='all, delete-orphan')
    
    # نظرسنجی
    quality_rating = db.Column(db.Integer)  # 1-5 (خوب=5، متوسط=3، بد=1)
    session_feedback = db.Column(db.Text)  # نظر کاربر
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class SessionScheduleLink(db.Model):
    """پیوند بین جلسات مطالعه و برنامه روزانه"""
    id = db.Column(db.Integer, primary_key=True)
    schedule_item_id = db.Column(db.Integer, db.ForeignKey('schedule_item.id'), nullable=False)
    study_session_id = db.Column(db.Integer, db.ForeignKey('study_session.id'), nullable=False)
    study_session = db.relationship('StudySession')
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


# =====================================================================
# کمکی‌های احراز هویت
# =====================================================================

def login_required(f):
    """دکوریتر برای چک کردن ورود کاربر"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def get_current_user():
    """دریافت کاربر فعلی"""
    if 'user_id' in session:
        return User.query.get(session['user_id'])
    return None
# =====================================================================
# کمک‌های تابعی برای تطبیق خودکار
# =====================================================================

def auto_match_schedule_item(user_id, subject_id, session_start_time, session_end_time, session_id):
    """
    تطبیق خودکار جلسه مطالعه با بخش‌های برنامه روزانه
    اگر جلسه در زمان یک بخش برنامه باشد، خودکار متصل می‌شود
    بازگشت: تعداد بخش‌های متصل‌شده (int)
    """
    try:
        # تاریخ جلسه را استخراج کنید (session_start_time یک datetime است)
        session_date = session_start_time.date()

        # برنامه روزانه را پیدا کنید
        daily_schedule = DailySchedule.query.filter_by(
            user_id=user_id,
            schedule_date=session_date
        ).first()

        if not daily_schedule:
            return 0

        matching_items = []

        for item in daily_schedule.schedule_items:
            # اگر هر دو subject مشخص باشند و برابر نباشند، رد کن
            if item.subject_id is not None and subject_id is not None and item.subject_id != subject_id:
                continue

            # تبدیل زمان‌های item به دقایق
            try:
                item_start_minutes = item.start_time.hour * 60 + item.start_time.minute
                item_end_minutes = item.end_time.hour * 60 + item.end_time.minute
            except Exception:
                # fallback اگر زمان‌ها رشته بودند
                s_h, s_m = map(int, str(item.start_time).split(':')[:2])
                e_h, e_m = map(int, str(item.end_time).split(':')[:2])
                item_start_minutes = s_h * 60 + s_m
                item_end_minutes = e_h * 60 + e_m

            # زمان جلسه به دقیقه
            session_start_minutes = session_start_time.hour * 60 + session_start_time.minute
            session_end_minutes = session_end_time.hour * 60 + session_end_time.minute

            # محاسبه همپوشانی
            overlap_start = max(item_start_minutes, session_start_minutes)
            overlap_end = min(item_end_minutes, session_end_minutes)

            if overlap_end > overlap_start:
                overlap_minutes = overlap_end - overlap_start
                item_duration = item_end_minutes - item_start_minutes
                session_duration = session_end_minutes - session_start_minutes

                # شرط تطبیق: حداقل 50% از کوتاه‌تر باید همپوشانی داشته باشد
                if overlap_minutes >= min(item_duration, session_duration) * 0.5:
                    matching_items.append(item)

        # ذخیره پیوندها
        if matching_items:
            for item in matching_items:
                existing = SessionScheduleLink.query.filter_by(
                    schedule_item_id=item.id,
                    study_session_id=session_id
                ).first()
                if not existing:
                    link = SessionScheduleLink(
                        schedule_item_id=item.id,
                        study_session_id=session_id
                    )
                    db.session.add(link)
            db.session.commit()
            return len(matching_items)

        return 0
    except Exception as e:
        print(f"خطا در تطبیق خودکار: {e}")
        return 0
    
    # =====================================================================
    # روت‌های احراز هویت
    # =====================================================================


    # =====================================================================
    # روت‌های احراز هویت
# =====================================================================

@app.route('/')
def index():
    """صفحه اصلی"""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    """صفحه ورود"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            session['user_id'] = user.id
            session.permanent = True
            return redirect(url_for('dashboard'))
        else:
            return render_template('login.html', error='نام کاربری یا رمز عبور اشتباه است')
    
    # اگر کاربر قبلاً وارد شده بود
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    
    return render_template('login.html')


@app.route('/logout')
def logout():
    """خروج"""
    session.clear()
    return redirect(url_for('login'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    """ثبت‌نام کاربر جدید"""
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        password2 = request.form.get('password2')

        if not username or not password or not password2:
            return render_template('register.html', error='لطفا تمام فیلدهای ضروری را پر کنید')
        if password != password2:
            return render_template('register.html', error='رمزها یکسان نیستند')
        existing = User.query.filter_by(username=username).first()
        if existing:
            return render_template('register.html', error='نام کاربری قبلا استفاده شده')

        user = User(username=username, email=email or f'{username}@local')
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        # login the user
        session['user_id'] = user.id
        session.permanent = True
        return redirect(url_for('dashboard'))
    return render_template('register.html')


# =====================================================================
# روت‌های داشبورد
# =====================================================================

@app.route('/dashboard')
@login_required
def dashboard():
    """داشبورد اصلی"""
    user = get_current_user()
    
    # آمار امروز
    today_hours = user.get_today_study_hours()
    
    # آمار هفتگی
    week_hours = user.get_total_study_hours(days=7)
    
    # تمام درس‌ها
    subjects = Subject.query.filter_by(user_id=user.id).all()
    
    # محاسبه آمار برای هر درس
    for subject in subjects:
        subject.hours_this_week = round(subject.get_total_hours(days=7), 2)
        subject.hours_today = round(subject.get_today_hours(), 2)
        subject.progress_percent = min(100, int((subject.hours_this_week / subject.target_hours_per_week * 100)))
    
    # جلسات امروز
    today = datetime.now(timezone.utc).date()
    today_sessions = StudySession.query.filter(
        StudySession.user_id == user.id,
        db.func.date(StudySession.created_at) == today
    ).all()
    
    return render_template(
        'dashboard.html',
        today_hours=round(today_hours, 2),
        week_hours=round(week_hours, 2),
        subjects=subjects,
        today_sessions=today_sessions
    )


@app.route('/subjects')
@login_required
def subjects():
    """صفحه درس‌ها"""
    user = get_current_user()
    subjects = Subject.query.filter_by(user_id=user.id).all()
    
    # محاسبه آمار برای هر درس
    for subject in subjects:
        subject.hours_this_week = round(subject.get_total_hours(days=7), 2)
        subject.hours_today = round(subject.get_today_hours(), 2)
    
    return render_template('subjects.html', subjects=subjects)


@app.route('/study-log')
@login_required
def study_log():
    """صفحه ثبت جلسات مطالعه"""
    user = get_current_user()
    subjects = Subject.query.filter_by(user_id=user.id).all()
    
    # دریافت تمام جلسات (صفحه‌بندی)
    page = request.args.get('page', 1, type=int)
    sessions = StudySession.query.filter_by(user_id=user.id).order_by(
        StudySession.created_at.desc()
    ).paginate(page=page, per_page=20)
    
    return render_template('study_log.html', subjects=subjects, sessions=sessions)


@app.route('/statistics')
@login_required
def statistics():
    """صفحه آمار و نمودارها"""
    user = get_current_user()
    
    # دریافت داده‌های آماری
    subjects = Subject.query.filter_by(user_id=user.id).all()
    
    # آمار روزانه برای 30 روز اخیر
    last_30_days = []
    for i in range(29, -1, -1):
        date = (datetime.now(timezone.utc) - timedelta(days=i)).date()
        sessions = StudySession.query.filter(
            StudySession.user_id == user.id,
            db.func.date(StudySession.created_at) == date
        ).all()
        total_hours = sum(s.duration_minutes for s in sessions) / 60
        last_30_days.append({
            'date': date.strftime('%Y-%m-%d'),
            'hours': round(total_hours, 2)
        })
    
    return render_template(
        'statistics.html',
        subjects=subjects,
        last_30_days=json.dumps(last_30_days)
    )


@app.route('/statistics-debug')
@login_required
def statistics_debug():
    """صفحهٔ دیباگ برای نمایش JSON خروجی /api/stats (برای کاربر واردشده)"""
    return render_template('statistics_debug.html')


@app.route('/admin0', methods=['GET', 'POST'])
def admin0():
    """بخش ادمین — نمایش تمام کاربران و ساعات مطالعهٔ آن‌ها"""
    admin_password = 'golden.gamer98'
    admin_session = session.get('admin0_verified', False)
    
    # بررسی درخواست خروج
    if request.args.get('logout') == 'true' or request.form.get('logout') == 'true':
        session.pop('admin0_verified', None)
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        password = request.form.get('password', '')
        if password == admin_password:
            session['admin0_verified'] = True
            return redirect(url_for('admin0'))
        else:
            return render_template('admin0.html', error='رمز عبور اشتباه است')
    
    if not admin_session:
        return render_template('admin0.html')
    
    # دریافت تمام کاربران و آمارشان
    users = User.query.all()
    users_stats = []
    
    for user in users:
        today_hours = user.get_today_study_hours()
        week_hours = user.get_total_study_hours(days=7)
        month_hours = user.get_total_study_hours(days=30)
        
        users_stats.append({
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'today_hours': round(today_hours, 2),
            'week_hours': round(week_hours, 2),
            'month_hours': round(month_hours, 2),
            'created_at': user.created_at.strftime('%Y-%m-%d %H:%M')
        })
    
    return render_template('admin0.html', users=users_stats, admin_verified=True)


# =====================================================================
# API روت‌ها
# =====================================================================

@app.route('/api/subjects', methods=['POST'])
@login_required
def create_subject():
    """ایجاد درس جدید"""
    user = get_current_user()
    data = request.get_json()
    
    subject = Subject(
        user_id=user.id,
        name=data.get('name'),
        color=data.get('color', '#3498db'),
        description=data.get('description'),
        target_hours_per_week=data.get('target_hours_per_week', 10.0)
    )
    
    db.session.add(subject)
    db.session.commit()
    
    return jsonify({'success': True, 'subject_id': subject.id})


@app.route('/api/subjects', methods=['GET'])
@login_required
def get_subjects():
    """دریافت تمام درس‌های کاربر"""
    user = get_current_user()
    subjects_data = Subject.query.filter_by(user_id=user.id).all()
    
    subjects_list = []
    for subject in subjects_data:
        subjects_list.append({
            'id': subject.id,
            'name': subject.name,
            'color': subject.color,
            'description': subject.description,
            'target_hours_per_week': subject.target_hours_per_week,
            'hours_this_week': round(subject.get_total_hours(days=7), 2),
            'hours_today': round(subject.get_today_hours(), 2)
        })
    
    return jsonify({'subjects': subjects_list})


@app.route('/api/subjects/<int:subject_id>', methods=['PUT'])
@login_required
def update_subject(subject_id):
    """ویرایش درس"""
    user = get_current_user()
    subject = Subject.query.filter_by(id=subject_id, user_id=user.id).first()
    
    if not subject:
        return jsonify({'error': 'درس یافت نشد'}), 404
    
    data = request.get_json()
    subject.name = data.get('name', subject.name)
    subject.color = data.get('color', subject.color)
    subject.description = data.get('description', subject.description)
    subject.target_hours_per_week = data.get('target_hours_per_week', subject.target_hours_per_week)
    
    db.session.commit()
    
    return jsonify({'success': True})


@app.route('/api/subjects/<int:subject_id>', methods=['DELETE'])
@login_required
def delete_subject(subject_id):
    """حذف درس"""
    user = get_current_user()
    subject = Subject.query.filter_by(id=subject_id, user_id=user.id).first()
    
    if not subject:
        return jsonify({'error': 'درس یافت نشد'}), 404
    
    db.session.delete(subject)
    db.session.commit()
    
    return jsonify({'success': True})


@app.route('/api/sessions', methods=['POST'])
@login_required
def create_session():
    """ایجاد جلسه مطالعه جدید"""
    user = get_current_user()
    data = request.get_json()
    
    subject = Subject.query.filter_by(id=data.get('subject_id'), user_id=user.id).first()
    if not subject:
        return jsonify({'error': 'درس یافت نشد'}), 404
    
    start_time = datetime.fromisoformat(data.get('start_time'))
    end_time = datetime.fromisoformat(data.get('end_time'))
    duration_minutes = int((end_time - start_time).total_seconds() / 60)
    
    session_obj = StudySession(
        user_id=user.id,
        subject_id=subject.id,
        duration_minutes=duration_minutes,
        start_time=start_time,
        end_time=end_time,
        notes=data.get('notes', '')
    )
    
    db.session.add(session_obj)
    db.session.commit()
    
    # تطبیق خودکار با برنامه روزانه
    matched = auto_match_schedule_item(
        user_id=user.id,
        subject_id=subject.id,
        session_start_time=start_time,
        session_end_time=end_time,
        session_id=session_obj.id
    )
    
    return jsonify({'success': True, 'session_id': session_obj.id, 'matched_schedule_items': matched or 0})


@app.route('/api/sessions/<int:session_id>', methods=['PUT'])
@login_required
def update_session(session_id):
    """ویرایش جلسه مطالعه"""
    user = get_current_user()
    study_session = StudySession.query.filter_by(id=session_id, user_id=user.id).first()
    
    if not study_session:
        return jsonify({'error': 'جلسه یافت نشد'}), 404
    
    data = request.get_json()
    
    if 'start_time' in data or 'end_time' in data:
        start_time = datetime.fromisoformat(data.get('start_time', study_session.start_time.isoformat()))
        end_time = datetime.fromisoformat(data.get('end_time', study_session.end_time.isoformat()))
        study_session.duration_minutes = int((end_time - start_time).total_seconds() / 60)
        study_session.start_time = start_time
        study_session.end_time = end_time
    
    study_session.notes = data.get('notes', study_session.notes)
    
    db.session.commit()
    
    return jsonify({'success': True})


@app.route('/api/sessions/<int:session_id>', methods=['DELETE'])
@login_required
def delete_session(session_id):
    """حذف جلسه مطالعه"""
    user = get_current_user()
    study_session = StudySession.query.filter_by(id=session_id, user_id=user.id).first()
    
    if not study_session:
        return jsonify({'error': 'جلسه یافت نشد'}), 404
    
    db.session.delete(study_session)
    db.session.commit()
    
    return jsonify({'success': True})


@app.route('/api/sessions', methods=['GET'])
@login_required
def get_sessions():
    """دریافت جلسات (برای AJAX)"""
    user = get_current_user()
    
    filter_date = request.args.get('date')
    filter_subject = request.args.get('subject_id', type=int)
    
    query = StudySession.query.filter_by(user_id=user.id)
    
    if filter_date:
        target_date = datetime.strptime(filter_date, '%Y-%m-%d').date()
        query = query.filter(db.func.date(StudySession.created_at) == target_date)
    
    if filter_subject:
        query = query.filter_by(subject_id=filter_subject)
    
    sessions = query.order_by(StudySession.created_at.desc()).all()
    
    return jsonify([s.to_dict() for s in sessions])


@app.route('/api/stats', methods=['GET'])
@login_required
def get_stats():
    """دریافت آمارهای کاربر (شامل برنامه روزانه و جلسات مطالعه)"""
    user = get_current_user()
    
    today_hours = user.get_today_study_hours()
    week_hours = user.get_total_study_hours(days=7)
    month_hours = user.get_total_study_hours(days=30)
    
    # آمار برنامه روزانه امروز
    today = datetime.now(timezone.utc).date()
    today_schedule = DailySchedule.query.filter_by(
        user_id=user.id,
        schedule_date=today
    ).first()
    
    scheduled_hours = 0
    scheduled_items = 0
    if today_schedule:
        for item in today_schedule.schedule_items:
            scheduled_items += 1
            start = item.start_time.hour * 60 + item.start_time.minute
            end = item.end_time.hour * 60 + item.end_time.minute
            scheduled_hours += (end - start) / 60
    
    subjects = Subject.query.filter_by(user_id=user.id).all()
    subject_stats = []
    for subject in subjects:
        # جلسات مطالعه
        study_hours = subject.get_total_hours(days=7)
        study_today = subject.get_today_hours()
        
        # برنامه روزانه
        scheduled = DailySchedule.query.filter_by(
            user_id=user.id,
            schedule_date=today
        ).first()
        
        subject_scheduled = 0
        if scheduled:
            for item in scheduled.schedule_items:
                if item.subject_id == subject.id:
                    start = item.start_time.hour * 60 + item.start_time.minute
                    end = item.end_time.hour * 60 + item.end_time.minute
                    subject_scheduled += (end - start) / 60
        
        subject_stats.append({
            'id': subject.id,
            'name': subject.name,
            'color': subject.color,
            'hours_this_week': round(study_hours, 2),
            'hours_today': round(study_today, 2),
            'target_hours_per_week': subject.target_hours_per_week,
            'scheduled_today': round(subject_scheduled, 2)
        })
    # تعداد جلسات امروز
    today_sessions = StudySession.query.filter(
        StudySession.user_id == user.id,
        db.func.date(StudySession.created_at) == today
    ).count()

    # میانگین طول جلسه در هفته (دقیقه)
    since = datetime.now(timezone.utc) - timedelta(days=7)
    recent_sessions = StudySession.query.filter(
        StudySession.user_id == user.id,
        StudySession.created_at >= since
    ).all()
    if recent_sessions:
        avg_session_length = sum(s.duration_minutes for s in recent_sessions) / len(recent_sessions)
    else:
        avg_session_length = 0

    # میانگین کیفیت (نمرات نظرسنجی) برای آیتم‌های امروز
    ratings = db.session.query(ScheduleItem.quality_rating).join(DailySchedule).filter(
        DailySchedule.user_id == user.id,
        DailySchedule.schedule_date == today,
        ScheduleItem.quality_rating != None
    ).all()
    ratings_vals = [r[0] for r in ratings if r[0] is not None]
    avg_quality = (sum(ratings_vals) / len(ratings_vals)) if ratings_vals else None

    # هدف هفته مجموع اهداف دروس (یک مقدار نمایشی)
    week_target_hours = sum(s.target_hours_per_week for s in subjects)

    return jsonify({
        'today_hours': round(today_hours, 2),
        'week_hours': round(week_hours, 2),
        'month_hours': round(month_hours, 2),
        'scheduled_hours': round(scheduled_hours, 2),
        'scheduled_items': scheduled_items,
        'today_sessions': int(today_sessions),
        'avg_session_length_minutes': round(avg_session_length, 1),
        'avg_quality': round(avg_quality, 2) if avg_quality is not None else None,
        'week_target_hours': round(week_target_hours, 1),
        'subjects': subject_stats
    })


@app.route('/api/debug-stats', methods=['GET'])
def debug_stats():
    """Debug route (no auth) - returns stats for admin user to help debugging in dev only."""
    user = User.query.filter_by(username='admin').first()
    if not user:
        return jsonify({'error': 'no admin user'}), 404

    # reuse logic from get_stats but for this user
    today_hours = user.get_today_study_hours()
    week_hours = user.get_total_study_hours(days=7)
    month_hours = user.get_total_study_hours(days=30)
    today = datetime.now(timezone.utc).date()

    today_schedule = DailySchedule.query.filter_by(user_id=user.id, schedule_date=today).first()
    scheduled_hours = 0
    scheduled_items = 0
    if today_schedule:
        for item in today_schedule.schedule_items:
            scheduled_items += 1
            start = item.start_time.hour * 60 + item.start_time.minute
            end = item.end_time.hour * 60 + item.end_time.minute
            scheduled_hours += (end - start) / 60

    subjects = Subject.query.filter_by(user_id=user.id).all()
    subject_stats = []
    for subject in subjects:
        study_hours = subject.get_total_hours(days=7)
        study_today = subject.get_today_hours()
        subject_scheduled = 0
        if today_schedule:
            for item in today_schedule.schedule_items:
                if item.subject_id == subject.id:
                    start = item.start_time.hour * 60 + item.start_time.minute
                    end = item.end_time.hour * 60 + item.end_time.minute
                    subject_scheduled += (end - start) / 60
        subject_stats.append({
            'id': subject.id,
            'name': subject.name,
            'color': subject.color,
            'hours_this_week': round(study_hours,2),
            'hours_today': round(study_today,2),
            'target_hours_per_week': subject.target_hours_per_week,
            'scheduled_today': round(subject_scheduled,2)
        })

    today_sessions = StudySession.query.filter(StudySession.user_id==user.id, db.func.date(StudySession.created_at)==today).count()
    since = datetime.now(timezone.utc) - timedelta(days=7)
    recent_sessions = StudySession.query.filter(StudySession.user_id==user.id, StudySession.created_at>=since).all()
    avg_session_length = (sum(s.duration_minutes for s in recent_sessions)/len(recent_sessions)) if recent_sessions else 0

    ratings = db.session.query(ScheduleItem.quality_rating).join(DailySchedule).filter(DailySchedule.user_id==user.id, DailySchedule.schedule_date==today, ScheduleItem.quality_rating!=None).all()
    ratings_vals = [r[0] for r in ratings if r[0] is not None]
    avg_quality = (sum(ratings_vals)/len(ratings_vals)) if ratings_vals else None

    week_target_hours = sum(s.target_hours_per_week for s in subjects)

    return jsonify({
        'today_hours': round(today_hours,2),
        'week_hours': round(week_hours,2),
        'month_hours': round(month_hours,2),
        'scheduled_hours': round(scheduled_hours,2),
        'scheduled_items': scheduled_items,
        'today_sessions': int(today_sessions),
        'avg_session_length_minutes': round(avg_session_length,1),
        'avg_quality': round(avg_quality,2) if avg_quality is not None else None,
        'week_target_hours': round(week_target_hours,1),
        'subjects': subject_stats
    })


# =====================================================================
# خطای 404
# =====================================================================

@app.errorhandler(404)
def not_found(error):
    """صفحه 404"""
    return render_template('404.html'), 404



# =====================================================================
# روت‌های برنامه روزانه (Daily Planner)
# =====================================================================

@app.route('/daily-planner')
@login_required
def daily_planner():
    """صفحه برنامه روزانه"""
    user = get_current_user()
    today = datetime.now(timezone.utc).date()
    
    # برنامه امروز
    schedule = DailySchedule.query.filter_by(
        user_id=user.id,
        schedule_date=today
    ).first()
    
    # اگر برنامه نباشد، خالی نمایش دهید
    if not schedule:
        schedule = None
    
    # تمام درس‌ها برای انتخاب
    subjects = Subject.query.filter_by(user_id=user.id).all()
    
    return render_template(
        'daily_planner_pro.html',
        schedule=schedule,
        subjects=subjects,
        today=today
    )


@app.route('/api/daily-schedule/<date_str>', methods=['GET'])
@login_required
def get_daily_schedule(date_str):
    """دریافت برنامه یک روز"""
    user = get_current_user()
    try:
        schedule_date = datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        return jsonify({'error': 'فرمت تاریخ نادرست'}), 400
    
    schedule = DailySchedule.query.filter_by(
        user_id=user.id,
        schedule_date=schedule_date
    ).first()
    
    if not schedule:
        return jsonify({'items': []})
    
    items = []
    for item in schedule.schedule_items:
        items.append({
            'id': item.id,
            'start_time': item.start_time.strftime('%H:%M'),
            'end_time': item.end_time.strftime('%H:%M'),
            'title': item.title,
            'subject_id': item.subject_id,
            'subject_name': item.subject.name if item.subject else None,
            'description': item.description,
            'color': item.color,
            'is_completed': item.is_completed,
            'quality_rating': item.quality_rating,
            'session_feedback': item.session_feedback,
            'linked_count': len(item.linked_sessions) if hasattr(item, 'linked_sessions') else 0
        })
    
    return jsonify({'items': items})


@app.route('/api/daily-schedule', methods=['POST'])
@login_required
def create_schedule_item():
    """ایجاد بخش جدید برنامه روزانه"""
    user = get_current_user()
    data = request.get_json()
    
    try:
        schedule_date = datetime.strptime(data.get('schedule_date'), '%Y-%m-%d').date()
    except (ValueError, TypeError):
        return jsonify({'error': 'تاریخ نادرست'}), 400
    
    # پیدا کردن یا ایجاد برنامه روز
    schedule = DailySchedule.query.filter_by(
        user_id=user.id,
        schedule_date=schedule_date
    ).first()
    
    if not schedule:
        schedule = DailySchedule(
            user_id=user.id,
            schedule_date=schedule_date
        )
        db.session.add(schedule)
        db.session.flush()
    
    # بخش جدید
    try:
        start_time = datetime.strptime(data.get('start_time'), '%H:%M').time()
        end_time = datetime.strptime(data.get('end_time'), '%H:%M').time()
    except (ValueError, TypeError):
        return jsonify({'error': 'ساعت نادرست'}), 400
    
    # اگر subject انتخاب شد، رنگ از درس استفاده شود
    subject_id = data.get('subject_id')
    color = data.get('color', '#3498db')
    
    if subject_id:
        subject = Subject.query.filter_by(id=subject_id, user_id=user.id).first()
        if subject:
            color = subject.color  # سازگاری رنگ با رنگ درس
    
    item = ScheduleItem(
        schedule_id=schedule.id,
        start_time=start_time,
        end_time=end_time,
        title=data.get('title'),
        subject_id=subject_id,
        description=data.get('description'),
        color=color
    )
    
    db.session.add(item)
    db.session.commit()
    
    return jsonify({'success': True, 'item_id': item.id})


@app.route('/api/daily-schedule/<int:item_id>', methods=['PUT'])
@login_required
def update_schedule_item(item_id):
    """ویرایش بخش برنامه"""
    user = get_current_user()
    item = ScheduleItem.query.filter_by(id=item_id).first()
    
    if not item or item.schedule.user_id != user.id:
        return jsonify({'error': 'بخش یافت نشد'}), 404
    
    data = request.get_json()
    
    if 'start_time' in data:
        item.start_time = datetime.strptime(data['start_time'], '%H:%M').time()
    if 'end_time' in data:
        item.end_time = datetime.strptime(data['end_time'], '%H:%M').time()
    if 'title' in data:
        item.title = data['title']
    if 'subject_id' in data:
        item.subject_id = data['subject_id']
        # اگر subject تغییر یافت، رنگ را نیز سازگار کن
        if data['subject_id']:
            subject = Subject.query.filter_by(id=data['subject_id'], user_id=user.id).first()
            if subject:
                item.color = subject.color
    if 'is_completed' in data:
        item.is_completed = data['is_completed']
        
        # اگر تکمیل شد، یک StudySession خودکار ایجاد کن
        if data['is_completed'] and item.subject_id:
            # بررسی اینکه آیا این item قبلاً یک session داشته است
            existing_link = SessionScheduleLink.query.filter_by(
                schedule_item_id=item.id
            ).first()
            
            # اگر قبلاً link وجود ندارد، session جدید ایجاد کن
            if not existing_link:
                schedule_date = item.schedule.schedule_date
                start_dt = datetime.combine(schedule_date, item.start_time)
                end_dt = datetime.combine(schedule_date, item.end_time)
                duration = int((end_dt - start_dt).total_seconds() / 60)
                
                session_obj = StudySession(
                    user_id=user.id,
                    subject_id=item.subject_id,
                    duration_minutes=duration,
                    start_time=start_dt,
                    end_time=end_dt,
                    notes=f'خودکار: {item.title}'
                )
                db.session.add(session_obj)
                db.session.flush()
                
                # متصل کردن
                link = SessionScheduleLink(
                    schedule_item_id=item.id,
                    study_session_id=session_obj.id
                )
                db.session.add(link)
    
    if 'quality_rating' in data:
        item.quality_rating = data['quality_rating']
    if 'session_feedback' in data:
        item.session_feedback = data['session_feedback']
    
    db.session.commit()
    
    return jsonify({'success': True})


@app.route('/api/daily-schedule/<int:item_id>', methods=['DELETE'])
@login_required
def delete_schedule_item(item_id):
    """حذف بخش برنامه"""
    user = get_current_user()
    item = ScheduleItem.query.filter_by(id=item_id).first()
    
    if not item or item.schedule.user_id != user.id:
        return jsonify({'error': 'بخش یافت نشد'}), 404
    
    # ابتدا تمام SessionScheduleLink های مرتبط را حذف کن
    links = SessionScheduleLink.query.filter_by(schedule_item_id=item.id).all()
    for link in links:
        # اگر session فقط به این item مرتبط است، session را نیز حذف کن
        session_obj = link.study_session
        if session_obj and session_obj.notes and session_obj.notes.startswith('خودکار:'):
            # بررسی اینکه آیا session به session های دیگری مرتبط است
            other_links = SessionScheduleLink.query.filter(
                SessionScheduleLink.study_session_id == session_obj.id,
                SessionScheduleLink.schedule_item_id != item.id
            ).first()
            
            # اگر این session فقط به این item مرتبط است، آن را حذف کن
            if not other_links:
                db.session.delete(session_obj)
        
        db.session.delete(link)
    
    # سپس ScheduleItem را حذف کن
    db.session.delete(item)
    db.session.commit()
    
    return jsonify({'success': True})


@app.route('/api/schedule-item/<int:item_id>/link-session', methods=['POST'])
@login_required
def link_session_to_schedule(item_id):
    """پیوند جلسه مطالعه به برنامه روزانه"""
    user = get_current_user()
    data = request.get_json()
    
    item = ScheduleItem.query.filter_by(id=item_id).first()
    if not item or item.schedule.user_id != user.id:
        return jsonify({'error': 'بخش یافت نشد'}), 404
    
    session_obj = StudySession.query.filter_by(
        id=data.get('session_id'),
        user_id=user.id
    ).first()
    
    if not session_obj:
        return jsonify({'error': 'جلسه یافت نشد'}), 404
    
    # بررسی وجود پیوند
    link = SessionScheduleLink.query.filter_by(
        schedule_item_id=item_id,
        study_session_id=session_obj.id
    ).first()
    
    if not link:
        link = SessionScheduleLink(
            schedule_item_id=item_id,
            study_session_id=session_obj.id
        )
        db.session.add(link)
        db.session.commit()
    
    return jsonify({'success': True})


@app.route('/api/schedule-item/<int:item_id>/sessions', methods=['GET'])
@login_required
def get_schedule_item_sessions(item_id):
    """دریافت جلسات مرتبط با بخش برنامه"""
    user = get_current_user()
    item = ScheduleItem.query.filter_by(id=item_id).first()
    
    if not item or item.schedule.user_id != user.id:
        return jsonify({'error': 'بخش یافت نشد'}), 404
    
    sessions = []
    for link in item.linked_sessions:
        session_obj = link.study_session
        sessions.append({
            'id': session_obj.id,
            'subject_name': session_obj.subject.name,
            'duration_hours': session_obj.duration_minutes / 60,
            'start_time': session_obj.start_time.strftime('%H:%M'),
            'end_time': session_obj.end_time.strftime('%H:%M')
        })
    
    return jsonify({'sessions': sessions})


# =====================================================================
# تابع ایجاد دیتابیس و کاربر پیش‌فرض
# =====================================================================
def init_db():
    """ایجاد دیتابیس و جداول"""
    with app.app_context():
        db.create_all()
        
        # بررسی وجود کاربر پیش‌فرض
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            admin = User(
                username='admin',
                email='admin@studyplanner.local'
            )
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
            print("[OK] Default admin user created (username: admin)")
        
        print("[OK] Database is ready")


# =====================================================================
# اجرای برنامه
# =====================================================================

if __name__ == '__main__':
    init_db()
    is_production = os.getenv('ENV') == 'production'
    
    if is_production:
        print("[INFO] Running in PRODUCTION mode")
        print("[INFO] Use a production WSGI server (gunicorn) instead")
    else:
        print("[SERVER] Starting on port 2020...")
        print("[INFO] Address: http://localhost:2020")
        print("[INFO] Default admin username: admin (password hidden)")
        print("[WARNING] Debug mode is ON - disable in production!")
    
    app.run(
        host='0.0.0.0',
        port=int(os.getenv('PORT', 2020)),
        debug=not is_production
    )

