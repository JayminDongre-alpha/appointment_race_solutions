const Provider = (function () {
    function refresh(providerId) {
        Api.listAppointments("provider", providerId).done(function (rows) {
            const $body = $("#provider-appointments-body");
            $body.empty();
            (rows || []).forEach(function (row) {
                const canConfirm = row.status === "pending";
                const canReschedule = row.status === "pending" || row.status === "confirmed";
                $body.append(`
                    <tr data-id="${row.id}" data-version="${row.version}" data-start="${row.start_at}">
                        <td>${formatDateTime(row.start_at)}</td>
                        <td>${row.patient_name}</td>
                        <td>${row.appointment_type}</td>
                        <td>${row.reason || ""}</td>
                        <td><span class="badge bg-${statusColor(row.status)}">${row.status}</span></td>
                        <td>
                            <button class="btn btn-sm btn-outline-success confirm-btn" ${canConfirm ? "" : "disabled"}>Confirm</button>
                            <button class="btn btn-sm btn-outline-primary reschedule-btn" ${canReschedule ? "" : "disabled"}>Reschedule</button>
                            <button class="btn btn-sm btn-outline-secondary history-btn">History</button>
                        </td>
                    </tr>`);
            });
        });
    }

    $(document).on("click", "#provider-appointments-body .confirm-btn", function () {
        const $row = $(this).closest("tr");
        const id = $row.data("id");
        const version = $row.data("version");
        Api.confirmRequest(id, { expected_version: version, actor_id: App.currentUserId() }).always(function () {
            // Refreshes the whole current view, not just this table, so a
            // successful confirm's notification shows up in the Notifications
            // panel without waiting for a role switch or page reload.
            App.refreshCurrentView();
        });
    });

    $(document).on("click", "#provider-appointments-body .reschedule-btn", function () {
        const $row = $(this).closest("tr");
        $("#reschedule-request-id").val($row.data("id"));
        $("#reschedule-version").val($row.data("version"));
        $("#reschedule-start").val(($row.data("start") || "").toString().slice(0, 16));
        openModal("reschedule-modal").show();
    });

    $(document).on("click", "#provider-appointments-body .history-btn", function () {
        HistoryModal.open($(this).closest("tr").data("id"));
    });

    $("#reschedule-submit").on("click", function () {
        const id = $("#reschedule-request-id").val();
        const payload = {
            expected_version: parseInt($("#reschedule-version").val(), 10),
            new_start_at: normalizeDatetime($("#reschedule-start").val()),
            actor_id: App.currentUserId(),
        };
        Api.rescheduleRequest(id, payload).done(function () {
            openModal("reschedule-modal").hide();
            App.refreshCurrentView();
        });
    });

    return { refresh };
})();
