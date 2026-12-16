/**
 * Botanical Luxury Chart.js scripts for the Farmer Dashboard.
 */

document.addEventListener("DOMContentLoaded", () => {
  const payloadEl = document.getElementById("dashboard-chart-payload");
  if (!payloadEl || typeof Chart === "undefined") return;

  let payload = null;
  try {
    payload = JSON.parse(payloadEl.textContent);
  } catch (_err) {
    return;
  }

  Chart.defaults.font.family = '"Plus Jakarta Sans", -apple-system, BlinkMacSystemFont, sans-serif';
  Chart.defaults.color = "#43564E";

  // 1. Recommended Crop Distribution Doughnut
  const distCanvas = document.getElementById("cropDistributionChart");
  if (distCanvas && payload.distribution && payload.distribution.labels.length > 0) {
    new Chart(distCanvas, {
      type: "doughnut",
      data: {
        labels: payload.distribution.labels,
        datasets: [
          {
            data: payload.distribution.counts,
            backgroundColor: [
              "#263A32",
              "#A8B5A0",
              "#C98F78",
              "#D8D1E8",
              "#D9B99B",
              "#5F7068",
            ],
            borderColor: "#FAF8F4",
            borderWidth: 2,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: "62%",
        plugins: {
          legend: {
            position: "bottom",
            labels: { boxWidth: 12, padding: 14 },
          },
        },
      },
    });
  }

  // 2. Soil N-P-K Trend Across Recent Analyses
  const trendCanvas = document.getElementById("nutrientTrendChart");
  if (trendCanvas && payload.trend && payload.trend.labels.length > 0) {
    new Chart(trendCanvas, {
      type: "line",
      data: {
        labels: payload.trend.labels,
        datasets: [
          {
            label: "Nitrogen (N)",
            data: payload.trend.N,
            borderColor: "#263A32",
            backgroundColor: "rgba(38, 58, 50, 0.12)",
            tension: 0.3,
            borderWidth: 2.2,
          },
          {
            label: "Phosphorus (P)",
            data: payload.trend.P,
            borderColor: "#C98F78",
            backgroundColor: "rgba(201, 143, 120, 0.12)",
            tension: 0.3,
            borderWidth: 2.2,
          },
          {
            label: "Potassium (K)",
            data: payload.trend.K,
            borderColor: "#7F9374",
            backgroundColor: "rgba(168, 181, 160, 0.16)",
            tension: 0.3,
            borderWidth: 2.2,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          y: {
            beginAtZero: true,
            grid: { color: "rgba(38, 58, 50, 0.08)" },
            title: { display: true, text: "kg / ha" },
          },
          x: {
            grid: { display: false },
          },
        },
        plugins: {
          legend: {
            position: "bottom",
            labels: { boxWidth: 12, padding: 14 },
          },
        },
      },
    });
  }
});
