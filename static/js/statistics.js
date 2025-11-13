// statistics.js - کارت‌های آماری و نمودارها

// helper: format hours
function fmtHours(h) {
    return (Math.round(h * 10) / 10) + 'h';
}

// Initialize 30-day chart on page load
document.addEventListener('DOMContentLoaded', () => {
    // Load chart data from template
    const last30Days = window.last30Days || [];
    
    // Create 30-day bar chart with gradient
    const ctx30 = document.getElementById('chart30Days');
    if (ctx30) {
        const grad = ctx30.getContext('2d').createLinearGradient(0, 0, 0, 400);
        grad.addColorStop(0, '#667eea');
        grad.addColorStop(1, '#764ba2');
        
        const chart30 = new Chart(ctx30, {
            type: 'bar',
            data: {
                labels: last30Days.map(d => d.date),
                datasets: [{
                    label: 'ساعات مطالعه',
                    data: last30Days.map(d => d.hours),
                    backgroundColor: grad,
                    borderRadius: 6,
                    barThickness: 18
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: { mode: 'index', intersect: false }
                },
                scales: {
                    x: { grid: { display: false } },
                    y: { beginAtZero: true, title: { display: true, text: 'ساعت' } }
                }
            }
        });
    }
    
    // Fetch and populate API stats
    fetch('/api/stats')
        .then(r => r.json())
        .then(data => {
            console.log('API /api/stats returned:', data);
            const subjects = data.subjects || [];

            // Parse values
            const weekHours = parseFloat(data.week_hours) || 0;
            const todayHours = parseFloat(data.today_hours) || 0;
            const todaySessions = parseInt(data.today_sessions) || 0;
            const avgDuration = parseFloat(data.avg_session_length_minutes) || 0;
            const avgQuality = data.avg_quality !== null && data.avg_quality !== undefined
                ? parseFloat(data.avg_quality)
                : null;
            const weekTarget = parseFloat(data.week_target_hours) || 0;

            // Update top cards
            const cardWeek = document.getElementById('cardWeek');
            const cardToday = document.getElementById('cardToday');
            const cardTodaySessions = document.getElementById('cardTodaySessions');
            const cardAvgDuration = document.getElementById('cardAvgDuration');
            const cardAvgRating = document.getElementById('cardAvgRating');
            const cardWeekTarget = document.getElementById('cardWeekTarget');

            if (cardWeek) cardWeek.textContent = fmtHours(weekHours);
            if (cardToday) cardToday.textContent = fmtHours(todayHours);
            if (cardTodaySessions) cardTodaySessions.textContent = todaySessions;
            if (cardAvgDuration) cardAvgDuration.textContent = Math.round(avgDuration) + 'm';
            if (cardAvgRating) cardAvgRating.textContent = avgQuality !== null ? avgQuality.toFixed(1) + '/5' : '—';
            if (cardWeekTarget && weekTarget > 0) cardWeekTarget.textContent = weekTarget + 'h';

            // Create doughnut chart
            const ctxS = document.getElementById('chartSubjects');
            if (ctxS && subjects.length > 0) {
                const chartS = new Chart(ctxS, {
                    type: 'doughnut',
                    data: {
                        labels: subjects.map(s => s.name),
                        datasets: [{
                            data: subjects.map(s => s.hours_this_week),
                            backgroundColor: subjects.map(s => s.color),
                            borderColor: '#fff',
                            borderWidth: 2
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: { display: false },
                            tooltip: {
                                callbacks: {
                                    label: (ctx) => ctx.label + ': ' + ctx.parsed + 'h'
                                }
                            }
                        }
                    }
                });
            }

            // Populate legend
            const legend = document.getElementById('subjectsLegend');
            if (legend) {
                legend.innerHTML = '';
                subjects.forEach(s => {
                    const el = document.createElement('div');
                    el.className = 'legend-item';
                    el.innerHTML = `<span class="dot" style="background:${s.color}"></span><span>${s.name} — ${s.hours_this_week}h</span>`;
                    legend.appendChild(el);
                });
            }
        })
        .catch(err => {
            console.error('Error fetching /api/stats:', err);
        });
    
    // Export charts handler
    const exportBtn = document.getElementById('exportCharts');
    if (exportBtn) {
        exportBtn.addEventListener('click', () => {
            const link = document.createElement('a');
            const chart30 = document.getElementById('chart30Days');
            if (chart30) {
                link.href = chart30.toDataURL('image/png');
                link.download = 'study-30days.png';
                link.click();
            }
        });
    }
});
