document.getElementById("registerForm").addEventListener("submit", async function(event) {

    event.preventDefault();

    const name = document.getElementById("name").value.trim();
    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value;
    const confirmPassword = document.getElementById("confirmPassword").value;

    const message = document.getElementById("message");


    // Password length check
    if (password.length < 8) {

        message.innerText = "Password must be at least 8 characters long.";
        message.style.color = "red";

        return;
    }


    // Confirm password check
    if (password !== confirmPassword) {

        message.innerText = "Passwords do not match.";
        message.style.color = "red";

        return;
    }


    try {

        const response = await fetch("/auth/register", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                name: name,
                email: email,
                password: password
            })

        });


        const data = await response.json();

        message.innerText = data.message;


        if (response.ok) {

            message.style.color = "green";

            document.getElementById("registerForm").reset();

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

function setupPasswordToggle(inputId, buttonId) {

    const input = document.getElementById(inputId);
    const button = document.getElementById(buttonId);


    button.addEventListener("click", function() {

        if (input.type === "password") {

            input.type = "text";

            button.innerText = "🙈";
            button.setAttribute("aria-label", "Hide password");

        } else {

            input.type = "password";

            button.innerText = "👁️";
            button.setAttribute("aria-label", "Show password");

        }

    });

}


/* Password */
setupPasswordToggle(
    "password",
    "passwordToggle"
);


/* Confirm Password */
setupPasswordToggle(
    "confirmPassword",
    "confirmPasswordToggle"
);