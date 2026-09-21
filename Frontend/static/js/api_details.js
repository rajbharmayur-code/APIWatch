console.log("API DETAILS JS LOADED");


/* =========================================================
   GET API ID FROM URL
========================================================= */

const pathParts = window.location.pathname.split("/");
const apiId = pathParts[pathParts.length - 1];

console.log("API ID:", apiId);


/* =========================================================
   STORE CURRENT API
========================================================= */

let currentAPI = null;


/* =========================================================
   LOAD API DETAILS
========================================================= */

async function loadApiDetails() {

    if (!apiId) {
        console.error("API ID not found.");
        return;
    }

    try {

        const response = await fetch("/apis");
        const data = await response.json();

        console.log("API DATA:", data);

        if (!response.ok || !data.success) {
            throw new Error(
                data.message || "Failed to load APIs."
            );
        }

        const apis = data.apis || [];

        const api = apis.find(
            item => Number(item.api_id) === Number(apiId)
        );

        if (!api) {

            console.error("API not found.");

            const nameElement =
                document.getElementById("apiName");

            if (nameElement) {
                nameElement.textContent = "API Not Found";
            }

            return;
        }

        currentAPI = api;


        /* =====================================================
           API BASIC INFORMATION
        ===================================================== */

        const nameElement =
            document.getElementById("apiName");

        const urlElement =
            document.getElementById("apiUrl");

        if (nameElement) {
            nameElement.textContent =
                api.api_name || "Unnamed API";
        }

        if (urlElement) {
            urlElement.textContent =
                api.url || "No URL";
        }


        /* =====================================================
           API CONFIGURATION
        ===================================================== */

        const methodElement =
            document.getElementById("apiMethod");

        const expectedStatusElement =
            document.getElementById("apiExpectedStatus");

        const intervalElement =
            document.getElementById("apiInterval");

        const monitoringElement =
            document.getElementById("apiMonitoringStatus");


        if (methodElement) {
            methodElement.textContent =
                api.method || "GET";
        }

        if (expectedStatusElement) {
            expectedStatusElement.textContent =
                api.expected_status ?? "200";
        }

        if (intervalElement) {
            intervalElement.textContent =
                `${api.interval_seconds ?? 300} seconds`;
        }


        /* =====================================================
           MONITORING STATUS
        ===================================================== */

        const isActive =
            Number(api.is_active) === 1;

        if (monitoringElement) {

            monitoringElement.textContent =
                isActive ? "Active" : "Inactive";

            monitoringElement.classList.remove(
                "active",
                "inactive"
            );

            monitoringElement.classList.add(
                isActive ? "active" : "inactive"
            );
        }


        /* =====================================================
           HEALTH STATUS
        ===================================================== */

        updateHealthStatus(api);


        /* =====================================================
           LOAD STATISTICS AND HISTORY
        ===================================================== */

        await Promise.all([
            loadStatistics(),
            loadCheckHistory()
        ]);

    } catch (error) {

        console.error(
            "Error loading API details:",
            error
        );

        const nameElement =
            document.getElementById("apiName");

        if (nameElement) {
            nameElement.textContent =
                "Unable to load API";
        }
    }
}


/* =========================================================
   UPDATE HEALTH STATUS
========================================================= */

function updateHealthStatus(api) {

    const statusElement =
        document.getElementById("apiStatus");

    if (!statusElement) {
        return;
    }

    statusElement.classList.remove(
        "status-up",
        "status-down",
        "status-unknown"
    );

    const healthStatus =
        String(api.health_status || "")
            .toUpperCase();


    if (healthStatus === "UP") {

        statusElement.textContent = "UP";

        statusElement.classList.add(
            "status-up"
        );

    } else if (healthStatus === "DOWN") {

        statusElement.textContent = "DOWN";

        statusElement.classList.add(
            "status-down"
        );

    } else if (
        Number(api.is_active) === 0
    ) {

        statusElement.textContent =
            "Monitoring Inactive";

        statusElement.classList.add(
            "status-unknown"
        );

    } else {

        statusElement.textContent =
            "Checking...";

        statusElement.classList.add(
            "status-unknown"
        );
    }
}


/* =========================================================
   LOAD STATISTICS
========================================================= */

async function loadStatistics() {

    try {

        const response =
            await fetch(
                `/apis/statistics/${apiId}`
            );

        const data =
            await response.json();

        console.log(
            "STATISTICS DATA:",
            data
        );

        if (!response.ok || !data.success) {
            throw new Error(
                data.message ||
                "Failed to load statistics."
            );
        }

        const statistics =
            data.statistics || {};


        setText(
            "totalChecks",
            statistics.total_checks ?? 0
        );

        setText(
            "successfulChecks",
            statistics.successful_checks ?? 0
        );

        setText(
            "failedChecks",
            statistics.failed_checks ?? 0
        );

        setText(
            "uptimePercentage",
            `${Number(
                statistics.uptime_percentage ?? 0
            ).toFixed(2)}%`
        );

        setText(
            "downtimePercentage",
            `${Number(
                statistics.downtime_percentage ?? 0
            ).toFixed(2)}%`
        );

        setText(
            "averageResponse",
            `${Number(
                statistics.average_response_time ?? 0
            ).toFixed(2)} ms`
        );

        setText(
            "minimumResponse",
            `${Number(
                statistics.minimum_response_time ?? 0
            ).toFixed(2)} ms`
        );

        setText(
            "maximumResponse",
            `${Number(
                statistics.maximum_response_time ?? 0
            ).toFixed(2)} ms`
        );

    } catch (error) {

        console.error(
            "Error loading statistics:",
            error
        );
    }
}


/* =========================================================
   LOAD CHECK HISTORY
========================================================= */

async function loadCheckHistory() {

    const historyElement =
        document.getElementById("checkHistory");

    if (!historyElement) {
        return;
    }

    try {

        const response =
            await fetch(
                `/apis/check-history/${apiId}`
            );

        const data =
            await response.json();

        console.log(
            "CHECK HISTORY DATA:",
            data
        );

        if (!response.ok || !data.success) {
            throw new Error(
                data.message ||
                "Failed to load check history."
            );
        }

        const checks =
            data.checks || [];


        if (checks.length === 0) {

            historyElement.innerHTML = `
                <tr>
                    <td colspan="5">
                        No monitoring checks available yet.
                    </td>
                </tr>
            `;

            return;
        }


        const recentChecks =
            checks.slice(0, 10);

        historyElement.innerHTML = "";


        recentChecks.forEach(check => {

            const row =
                document.createElement("tr");

            const status =
                String(
                    check.status || "UNKNOWN"
                ).toUpperCase();


            const statusClass =
                status === "UP"
                    ? "up"
                    : status === "DOWN"
                        ? "down"
                        : "unknown";


            const time =
                formatDateTime(
                    check.checked_at
                );


            const responseTime =
                check.response_time !== null &&
                check.response_time !== undefined
                    ? `${Number(
                        check.response_time
                    ).toFixed(2)} ms`
                    : "—";


            const statusCode =
                check.status_code !== null &&
                check.status_code !== undefined
                    ? check.status_code
                    : "—";


            const errorMessage =
                check.error_message
                    ? escapeHtml(
                        check.error_message
                    )
                    : "—";


            row.innerHTML = `
                <td>
                    ${escapeHtml(time)}
                </td>

                <td>
                    <span class="history-status ${statusClass}">
                        <span class="status-indicator"></span>
                        ${escapeHtml(status)}
                    </span>
                </td>

                <td>
                    ${escapeHtml(String(statusCode))}
                </td>

                <td>
                    ${escapeHtml(responseTime)}
                </td>

                <td>
                    ${errorMessage}
                </td>
            `;


            historyElement.appendChild(row);
        });

    } catch (error) {

        console.error(
            "Error loading check history:",
            error
        );

        historyElement.innerHTML = `
            <tr>
                <td colspan="5">
                    Unable to load check history.
                </td>
            </tr>
        `;
    }
}


/* =========================================================
   CHECK API NOW
========================================================= */

async function checkAPI() {

    const button =
        document.getElementById("checkNowButton");


    if (button) {

        button.disabled = true;

        button.textContent =
            "Checking...";
    }


    try {

        const response =
            await fetch(
                `/apis/check/${apiId}`
            );

        const data =
            await response.json();


        console.log(
            "MANUAL CHECK RESPONSE:",
            data
        );


        if (!response.ok || !data.success) {

            alert(
                data.message ||
                "API health check failed."
            );

            return;
        }


        await loadApiDetails();


        alert(
            `API check completed: ${
                data.status ||
                "Check finished"
            }`
        );


    } catch (error) {

        console.error(
            "Manual API check error:",
            error
        );

        alert(
            "Unable to connect to the server."
        );


    } finally {

        if (button) {

            button.disabled = false;

            button.textContent =
                "▶ Check Now";
        }
    }
}


/* =========================================================
   EDIT CURRENT API
========================================================= */

function editCurrentAPI() {

    if (!apiId) {

        alert(
            "API ID not found."
        );

        return;
    }


    if (currentAPI) {

        localStorage.setItem(
            "editAPI",
            JSON.stringify(currentAPI)
        );
    }


    window.location.href =
        "/edit-api/" + apiId;
}


/* =========================================================
   BACK TO API MANAGEMENT
========================================================= */

function goBackToAPIs() {

    window.location.href =
        "/dashboard/apis";
}


/* =========================================================
   AI ANALYZE
========================================================= */
async function analyzeWithAI() {

    const button =
        document.querySelector(".ai-analyze-btn");

    const aiSection =
        document.getElementById(
            "aiAnalysisSection"
        );

    const aiContent =
        document.getElementById(
            "aiAnalysisContent"
        );


    if (!apiId) {

        alert(
            "API ID not found."
        );

        return;
    }


    if (!aiSection || !aiContent) {

        alert(
            "AI analysis panel not found."
        );

        return;
    }


    if (button) {

        button.disabled = true;

        button.textContent =
            "🤖 Analyzing...";
    }


    aiSection.style.display =
        "block";


    aiContent.innerHTML = `
        <div class="ai-loading">

            <div class="ai-loading-icon">
                🤖
            </div>

            <p>
                Analyzing API health and performance...
            </p>

            <span>
                Gemini is analyzing the monitoring data.
                This may take a few seconds.
            </span>

        </div>
    `;


    try {

        /* =================================================
           START BACKGROUND GEMINI ANALYSIS
        ================================================= */

        const response =
            await fetch(
                `/ai/analyze/${apiId}`
            );


        const data =
            await response.json();


        console.log(
            "AI ANALYSIS START RESPONSE:",
            data
        );


        if (!response.ok || !data.success) {

            throw new Error(
                data.message ||
                data.error ||
                "AI analysis could not be started."
            );
        }


        const interactionId =
            data.interaction_id;


        if (!interactionId) {

            throw new Error(
                "Gemini did not return an interaction ID."
            );
        }


        /* =================================================
           POLL GEMINI STATUS
        ================================================= */

        let completed = false;

        let attempts = 0;

        const maxAttempts = 40;


        while (
            !completed &&
            attempts < maxAttempts
        ) {

            attempts++;


            console.log(
                `Checking AI status: ${attempts}/${maxAttempts}`
            );


            await new Promise(
                resolve =>
                    setTimeout(
                        resolve,
                        3000
                    )
            );


            const statusResponse =
                await fetch(
                    `/ai/analyze/status/${encodeURIComponent(
                        interactionId
                    )}`
                );


            const statusData =
                await statusResponse.json();


            console.log(
                "AI STATUS RESPONSE:",
                statusData
            );


            /* =============================================
               GEMINI QUOTA / RATE LIMIT
            ============================================= */

            const errorMessage =
                String(
                    statusData.error ||
                    statusData.message ||
                    ""
                );


            const lowerError =
                errorMessage.toLowerCase();


           if (
    statusData.status === "failed" &&
    (
        errorMessage.includes("429") ||
        errorMessage.includes("500") ||
        lowerError.includes("too_many_requests") ||
        lowerError.includes("quota") ||
        lowerError.includes("rate limit") ||
        lowerError.includes("too many requests") ||
        lowerError.includes("high demand") ||
        lowerError.includes("api_error")
    )
) {

                aiContent.innerHTML = `
                    <div class="ai-error">

                        <div class="ai-error-icon">
                            ⚠️
                        </div>

                        <h3>
                            Gemini AI Temporarily Unavailable
                        </h3>

                        <p>
                            Gemini AI has temporarily reached
                            its API request limit.
                        </p>

                        <p>
                            Please wait a few minutes and
                            try again.
                        </p>

                        <button
                            type="button"
                            class="ai-retry-btn"
                            onclick="analyzeWithAI()">

                            🔄 Try Again

                        </button>

                    </div>
                `;


                aiSection.scrollIntoView({
                    behavior: "smooth",
                    block: "start"
                });


                completed = true;

                break;
            }


            /* =============================================
               OTHER FAILED STATUS
            ============================================= */

            if (
                statusData.status === "failed"
            ) {

                throw new Error(
                    statusData.message ||
                    statusData.error ||
                    "Gemini analysis failed."
                );
            }


            /* =============================================
               COMPLETED
            ============================================= */

            if (
                statusResponse.ok &&
                statusData.success &&
                statusData.status === "completed"
            ) {

                if (!statusData.analysis) {

                    throw new Error(
                        "Gemini completed without returning an analysis."
                    );
                }


                aiContent.innerHTML =
                    formatAIAnalysis(
                        statusData.analysis
                    );


                aiSection.scrollIntoView({
                    behavior: "smooth",
                    block: "start"
                });


                completed = true;

                break;
            }


            /* =============================================
               STILL PROCESSING
            ============================================= */

            aiContent.innerHTML = `
                <div class="ai-loading">

                    <div class="ai-loading-icon">
                        🤖
                    </div>

                    <p>
                        Gemini is analyzing your API...
                    </p>

                    <span>
                        Analysis is still processing.
                        Please wait...
                    </span>

                </div>
            `;
        }


        /* =================================================
           TIMEOUT
        ================================================= */

        if (!completed) {
    aiContent.innerHTML = `
        <div class="ai-processing">
            <strong>🤖 AI analysis is still processing.</strong>
            <p>
                Gemini is taking longer than expected.
                You can wait and check again later.
            </p>
        </div>
    `;

    console.log(
        "AI analysis is still processing. Interaction ID:",
        interactionId
    );
}


    } catch (error) {

        console.error(
            "AI analysis error:",
            error
        );


        aiContent.innerHTML = `
            <div class="ai-error">

                <div class="ai-error-icon">
                    ⚠️
                </div>

                <h3>
                    AI Analysis Unavailable
                </h3>

                <p>
                    ${escapeHtml(
                        error.message ||
                        "Unable to generate AI analysis."
                    )}
                </p>

                <button
                    type="button"
                    class="ai-retry-btn"
                    onclick="analyzeWithAI()">

                    🔄 Try Again

                </button>

            </div>
        `;


        aiSection.scrollIntoView({
            behavior: "smooth",
            block: "start"
        });


    } finally {

        if (button) {

            button.disabled = false;

            button.textContent =
                "🤖 AI Analyze";
        }
    }
}


/* =========================================================
   FORMAT AI ANALYSIS
========================================================= */

function formatAIAnalysis(text) {

    if (!text) {

        return `
            <div class="ai-empty">
                No AI analysis was returned.
            </div>
        `;
    }


    /*
       Escape HTML first so Gemini's response
       cannot directly inject HTML/JavaScript.
    */

    let safeText =
        escapeHtml(text);


    /*
       Remove Markdown escape characters.
    */

    safeText =
        safeText.replace(/\\([\\`*_[\]])/g, "$1");


    /*
       Convert Markdown horizontal rules.
    */

    safeText =
        safeText.replace(
            /^\s*[-*_]{3,}\s*$/gm,
            "<hr>"
        );


    /*
       Convert headings.
    */

    safeText =
        safeText.replace(
            /^### (.*?)$/gm,
            "<h4>$1</h4>"
        );

    safeText =
        safeText.replace(
            /^## (.*?)$/gm,
            "<h3>$1</h3>"
        );

    safeText =
        safeText.replace(
            /^# (.*?)$/gm,
            "<h2>$1</h2>"
        );


    /*
       Convert bold text.
    */

    safeText =
        safeText.replace(
            /\*\*(.*?)\*\*/g,
            "<strong>$1</strong>"
        );


    /*
       Convert italic text.
    */

    safeText =
        safeText.replace(
            /(?<!\*)\*([^*\n]+)\*(?!\*)/g,
            "<em>$1</em>"
        );


    /*
       Convert inline code.
    */

    safeText =
        safeText.replace(
            /`([^`]+)`/g,
            "<code>$1</code>"
        );


    /*
       Convert Markdown links.
    */

    safeText =
        safeText.replace(
            /\[([^\]]+)\]\((https?:\/\/[^)]+)\)/g,
            '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>'
        );


    /*
       Convert lines into HTML.
    */

    const lines =
        safeText.split("\n");

    let html = "";

    let inList = false;
    let inOrderedList = false;


    lines.forEach(function(line) {

        const trimmed =
            line.trim();


        /*
           Empty line
        */

        if (trimmed === "") {

            if (inList) {

                html += "</ul>";

                inList = false;
            }

            if (inOrderedList) {

                html += "</ol>";

                inOrderedList = false;
            }

            return;
        }


        /*
           Bullet point
        */

        if (
            trimmed.startsWith("- ") ||
            trimmed.startsWith("* ")
        ) {

            if (inOrderedList) {

                html += "</ol>";

                inOrderedList = false;
            }


            if (!inList) {

                html += "<ul>";

                inList = true;
            }


            html += `
                <li>
                    ${trimmed.substring(2)}
                </li>
            `;

            return;
        }


        /*
           Numbered list
        */

        const numberedMatch =
            trimmed.match(
                /^\d+[.)]\s+(.*)$/
            );


        if (numberedMatch) {

            if (inList) {

                html += "</ul>";

                inList = false;
            }


            if (!inOrderedList) {

                html += "<ol>";

                inOrderedList = true;
            }


            html += `
                <li>
                    ${numberedMatch[1]}
                </li>
            `;

            return;
        }


        /*
           Close lists before normal text.
        */

        if (inList) {

            html += "</ul>";

            inList = false;
        }


        if (inOrderedList) {

            html += "</ol>";

            inOrderedList = false;
        }


        /*
           Preserve generated heading and HR elements.
        */

        if (
            trimmed.startsWith("<h2>") ||
            trimmed.startsWith("<h3>") ||
            trimmed.startsWith("<h4>") ||
            trimmed === "<hr>"
        ) {

            html += trimmed;

            return;
        }


        /*
           Normal paragraph.
        */

        html += `
            <p>
                ${trimmed}
            </p>
        `;
    });


    /*
       Close any remaining lists.
    */

    if (inList) {

        html += "</ul>";
    }


    if (inOrderedList) {

        html += "</ol>";
    }


    return `
        <div class="ai-analysis-result">
            ${html}
        </div>
    `;
}


/* =========================================================
   SET TEXT HELPER
========================================================= */

function setText(elementId, value) {

    const element =
        document.getElementById(
            elementId
        );

    if (element) {

        element.textContent =
            value;
    }
}


/* =========================================================
   FORMAT DATE/TIME
========================================================= */

function formatDateTime(value) {

    if (!value) {
        return "—";
    }


    const date =
        new Date(value);


    if (Number.isNaN(date.getTime())) {

        return String(value);
    }


    return date.toLocaleString();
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
   INITIAL LOAD
========================================================= */

document.addEventListener(
    "DOMContentLoaded",
    () => {
        loadApiDetails();
    }
);

