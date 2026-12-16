/**
 * Core client-side interactions for navigation, reveal animations, and preview notices.
 */

document.addEventListener("DOMContentLoaded", () => {
  const navbar = document.querySelector(".navbar");
  const navToggle = document.getElementById("nav-toggle");
  const mobileMenu = document.getElementById("mobile-menu");

  // Sticky navbar elevation on scroll
  if (navbar) {
    const syncNavbarShadow = () => {
      navbar.classList.toggle("is-scrolled", window.scrollY > 12);
    };
    syncNavbarShadow();
    window.addEventListener("scroll", syncNavbarShadow, { passive: true });
  }

  // Mobile navigation drawer toggle
  if (navToggle && mobileMenu) {
    navToggle.addEventListener("click", () => {
      const isOpen = mobileMenu.classList.toggle("is-open");
      navToggle.setAttribute("aria-expanded", String(isOpen));
    });

    mobileMenu.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", () => {
        mobileMenu.classList.remove("is-open");
        navToggle.setAttribute("aria-expanded", "false");
      });
    });
  }

  // Subtle intersection reveal animation
  const revealItems = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window && revealItems.length > 0) {
    const observer = new IntersectionObserver(
      (entries, obs) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            obs.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.12 }
    );
    revealItems.forEach((el) => observer.observe(el));
  } else {
    revealItems.forEach((el) => el.classList.add("is-visible"));
  }

  // Stage-gated CTA preview toast (for auth/predict routes implemented in Stages 3-5)
  const toast = document.getElementById("stage-toast");
  const toastTitle = document.getElementById("stage-toast-title");
  const toastBody = document.getElementById("stage-toast-body");
  const toastClose = document.getElementById("stage-toast-close");
  let toastTimer = null;

  const showStageToast = (title, body) => {
    if (!toast || !toastTitle || !toastBody) return;
    toastTitle.textContent = title;
    toastBody.textContent = body;
    toast.classList.add("is-visible");
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(() => toast.classList.remove("is-visible"), 5000);
  };

  if (toastClose && toast) {
    toastClose.addEventListener("click", () => toast.classList.remove("is-visible"));
  }

  document.querySelectorAll("[data-stage-notice]").forEach((trigger) => {
    trigger.addEventListener("click", (event) => {
      event.preventDefault();
      const title = trigger.getAttribute("data-notice-title") || "Coming in Next Stage";
      const body =
        trigger.getAttribute("data-notice-body") ||
        "This module will be connected in the next development stage.";
      showStageToast(title, body);
    });
  });
});
