// Progressive enhancement: never run supplied code, fetch data or interpolate markup.
for (const lab of document.querySelectorAll('.lab')) {
  const panel = lab.querySelector('.switch');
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
  panel.hidden = false;
  filter();
}
