const filters = document.querySelector(".filters");
const chart = document.querySelector(".chart");
const films = [...chart.querySelectorAll(".film")];
const arrows = [...chart.querySelectorAll(".chart-arrow")];
const lineup = chart.querySelector(".lineup");
let active = films[0];

function updateChart() {
  const visible = films.filter((film) => !film.hidden);
  films.forEach((film) => film.classList.toggle("spotlight", film === active));
  const activeIndex = visible.indexOf(active);
  const hasNeighbors = visible.length > 1;
  const firstIndex = hasNeighbors ? (activeIndex + visible.length - 1) % visible.length : 0;
  for (const [index, film] of visible.entries()) {
    const order = (index - firstIndex + visible.length) % visible.length;
    film.style.order = order;
    film.inert = order > 2;
  }
  lineup.style.setProperty("--active-index", hasNeighbors ? 1 : 0);
  arrows.forEach((arrow) => { arrow.hidden = visible.length < 2; });
}

filters.addEventListener("click", (event) => {
  const button = event.target.closest("[data-filter]");
  if (!button) return;
  for (const option of filters.querySelectorAll("[data-filter]")) {
    option.setAttribute("aria-pressed", String(option === button));
  }
  for (const film of films) {
    film.hidden = button.dataset.filter !== "all" && film.dataset.status !== button.dataset.filter;
  }
  active = films.find((film) => !film.hidden);
  updateChart();
});

arrows.forEach((arrow) => arrow.addEventListener("click", () => {
  const visible = films.filter((film) => !film.hidden);
  const direction = arrow.classList.contains("next") ? 1 : -1;
  active = visible[(visible.indexOf(active) + direction + visible.length) % visible.length];
  updateChart();
}));
updateChart();
