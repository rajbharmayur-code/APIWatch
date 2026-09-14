console.log("API.JS LOADED");


/* =========================================================
   LOAD APIs
========================================================= */

async function loadAPIs() {

    const apiList = document.getElementById("apiList");

    if (!apiList) {
        console.error("apiList element not found.");
        return;
    }

    try {

        const response = await fetch("/apis");

        const data = await response.json();

        console.log("API DATA:", data);

        if (!response.ok || !data.success) {

            apiList.innerHTML = `
                <div class="api-card">
                    <h3>Failed to load APIs</h3>
                </div>
            `;

            return;
        }


        /* =====================================================
           UPDATE SUMMARY COUNTERS
        ===================================================== */

        const apis = data.apis || [];

        const totalCount =
            document.getElementById("totalApiCount");

        const activeCount =
            document.getElementById("activeApiCount");

        const inactiveCount =
            document.getElementById("inactiveApiCount");


        const activeAPIs =
            apis.filter(
                api => Number(api.is_active) === 1
            ).length;


        const inactiveAPIs =
            apis.filter(
                api => Number(api.is_active) === 0
            ).length;


        if (totalCount) {
            totalCount.textContent = apis.length;
        }

        if (activeCount) {
            activeCount.textContent = activeAPIs;
        }

        if (inactiveCount) {
            inactiveCount.textContent = inactiveAPIs;
        }


        /* =====================================================
           NO APIs
        ===================================================== */

        if (apis.length === 0) {

            apiList.innerHTML = `
                <div class="api-card">
                    <h3>No APIs added yet.</h3>
                </div>
            `;

            return;
        }


        /* =====================================================
           DISPLAY APIs
        ===================================================== */

        apiList.innerHTML = "";


        apis.forEach(api => {

            const isActive =
                Number(api.is_active) === 1;


            const apiCard =
                document.createElement("div");


            apiCard.className =
                "api-card";


            apiCard.innerHTML = `

                <div class="api-card-info">

                    <h3>
                        ${escapeHtml(api.api_name)}
                    </h3>


                    <p>
                        <strong>URL:</strong>
                        ${escapeHtml(api.url)}
                    </p>


                    <p>
                        <strong>Method:</strong>
                        ${escapeHtml(api.method)}
                    </p>


                    <p>
                        <strong>Expected Status:</strong>
                        ${api.expected_status}
                    </p>


                    <p>
                        <strong>Monitoring Interval:</strong>
                        ${api.interval_seconds} seconds
                    </p>


                    <p class="api-status-row">
                        <strong>Health:</strong>

                        <span class="api-health-badge ${
                            api.health_status === "UP"
                                ? "up"
                                : api.health_status === "DOWN"
                                    ? "down"
                                    : "unknown"
                        }">

                            <span class="status-indicator"></span>

                            ${
                                api.health_status === "UP"
                                    ? "UP"
                                    : api.health_status === "DOWN"
                                        ? "DOWN"
                                        : "Checking..."
                            }

                        </span>

                    </p>


                    <p class="api-status-row">

                        <strong>Monitoring:</strong>

                        <span class="api-status-badge ${
                            isActive
                                ? "active"
                                : "inactive"
                        }">

                            <span class="status-indicator"></span>

                            ${isActive ? "Active" : "Inactive"}

                        </span>

                    </p>

                </div>


                <!-- ACTION BUTTONS -->

                <div class="api-card-actions">


                    <button
                        type="button"
                        class="api-details-btn"
                        onclick="viewAPI(${api.api_id})">

                        View Details

                    </button>


                    <button
                        type="button"
                        class="api-edit-btn"
                        onclick="editAPI(${api.api_id})">

                        Edit

                    </button>


                    <button
                        type="button"
                        class="api-toggle-switch ${
                            isActive
                                ? "active"
                                : ""
                        }"
                        data-api-id="${api.api_id}"
                        title="${
                            isActive
                                ? "Disable monitoring"
                                : "Enable monitoring"
                        }"
                        onclick="toggleAPI(
                            ${api.api_id},
                            this
                        )">

                        <span class="toggle-slider"></span>

                    </button>


                    <button
                        type="button"
                        class="api-delete-btn"
                        onclick="deleteAPI(${api.api_id})">

                        Delete

                    </button>


                </div>

            `;


            apiList.appendChild(apiCard);

        });


    } catch (error) {

        console.error(
            "Error loading APIs:",
            error
        );

        apiList.innerHTML = `
            <div class="api-card">

                <h3>
                    Unable to connect to the server.
                </h3>

                <p>
                    ${escapeHtml(error.message)}
                </p>

            </div>
        `;
    }
}


/* =========================================================
   TOGGLE MONITORING
========================================================= */

async function toggleAPI(apiId, toggleButton) {

    const currentlyActive =
        toggleButton.classList.contains("active");


    const newStatus =
        currentlyActive ? 0 : 1;


    const action =
        newStatus === 1
            ? "enable"
            : "disable";


    const confirmed =
        confirm(
            `Are you sure you want to ${action} monitoring?`
        );


    if (!confirmed) {
        return;
    }


    try {

        toggleButton.disabled = true;


        const response =
            await fetch(
                `/apis/toggle-monitoring/${apiId}`,
                {
                    method: "PUT",

                    headers: {
                        "Content-Type":
                            "application/json"
                    },

                    body: JSON.stringify({
                        is_active: newStatus
                    })
                }
            );


        const data =
            await response.json();


        console.log(
            "TOGGLE RESPONSE:",
            data
        );


        if (
            !response.ok ||
            !data.success
        ) {

            alert(
                data.message ||
                "Failed to change monitoring status."
            );

            return;
        }


        await loadAPIs();


    } catch (error) {

        console.error(
            "Toggle monitoring error:",
            error
        );

        alert(
            "Unable to connect to the server."
        );


    } finally {

        toggleButton.disabled = false;
    }
}


/* =========================================================
   EDIT API
========================================================= */

async function editAPI(apiId) {

    try {

        const response =
            await fetch("/apis");


        const data =
            await response.json();


        if (
            !response.ok ||
            !data.success
        ) {

            alert(
                "Failed to load API details."
            );

            return;
        }


        const api =
            data.apis.find(
                item =>
                    Number(item.api_id) ===
                    Number(apiId)
            );


        if (!api) {

            alert(
                "API not found."
            );

            return;
        }


        localStorage.setItem(
            "editAPI",
            JSON.stringify(api)
        );


        /*
         * Use normal navigation to open Edit page.
         * The Edit page itself uses replace() when
         * returning to API Management.
         */

        window.location.href =
            "/edit-api/" + apiId;


    } catch (error) {

        console.error(
            "Edit API error:",
            error
        );

        alert(
            "Unable to load API details."
        );
    }
}


/* =========================================================
   DELETE API
========================================================= */

async function deleteAPI(apiId) {

    const confirmDelete =
        confirm(
            "Are you sure you want to delete this API?"
        );


    if (!confirmDelete) {
        return;
    }


    try {

        const response =
            await fetch(
                "/apis/delete/" + apiId,
                {
                    method: "DELETE"
                }
            );


        const data =
            await response.json();


        if (
            !response.ok ||
            !data.success
        ) {

            alert(
                data.message ||
                "Failed to delete API."
            );

            return;
        }


        alert(
            "API deleted successfully."
        );


        await loadAPIs();


    } catch (error) {

        console.error(
            "Delete API error:",
            error
        );

        alert(
            "Unable to connect to the server."
        );
    }
}


/* =========================================================
   VIEW API DETAILS
========================================================= */

function viewAPI(apiId) {

    window.location.href =
        "/api-details/" + apiId;

}


/* =========================================================
   HTML ESCAPE
========================================================= */

function escapeHtml(value) {

    return String(value ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}


/* =========================================================
   LOAD APIs WHEN PAGE OPENS
========================================================= */

loadAPIs();