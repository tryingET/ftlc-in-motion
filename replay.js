// The animation is a scale drawing of a number in runs.json, never an emulator.
(() => {
  const byId = id => document.getElementById(id);
  const film = byId('episode');
  const watch = byId('watch');
  const poster = byId('poster');
  watch.hidden = poster.hidden = false;
  film.controls = false;
  function controls() {
    poster.hidden = true;
    film.controls = true;
  }
  function playOrPause(event) {
    controls();
    // The poster disappears. The independent play/pause button stays put.
    if (event.currentTarget === poster) film.focus();
    if (!film.paused) return film.pause();
    film.scrollIntoView({block:'nearest'});
    film.play().catch(() => film.focus());
  }
  const icon = watch.querySelector('[aria-hidden="true"]');
  function label(text) {
    icon.textContent = film.paused ? '▶' : '⏸︎';
    watch.replaceChildren(icon, ' ' + text);
  }
  watch.addEventListener('click', playOrPause);
  poster.addEventListener('click', playOrPause);
  film.addEventListener('play', () => { controls(); label('Pause film'); });
  film.addEventListener('pause', () => label('Resume film'));
  film.addEventListener('ended', () => label('Watch again'));

  const {sources, runs, expected} = JSON.parse(byId('runs-data').content.textContent);
  const [driver, shape, flag] = ['driver','shape','flag'].map(byId);
  const output = byId('count');
  const coast = new Image();
  const g = byId('bay').getContext('2d');
  const ripple = byId('animate');
  let count, frame, last = 0, t = 0;
  function draw() { window.channel(g, coast, t, count, {numbers:1}); }
  function render() {
    const test = runs.find(r => r.compiler === driver.value && r.flags === flag.value);
    count = test[shape.value];
    byId('source').textContent = sources[shape.value].source;
    output.textContent = `${count} of ${expected} lit | ${count === expected ? 'expected' : 'mismatch'}`;
    output.dataset.pass = count === expected;
    draw();
  }
  function tick(now) {
    if (now - last >= 1000 / 24) {
      t += Math.min((now - last) / 1000, .1);
      last = now;
      draw();
    }
    frame = requestAnimationFrame(tick);
  }
  function pause() {
    cancelAnimationFrame(frame);
    frame = null;
    ripple.setAttribute('aria-pressed','false');
  }
  ripple.addEventListener('click', () => {
    if (frame) return pause();
    ripple.setAttribute('aria-pressed','true');
    frame = requestAnimationFrame(tick);
  });
  const fields = [driver,shape,flag];
  byId('reset').addEventListener('click', () => {
    pause();
    t = 0;
    for (const field of fields) field.selectedIndex = 0;
    render();
  });
  for (const field of fields) field.addEventListener('change',render);
  coast.onload = () => {
    render();
    byId('bench').hidden = false;
    if (window.IntersectionObserver) new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) pause();
    }).observe(byId('bay'));
  };
  coast.src = 'sound.webp';
})();
