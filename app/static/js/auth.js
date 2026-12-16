/**
 * Client-side interaction helpers for Login, Registration, and Profile forms.
 */

document.addEventListener("DOMContentLoaded", () => {
  // Show / Hide password toggle buttons
  document.querySelectorAll("[data-toggle-password]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetId = btn.getAttribute("data-toggle-password");
      const input = document.getElementById(targetId);
      if (!input) return;

      const isHidden = input.type === "password";
      input.type = isHidden ? "text" : "password";
      btn.setAttribute("aria-pressed", String(isHidden));
      btn.setAttribute("aria-label", isHidden ? "Hide password" : "Show password");

      const eyeOpen = btn.querySelector("[data-eye-open]");
      const eyeClosed = btn.querySelector("[data-eye-closed]");
      if (eyeOpen && eyeClosed) {
        eyeOpen.style.display = isHidden ? "none" : "block";
        eyeClosed.style.display = isHidden ? "block" : "none";
      }
    });
  });

  // Live confirm-password matching feedback
  document.querySelectorAll("[data-match-source]").forEach((confirmInput) => {
    const sourceId = confirmInput.getAttribute("data-match-source");
    const hintId = confirmInput.getAttribute("data-match-hint");
    const sourceInput = document.getElementById(sourceId);
    const hintEl = hintId ? document.getElementById(hintId) : null;

    if (!sourceInput || !hintEl) return;

    const updateMatchState = () => {
      const val = confirmInput.value;
      if (!val) {
        hintEl.textContent = "";
        hintEl.classList.remove("is-match", "is-mismatch");
        return;
      }
      if (val === sourceInput.value) {
        hintEl.textContent = "Passwords match.";
        hintEl.classList.add("is-match");
        hintEl.classList.remove("is-mismatch");
      } else {
        hintEl.textContent = "Passwords do not match yet.";
        hintEl.classList.add("is-mismatch");
        hintEl.classList.remove("is-match");
      }
    };

    confirmInput.addEventListener("input", updateMatchState);
    sourceInput.addEventListener("input", updateMatchState);
  });

  // Dismissible flash banners
  document.querySelectorAll("[data-dismiss-flash]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const banner = btn.closest(".flash-banner");
      if (banner) banner.remove();
    });
  });
});
