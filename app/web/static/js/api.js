/* jQuery AJAX wrappers. Centralizes 409-conflict handling here, once, so
 * every action (cancel/confirm/reschedule) shows the same conflict banner
 * instead of each button reimplementing it (Problem 1). */
const Api = (function () {
    function request(method, url, data) {
        return $.ajax({
            url: url,
            method: method,
            contentType: "application/json",
            data: data !== undefined ? JSON.stringify(data) : undefined,
        }).fail(function (xhr) {
            if (xhr.status === 409) {
                const body = xhr.responseJSON || {};
                showConflictBanner(body.message || "This appointment changed since you last viewed it.");
            } else if (xhr.status === 422) {
                const body = xhr.responseJSON || {};
                showConflictBanner(body.message || "That action isn't allowed right now.");
            }
        });
    }

    function showConflictBanner(message) {
        const $banner = $("#conflict-banner");
        $banner.text(message).removeClass("d-none");
        clearTimeout(showConflictBanner._timer);
        showConflictBanner._timer = setTimeout(() => $banner.addClass("d-none"), 8000);
        if (typeof App !== "undefined") App.refreshCurrentView();
    }

    return {
        listUsers: (role) => request("GET", `/api/users?role=${encodeURIComponent(role)}`),
        listAppointments: (role, userId) =>
            request("GET", `/api/appointments?role=${encodeURIComponent(role)}&user_id=${userId}`),
        listNotifications: () => request("GET", "/api/appointments/notifications"),
        createRequest: (payload) => request("POST", "/api/requests", payload),
        cancelRequest: (id, payload) => request("POST", `/api/requests/${id}/cancel`, payload),
        confirmRequest: (id, payload) => request("POST", `/api/requests/${id}/confirm`, payload),
        rescheduleRequest: (id, payload) => request("POST", `/api/requests/${id}/reschedule`, payload),
        getHistory: (id) => request("GET", `/api/requests/${id}/history`),
    };
})();
