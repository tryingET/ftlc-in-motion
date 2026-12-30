// The journal, all profile notes and all links exist before enhancement.
(() => {
  const $ = sel => document.querySelector(sel);
  const columns = [...document.querySelectorAll('.tower')];
  const windows = [...document.querySelectorAll('.window')];
  const board = $('#ledger');
  const rows = [...board.children];
  const sort = $('#sort'), find = $('#find'), when = $('#when');
  const ids = new Map(rows.map(row => [row, [...row.querySelectorAll('a')].map(a=>a.textContent.slice(1))]));

  function select(index, expand) {
    for (const [i, panel] of windows.entries()) {
      const chosen = i === index;
      columns[i].classList.toggle('selected',chosen);
      if (chosen) columns[i].setAttribute('aria-current','true');
      else columns[i].removeAttribute('aria-current');
      panel.hidden = !chosen;
      panel.open = chosen && expand;
    }
  }
  function update() {
    const query = find.value.trim().toLowerCase();
    const numeric = /^#?\d+$/.test(query) ? query.replace('#','') : '';
    const list = [...rows].sort((a,b) => sort.value === 'name'
      ? a.dataset.name.localeCompare(b.dataset.name,'en')
      : Number(b.dataset[sort.value])-Number(a.dataset[sort.value]));
    let n = 0;
    for (const row of list) {
      const hits = numeric ? ids.get(row).includes(numeric) : row.dataset.name.toLowerCase().includes(query);
      row.hidden = !hits || (when.value && !row.dataset.windows.split(' ').includes(when.value));
      if (!row.hidden) {
        n++;
        if (numeric) row.open = true;
      }
      board.append(row);
    }
    $('#visible').textContent = n ? `${n} of ${list.length} reporters. Original ranks shown.` : 'No match in these profiles. Try clearing the filters.';
  }
  function clear() {
    find.value = when.value = '';
    sort.selectedIndex = 0;
    for (const row of rows) row.open = false;
    update();
  }
  function reveal() {
    if (!location.hash) return;
    const target = document.getElementById(location.hash.slice(1));
    if (windows.includes(target)) select(windows.indexOf(target),true);
    else if (rows.includes(target)) { clear(); target.open = true; }
    else return;
    target.scrollIntoView({block:'start'});
  }
  const links = JSON.parse($('#archive-data').content.textContent).runs;
  const lamps = $('#lamps');
  for (let i=0; i<17; i++) lamps.append(document.createElement('i'));
  function link() {
    const r = links.find(v => v.compiler === $('#linker').value && v.scope === $('#scope').value
      && v.supply === $('#supply').value);
    const wanted = r.supply === 'missing' ? 'link error' : '17';
    const observed = r.link ? 'Link rejected. Nothing ran.' : `Linked. Returned ${r.exit}.`;
    $('#linkresult').textContent = `${observed} Expected: ${wanted}.`;
    lamps.hidden = r.link !== 0;
    for (const [i, lamp] of [...lamps.children].entries()) lamp.classList.toggle('lit',i < r.exit);
  }
  $('#pier').addEventListener('change',link);
  link();
  $('#pier').hidden = false;
  $('.catalogue').classList.add('enhanced');

  select(6,false);
  document.querySelectorAll('.tower, .river td a').forEach(column => column.addEventListener('click', event => {
    const i = windows.findIndex(el => el.id === column.hash.slice(1));
    if (i < 0) return;

    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    select(i,true);
    windows[i].querySelector('summary').focus({preventScroll:true});
    windows[i].querySelector('summary').scrollIntoView({block:column.matches('.tower') ? 'nearest' : 'start'});
  }));
  $('#filters').hidden = false;
  find.addEventListener('input',update);
  when.addEventListener('change',update);
  sort.addEventListener('change',update);
  $('#clear').addEventListener('click',clear);
  update();
  reveal();
  window.addEventListener('hashchange', reveal);
})();
