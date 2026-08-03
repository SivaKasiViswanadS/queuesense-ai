/**
 * analytics.js
 * Fetches analytics data from /api/analytics and renders Chart.js charts.
 * Auto-refreshes every 5 seconds to stay in sync with dashboard actions.
 * Live charts update smoothly without full redraw when data changes.
 */

const CHART_COLORS = {
    blue: "rgba(13, 110, 253, 0.7)",
    blueBorder: "rgba(13, 110, 253, 1)",
    green: "rgba(25, 135, 84, 0.7)",
    greenBorder: "rgba(25, 135, 84, 1)",
    orange: "rgba(255, 193, 7, 0.7)",
    orangeBorder: "rgba(255, 193, 7, 1)",
    red: "rgba(220, 53, 69, 0.5)",
    redBorder: "rgba(220, 53, 69, 1)",
    purple: "rgba(111, 66, 193, 0.7)",
    purpleBorder: "rgba(111, 66, 193, 1)",
    teal: "rgba(32, 201, 151, 0.7)",
    tealBorder: "rgba(32, 201, 151, 1)",
};

let charts = {};
let refreshInterval = null;
let isFirstLoad = true;

// ─── Chart Theming ───

function applyChartThemeDefaults() {
    if (!window.Chart) return;
    const isDark = window.isDarkTheme && window.isDarkTheme();
    Chart.defaults.color = isDark ? "#999" : "#666";
    Chart.defaults.borderColor = isDark ? "rgba(255, 255, 255, 0.08)" : "rgba(0, 0, 0, 0.1)";
}

document.addEventListener("themeChanged", () => {
    applyChartThemeDefaults();
    Object.values(charts).forEach((chart) => chart.update("none"));
});

// ─── Main Fetch & Render ───

async function fetchAnalytics() {
    try {
        const res = await fetch("/api/analytics");
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        renderStats(data);
        renderCharts(data);
        updateSyncIndicator(true);
    } catch (err) {
        console.error("Failed to fetch analytics:", err);
        updateSyncIndicator(false);
    }
}

function updateSyncIndicator(connected) {
    const indicator = document.getElementById("sync-indicator");
    if (!indicator) return;
    if (connected) {
        indicator.className = "badge bg-success sync-badge";
        indicator.innerHTML = '<i class="bi bi-broadcast me-1"></i>Live';
    } else {
        indicator.className = "badge bg-danger sync-badge";
        indicator.innerHTML = '<i class="bi bi-exclamation-circle me-1"></i>Disconnected';
    }
}

// ─── Stats Cards ───

function renderStats(data) {
    setText("stat-avg-wait", data.avg_wait || "—");
    setText("stat-busiest", data.busiest_hour || "—");
    setText("stat-fastest", data.fastest_counter || "—");
    setText("stat-total", data.total_customers_added || 0);
    setText("stat-best", data.current_best || "—");
}

function setText(id, value) {
    const el = document.getElementById(id);
    if (el) el.textContent = value;
}

// ─── Charts ───

function renderCharts(data) {
    renderLiveCountersChart(data.live_counters);
    renderLiveQueuesChart(data.live_counters);
    renderHourlyChart(data.hourly_wait);
    renderCounterChart(data.counter_performance);
    renderQueueWaitChart(data.queue_vs_wait);
}

// ─── Live Counter Predictions Chart (syncs with dashboard) ───

function renderLiveCountersChart(liveCounters) {
    const ctx = document.getElementById("chart-live-counters");
    if (!ctx || !liveCounters) return;

    const labels = liveCounters.map((c) => `Counter ${c.counter_id}`);
    const values = liveCounters.map((c) => c.predicted_wait);

    // Color bars by status: green < 5, yellow < 12, red >= 12
    const bgColors = values.map((v) =>
        v <= 5 ? CHART_COLORS.green : v <= 12 ? CHART_COLORS.orange : CHART_COLORS.red
    );
    const borderColors = values.map((v) =>
        v <= 5 ? CHART_COLORS.greenBorder : v <= 12 ? CHART_COLORS.orangeBorder : CHART_COLORS.redBorder
    );

    if (charts.liveCounters) {
        // Smooth update without destroying
        charts.liveCounters.data.labels = labels;
        charts.liveCounters.data.datasets[0].data = values;
        charts.liveCounters.data.datasets[0].backgroundColor = bgColors;
        charts.liveCounters.data.datasets[0].borderColor = borderColors;
        charts.liveCounters.update("none"); // skip animation for smooth sync
    } else {
        charts.liveCounters = new Chart(ctx, {
            type: "bar",
            data: {
                labels: labels,
                datasets: [{
                    label: "Predicted Wait (min)",
                    data: values,
                    backgroundColor: bgColors,
                    borderColor: borderColors,
                    borderWidth: 2,
                    borderRadius: 6,
                }],
            },
            options: {
                responsive: true,
                animation: { duration: 400 },
                plugins: {
                    legend: { display: false },
                    title: { display: false },
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        title: { display: true, text: "Minutes" },
                    },
                },
            },
        });
    }
}

// ─── Live Queue Sizes Chart (syncs with dashboard) ───

function renderLiveQueuesChart(liveCounters) {
    const ctx = document.getElementById("chart-live-queues");
    if (!ctx || !liveCounters) return;

    const labels = liveCounters.map((c) => `Counter ${c.counter_id}`);
    const values = liveCounters.map((c) => c.people_waiting);

    if (charts.liveQueues) {
        charts.liveQueues.data.labels = labels;
        charts.liveQueues.data.datasets[0].data = values;
        charts.liveQueues.update("none");
    } else {
        charts.liveQueues = new Chart(ctx, {
            type: "bar",
            data: {
                labels: labels,
                datasets: [{
                    label: "People Waiting",
                    data: values,
                    backgroundColor: [CHART_COLORS.blue, CHART_COLORS.teal, CHART_COLORS.purple],
                    borderColor: [CHART_COLORS.blueBorder, CHART_COLORS.tealBorder, CHART_COLORS.purpleBorder],
                    borderWidth: 2,
                    borderRadius: 6,
                }],
            },
            options: {
                responsive: true,
                animation: { duration: 400 },
                plugins: {
                    legend: { display: false },
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: { stepSize: 1 },
                        title: { display: true, text: "Customers" },
                    },
                },
            },
        });
    }
}

// ─── Historical: Hourly Waiting Time ───

function renderHourlyChart(hourly) {
    const ctx = document.getElementById("chart-hourly");
    if (!ctx || !hourly) return;

    if (charts.hourly) {
        charts.hourly.data.labels = hourly.labels;
        charts.hourly.data.datasets[0].data = hourly.values;
        charts.hourly.update("none");
    } else {
        charts.hourly = new Chart(ctx, {
            type: "line",
            data: {
                labels: hourly.labels,
                datasets: [{
                    label: "Avg Waiting Time (min)",
                    data: hourly.values,
                    borderColor: CHART_COLORS.blueBorder,
                    backgroundColor: CHART_COLORS.blue,
                    fill: true,
                    tension: 0.3,
                    pointRadius: 4,
                    pointHoverRadius: 6,
                }],
            },
            options: {
                responsive: true,
                plugins: {
                    legend: { display: false },
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        title: { display: true, text: "Minutes" },
                    },
                },
            },
        });
    }
}

// ─── Historical: Counter Performance ───

function renderCounterChart(counterPerf) {
    const ctx = document.getElementById("chart-counter");
    if (!ctx || !counterPerf) return;

    if (charts.counter) {
        charts.counter.data.labels = counterPerf.labels;
        charts.counter.data.datasets[0].data = counterPerf.values;
        charts.counter.update("none");
    } else {
        charts.counter = new Chart(ctx, {
            type: "bar",
            data: {
                labels: counterPerf.labels,
                datasets: [{
                    label: "Avg Waiting Time (min)",
                    data: counterPerf.values,
                    backgroundColor: [CHART_COLORS.blue, CHART_COLORS.green, CHART_COLORS.orange],
                    borderColor: [CHART_COLORS.blueBorder, CHART_COLORS.greenBorder, CHART_COLORS.orangeBorder],
                    borderWidth: 1,
                    borderRadius: 4,
                }],
            },
            options: {
                responsive: true,
                plugins: {
                    legend: { display: false },
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        title: { display: true, text: "Minutes" },
                    },
                },
            },
        });
    }
}

// ─── Historical: Queue Length vs Waiting Time ───

function renderQueueWaitChart(queueWait) {
    const ctx = document.getElementById("chart-queue-wait");
    if (!ctx || !queueWait) return;

    if (charts.queueWait) {
        charts.queueWait.data.labels = queueWait.labels;
        charts.queueWait.data.datasets[0].data = queueWait.values;
        charts.queueWait.update("none");
    } else {
        charts.queueWait = new Chart(ctx, {
            type: "bar",
            data: {
                labels: queueWait.labels,
                datasets: [{
                    label: "Avg Waiting Time (min)",
                    data: queueWait.values,
                    backgroundColor: CHART_COLORS.purple,
                    borderColor: CHART_COLORS.purpleBorder,
                    borderWidth: 1,
                    borderRadius: 4,
                }],
            },
            options: {
                responsive: true,
                plugins: {
                    legend: { display: false },
                },
                scales: {
                    x: {
                        title: { display: true, text: "People in Queue" },
                    },
                    y: {
                        beginAtZero: true,
                        title: { display: true, text: "Minutes" },
                    },
                },
            },
        });
    }
}

// ─── Init with Auto-Refresh ───

document.addEventListener("DOMContentLoaded", () => {
    applyChartThemeDefaults();
    fetchAnalytics();
    // Auto-refresh every 5 seconds to sync with dashboard changes
    refreshInterval = setInterval(fetchAnalytics, 5000);
});

// Clean up on page unload
window.addEventListener("beforeunload", () => {
    if (refreshInterval) clearInterval(refreshInterval);
});
