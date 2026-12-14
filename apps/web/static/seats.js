const map = document.querySelector("#map");
const nextSeat = document.querySelector("#next-seat");
const checkout = document.querySelector("#checkout");
const preview = document.querySelector("#expand");
const summary = document.querySelector("#seat-summary");
const badge = document.querySelector("#selected-place");
let selected = null;

function updateSummary(input) {
  nextSeat.disabled = !input;
  summary.textContent = "일반 1명 · " + (input ? input.nextElementSibling.textContent : "좌석 미선택");
}

preview.onclick = () => {
  map.showModal();
  if (selected) selected.focus();
};
document.querySelector("#close").onclick = () => map.close();
map.addEventListener("change", event => {
  if (event.target.name === "seat") updateSummary(event.target);
});

// Closing without completing an edit must not change the seat submitted for payment.
function restoreSelection() {
  const draft = map.querySelector("input:checked");
  if (draft) draft.checked = false;
  if (selected) selected.checked = true;
  updateSummary(selected);
}
map.addEventListener("close", restoreSelection);

nextSeat.onclick = () => {
  const draft = map.querySelector("input:checked");
  if (!draft) return;
  selected = draft;
  const label = selected.nextElementSibling.textContent;
  map.close();
  document.querySelector("#admission-options").hidden = true;
  document.querySelector("#guest-review").hidden = false;
  document.querySelector("#seat-prompt").textContent = "선택하신 좌석 정보입니다.";
  document.querySelector("#seat-action").textContent = "변경";
  preview.setAttribute("aria-label", label + " 좌석 변경");
  badge.textContent = label;
  badge.hidden = false;
  preview.querySelector(".chosen")?.classList.remove("chosen");
  preview.querySelector('[data-place="' + selected.value + '"]').classList.add("chosen");
  checkout.hidden = false;
  const page = document.querySelector(".admission");
  page.classList.add("reviewing");
  requestAnimationFrame(() => {
    document.querySelector("#confirm").focus({preventScroll:true});
    page.scrollTo({
      top: page.scrollHeight,
      behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth"
    });
  });
};

const payment = document.querySelector("#payment-review");
const submitPayment = document.querySelector("#payment-submit");
document.querySelector("#confirm").onclick = () => {
  if (map.open || !selected?.checked) return;
  document.querySelector("#payment-seat").textContent = badge.textContent;
  payment.showModal();
};
document.querySelector("#payment-back").onclick = () => payment.close();

checkout.addEventListener("submit", event => {
  if (!payment.open || event.submitter !== submitPayment || submitPayment.disabled || !selected?.checked) {
    event.preventDefault();
    return;
  }
  submitPayment.disabled = true;
});
window.addEventListener("pageshow", () => {
  if (payment.open) payment.close();
  submitPayment.disabled = false;
  restoreSelection();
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

if (map.hasAttribute("data-reopen")) map.showModal();
