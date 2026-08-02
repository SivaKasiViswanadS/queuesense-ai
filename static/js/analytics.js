// analytics.js - Smart Queue Optimizer Analytics

let hourlyChart = null;
let counterChart = null;
let queueWaitChart = null;

async function fetchAnalytics() {
    try {
        const res = await fetch('/api/analytics');
        const data = await res.json();
        updateAnalytics(data);
    } catch (err) {
        console.error('Failed to fetch analytics:', err);
    }
}

function updateAnalytics(data) {
    // Update summary cards
    document.getElementById('analytics-avg-wait').textContent = 
        data.avg_wait ? `${data.avg_wait} min` : 'N/A';
    document.getElementById('analytics-busiest-hour').textContent = 
        data.busiest_hour !== null ? `${data.busiest_hour}:00` : 'N/A';
    document.getElementById('analytics-fastest-counter').textContent = 
        data.fastest_counter ? `Counter ${data.fastest_counter}` : 'N/A';
    document.getElementById('analytics-total-customers').textContent = 
        data.total_customers || 0;
    document.getElementById('analytics-current-best').textContent = 
        data.current_best ? `Counter ${data.current_best}` : 'N/A';
    
    // Render charts
    renderHourlyChart(data.hourly_data);
    renderCounterChart(data.counter_data);
    renderQueueWaitChart(data.queue_wait_data);
}

function renderHourlyChart(data) {
    const ctx = document.getElementById('hourlyChart');
    if (!ctx) return;
    if (hourlyChart) hourlyChart.destroy();
    
    if (!data || data.length === 0) {
        ctx.parentElement.innerHTML += '<p class="text-muted text-center mt-3" id="no-hourly-data">No data yet. Add customers on the dashboard to generate analytics.</p>';
        return;
    }
    
    const noDataMsg = document.getElementById('no-hourly-data');
    if (noDataMsg) noDataMsg.remove();
    
    hourlyChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: data.map(d => `${d.hour}:00`),
            datasets: [{
                label: 'Avg Wait Time (min)',
                data: data.map(d => d.avg_wait),
                backgroundColor: 'rgba(37, 99, 235, 0.6)',
                borderColor: 'rgba(37, 99, 235, 1)',
                borderWidth: 1,
                borderRadius: 4
            }]
        },
        options: {
            responsive: true,
            plugins: { legend: { display: false } },
            scales: {
                y: { beginAtZero: true, title: { display: true, text: 'Wait Time (min)' } },
                x: { title: { display: true, text: 'Hour' } }
            }
        }
    });
}

function renderCounterChart(data) {
    const ctx = document.getElementById('counterChart');
    if (!ctx) return;
    if (counterChart) counterChart.destroy();
    
    if (!data || data.length === 0) return;
    
    counterChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: data.map(d => `Counter ${d.counter_id}`),
            datasets: [{
                label: 'Avg Wait Time (min)',
                data: data.map(d => d.avg_wait),
                backgroundColor: ['rgba(37, 99, 235, 0.6)', 'rgba(22, 163, 74, 0.6)', 'rgba(217, 119, 6, 0.6)'],
                borderColor: ['rgba(37, 99, 235, 1)', 'rgba(22, 163, 74, 1)', 'rgba(217, 119, 6, 1)'],
                borderWidth: 1,
                borderRadius: 4
            }]
        },
        options: {
            responsive: true,
            plugins: { legend: { display: false } },
            scales: { y: { beginAtZero: true, title: { display: true, text: 'Wait Time (min)' } } }
        }
    });
}

function renderQueueWaitChart(data) {
    const ctx = document.getElementById('queueWaitChart');
    if (!ctx) return;
    if (queueWaitChart) queueWaitChart.destroy();
    
    if (!data || data.length === 0) return;
    
    queueWaitChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: data.map(d => d.queue_length),
            datasets: [{
                label: 'Avg Wait Time (min)',
                data: data.map(d => d.avg_wait),
                borderColor: 'rgba(37, 99, 235, 1)',
                backgroundColor: 'rgba(37, 99, 235, 0.1)',
                fill: true,
                tension: 0.3,
                pointRadius: 4,
                pointBackgroundColor: 'rgba(37, 99, 235, 1)'
            }]
        },
        options: {
            responsive: true,
            plugins: { legend: { display: false } },
            scales: {
                y: { beginAtZero: true, title: { display: true, text: 'Wait Time (min)' } },
                x: { title: { display: true, text: 'People in Queue' } }
            }
        }
    });
}

document.addEventListener('DOMContentLoaded', () => {
    fetchAnalytics();
    // Refresh analytics every 30 seconds
    setInterval(fetchAnalytics, 30000);
});
