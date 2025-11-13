# برنامه مطالعه شخصی - Study Planner

یک وب‌اپلیکیشن حرفه‌ای برای مدیریت برنامه مطالعه، ثبت جلسات مطالعه و نمایش آمارها.

## ویژگی‌ها

- 📚 مدیریت درس‌ها و موضوعات مطالعه
- 📝 برنامه‌ریزی روزانه (Daily Planner)
- ⏱️ ثبت جلسات مطالعه با مدت زمان
- 📊 نمودارهای آماری مفصل
- 🔐 احراز هویت کاربری و نقش‌های مختلف
- 📱 رابط واکنش‌گرا (Responsive)
- 🎯 شمارنده کنکور سراسری

## نصب

### الزامات
- Python 3.8+
- pip

### مراحل نصب

```bash
# کلون کردن پروژه
git clone <repository-url>
cd study-planner

# ایجاد محیط مجازی
python -m venv venv
source venv/bin/activate  # یا برای Windows: venv\Scripts\activate

# نصب وابستگی‌ها
pip install -r requirements.txt

# تنظیم متغیرهای محیطی
cp .env.example .env
# ویرایش .env و تغییر SECRET_KEY و DATABASE_URL

# ایجاد پایگاه داده
python app.py  # این پایگاه داده را ایجاد می‌کند

```

## اجرا

### توسعه (Development)
```bash
python app.py
```

سرویس دهنده در `http://localhost:2020` اجرا می‌شود.

### Production (سرور)

استفاده از Gunicorn:
```bash
export ENV=production
export SECRET_KEY=your-very-secure-key-here
gunicorn -w 4 -b 0.0.0.0:8000 app:app
```

یا برای سرور Nginx:
```nginx
upstream study_planner {
    server 127.0.0.1:8000;
}

server {
    listen 80;
    server_name yourdomain.com;

    location / {
        proxy_pass http://study_planner;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    location /static {
        alias /path/to/project/static;
        expires 30d;
    }
}
```

## تنظیمات محیط

فایل `.env` را ایجاد کنید:

```env
ENV=production
SECRET_KEY=your-secure-random-string
DATABASE_URL=postgresql://user:password@localhost/study_planner
PORT=8000
```

## ساختار پروژه

```
study-planner/
├── app.py              # اپلیکیشن اصلی
├── requirements.txt    # وابستگی‌ها
├── .env.example        # نمونه متغیرهای محیطی
├── .gitignore
├── templates/          # قالب‌های HTML
│   ├── base.html
│   ├── login.html
│   ├── dashboard.html
│   ├── daily-planner.html
│   ├── statistics.html
│   └── admin0.html
└── static/            # فایل‌های ثابت
    ├── css/
    └── js/
```

## امنیت

- ✅ رمزنگاری رمز عبور با Werkzeug
- ✅ جلسات محفوظ HTTP-only
- ✅ CSRF Protection
- ✅ بدون نمایش داده‌های حساس در کد
- ✅ متغیرهای محیطی برای اسرار

## مسیرهای API

- `POST /register` - ثبت‌نام کاربری جدید
- `POST /login` - ورود کاربر
- `GET /dashboard` - داشبورد اصلی
- `GET /daily-planner` - برنامهٔ روزانه
- `GET /statistics` - آمارها و نمودارها
- `GET /admin0` - بخش ادمین (پسورد: `golden.gamer98`)
- `GET /api/stats` - API آمارها
- `GET /api/subjects` - API درس‌ها
- `POST /api/sessions` - ایجاد جلسهٔ مطالعه

## توسعه

برای اضافه کردن ویژگی‌های جدید:

1. تغییرات مدل را در `app.py` انجام دهید
2. مایگریشن دیتابیس را اجرا کنید (در صورت نیاز)
3. جلسهٔ Flask را ریستارت کنید
4. تست کنید

## لایسنس

MIT

## تماس

برای سوالات و پیشنهادات تماس بگیرید.
