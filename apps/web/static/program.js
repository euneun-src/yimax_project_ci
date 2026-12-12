const filters = document.querySelector(".filters");
const chart = document.querySelector(".chart");
const films = [...chart.querySelectorAll(".film")];
const arrows = [...chart.querySelectorAll(".chart-arrow")];
let active = films[0];

function updateChart() {
  const visible = films.filter((film) => !film.hidden);
  films.forEach((film) => film.classList.toggle("spotlight", film === active));
  chart.classList.toggle("alternate", visible.length > 1 && active !== visible[0]);
  arrows.forEach((arrow) => { arrow.hidden = visible.length < 2; });
}

filters.addEventListener("click", (event) => {
  const button = event.target.closest("[data-filter]");
  if (!button) return;
  for (const option of filters.querySelectorAll("button")) {
    option.setAttribute("aria-pressed", String(option === button));
  }
  for (const film of films) {
    film.hidden = button.dataset.filter !== "all" && film.dataset.status !== button.dataset.filter;
  }
  active = films.find((film) => !film.hidden);
  updateChart();
});

arrows.forEach((arrow) => arrow.addEventListener("click", () => {
  active = films.find((film) => film !== active && !film.hidden) || active;
  updateChart();
}));
updateChart();
