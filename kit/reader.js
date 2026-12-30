// Progressive enhancement: never run supplied code, fetch data or interpolate markup.
for (const lab of document.querySelectorAll('.lab')) {
  const panel = lab.querySelector('.case-switch');
  const selector = panel.querySelector('select');
  const rows = [...lab.querySelectorAll('tbody tr')];
  for (const row of rows) selector.add(new Option(row.cells[0].textContent));
  const update = () => {
    const chosen = rows[selector.selectedIndex];
    const [, expected, observed] = chosen.cells;
    panel.querySelector('output').textContent =
      `Expected: ${expected.textContent} / Observed: ${observed.textContent}`;
    for (const row of rows) row.classList.toggle('selected', row === chosen);
  };
  selector.addEventListener('change', update);
  panel.hidden = false;
  update();
}

for (const panel of document.querySelectorAll('.filter')) {
  const query = panel.querySelector('input');
  const people = document.querySelectorAll('.profiles article');
  const filter = () => {
    const term = query.value.trim().toLowerCase();
    let total = 0;
    for (const card of people) {
      card.hidden = !card.textContent.toLowerCase().includes(term);
      if (!card.hidden) total++;
    }
    panel.querySelector('output').textContent = `${total} of ${people.length} profiles`;
  };
  query.addEventListener('input', filter);
  window.addEventListener('hashchange', () => {
    if (location.hash.startsWith('#p-') && query.value) {
      query.value = '';
      filter();
      document.querySelector('.profiles :target')?.scrollIntoView();
    }
  });

  panel.hidden = false;
  filter();
}

const get = id => document.getElementById(id);
const video = get('episode');
if (video) {
  const poster = get('poster');
  const watch = get('watch');
  const play = async () => {
    poster.hidden = true;
    video.controls = true;
    video.focus({preventScroll: true});
    video.scrollIntoView({block: 'nearest'});
    try {
      await video.play();
    } catch {
      // Leave native controls usable (e.g. low-power or codec restrictions).
      watch.hidden = true;
    }
  };
  watch.addEventListener('click', play);
  poster.addEventListener('click', play);
  video.addEventListener('play', () => { poster.hidden = true; video.controls = true; });
  video.addEventListener('ended', () => { video.controls = false; poster.hidden = false; });
  video.controls = false;
  watch.hidden = poster.hidden = false;
}

// The printed comparison is the only result store. Selects can expose gaps, never invent a value.
function recall(section, control) {
  let value = '';
  for (const cell of section.querySelectorAll('td[data-case]')) {
    const selected = cell.dataset.case === control;
    cell.classList.toggle('picked', selected);
    if (selected) value = cell.textContent;
  }
  return value;
}

const bench = get('bench');
if (bench) {
  function deliver() {
    const vector = get('shape').value === 'Vec';
    const call = get('flag').value;
    const tool = get('driver').value;
    const value = recall(get('replay'), `${get('shape').value} ${call} ${tool}`);
    const variable = vector ? 'numbers' : 'letters';
    const source = vector ? 'std::vector<int> numbers{7, 8, 9};' : 'std::string letters("789");';
    get('source').textContent = `${source}\ndoor(${variable}.${call}());`;
    bench.dataset.route = value.split(' ')[0];
    get('count').textContent = value || 'Not recorded. Try FTLC.';
  }
  bench.addEventListener('change', deliver);
  get('reset').addEventListener('click', () => {
    bench.querySelectorAll('select').forEach(s => { s.selectedIndex = 0; });
    deliver();
  });
  bench.hidden = false;
  deliver();
}
const wire = document.querySelector('.wirebench');
if (wire) {
  function inspect() {
    const name = get('wire-case').value;
    const tool = get('wire-tool').value;
    const result = recall(get('wire'), `${name} ${tool}`);
    const meaning = {Silent: 'Build passed in silence', Warn: 'Built with a warning', Stop: 'Build stopped'};
    const count = name.includes('int') ? 4 : name.includes('char') ? 1 : 0;
    get('bytes').replaceChildren();
    if (count) {
      for (let i=0; i<count; i++) get('bytes').append(document.createElement('i'));
    } else get('bytes').textContent = 'sequence.load()';
    const label = count ? `${count} byte${count === 1 ? '' : 's'} / 1 allowed` : 'Atomic control';
    wire.dataset.result = result;
    wire.querySelector('output').textContent = `${label} — ${meaning[result] || 'Not recorded here'}`;
  }
  wire.addEventListener('change', inspect);
  wire.hidden = false;
  inspect();
}

// The picture holds the times and the ledger holds the names. Nothing is stored twice.
const yours = get('yours');
if (yours) {
  const section = get('reports');
  const marks = [...section.querySelectorAll('.flow [data-n]')];
  const facts = new Map(marks.filter(m => m.dataset.from).map(m => [m.dataset.n, m.dataset]));
  const accounts = new Map();
  for (const node of document.querySelectorAll('.reporter')) {
    const name = node.querySelector('.who').textContent;
    accounts.set(name.toLowerCase(), [...node.querySelectorAll('.ids span')].map(s => s.id.replace('report-', '')));
    get('names').append(new Option(name, name));
  }
  const stamp = text => `${text.slice(5, 16).replace('T', ' ')} UTC`;
  const age = start => {
    const minutes = Math.floor((new Date(section.dataset.end) - new Date(start)) / 60000);
    const [days, hours] = [Math.floor(minutes / 1440), Math.floor(minutes % 1440 / 60)];
    return days ? `${days} d ${hours} h` : `${hours} h ${minutes % 60} min`;
  };
  function tell(before, number) {
    const link = document.createElement('a');
    const d = facts.get(number);
    link.href = `https://github.com/rysana-os/ftlc/issues/${number}`;
    link.textContent = `#${number}`;
    const comments = d.comments === '1' ? '1 comment' : `${d.comments === '0' ? 'no' : d.comments} comments`;
    const end = d.to
      ? `closed ${stamp(d.to)}, counted under ${d.tag} by ${'reply' in d ? 'the maintainer’s reply' : 'date'}.`
      : `open for ${age(d.from)} at the capture, ${comments}.`;
    get('told').replaceChildren(before, link, ` filed ${stamp(d.from)}, ${end}`);
  }
  // The prompt and the command are printed in the page. Only digits and a checked version go in.
  const templates = {prompt: get('prompt').textContent, closing: get('closing').textContent};
  const copies = {prompt: 'Copy the prompt', closing: 'Copy the command'};
  let current = '';
  function fill() {
    const version = get('worked').value.trim();
    const ready = /^\d+$/.test(current) && /^\d{1,3}\.\d{1,3}\.\d{1,4}$/.test(version);
    get('prompt').textContent = templates.prompt.replaceAll('NUMBER', current || 'NUMBER');
    get('closing').textContent = ready
      ? templates.closing.replace('NUMBER', current).replace('VERSION', version)
      : current ? 'Type the version you tested. Then the command appears here.' : 'Pick your report first.';
    get('by-hand').hidden = !!current;
    for (const button of document.querySelectorAll('[data-copy]')) {
      button.disabled = button.dataset.copy === 'prompt' ? !current : !ready;
      button.textContent = copies[button.dataset.copy];
    }
    for (const button of get('waiting').querySelectorAll('button')) {
      button.setAttribute('aria-pressed', button.value === current);
    }
  }
  function check(number) {
    current = number;
    get('worked').value = '';
    get('check-title').textContent = `Is #${number} already fixed? Check it with your own agent`;
    get('check').open = true;
    fill();
    get('check').scrollIntoView({block: 'nearest'});
    get('check-title').focus({preventScroll: true});
  }
  function offer(numbers) {
    const buttons = numbers.map(number => {
      const button = document.createElement('button');
      button.type = 'button';
      button.value = number;
      button.textContent = `#${number}`;
      button.addEventListener('click', () => check(number));
      return button;
    });
    get('waiting').replaceChildren(numbers.length > 1 ? 'Already fixed? Pick one to check: ' : 'Already fixed? Check it: ', ...buttons);
    get('waiting').hidden = !numbers.length;
    if (current && !numbers.includes(current)) {
      current = '';
      get('check').open = false;
      get('check-title').textContent = 'Is your report already fixed? Check it with your own agent';
    }
    fill();
  }
  for (const button of document.querySelectorAll('[data-copy]')) {
    button.hidden = false;
    button.addEventListener('click', async () => {
      const source = get(button.dataset.copy);
      try {
        await navigator.clipboard.writeText(source.textContent);
        button.textContent = 'Copied';
      } catch {
        getSelection().selectAllChildren(source);
        button.textContent = 'Selected. Now press copy';
      }
    });
  }
  get('by-hand').textContent = 'First pick your report above.';
  get('tested').hidden = false;
  get('worked').addEventListener('input', fill);

  function choose() {
    const term = get('who').value.trim().toLowerCase().replace(/^#(?=\d+$)/, '');
    const found = accounts.get(term) || (facts.has(term) ? [term] : []);
    const mine = new Set(found);
    section.classList.toggle('chosen', mine.size > 0);
    for (const mark of marks) mark.classList.toggle('me', mine.has(mark.dataset.n));
    const waiting = found.filter(n => !facts.get(n).to).sort((a, b) => a - b);
    offer(waiting);
    if (!term) get('told').textContent = 'Tap or point at a thread or a block, or type a name.';
    else if (!found.length) get('told').textContent = 'No report under that name yet.';
    else if (found.length === 1) tell('', found[0]);
    else if (!waiting.length) get('told').textContent = `${found.length} closed, 0 open.`;
    else tell(`${found.length - waiting.length} closed, ${waiting.length} open. Longest open: `, waiting[0]);
  }
  // A click holds the line, so its link can be reached without crossing other threads.
  let held = false;
  for (const picture of section.querySelectorAll('.flow')) {
    picture.addEventListener('pointerover', event => {
      if (event.target.dataset.n && !held && !get('who').value) tell('', event.target.dataset.n);
    });
    picture.addEventListener('click', event => {
      held = !!event.target.dataset.n;
      if (held) {
        const number = event.target.dataset.n;
        tell('', number);
        if (!get('who').value) offer(facts.get(number).to ? [] : [number]);
      }
    });
  }
  get('who').addEventListener('input', () => { held = false; choose(); });
  yours.hidden = false;
  choose();
}

const filters = get('filters');
function clearFilters() {
  for (const input of filters.querySelectorAll('select')) input.selectedIndex = 0;
  get('find').value = '';
}
if (filters) {
  const container = get('ledger');
  const reporters = [...container.children].map(node => ({
    node,
    name: node.querySelector('.who').textContent.toLowerCase(),
    lines: [...node.querySelectorAll('li')].map(line => ({line, items: [...line.querySelectorAll('span')]}))
  }));
  let order = 'matches';
  function renderLedger() {
    const term = get('find').value.trim().toLowerCase();
    const number = /^#?\d+$/.test(term) ? term.replace(/^#/, '') : '';
    const tag = get('when').value;
    const route = get('route').value;
    const sort = get('sort').value;
    const visible = reporters.slice();
    if (sort === 'name') visible.sort((a,b) => a.name.localeCompare(b.name, 'en'));
    if (sort === 'open') visible.sort((a,b) => b.node.dataset.open - a.node.dataset.open);
    let total = 0, accounts = 0;
    for (const {node, name, lines} of visible) {
      if (sort !== order) container.append(node);
      let found = 0;
      for (const {line, items} of lines) {
        const d = line.dataset;
        const keep = (!term || number || name.includes(term)) && (!tag || tag === d.tag) &&
          (!route || route === `${d.from}-${d.to}`);
        let count = 0;
        for (const item of items) {
          item.hidden = !!number && item.id !== `report-${number}`;
          if (keep && !item.hidden) count++;
        }
        line.hidden = !count;
        found += count;
      }
      node.hidden = !found;
      if (found) {
        total += found;
        node.querySelector('.rank').textContent = ++accounts;
        if (number) node.open = true;
      }
    }
    order = sort;
    const noun = accounts === 1 ? container.dataset.noun.slice(0, -1) : container.dataset.noun;
    get('visible').textContent = `${total.toLocaleString('en')} ${total === 1 ? 'report' : 'reports'} across ${accounts} ${noun}. Bars show totals before filtering.`;

  }
  filters.addEventListener('input', renderLedger);
  filters.addEventListener('change', renderLedger);
  get('clear').addEventListener('click', () => {
    clearFilters();
    reporters.forEach(({node}) => { node.open = false; });
    renderLedger();
    get('find').focus();
  });
  filters.hidden = false;
  for (const jump of document.querySelectorAll('.filter-link')) jump.hidden = false;
  renderLedger();
}

function reveal() {
  const target = get(location.hash.slice(1));
  if (!target) return;
  const reporter = target.closest('.reporter');
  if (reporter && filters) {
    clearFilters();
    filters.dispatchEvent(new Event('input'));
    reporter.open = true;
  }
  if (target.matches('details')) target.open = true;
  for (const tower of document.querySelectorAll('.quay a')) {
    tower.classList.toggle('selected', tower.hash === location.hash);
  }
  if (reporter || target.matches('details')) target.scrollIntoView({block:'start'});
}
window.addEventListener('hashchange', reveal);
window.addEventListener('load', reveal);
document.addEventListener('click', event => {
  const link = event.target.closest('a');
  if (link && link.hash && link.href === location.href) reveal();
});
