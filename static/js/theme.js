/**
 * theme.js
 * Dark / Light mode toggle with AMOLED dark.
 * Persists preference in localStorage.
 * Loaded in both dashboard and analytics pages.
 */

(function () {
    const STORAGE_KEY = "sqo-theme";

    function getPreferred() {
        const saved = localStorage.getItem(STORAGE_KEY);
        if (saved) return saved;
        // Respect system preference
        return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
    }

    function applyTheme(theme) {
        document.documentElement.setAttribute("data-theme", theme);
        localStorage.setItem(STORAGE_KEY, theme);
        updateToggleIcon(theme);
        document.dispatchEvent(new Event("themeChanged"));
    }

    function updateToggleIcon(theme) {
        const btn = document.getElementById("theme-toggle");
        if (!btn) return;
        if (theme === "dark") {
            btn.innerHTML = '<i class="bi bi-sun-fill"></i>';
            btn.title = "Switch to Light Mode";
        } else {
            btn.innerHTML = '<i class="bi bi-moon-fill"></i>';
            btn.title = "Switch to Dark Mode";
        }
    }

    function toggle() {
        const current = document.documentElement.getAttribute("data-theme") || "light";
        applyTheme(current === "dark" ? "light" : "dark");
    }

    // Apply theme immediately (before DOM ready) to avoid flash
    applyTheme(getPreferred());

    // Bind toggle button once DOM is ready
    document.addEventListener("DOMContentLoaded", () => {
        const btn = document.getElementById("theme-toggle");
        if (btn) btn.addEventListener("click", toggle);
        // Update icon now that button exists
        updateToggleIcon(getPreferred());
    });

    // Listen for system theme changes
    window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", (e) => {
        if (!localStorage.getItem(STORAGE_KEY)) {
            applyTheme(e.matches ? "dark" : "light");
        }
    });

    // Expose for chart JS files to read
    window.isDarkTheme = () => document.documentElement.getAttribute("data-theme") === "dark";
})();
