console.log("HISTORY JS LOADED");


/* =========================================================
   GLOBAL API DATA
========================================================= */

let allApis = [];


/* =========================================================
   CREATE CHECK ROW
========================================================= */

function createCheckRow(check) {

    const row = document.createElement("tr");

    row.innerHTML = `
        <td>
            <span class="status-badge ${
                check.status === "UP"
                    ? "status-up"
                    : "status-down"
            }">
                ${check.status || "UNKNOWN"}
            </span>
        </td>

        <td>
            ${check.status_code ?? "-"}
        </td>

        <td>
            ${
                check.response_time != null
                    ? Number(check.response_time).toFixed(2) + " ms"
                    : "-"
            }
        </td>

        <td>
            ${check.checked_at ?? "-"}
        </td>
    `;

    return row;
}


/* =========================================================
   CREATE UP / DOWN SECTION
========================================================= */

function createHistorySection(checks, isUp) {

    const section =
        document.createElement("div");

    section.className =
        isUp
            ? "history-status-section history-up-section"
            : "history-status-section history-down-section";


    const visibleChecks =
        checks.slice(0, 10);


    section.innerHTML = `

        <div class="history-status-header">

            <h4>
                ${isUp ? "🟢 UP Checks" : "🔴 DOWN Checks"}
            </h4>

            <span>
                ${checks.length} checks
            </span>

        </div>


        <div class="history-table-wrapper">

            <table class="data-table">

                <thead>

                    <tr>

                        <th>Status</th>

                        <th>Status Code</th>

                        <th>Response Time</th>

                        <th>Checked At</th>

                    </tr>

                </thead>


                <tbody class="history-status-body">
                </tbody>

            </table>

        </div>

    `;


    const tableBody =
        section.querySelector(
            ".history-status-body"
        );


    /* =====================================================
       NO CHECKS
    ===================================================== */

    if (visibleChecks.length === 0) {

        tableBody.innerHTML = `

            <tr>

                <td colspan="4">

                    No ${
                        isUp
                            ? "UP"
                            : "DOWN"
                    } checks available.

                </td>

            </tr>

        `;

    } else {

        visibleChecks.forEach(check => {

            tableBody.appendChild(
                createCheckRow(check)
            );

        });

    }


    /* =====================================================
       VIEW MORE
    ===================================================== */

    if (checks.length > 10) {

        const button =
            document.createElement("button");


        button.type = "button";

        button.className =
            "history-view-more-btn";


        button.textContent =
            `View More ${
                isUp
                    ? "UP"
                    : "DOWN"
            } Checks`;


        button.dataset.expanded =
            "false";


        button.addEventListener(
            "click",
            () => {

                const expanded =
                    button.dataset.expanded === "true";


                if (!expanded) {

                    tableBody.innerHTML = "";


                    checks.forEach(check => {

                        tableBody.appendChild(
                            createCheckRow(check)
                        );

                    });


                    button.textContent =
                        `Show Less ${
                            isUp
                                ? "UP"
                                : "DOWN"
                        } Checks`;


                    button.dataset.expanded =
                        "true";

                } else {

                    tableBody.innerHTML = "";


                    checks
                        .slice(0, 10)
                        .forEach(check => {

                            tableBody.appendChild(
                                createCheckRow(check)
                            );

                        });


                    button.textContent =
                        `View More ${
                            isUp
                                ? "UP"
                                : "DOWN"
                        } Checks`;


                    button.dataset.expanded =
                        "false";

                }

            }
        );


        section.appendChild(button);

    }


    return section;
}


/* =========================================================
   CREATE API CARD
========================================================= */

async function createApiCard(api) {

    try {

        const response =
            await fetch(
                `/apis/check-history/${api.api_id}`
            );


        const data =
            await response.json();


        if (!response.ok || !data.success) {

            return null;

        }


        const checks =
            data.checks || [];


        /* Separate UP and DOWN */

        const upChecks =
            checks.filter(
                check =>
                    check.status === "UP"
            );


        const downChecks =
            checks.filter(
                check =>
                    check.status === "DOWN"
            );


        /* =================================================
           API CARD
        ================================================= */

        const card =
            document.createElement("div");


        card.className =
            "history-api-card";


        card.innerHTML = `

            <div class="history-card-header">

                <div>

                    <h3>
                        ${api.api_name || "Unnamed API"}
                    </h3>

                    <p>
                        ${api.url || "No URL"}
                    </p>

                </div>


                <span class="history-count">

                    ${checks.length} total checks

                </span>

            </div>

        `;


        /* UP */

        card.appendChild(
            createHistorySection(
                upChecks,
                true
            )
        );


        /* DOWN */

        card.appendChild(
            createHistorySection(
                downChecks,
                false
            )
        );


        return card;

    } catch (error) {

        console.error(
            `Error loading history for API ${api.api_id}:`,
            error
        );

        return null;

    }

}


/* =========================================================
   DISPLAY HISTORY
========================================================= */

async function displayHistory(selectedApiId) {

    const historyContainer =
        document.getElementById(
            "historyContainer"
        );


    historyContainer.innerHTML = `

        <div class="history-loading">

            Loading history...

        </div>

    `;


    let apisToDisplay = allApis;


    /* =====================================================
       FILTER SELECTED API
    ===================================================== */

    if (selectedApiId !== "all") {

        apisToDisplay =
            allApis.filter(
                api =>
                    String(api.api_id) ===
                    String(selectedApiId)
            );

    }


    if (apisToDisplay.length === 0) {

        historyContainer.innerHTML = `

            <div class="history-empty">

                No API history available.

            </div>

        `;

        return;

    }


    historyContainer.innerHTML = "";


    for (const api of apisToDisplay) {

        const card =
            await createApiCard(api);


        if (card) {

            historyContainer.appendChild(card);

        }

    }


    if (historyContainer.children.length === 0) {

        historyContainer.innerHTML = `

            <div class="history-empty">

                No check history available.

            </div>

        `;

    }

}


/* =========================================================
   LOAD APIs
========================================================= */

async function loadHistory() {

    const historyContainer =
        document.getElementById(
            "historyContainer"
        );


    const apiSelector =
        document.getElementById(
            "apiSelector"
        );


    try {

        const response =
            await fetch("/apis");


        const data =
            await response.json();


        if (!response.ok || !data.success) {

            throw new Error(
                "Failed to load APIs."
            );

        }


        allApis =
            data.apis || [];


        /* =================================================
           NO APIs
        ================================================= */

        if (allApis.length === 0) {

            historyContainer.innerHTML = `

                <div class="history-empty">

                    No APIs available.

                </div>

            `;

            return;

        }


        /* =================================================
           FILL DROPDOWN
        ================================================= */

        apiSelector.innerHTML = `

            <option value="all">
                All APIs
            </option>

        `;


        allApis.forEach(api => {

            const option =
                document.createElement("option");


            option.value =
                api.api_id;


            option.textContent =
                api.api_name || "Unnamed API";


            apiSelector.appendChild(
                option
            );

        });


        /* =================================================
           SELECT API EVENT
        ================================================= */

        apiSelector.addEventListener(
            "change",
            () => {

                displayHistory(
                    apiSelector.value
                );

            }
        );


        /* =================================================
           INITIAL DISPLAY
        ================================================= */

        displayHistory("all");


    } catch (error) {

        console.error(
            "Error loading history:",
            error
        );


        historyContainer.innerHTML = `

            <div class="history-empty">

                Unable to load check history.

            </div>

        `;

    }

}


/* =========================================================
   INITIAL LOAD
========================================================= */

document.addEventListener(
    "DOMContentLoaded",
    () => {

        loadHistory();

    }
);