/* =========================================================
   APIWATCH LOGIN
   ========================================================= */

document.getElementById("loginForm").addEventListener("submit", async function(event) {

    event.preventDefault();

    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value;

    const message = document.getElementById("message");


    try {

        const response = await fetch("/auth/login", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                email: email,
                password: password
            })

        });


        const data = await response.json();

        message.innerText = data.message;


        if (response.ok) {

            message.style.color = "green";

            /*
             * Replace login page instead of adding
             * another browser history entry.
             */
            window.location.replace("/dashboard");

        } else {

            message.style.color = "red";

        }


    } catch (error) {

        message.innerText =
            "Unable to connect to APIWatch server.";

        message.style.color = "red";

        console.error(error);

    }

});



/* =========================================================
   SHOW / HIDE PASSWORD
========================================================= */

const passwordInput = document.getElementById("password");
const passwordToggle = document.getElementById("passwordToggle");


if (passwordInput && passwordToggle) {

    passwordToggle.addEventListener("click", function() {

        if (passwordInput.type === "password") {

            passwordInput.type = "text";

            passwordToggle.innerText = "🙈";
            passwordToggle.setAttribute(
                "aria-label",
                "Hide password"
            );

        } else {

            passwordInput.type = "password";

            passwordToggle.innerText = "👁️";
            passwordToggle.setAttribute(
                "aria-label",
                "Show password"
            );

        }

    });

}