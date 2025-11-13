// ===================================================================
// فایل JavaScript اصلی
// ===================================================================

// بستن الرت‌ها
document.querySelectorAll('.alert .close').forEach(btn => {
    btn.addEventListener('click', function() {
        this.parentElement.remove();
    });
});

// بستن مدال‌ها با کلیک خارج
document.querySelectorAll('.modal').forEach(modal => {
    modal.addEventListener('click', (e) => {
        if (e.target === modal) {
            modal.classList.remove('active');
        }
    });
});

// اسکرول به بالا
function scrollToTop() {
    window.scrollTo({
        top: 0,
        behavior: 'smooth'
    });
}

// تنظیم تاریخ پیش‌فرض
if (document.querySelector('input[type="date"]')) {
    const today = new Date();
    const yyyy = today.getFullYear();
    const mm = String(today.getMonth() + 1).padStart(2, '0');
    const dd = String(today.getDate()).padStart(2, '0');
    document.querySelector('input[type="date"]').value = `${yyyy}-${mm}-${dd}`;
}

// توابع برای API
async function fetchAPI(url, method = 'GET', data = null) {
    const options = {
        method: method,
        headers: {
            'Content-Type': 'application/json'
        }
    };

    if (data) {
        options.body = JSON.stringify(data);
    }

    try {
        const response = await fetch(url, options);
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        return await response.json();
    } catch (error) {
        console.error('Error:', error);
        alert('خطایی رخ داد');
        return null;
    }
}

// بارگذاری متحرک داده‌ها
function showLoadingSpinner() {
    const spinner = document.createElement('div');
    spinner.className = 'loading-spinner';
    spinner.innerHTML = '<i class="fas fa-spinner"></i>';
    document.body.appendChild(spinner);
}

function hideLoadingSpinner() {
    const spinner = document.querySelector('.loading-spinner');
    if (spinner) spinner.remove();
}

// تاریخ‌های دوست‌داشتنی
function formatDate(date) {
    const options = { year: 'numeric', month: 'long', day: 'numeric' };
    return new Intl.DateTimeFormat('fa-IR', options).format(new Date(date));
}

// ساعات دوست‌داشتنی
function formatTime(date) {
    const options = { hour: '2-digit', minute: '2-digit' };
    return new Intl.DateTimeFormat('fa-IR', options).format(new Date(date));
}

// نمایش پیام‌های موفقیت
function showSuccess(message) {
    const alert = document.createElement('div');
    alert.className = 'alert alert-success';
    alert.innerHTML = `
        <span><i class="fas fa-check-circle"></i> ${message}</span>
        <button class="close">&times;</button>
    `;
    document.querySelector('.main-content').prepend(alert);
    
    alert.querySelector('.close').addEventListener('click', () => {
        alert.remove();
    });
}

// نمایش پیام‌های خطا
function showError(message) {
    const alert = document.createElement('div');
    alert.className = 'alert alert-danger';
    alert.innerHTML = `
        <span><i class="fas fa-exclamation-circle"></i> ${message}</span>
        <button class="close">&times;</button>
    `;
    document.querySelector('.main-content').prepend(alert);
    
    alert.querySelector('.close').addEventListener('click', () => {
        alert.remove();
    });
}

// محاسبه میانگین
function calculateAverage(numbers) {
    const sum = numbers.reduce((a, b) => a + b, 0);
    return sum / numbers.length;
}

// تبدیل دقیقه‌ها به ساعات و دقیقه
function minutesToTimeString(minutes) {
    const hours = Math.floor(minutes / 60);
    const mins = minutes % 60;
    
    let result = '';
    if (hours > 0) result += `${hours}h `;
    if (mins > 0) result += `${mins}m`;
    return result || '0m';
}

// تحقق از اعتبار ایمیل
function isValidEmail(email) {
    const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return re.test(email);
}

// نمایش توجه (کنفرمیشن)
function confirm(message) {
    return window.confirm(message);
}

// ایجاد رنگ تصادفی
function getRandomColor() {
    const colors = ['#667eea', '#48bb78', '#ed8936', '#ef5350', '#9f7aea', '#38b2ac', '#ecc94b'];
    return colors[Math.floor(Math.random() * colors.length)];
}

// محاسبه درصد پیشرفت
function calculateProgress(current, target) {
    if (target === 0) return 0;
    return Math.min(100, Math.round((current / target) * 100));
}

// تاخیر غیر زیادی
function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

console.log('✓ JavaScript اصلی بارگذاری شد');
