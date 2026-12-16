/**
 * Botanical Luxury Chart.js visualizations for the Crop Prediction Result page.
 */

document.addEventListener("DOMContentLoaded", () => {
  const payloadEl = document.getElementById("chart-payload");
  if (!payloadEl || typeof Chart === "undefined") return;

  let payload = null;
  try {
    payload = JSON.parse(payloadEl.textContent);
  } catch (_err) {
    return;
  }

  Chart.defaults.font.family = '"Plus Jakarta Sans", -apple-system, BlinkMacSystemFont, sans-serif';
  Chart.defaults.color = "#43564E";

  // 1. Soil & Climate Radar Comparison Chart
  const radarCanvas = document.getElementById("soilRadarChart");
  if (radarCanvas && payload.radar) {
    const rawDetails = payload.radar.details || [];
    new Chart(radarCanvas, {
      type: "radar",
      data: {
        labels: payload.radar.labels,
        datasets: [
          {
            label: "Your Field Readings",
            data: payload.radar.user,
            borderColor: "#C98F78",
            backgroundColor: "rgba(201, 143, 120, 0.22)",
            pointBackgroundColor: "#C98F78",
            pointBorderColor: "#FAF8F4",
            borderWidth: 2.2,
          },
          {
            label: "Crop Dataset Mean",
            data: payload.radar.ideal,
            borderColor: "#263A32",
            backgroundColor: "rgba(168, 181, 160, 0.24)",
            pointBackgroundColor: "#263A32",
            pointBorderColor: "#FAF8F4",
            borderDash: [5, 4],
            borderWidth: 2,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          r: {
            min: 0,
            max: 100,
            ticks: { display: false, stepSize: 25 },
            grid: { color: "rgba(38, 58, 50, 0.1)" },
            angleLines: { color: "rgba(38, 58, 50, 0.1)" },
            pointLabels: {
              color: "#263A32",
              font: { size: 11, weight: "600" },
            },
          },
        },
        plugins: {
          legend: {
            position: "bottom",
            labels: { boxWidth: 12, padding: 16 },
          },
          tooltip: {
            callbacks: {
              label(ctx) {
                const detail = rawDetails[ctx.dataIndex];
                if (!detail) return `${ctx.dataset.label}: ${ctx.raw}%`;
                if (ctx.datasetIndex === 0) {
                  return `Your Input: ${detail.user} ${detail.unit}`;
                }
                return `Crop Mean: ${detail.ideal_mean} ${detail.unit} (Core: ${detail.ideal_range})`;
              },
            },
          },
        },
      },
    });
  }

  // 2. Random Forest Class Probability Bar Chart
  const probCanvas = document.getElementById("probabilityBarChart");
  if (probCanvas && payload.probabilities) {
    new Chart(probCanvas, {
      type: "bar",
      data: {
        labels: payload.probabilities.labels,
        datasets: [
          {
            label: "Model Confidence (%)",
            data: payload.probabilities.scores,
            backgroundColor: ["#263A32", "#A8B5A0", "#D8D1E8", "#D9B99B"],
            borderRadius: 8,
            barThickness: 26,
          },
        ],
      },
      options: {
        indexAxis: "y",
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          x: {
            min: 0,
            max: 100,
            grid: { color: "rgba(38, 58, 50, 0.08)" },
            ticks: {
              callback: (val) => `${val}%`,
            },
          },
          y: {
            grid: { display: false },
            ticks: { color: "#263A32", font: { weight: "600" } },
          },
        },
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: (ctx) => `Probability: ${ctx.raw}%`,
            },
          },
        },
      },
    });
  }
});
