// dashboard.js - Smart Queue Optimizer Dashboard

const API_BASE = '';
let autoRefreshInterval = null;

// --- API Functions ---

async function fetchQueues() {
    try {
        const res = await fetch(`${API_BASE}/api/queues`);
        const data = await res.json();
        updateDashboard(data);
    } catch (err) {
        console.error('Failed to fetch queues:', err);
    }
}

async function addCustomer(counterId) {
    try {
        const res = await fetch(`${API_BASE}/api/customer/add`, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({counter_id: counterId})
        });
        const data = await res.json();
        if (data.success) {
            updateDashboard(data.state);
            showToast(`Customer ${data.customer.customer_id} added to Counter ${counterId}`);
        } else {
            showToast(data.error, 'danger');
        }
    } catch (err) {
        console.error('Failed to add customer:', err);
    }
}

async function serveCustomer(counterId) {
    try {
        const res = await fetch(`${API_BASE}/api/customer/serve`, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({counter_id: counterId})
        });
        const data = await res.json();
        if (data.success) {
            updateDashboard(data.state);
            showToast(`Customer ${data.customer.customer_id} served at Counter ${counterId}`, 'success');
        } else {
            showToast(data.error, 'warning');
        }
    } catch (err) {
        console.error('Failed to serve customer:', err);
    }
}

async function addRandomCustomer() {
    try {
        const res = await fetch(`${API_BASE}/api/customer/random`, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'}
        });
        const data = await res.json();
        if (data.success) {
            updateDashboard(data.state);
            showToast(`Random customer ${data.customer.customer_id} added to Counter ${data.counter_id}`);
        }
    } catch (err) {
        console.error('Failed to add random customer:', err);
    }
}

async function resetSimulation() {
    if (!confirm('Reset all queues?')) return;
    try {
        const res = await fetch(`${API_BASE}/api/reset`, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'}
        });
        const data = await res.json();
        if (data.success) {
            updateDashboard(data.state);
            showToast('Simulation reset', 'info');
        }
    } catch (err) {
        console.error('Failed to reset:', err);
    }
}

// --- UI Update Functions ---

function updateDashboard(data) {
    if (!data) return;
    
    // Update counter cards
    data.counters.forEach(counter => {
        updateCounterCard(counter);
    });
    
    // Update recommendation
    updateRecommendation(data.recommendation);
    
    // Update rush hour alert
    updateRushHour(data.rush_hour);
    
    // Update total served
    const servedEl = document.getElementById('total-served');
    if (servedEl) servedEl.textContent = data.total_served || 0;
}

function updateCounterCard(counter) {
    const id = counter.counter_id;
    
    // People waiting
    const peopleEl = document.getElementById(`people-${id}`);
    if (peopleEl) peopleEl.textContent = counter.people_waiting;
    
    // Avg service time
    const avgEl = document.getElementById(`avg-time-${id}`);
    if (avgEl) avgEl.textContent = `${counter.avg_service_time} min`;
    
    // Predicted wait
    const waitEl = document.getElementById(`predicted-wait-${id}`);
    if (waitEl) waitEl.textContent = `${counter.predicted_wait} min`;
    
    // Status badge
    const statusEl = document.getElementById(`status-${id}`);
    if (statusEl) {
        statusEl.textContent = counter.status.label;
        statusEl.className = `badge status-${counter.status.label.toLowerCase()}`;
    }
    
    // Queue visualization
    const queueVizEl = document.getElementById(`queue-viz-${id}`);
    if (queueVizEl) {
        if (counter.customers.length === 0) {
            queueVizEl.innerHTML = '<span class="queue-empty">Queue is empty</span>';
        } else {
            let html = '';
            counter.customers.forEach((c, idx) => {
                const frontClass = idx === 0 ? ' front' : '';
                html += `<span class="queue-customer${frontClass}">${c.customer_id}</span>`;
                html += '<span class="queue-arrow">→</span>';
            });
            html += '<span class="queue-service">SERVICE</span>';
            queueVizEl.innerHTML = html;
        }
    }
}

function updateRecommendation(rec) {
    const recEl = document.getElementById('recommendation');
    if (!recEl || !rec) return;
    
    document.getElementById('rec-counter').textContent = `Counter ${rec.counter_id}`;
    document.getElementById('rec-wait').textContent = `${rec.predicted_wait} minutes`;
}

function updateRushHour(rushInfo) {
    const alertEl = document.getElementById('rush-hour-alert');
    if (!alertEl) return;
    
    if (rushInfo && rushInfo.is_rush_hour) {
        alertEl.style.display = 'block';
        document.getElementById('rush-period').textContent = rushInfo.rush_period || 'Rush Hour';
        document.getElementById('rush-suggestion').textContent = rushInfo.suggestion || '';
        document.getElementById('rush-reduction').textContent = rushInfo.estimated_reduction || '';
    } else {
        alertEl.style.display = 'none';
    }
}

function showToast(message, type = 'primary') {
    const container = document.getElementById('toast-container');
    if (!container) return;
    const toast = document.createElement('div');
    toast.className = `alert alert-${type} alert-dismissible fade show shadow-sm`;
    toast.style.cssText = 'margin-bottom: 0.5rem; padding: 0.5rem 1rem; font-size: 0.85rem;';
    toast.innerHTML = `${message}<button type="button" class="btn-close btn-close-sm" data-bs-dismiss="alert"></button>`;
    container.appendChild(toast);
    setTimeout(() => { if (toast.parentNode) toast.remove(); }, 3000);
}

// --- Init ---

document.addEventListener('DOMContentLoaded', () => {
    fetchQueues();
    // Auto-refresh every 10 seconds
    autoRefreshInterval = setInterval(fetchQueues, 10000);
});
