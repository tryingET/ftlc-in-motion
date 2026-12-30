// Read-only lookup. Every setting has one recorded observation, including failed builds.
(() => {
  const $ = id => document.getElementById(id);
  const text = (id, value) => { $(id).textContent = value; };
  const runs = id => JSON.parse($(id+'-data').content.textContent).runs;
  const fmt = n => n.toLocaleString('en-US');
  function bind(id, render) {
    const panel = $(id);
    panel.addEventListener('change',render);
    render();
    panel.hidden = false;
  }
  const files = runs('spawn');
  bind('files', () => {
    const r = files.find(v => v.compiler === $('sv').value && v.order === $('order').value
      && v.control === !$('close').checked);
    const dest = r.order === 'dup-first' ? 0 : 11;
    $('route').dataset.result = r.markers || 'unbuilt';
    text('pipe','Message 7');
    text('traffic', r.buildError ? '—' : `${r.traffic} at ${dest}`);
    text('mark1',`Marker ${r.markerFds[0]}`);
    for (const id of ['first','last']) text(id,r.markers || '—');
    text('status', r.buildError ? `No child ran. Build error: ${r.buildError}.`
      : `Exit ${r.exit}. Standard streams ${r.stdio}. Parent handles ${r.parent}.`);
  });

  const tail = runs('tail');
  bind('crossing', () => {
    const r = tail.find(v => v.compiler === $('tv').value && v.flags === $('opt').value
      && v.arity === Number($('arity').value) && v.marked === $('marked').checked);
    $('flight').dataset.op = r.transfer;
    text('instructions',`${r.assembly.dawn}\n${r.assembly.dusk}`);
    text('long',`10 crossings: ${r.short}  /  1,000,000: ${r.million}`);
    const strict = r.strictExit !== 0 ? 'rejected' : r.strictDiagnostics.length ? 'unknown option (built)' : 'built';
    text('warn',`${r.warnings || 'No'} warnings. With -Werror=musttail: ${strict}.`);
  });

  const strip = runs('strip');
  bind('module', () => {
    const run = strip.find(v => v.version === $('wv').value);
    const r = $('stripFlag').checked ? run.stripped : run.plain;
    const key = $('gzip').checked ? 'gzipBytes' : 'bytes';
    const {frame,height} = r.samples[Number($('frame').value)];
    const size = r[key], full = run.plain[key];
    text('height',`Frame ${frame} | Height ${height}`);
    text('size',`${fmt(size)} bytes`);
    text('saving',`${fmt(full-size)} bytes saved. Name section ${r.nameSections ? 'present' : 'absent'}.`);
    $('bytes').setAttribute('width',1000 * size/full);
    $('float').setAttribute('transform',`translate(22 ${178-height*1.35})`);
  });
  const pairs = runs('friends');
  const label = n => n.toLocaleString('en-US',{minimumFractionDigits:1,maximumFractionDigits:1}) + ' ms';
  bind('clock', () => {
    const r = pairs.find(v => v.classes === Number($('classes').value) && v.access === $('access').value);
    const high = Math.max(...Object.values(r.medianMs));
    const scale = $('expand').checked ? Math.ceil(high / 5) * 5 : 4200;
    for (const [prefix,version] of [['old','0.5.1'],['new','0.5.5']]) {
      const time = r.medianMs[version];
      text(prefix+'Time',label(time));
      $(prefix+'Bar').setAttribute('width',1000*time/scale);
    }
    text('scale',fmt(scale)+' ms');
  });
})();
