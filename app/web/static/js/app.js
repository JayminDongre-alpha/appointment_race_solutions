/* Role switcher: persisted in localStorage so a page refresh doesn't lose it.
 * Also owns the shared History modal, used by both patient and provider views. */
function statusColor(status) {
    return { pending: "secondary", confirmed: "success", cancelled: "dark" }[status] || "secondary";
}

function formatDateTime(iso) {
    try { return new Date(iso).toLocaleString(); } catch (e) { return iso; }
}

function openModal(id) {
    return bootstrap.Modal.getOrCreateInstance(document.getElementById(id));
}

/* <input type="datetime-local"> yields "YYYY-MM-DDTHH:MM" (no seconds). The
 * slot-uniqueness check is an exact string match on requested_start_at /
 * slot_start_at, so every writer needs to agree on the format - pad seconds
 * so a UI-submitted time matches a seed/CLI-submitted time for the same slot. */
function normalizeDatetime(value) {
    if (value && value.length === 16) return value + ":00";
    return value;
}

const HistoryModal = (function () {
    function open(requestId) {
        Api.getHistory(requestId).done(function (entries) {
            const $list = $("#history-list");
            $list.empty();
            if (!entries.length) {
                $list.append('<li class="list-group-item text-muted">No history yet.</li>');
            }
            entries.forEach(function (e) {
                const meta = e.metadata ? ` <span class="text-muted">(${JSON.stringify(e.metadata)})</span>` : "";
                $list.append(
                    `<li class="list-group-item">
                        <div class="d-flex justify-content-between">
                            <strong>${e.action}</strong>
                            <small class="text-muted">${formatDateTime(e.created_at)}</small>
                        </div>
                        <div>by ${e.actor_role}${e.actor_id ? " #" + e.actor_id : ""}:
                            ${e.old_value ?? "—"} &rarr; ${e.new_value ?? "—"}${meta}</div>
                    </li>`
                );
            });
            openModal("history-modal").show();
        });
    }
    return { open };
})();

const App = (function () {
    function currentRole() {
        return $("#role-select").val();
    }

    function currentUserId() {
        const v = $("#identity-select").val();
        return v ? parseInt(v, 10) : null;
    }

    function saveState() {
        localStorage.setItem("portal_role", currentRole());
        const uid = currentUserId();
        if (uid) localStorage.setItem("portal_user_id_" + currentRole(), uid);
    }

    function loadRole() {
        $("#role-select").val(localStorage.getItem("portal_role") || "patient");
    }

    function toggleViews() {
        const role = currentRole();
        $("#patient-view").toggleClass("d-none", role !== "patient");
        $("#provider-view").toggleClass("d-none", role !== "provider");
    }

    function populateIdentities() {
        const role = currentRole();
        return Api.listUsers(role).then(function (users) {
            const $select = $("#identity-select");
            $select.empty();
            users.forEach((u) => $select.append(`<option value="${u.id}">${u.name}</option>`));
            const saved = localStorage.getItem("portal_user_id_" + role);
            if (saved && users.some((u) => String(u.id) === saved)) {
                $select.val(saved);
            }
            saveState();
        });
    }

    function refreshNotifications() {
        Api.listNotifications().done(function (rows) {
            const $body = $("#notifications-body");
            $body.empty();
            (rows || []).forEach(function (n) {
                $body.append(
                    `<tr><td>${n.channel}</td><td>${n.recipient}</td><td>${n.message}</td>` +
                        `<td>${n.status}</td><td>${formatDateTime(n.created_at)}</td></tr>`
                );
            });
        });
    }

    function refreshCurrentView() {
        const role = currentRole();
        const userId = currentUserId();
        if (!userId) return;
        if (role === "patient") {
            Patient.refresh(userId);
        } else {
            Provider.refresh(userId);
        }
        refreshNotifications();
    }

    function init() {
        loadRole();
        toggleViews();
        populateIdentities().then(refreshCurrentView);

        $("#role-select").on("change", function () {
            toggleViews();
            populateIdentities().then(refreshCurrentView);
        });
        $("#identity-select").on("change", function () {
            saveState();
            refreshCurrentView();
        });
    }

    $(document).ready(init);

    return { currentRole, currentUserId, refreshCurrentView };
})();
