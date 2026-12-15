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

document.querySelectorAll('[data-opening-delay]').forEach(countdown => {
  const deadline = performance.now() + Number(countdown.dataset.openingDelay);
  const output = countdown.querySelector('[data-countdown-output]');

  function updateCountdown() {
    const remaining = Math.max(0, Math.ceil((deadline - performance.now()) / 1000));
    if (!remaining) {
      countdown.querySelector('[data-opening-label]').textContent = '예매 오픈';
      output.hidden = true;
      countdown.querySelector('time').hidden = true;
      document.querySelectorAll('[data-booking-locked]').forEach(button => { button.hidden = true; });
      document.querySelectorAll('[data-booking-open]').forEach(link => { link.hidden = false; });
      countdown.querySelector('[role="status"]').textContent = '듄: 파트 3 예매가 열렸습니다.';
      return;
    }
    const hours = Math.floor(remaining / 3600);
    const minutes = Math.floor(remaining / 60) % 60;
    const seconds = remaining % 60;
    output.textContent = [hours, minutes, seconds].map(value => String(value).padStart(2, '0')).join(':');
    window.setTimeout(updateCountdown, 250);
  }

  updateCountdown();
});
