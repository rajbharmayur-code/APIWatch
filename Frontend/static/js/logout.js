/* =========================================================
   APIWATCH USER SESSION & LOGOUT
   ========================================================= */

document.addEventListener("DOMContentLoaded", async function () {

    const userName = document.getElementById("userName");
    const userEmail = document.getElementById("userEmail");
    const userInitial = document.getElementById("userInitial");
    const logoutButton = document.getElementById("logoutButton");


    // ---------------------------------------------------------
    // LOAD CURRENT USER
    // ---------------------------------------------------------

    try {

        const response = await fetch("/auth/me", {
            method: "GET",
            credentials: "same-origin"
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            window.location.replace("/login");
            return;
        }

        const user = data.user;

        if (userName) {
            userName.textContent = user.name || "User";
        }

        if (userEmail) {
            userEmail.textContent = user.email || "";
        }

        if (userInitial && user.name) {
            userInitial.textContent =
                user.name.charAt(0).toUpperCase();
        }

    } catch (error) {

        console.error("User loading error:", error);

    }


    // ---------------------------------------------------------
    // LOGOUT
    // ---------------------------------------------------------

    if (logoutButton) {

        logoutButton.addEventListener("click", async function () {

            const confirmed = confirm(
                "Are you sure you want to logout?"
            );

            if (!confirmed) {
                return;
            }

            try {

                logoutButton.disabled = true;
                logoutButton.textContent = "Logging out...";

                const response = await fetch("/auth/logout", {
                    method: "POST",
                    credentials: "same-origin"
                });

                const data = await response.json();

                if (!response.ok || !data.success) {

                    alert(data.message || "Logout failed.");

                    logoutButton.disabled = false;
                    logoutButton.innerHTML =
                        "<span>↪</span> Logout";

                    return;
                }

                // Prevent returning to protected pages
                // through normal browser history.
                window.location.replace("/login");

            } catch (error) {

                console.error("Logout error:", error);

                alert("Unable to connect to the server.");

                logoutButton.disabled = false;
                logoutButton.innerHTML =
                    "<span>↪</span> Logout";
            }

        });

    }

});
/* =========================================================
   PREVENT RETURN TO PROTECTED PAGE AFTER LOGOUT
========================================================= */

window.addEventListener("pageshow", function (event) {

    if (event.persisted) {
        window.location.replace("/login");
    }

});