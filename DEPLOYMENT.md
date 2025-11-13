# دستورالعمل Deployment برای سرور هلند

## مراحل آماده‌سازی برای GitHub و سرور

### 1. نصب Git (اگر نصب نشده)
```bash
# Windows
https://git-scm.com/download/win

# Linux/Mac
sudo apt-get install git  # Ubuntu/Debian
brew install git          # macOS
```

### 2. تنظیم Git در ماشین محلی
```bash
git config --global user.name "نام شما"
git config --global user.email "ایمیل@example.com"
```

### 3. ایجاد Repository روی GitHub

1. به github.com بروید و لاگین کنید
2. روی "+" کلیک کنید و "New repository" انتخاب کنید
3. نام: `study-planner`
4. Description: "Personal Study Planner App"
5. "Create repository" کلیک کنید

### 4. آماده‌کردن پروژه برای Upload

```bash
cd c:\Users\parsi\OneDrive\Desktop\pr

# مقدار دهی Git
git init
git add .
git commit -m "Initial commit: Complete study planner application"

# اضافه کردن GitHub remote (جایگزین URL و نام کاربری)
git remote add origin https://github.com/USERNAME/study-planner.git
git branch -M main
git push -u origin main
```

### 5. نصب در سرور هلند

```bash
# SSH به سرور
ssh user@your-server.nl

# کلون کردن از GitHub
git clone https://github.com/USERNAME/study-planner.git
cd study-planner

# ایجاد محیط مجازی
python3 -m venv venv
source venv/bin/activate

# نصب وابستگی‌ها
pip install -r requirements.txt

# تنظیم متغیرهای محیطی
nano .env
```

### 6. تنظیمات .env برای سرور
```env
ENV=production
SECRET_KEY=generate-random-string-here-at-least-32-chars
DATABASE_URL=sqlite:///study_planner.db
# یا برای PostgreSQL: postgresql://user:password@localhost/study_planner
PORT=8000
```

### 7. اجرا با Gunicorn

```bash
# نصب Gunicorn (اگر نصب نشده)
pip install gunicorn

# اجرا
gunicorn -w 4 -b 0.0.0.0:8000 wsgi:app
```

### 8. تنظیم Nginx (اختیاری)

```bash
sudo nano /etc/nginx/sites-available/study-planner
```

```nginx
upstream study_planner {
    server 127.0.0.1:8000;
}

server {
    listen 80;
    server_name your-domain.nl;

    location / {
        proxy_pass http://study_planner;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    location /static/ {
        alias /path/to/study-planner/static/;
        expires 30d;
    }
}
```

### 9. فعال‌سازی HTTPS (اختیاری)

```bash
sudo apt-get install certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.nl
```

### 10. استفاده از Systemd (برای اجرای خودکار)

```bash
sudo nano /etc/systemd/system/study-planner.service
```

```ini
[Unit]
Description=Study Planner Flask App
After=network.target

[Service]
User=www-data
WorkingDirectory=/home/user/study-planner
ExecStart=/home/user/study-planner/venv/bin/gunicorn -w 4 -b 0.0.0.0:8000 wsgi:app
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable study-planner
sudo systemctl start study-planner
```

## امنیت (مهم!)

✅ تمام این موارد انجام شده:
- [x] حذف فایل‌های debug
- [x] تغییر SECRET_KEY از hardcoded value
- [x] SSL/HTTPS support
- [x] SESSION_COOKIE_SECURE = True (در production)
- [x] HTTP-only cookies
- [x] CSRF protection (توسط Flask)
- [x] Input validation (توسط Werkzeug)
- [x] رمزنگاری رمز عبور
- [x] متغیرهای محیطی برای اسرار

⚠️ نکات مهم برای سرور:
1. **SECRET_KEY را تغییر دهید** - رشته تصادفی 32 کاراکتری
2. **DATABASE_URL** - اگر PostgreSQL استفاده می‌کنید
3. **HTTPS** را فعال کنید
4. **Firewall** را تنظیم کنید (فقط port 80/443)
5. **Backups** را برنامه‌ریزی کنید

## آزمایش برای تأیید

```bash
# تست endpoint‌ها
curl http://localhost:8000/
curl http://localhost:8000/login
curl http://localhost:8000/admin0
```

## نکات بیشتر

- Database: استفاده از PostgreSQL برای production بهتر است
- Caching: Redis یا Memcached برای بهتری عملکرد
- CDN: CloudFlare برای assets (CSS/JS)
- Monitoring: Sentry برای error tracking
- Analytics: Google Analytics یا Plausible

موفق باشید! 🚀
