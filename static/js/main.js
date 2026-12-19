// Shared navigation, alerts, and authentication form helpers

document.addEventListener("DOMContentLoaded", () => {
    // 1. Mobile sidebar toggle
    const menuToggle = document.getElementById("menuToggle");
    const sidebar = document.getElementById("sidebar");
    if (menuToggle && sidebar) {
        menuToggle.addEventListener("click", () => {
            sidebar.classList.toggle("open");
        });
    }

    // 2. Dismissible alert banners
    document.querySelectorAll(".alert-close").forEach((btn) => {
        btn.addEventListener("click", () => {
            const alertBox = btn.closest(".alert");
            if (alertBox) {
                alertBox.remove();
            }
        });
    });

    // 3. Password visibility toggle
    document.querySelectorAll(".toggle-password").forEach((btn) => {
        btn.addEventListener("click", () => {
            const targetId = btn.getAttribute("data-target");
            const input = document.getElementById(targetId);
            if (!input) return;
            const isPassword = input.type === "password";
            input.type = isPassword ? "text" : "password";
            btn.textContent = isPassword ? "Hide" : "Show";
        });
    });

    // 4. Registration live password match & strength hint
    const regForm = document.getElementById("registerForm");
    const passwordInput = document.getElementById("password");
    const confirmInput = document.getElementById("confirm_password");
    const matchStatus = document.getElementById("passwordMatchStatus");

    if (regForm && passwordInput && confirmInput && matchStatus) {
        const updateMatchStatus = () => {
            const pw = passwordInput.value;
            const confirmPw = confirmInput.value;
            if (!confirmPw) {
                matchStatus.textContent = "";
                matchStatus.className = "validation-status";
                return;
            }
            if (pw === confirmPw) {
                matchStatus.textContent = "Passwords match.";
                matchStatus.className = "validation-status valid";
            } else {
                matchStatus.textContent = "Passwords do not match.";
                matchStatus.className = "validation-status invalid";
            }
        };

        passwordInput.addEventListener("input", updateMatchStatus);
        confirmInput.addEventListener("input", updateMatchStatus);
    }
});
