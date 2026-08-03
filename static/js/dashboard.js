/**
 * dashboard.js
 * Handles fetching queue data, rendering counter cards, queue visualizations,
 * and managing Add/Serve/Random/Reset interactions.
 * Auto-refreshes every 10 seconds so all data stays in sync.
 */

const API = {
    queues: "/api/queues",
    addCustomer: "/api/customer/add",
    serveCustomer: "/api/customer/serve",
    addRandom: "/api/customer/random",
    reset: "/api/reset",
};

let isDashboardFirstLoad = true;

// ─── Fetch & Render ───

async function fetchQueues() {
    try {
        const res = await fetch(API.queues);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        renderDashboard(data);
        showMainContent();
        isDashboardFirstLoad = false;
    } catch (err) {
        console.error("Failed to fetch queue data:", err);
        showError();
    }
}

function showMainContent() {
    const spinner = document.getElementById("loading-spinner");
    const main = document.getElementById("main-content");
    const error = document.getElementById("error-message");
    if (spinner) spinner.style.display = "none";
    if (main) main.style.display = "block";
    if (error) error.classList.add("d-none");
}

function showError() {
    const spinner = document.getElementById("loading-spinner");
    const error = document.getElementById("error-message");
    if (spinner) spinner.style.display = "none";
    if (error) error.classList.remove("d-none");
}

function renderDashboard(data) {
    renderCounters(data.counters, data.recommendation.counter_id);
    renderRecommendation(data.recommendation);
    renderHeapState(data.heap_state);
    renderRushHour(data.rush_hour);
}

// ─── Counter Cards ───

function renderCounters(counters, recommendedId) {
    counters.forEach((c) => {
        const container = document.getElementById(`counter-card-${c.counter_id}`);
        if (!container) return;

        const isRec = c.counter_id === recommendedId;
        const badgeClass =
            c.status === "Fast"
                ? "badge-fast"
                : c.status === "Moderate"
                ? "badge-moderate"
                : "badge-busy";

        container.innerHTML = `
            <div class="card counter-card ${isRec ? "recommended" : ""}">
                <div class="card-header bg-white">
                    <span>
                        <i class="bi bi-shop me-1"></i>Counter ${c.counter_id}
                        ${isRec ? '<i class="bi bi-star-fill text-warning ms-1" title="Recommended"></i>' : ""}
                    </span>
                    <span class="badge ${badgeClass}">${c.status}</span>
                </div>
                <div class="card-body">
                    <div class="stat-row">
                        <span class="stat-label">People Waiting</span>
                        <span class="stat-value">${c.people_waiting}</span>
                    </div>
                    <div class="stat-row">
                        <span class="stat-label">Avg Service Time</span>
                        <span class="stat-value">${c.avg_service_time} min</span>
                    </div>
                    <div class="stat-row">
                        <span class="stat-label">Predicted Wait</span>
                        <span class="stat-value">${c.predicted_wait} min</span>
                    </div>

                    <!-- Queue Visualization -->
                    <div class="queue-viz" id="queue-viz-${c.counter_id}">
                        ${renderQueueViz(c.customers)}
                    </div>

                    <!-- Action Buttons -->
                    <div class="counter-actions">
                        <button class="btn btn-sm btn-outline-success"
                                onclick="addCustomer(${c.counter_id})"
                                id="btn-add-${c.counter_id}">
                            <i class="bi bi-person-plus"></i> Add
                        </button>
                        <button class="btn btn-sm btn-outline-secondary"
                                onclick="serveCustomer(${c.counter_id})"
                                id="btn-serve-${c.counter_id}"
                                ${c.people_waiting === 0 ? "disabled" : ""}>
                            <i class="bi bi-check-circle"></i> Serve
                        </button>
                    </div>
                </div>
            </div>
        `;
    });
}

function renderQueueViz(customers) {
    if (!customers || customers.length === 0) {
        return '<span class="queue-empty">Queue empty</span>';
    }

    let html = "";
    customers.forEach((c, i) => {
        const isFront = i === 0;
        html += `<span class="queue-node ${isFront ? "front" : ""}" title="${c.service_type} — ${c.estimated_service_time} min">${c.customer_id}</span>`;
        if (i < customers.length - 1) {
            html += '<span class="queue-arrow">→</span>';
        }
    });
    html += '<span class="queue-arrow">→</span><span class="queue-service">SERVICE</span>';
    return html;
}

// ─── Recommendation ───

function renderRecommendation(rec) {
    document.getElementById("rec-counter").textContent = `Counter ${rec.counter_id}`;
    document.getElementById("rec-wait").textContent = rec.predicted_wait;
}

// ─── Heap State ───

function renderHeapState(heapEntries) {
    const container = document.getElementById("heap-state");
    if (!container || !heapEntries) return;

    container.innerHTML = heapEntries
        .map(
            (entry, i) => `
        <div class="heap-node ${i === 0 ? "best" : ""}">
            <div class="heap-wait">${entry[0]} min</div>
            <div class="heap-label">Counter ${entry[1]}</div>
        </div>
    `
        )
        .join('<span class="text-muted mx-1">≤</span>');
}

// ─── Rush Hour ───

function renderRushHour(rush) {
    const alert = document.getElementById("rush-hour-alert");
    const msg = document.getElementById("rush-hour-message");
    if (!rush || !rush.is_rush_hour) {
        alert.classList.add("d-none");
        return;
    }
    alert.classList.remove("d-none");

    let text = `Current estimated average wait: ${rush.current_avg_wait || "—"} minutes.`;
    if (rush.suggestion) {
        text += `<br><strong>Suggestion:</strong> ${rush.suggestion}`;
        if (rush.suggested_avg_wait) {
            text += ` (historical avg: ${rush.suggested_avg_wait} min)`;
        }
    }
    msg.innerHTML = text;
}

// ─── Actions ───

async function addCustomer(counterId) {
    try {
        const res = await fetch(API.addCustomer, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ counter_id: counterId }),
        });
        const data = await res.json();
        if (data.error) {
            showToast(data.error, "danger");
            return;
        }
        renderDashboard(data);
        showToast(data.message);
    } catch (err) {
        console.error(err);
    }
}

async function serveCustomer(counterId) {
    try {
        const res = await fetch(API.serveCustomer, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ counter_id: counterId }),
        });
        const data = await res.json();
        if (data.error) {
            showToast(data.error, "danger");
            return;
        }
        renderDashboard(data);
        showToast(data.message);
    } catch (err) {
        console.error(err);
    }
}

async function addRandomCustomer() {
    try {
        const res = await fetch(API.addRandom, { method: "POST" });
        const data = await res.json();
        renderDashboard(data);
        showToast(data.message);
    } catch (err) {
        console.error(err);
    }
}

async function resetSimulation() {
    try {
        const res = await fetch(API.reset, { method: "POST" });
        const data = await res.json();
        renderDashboard(data);
        showToast(data.message, "warning");
    } catch (err) {
        console.error(err);
    }
}

// ─── Toast ───

function showToast(message, type = "success") {
    const toast = document.getElementById("toast");
    const body = document.getElementById("toast-body");
    body.textContent = message;
    toast.className = `toast align-items-center text-bg-${type} border-0`;
    const bsToast = new bootstrap.Toast(toast, { delay: 2500 });
    bsToast.show();
}

// ─── Init ───

document.addEventListener("DOMContentLoaded", () => {
    fetchQueues();
    // Auto-refresh every 10 seconds to keep dashboard synced
    setInterval(fetchQueues, 10000);
});
