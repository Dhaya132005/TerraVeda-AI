/**
 * Client-side helpers for the 7-parameter Crop Prediction form.
 */

document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("crop-predict-form");
  const submitBtn = document.getElementById("predict-submit-btn");

  // One-click preset soil/climate profiles
  document.querySelectorAll("[data-preset-values]").forEach((btn) => {
    btn.addEventListener("click", () => {
      try {
        const values = JSON.parse(btn.getAttribute("data-preset-values") || "{}");
        Object.entries(values).forEach(([key, val]) => {
          const input = document.getElementById(`param_${key}`);
          if (input) {
            input.value = val;
            input.classList.remove("is-invalid");
            const errEl = document.getElementById(`err_${key}`);
            if (errEl) errEl.textContent = "";
          }
        });
      } catch (_err) {
        // Ignore malformed preset data
      }
    });
  });

  if (!form) return;

  // Lightweight live range validation on numeric fields
  const validateField = (input) => {
    const min = parseFloat(input.getAttribute("min"));
    const max = parseFloat(input.getAttribute("max"));
    const unit = input.getAttribute("data-unit") || "";
    const label = input.getAttribute("data-label") || "Value";
    const errEl = document.getElementById(`err_${input.name}`);
    const raw = input.value.trim();

    let message = "";
    if (!raw) {
      message = `${label} is required.`;
    } else {
      const num = Number(raw);
      if (!Number.isFinite(num)) {
        message = `${label} must be a valid number.`;
      } else if (num < min || num > max) {
        message = `${label} must be between ${min} and ${max} ${unit}.`;
      }
    }

    input.classList.toggle("is-invalid", Boolean(message));
    if (errEl) errEl.textContent = message;
    return !message;
  };

  form.querySelectorAll("input[type='number']").forEach((input) => {
    input.addEventListener("blur", () => validateField(input));
  });

  form.addEventListener("submit", (event) => {
    let allValid = true;
    form.querySelectorAll("input[type='number']").forEach((input) => {
      if (!validateField(input)) {
        allValid = false;
      }
    });

    if (!allValid) {
      event.preventDefault();
      return;
    }

    if (submitBtn) {
      submitBtn.disabled = true;
      submitBtn.textContent = "Analyzing Soil & Climate...";
    }
  });
});
