/**
 * Smart Campus Resource Booking Platform
 * Phase 1: Verify connection between frontend and Flask backend (/api/health).
 */

async function checkServerHealth() {
    const badge = document.getElementById("statusBadge");
    const message = document.getElementById("statusMessage");
    const phase = document.getElementById("statusPhase");
    const database = document.getElementById("statusDb");

    if (!badge || !message || !phase || !database) {
        return;
    }

    badge.className = "badge bg-secondary-subtle text-secondary rounded-pill px-3 py-1";
    badge.textContent = "Checking...";

    try {
        const response = await fetch("/api/health");
        if (!response.ok) {
            throw new Error(`HTTP error ${response.status}`);
        }

        const data = await response.json();

        badge.className = "badge bg-success-subtle text-success border border-success-subtle rounded-pill px-3 py-1";
        badge.textContent = "Online";
        message.textContent = data.message;
        phase.textContent = `Phase ${data.phase}`;
        database.textContent = data.database;
    } catch (error) {
        badge.className = "badge bg-danger-subtle text-danger border border-danger-subtle rounded-pill px-3 py-1";
        badge.textContent = "Offline";
        message.textContent = "Could not reach the Flask server. Make sure backend/app.py is running.";
        phase.textContent = "Unavailable";
        database.textContent = "Unavailable";
        console.error("Health check failed:", error);
    }
}

document.addEventListener("DOMContentLoaded", () => {
    checkServerHealth();

    const checkBtn = document.getElementById("checkHealthBtn");
    if (checkBtn) {
        checkBtn.addEventListener("click", checkServerHealth);
    }
});