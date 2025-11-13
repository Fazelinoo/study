"""
WSGI entry point for production servers (Gunicorn, uWSGI, etc.)
"""
import os
from app import app, init_db

# ایجاد پایگاه داده هنگام شروع
with app.app_context():
    init_db()

if __name__ == '__main__':
    app.run()
