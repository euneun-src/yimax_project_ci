(() => {
  const reel = document.querySelector('.reel');
  const films = [...reel.querySelectorAll('.reel-film')];
  const slot = document.querySelector('#screen-slot');
  const initial = Number(reel.dataset.selected);
  let current = initial;
  const times = [...slot.querySelectorAll('.screen-time')];

  function filter() {
    const day = document.querySelector('.week [aria-pressed=true]').dataset.day;
    const period = [...document.querySelectorAll('.periods button')].findIndex(b => b.getAttribute('aria-pressed') === 'true');
    // The only venue is IMAX, included in both hall filters.
    times.forEach(time => {
      const hour = Number(time.dataset.hour);
      const matches = [true, hour >= 6 && hour < 12, hour >= 12 && hour < 18, hour >= 18, hour >= 23 || hour < 6];
      time.hidden = !matches[period];
    });
    slot.hidden = current !== initial || day !== slot.dataset.day || times.every(time => time.hidden);
    document.querySelector('#no-screens').hidden = !slot.hidden;
  }

  function select(index) {
    current = (index + films.length) % films.length;
    films.forEach((film, i) => {
      let gap = i - current;
      if (Math.abs(gap) > films.length / 2) gap -= Math.sign(gap) * films.length;
      film.style.setProperty('--gap', gap);
      film.hidden = Math.abs(gap) > 4;
      film.tabIndex = i === current ? 0 : -1;
      film.setAttribute('aria-pressed', i === current);
    });
    const movie = films[current];
    document.querySelector('#reel-title').textContent = movie.getAttribute('aria-label');
    const rating = document.querySelector('#reel-rating');
    const label = movie.dataset.rating;
    const grade = {'전체 관람가':'all','12세 관람가':'12','15세 관람가':'15','청소년 관람불가':'19'}[label];
    rating.hidden = !grade;
    rating.className = 'rating-icon rating-' + grade;
    rating.textContent = grade ? grade.toUpperCase() : '';
    rating.title = label;
    filter();
  }

  films.forEach((film, i) => film.onclick = () => select(i));
  reel.querySelectorAll('[data-step]').forEach(b => b.onclick = () => select(current + Number(b.dataset.step)));
  reel.onkeydown = e => {
    if (!['ArrowLeft','ArrowRight'].includes(e.key)) return;
    e.preventDefault();
    select(current + (e.key === 'ArrowRight' ? 1 : -1));
    films[current].focus({preventScroll:true});
  };
  let start;
  reel.ontouchstart = e => { start = e.touches[0].clientX; };
  reel.ontouchend = e => {
    const delta = start - e.changedTouches[0].clientX;
    if (Math.abs(delta) > 45) select(current + Math.sign(delta));
  };
  const week = document.querySelector('.week');
  const centerDay = day => {
    week.scrollLeft = day.offsetLeft - (week.clientWidth - day.offsetWidth) / 2;
  };
  new ResizeObserver(() => centerDay(week.querySelector('[aria-pressed=true]'))).observe(week);
  document.querySelectorAll('.date-arrow').forEach(arrow => {
    arrow.onclick = () => week.scrollBy({left: Number(arrow.dataset.shift) * week.clientWidth * .7, behavior:'smooth'});
  });
  document.querySelectorAll('.schedule [aria-pressed]').forEach(button => {
    button.onclick = () => {
      button.parentElement.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', b === button));
      filter();
    };
  });
  select(initial);
})();
