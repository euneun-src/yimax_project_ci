const map = document.querySelector("#map");
const nextSeat = document.querySelector("#next-seat");
const confirmSeat = document.querySelector("#confirm");
const seatStep = document.querySelector("#seat-step");
const reviewStep = document.querySelector("#review-step");

document.querySelector("#expand").onclick = () => map.showModal();
document.querySelector("#close").onclick = () => map.close();
if (map.hasAttribute("data-reopen")) map.showModal();

map.addEventListener("change", (event) => {
  if (event.target.name !== "seat") return;
  const label = event.target.nextElementSibling.textContent;
  nextSeat.disabled = false;
  document.querySelector("#review-seat").textContent = label;
  document.querySelector("#seat-summary").textContent = "일반 1명 · " + label;
});

nextSeat.onclick = () => {
  seatStep.hidden = true;
  nextSeat.hidden = true;
  reviewStep.hidden = false;
  confirmSeat.hidden = false;
  confirmSeat.focus();
};

document.querySelector("#edit-seat").onclick = () => {
  reviewStep.hidden = true;
  confirmSeat.hidden = true;
  seatStep.hidden = false;
  nextSeat.hidden = false;
  map.querySelector('input[name="seat"]:checked').focus();
};

map.querySelector("form").addEventListener("submit", (event) => {
  if (confirmSeat.hidden) {
    event.preventDefault();
    return;
  }
  confirmSeat.disabled = true;
});

const strip = document.querySelector(".time-strip");
const liveTime = strip.querySelector('[aria-pressed="true"]');
new ResizeObserver(() => {
  strip.scrollLeft = liveTime.offsetLeft - (strip.clientWidth - liveTime.offsetWidth) / 2;
}).observe(strip);

const viewport = document.querySelector(".plan-scroll");
map.addEventListener("toggle", () => {
  if (map.open && !map.querySelector("input:checked")) {
    viewport.scrollLeft = (viewport.scrollWidth - viewport.clientWidth) / 2;
  }
});
