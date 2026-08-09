const Patient = (function () {
    function refresh(patientId) {
        Api.listAppointments("patient", patientId).done(function (rows) {
            const $body = $("#patient-appointments-body");
            $body.empty();
            (rows || []).forEach(function (row) {
                const canCancel = row.status === "confirmed";
                $body.append(`
                    <tr data-id="${row.id}" data-version="${row.version}">
                        <td>${formatDateTime(row.start_at)}</td>
                        <td>${row.provider_name}</td>
                        <td>${row.appointment_type}</td>
                        <td>${row.reason || ""}</td>
                        <td><span class="badge bg-${statusColor(row.status)}">${row.status}</span></td>
                        <td>
                            <button class="btn btn-sm btn-outline-danger cancel-btn" ${canCancel ? "" : "disabled"}>Cancel</button>
                            <button class="btn btn-sm btn-outline-secondary history-btn">History</button>
                        </td>
                    </tr>`);
            });
        });
    }

    $(document).on("click", "#patient-appointments-body .cancel-btn", function () {
        const $row = $(this).closest("tr");
        const id = $row.data("id");
        const version = $row.data("version");
        Api.cancelRequest(id, { expected_version: version, actor_id: App.currentUserId() }).always(function () {
            App.refreshCurrentView();
        });
    });

    $(document).on("click", "#patient-appointments-body .history-btn", function () {
        HistoryModal.open($(this).closest("tr").data("id"));
    });

    function populateProviderOptions() {
        Api.listUsers("provider").done(function (providers) {
            const $select = $("#request-provider");
            $select.empty();
            (providers || []).forEach((p) => $select.append(`<option value="${p.id}">${p.name}</option>`));
        });
    }

    $("#request-modal").on("show.bs.modal", populateProviderOptions);

    $("#request-submit").on("click", function () {
        const payload = {
            patient_id: App.currentUserId(),
            provider_id: parseInt($("#request-provider").val(), 10),
            appointment_type: $("#request-type").val(),
            requested_start_at: normalizeDatetime($("#request-start").val()),
            reason: $("#request-reason").val(),
        };
        Api.createRequest(payload).done(function () {
            openModal("request-modal").hide();
            $("#request-form")[0].reset();
            App.refreshCurrentView();
        });
    });

    return { refresh };
})();
