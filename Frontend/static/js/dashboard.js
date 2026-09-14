async function loadDashboard() {
    try {

        // =====================================================
        // LOAD ALL APIs
        // =====================================================

        const response = await fetch("/apis");
        const data = await response.json();

        if (!data.success) {
            console.error("Failed to load APIs");
            return;
        }

        const apis = data.apis;

        document.getElementById("totalApis").textContent = apis.length;

        let healthy = 0;
        let down = 0;

        const apiContainer =
            document.getElementById("apiStatistics");

        apiContainer.innerHTML = "";

        const responseTimeData = [];
        const historyData = [];

        // =====================================================
        // LOAD STATISTICS + HISTORY IN PARALLEL
        // =====================================================

        const apiResults = await Promise.all(
            apis.map(async (api) => {

                let stats = null;
                let checks = [];

                // ---------------------------------------------
                // STATISTICS + HISTORY AT THE SAME TIME
                // ---------------------------------------------

                const [statsResult, historyResult] =
                    await Promise.allSettled([

                        fetch(
                            `/apis/statistics/${api.api_id}`
                        ).then(res => res.json()),

                        fetch(
                            `/apis/check-history/${api.api_id}`
                        ).then(res => res.json())

                    ]);

                // ---------------------------------------------
                // STATISTICS
                // ---------------------------------------------

                if (
                    statsResult.status === "fulfilled" &&
                    statsResult.value.success
                ) {
                    stats =
                        statsResult.value.statistics;
                }

                // ---------------------------------------------
                // HISTORY
                // ---------------------------------------------

                if (
                    historyResult.status === "fulfilled" &&
                    historyResult.value.success &&
                    historyResult.value.checks
                ) {
                    checks =
                        historyResult.value.checks;
                }

                return {
                    api,
                    stats,
                    checks
                };
            })
        );

        // =====================================================
        // PROCESS API RESULTS
        // =====================================================

        apiResults.forEach((result) => {

            const api = result.api;
            const stats = result.stats;
            const checks = result.checks;

            if (!stats) {
                return;
            }

            // -------------------------------------------------
            // CURRENT HEALTH STATUS
            // -------------------------------------------------

            let currentStatus = "DOWN";

            if (checks.length > 0) {
                currentStatus =
                    checks[0].status || "DOWN";
            }

            // -------------------------------------------------
            // COUNT HEALTH
            // -------------------------------------------------

            if (currentStatus === "UP") {
                healthy++;
            } else {
                down++;
            }

            // -------------------------------------------------
            // RESPONSE TIME DATA
            // -------------------------------------------------

            responseTimeData.push({
                name: api.api_name,
                responseTime:
                    parseFloat(
                        stats.average_response_time
                    ) || 0
            });

            // =================================================
            // CREATE API CARD
            // =================================================

            const card =
                document.createElement("div");

            card.className = "api-card";

            const isHealthy =
                currentStatus === "UP";

            card.innerHTML = `
                <div class="api-card-header">

                    <h3>
                        ${api.api_name}
                    </h3>

                    <span class="api-status ${
                        isHealthy
                            ? "status-healthy"
                            : "status-down"
                    }">

                        ${
                            isHealthy
                                ? "● Healthy"
                                : "● Down"
                        }

                    </span>

                </div>

                <p class="url">
                    ${api.url}
                </p>

                <div class="api-stats">

                    <div class="api-stat">
                        <span>Uptime</span>
                        <strong>
                            ${stats.uptime_percentage}%
                        </strong>
                    </div>

                    <div class="api-stat">
                        <span>Downtime</span>
                        <strong>
                            ${stats.downtime_percentage}%
                        </strong>
                    </div>

                    <div class="api-stat">
                        <span>Avg Response</span>
                        <strong>
                            ${stats.average_response_time} ms
                        </strong>
                    </div>

                    <div class="api-stat">
                        <span>Total Checks</span>
                        <strong>
                            ${stats.total_checks}
                        </strong>
                    </div>

                    <div class="api-stat">
                        <span>Successful</span>
                        <strong>
                            ${stats.successful_checks}
                        </strong>
                    </div>

                    <div class="api-stat">
                        <span>Failed</span>
                        <strong>
                            ${stats.failed_checks}
                        </strong>
                    </div>

                    <div class="api-stat">
                        <span>Minimum Response</span>
                        <strong>
                            ${stats.minimum_response_time} ms
                        </strong>
                    </div>

                    <div class="api-stat">
                        <span>Maximum Response</span>
                        <strong>
                            ${stats.maximum_response_time} ms
                        </strong>
                    </div>

                </div>

                <div class="api-card-actions">

                    <button
                        type="button"
                        class="api-edit-btn"
                        onclick="editDashboardAPI(${api.api_id})">

                        ✏️ Edit

                    </button>

                    <button
                        type="button"
                        class="api-delete-btn"
                        onclick="deleteApi(${api.api_id}, this)">

                        🗑️ Delete

                    </button>

                </div>
            `;

            apiContainer.appendChild(card);

            // =================================================
            // SAVE HISTORY FOR CHART
            // =================================================

            const chartChecks =
                checks
                    .filter(
                        check =>
                            check.response_time !== null
                    )
                    .slice(0, 20)
                    .reverse();

            if (chartChecks.length > 0) {

                historyData.push({
                    name: api.api_name,
                    checks: chartChecks
                });

            }

        });

        // =====================================================
        // RESPONSE TIME HISTORY CHART
        // =====================================================

        const chartContainer =
            document.getElementById(
                "responseTimeChart"
            );

        chartContainer.style.display = "block";
        chartContainer.style.width = "100%";
        chartContainer.innerHTML = "";

        // =====================================================
        // NO HISTORY
        // =====================================================

        if (historyData.length === 0) {

            chartContainer.innerHTML = `
                <div style="
                    display:flex;
                    align-items:center;
                    justify-content:center;
                    min-height:220px;
                    color:#64748b;
                    font-size:13px;
                ">
                    No response-time history available
                </div>
            `;

        } else {

            // =================================================
            // CHART HEADER
            // =================================================

            const chartHeader =
                document.createElement("div");

            chartHeader.style.display = "flex";
            chartHeader.style.justifyContent =
                "space-between";
            chartHeader.style.alignItems =
                "center";
            chartHeader.style.marginBottom =
                "20px";

            chartHeader.innerHTML = `
                <div>

                    <span style="
                        color:#94a3b8;
                        font-size:12px;
                    ">
                        Recent checks
                    </span>

                    <strong style="
                        color:#cbd5e1;
                        font-size:12px;
                        margin-left:6px;
                    ">
                        (Latest 20)
                    </strong>

                </div>

                <div style="
                    color:#64748b;
                    font-size:11px;
                ">
                    Response time (ms)
                </div>
            `;

            chartContainer.appendChild(
                chartHeader
            );

            // =================================================
            // API TRENDS
            // =================================================

            historyData.forEach((apiData) => {

                const apiSection =
                    document.createElement("div");

                apiSection.style.marginBottom =
                    "28px";

                // -------------------------------------------------
                // API NAME
                // -------------------------------------------------

                const apiTitle =
                    document.createElement("div");

                apiTitle.style.display = "flex";
                apiTitle.style.justifyContent =
                    "space-between";
                apiTitle.style.alignItems =
                    "center";
                apiTitle.style.marginBottom =
                    "10px";

                const latestCheck =
                    apiData.checks[
                        apiData.checks.length - 1
                    ];

                const latestResponse =
                    parseFloat(
                        latestCheck.response_time
                    ) || 0;

                apiTitle.innerHTML = `
                    <span style="
                        color:#e2e8f0;
                        font-size:13px;
                        font-weight:600;
                    ">
                        ${apiData.name}
                    </span>

                    <span style="
                        color:#60a5fa;
                        font-size:12px;
                        font-weight:600;
                    ">
                        ${latestResponse.toFixed(2)} ms
                    </span>
                `;

                apiSection.appendChild(
                    apiTitle
                );

                // =================================================
                // MINI GRAPH
                // =================================================

                const graph =
                    document.createElement("div");

                graph.style.height = "85px";
                graph.style.width = "100%";
                graph.style.display = "flex";
                graph.style.alignItems =
                    "flex-end";
                graph.style.gap = "4px";
                graph.style.padding = "10px";
                graph.style.background =
                    "#0b1321";
                graph.style.border =
                    "1px solid #1e2b42";
                graph.style.borderRadius =
                    "10px";
                graph.style.overflow =
                    "hidden";

                const maxTime =
                    Math.max(
                        ...apiData.checks.map(
                            check =>
                                parseFloat(
                                    check.response_time
                                ) || 0
                        )
                    );

                apiData.checks.forEach(
                    (check) => {

                        const responseTime =
                            parseFloat(
                                check.response_time
                            ) || 0;

                        const bar =
                            document.createElement(
                                "div"
                            );

                        let heightPercentage = 5;

                        if (maxTime > 0) {

                            heightPercentage =
                                (
                                    responseTime /
                                    maxTime
                                ) * 100;

                        }

                        bar.style.height =
                            `${Math.max(
                                heightPercentage,
                                5
                            )}%`;

                        bar.style.flex = "1";
                        bar.style.minWidth =
                            "4px";

                        bar.style.background =
                            "linear-gradient(180deg, #38bdf8, #2563eb)";

                        bar.style.borderRadius =
                            "3px 3px 1px 1px";

                        bar.style.opacity = "0.9";

                        bar.style.transition =
                            "height 0.5s ease";

                        bar.title =
                            `${responseTime.toFixed(
                                2
                            )} ms`;

                        graph.appendChild(bar);

                    }
                );

                apiSection.appendChild(graph);

                // =================================================
                // TIME LABELS
                // =================================================

                const labels =
                    document.createElement(
                        "div"
                    );

                labels.style.display = "flex";
                labels.style.justifyContent =
                    "space-between";
                labels.style.marginTop = "6px";
                labels.style.color =
                    "#64748b";
                labels.style.fontSize =
                    "10px";

                const firstCheck =
                    apiData.checks[0];

                const lastCheck =
                    apiData.checks[
                        apiData.checks.length - 1
                    ];

                const firstTime =
                    new Date(
                        firstCheck.checked_at
                    );

                const lastTime =
                    new Date(
                        lastCheck.checked_at
                    );

                labels.innerHTML = `
                    <span>
                        ${
                            firstTime.toLocaleTimeString(
                                [],
                                {
                                    hour: "2-digit",
                                    minute: "2-digit"
                                }
                            )
                        }
                    </span>

                    <span>
                        ${
                            lastTime.toLocaleTimeString(
                                [],
                                {
                                    hour: "2-digit",
                                    minute: "2-digit"
                                }
                            )
                        }
                    </span>
                `;

                apiSection.appendChild(labels);

                chartContainer.appendChild(
                    apiSection
                );

            });

        }

        // =====================================================
        // UPDATE HEALTH CARDS
        // =====================================================

        document.getElementById(
            "healthyApis"
        ).textContent = healthy;

        document.getElementById(
            "downApis"
        ).textContent = down;

        document.getElementById(
            "healthHealthy"
        ).textContent = healthy;

        document.getElementById(
            "healthDown"
        ).textContent = down;

        // =====================================================
        // HEALTH PERCENTAGE
        // =====================================================

        let healthPercentage = 0;

        if (apis.length > 0) {

            healthPercentage =
                Math.round(
                    (healthy / apis.length) * 100
                );

        }

        document.getElementById(
            "healthPercentage"
        ).textContent =
            healthPercentage + "%";

        // =====================================================
        // LOAD ACTIVE ALERTS
        // =====================================================

        try {

            const alertsResponse =
                await fetch("/apis/alerts");

            const alertsData =
                await alertsResponse.json();

            if (alertsData.success) {

                document.getElementById(
                    "activeAlerts"
                ).textContent =
                    alertsData.active_alerts;

            } else {

                document.getElementById(
                    "activeAlerts"
                ).textContent = 0;

            }

        } catch (error) {

            console.error(
                "Failed to load active alerts:",
                error
            );

            document.getElementById(
                "activeAlerts"
            ).textContent = 0;

        }

    } catch (error) {

        console.error(
            "Dashboard loading error:",
            error
        );

    }
}


// =========================================================
// LOAD DASHBOARD WHEN PAGE OPENS
// =========================================================

loadDashboard();


// =========================================================
// DELETE API
// =========================================================

async function deleteApi(apiId, button) {

    const confirmed = confirm(
        "Are you sure you want to delete this API?"
    );

    if (!confirmed) {
        return;
    }

    try {

        const response =
            await fetch(
                `/apis/delete/${apiId}`,
                {
                    method: "DELETE",
                    credentials: "same-origin"
                }
            );

        const data =
            await response.json();

        if (!response.ok || !data.success) {

            alert(
                data.message ||
                "Failed to delete API."
            );

            return;
        }

        // Remove card immediately
        const card =
            button.closest(".api-card");

        if (card) {
            card.remove();
        }

        // Update total API count
        const remainingCards =
            document.querySelectorAll(
                ".api-card"
            ).length;

        document.getElementById(
            "totalApis"
        ).textContent =
            remainingCards;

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


// =========================================================
// EDIT API
// =========================================================

async function editDashboardAPI(apiId) {

    try {

        const response =
            await fetch("/apis");

        const data =
            await response.json();

        if (!response.ok || !data.success) {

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

            alert("API not found.");

            return;
        }

        localStorage.setItem(
            "editAPI",
            JSON.stringify(api)
        );

        window.location.href =
            "/edit-api/" + apiId;

    } catch (error) {

        console.error(
            "Dashboard Edit API error:",
            error
        );

        alert(
            "Unable to load API details."
        );

    }
}