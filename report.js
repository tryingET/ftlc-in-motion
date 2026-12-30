// The student's draft and the practice copy live only as long as this page.
(() => {
  'use strict';
  const get = name => document.getElementById(`report-${name}`);
  const lab = get('lab');
  const kind = get('kind');
  const preview = get('preview');
  const status = get('status');
  const prompts = {
    result: ['Wrong result', 'Show a successful build and the exact wrong value.',
      'Change one expression or compiler. What result did that give?'],
    build: ['Build failure', 'Which step failed? Include the first diagnostic and exit status.',
      'Can a smaller case, another flag or a previous release build it?'],
    interface: ['Interface mismatch', 'Name the target API, system version and relevant declarations.',
      'Compare sizes and offsets, then try a valid and an invalid call.'],
    timing: ['Slowdown', 'Describe the workload, machine, cache state and what you timed.',
      'Give repeated timings with units at several sizes for each version.']
  };
  const fields = [
    ['title', 'Title'], ['system', 'Environment'], ['source', 'Smallest example'],
    ['steps', 'Steps to reproduce'], ['expected', 'Expected result'],
    ['actual', 'Observed result'], ['control', 'Comparison']
  ].map(([key, label]) => {
    const item = document.createElement('li');
    const jump = document.createElement('a');
    const state = document.createElement('span');
    jump.href = `#report-${key}`;
    jump.append(label, ' ', state);
    item.append(jump);
    get('checks').append(item);
    return { key, label, input: get(key), state };
  });

  // Reproduce site/runs.json's integer reduction, not the reporter’s graphics case.
  let other = {
    kind: 'result',
    title: 'FTLC 0.5.1 counts three array elements as two in a generic lambda',
    system: 'Linux x86-64, FTLC 0.5.1, C++23, native executable.',
    source: `// main.cpp
using Beacons = int[];

int main() {
  auto extent = [](const auto &row) { return sizeof(row) / sizeof(row[0]); };
  return extent(Beacons{1, 2, 3});
}`,
    steps: `ftlc -std=c++23 -O0 main.cpp -o probe && (
  status=0; ./probe || status=$?; echo "$status"
)
# Repeat with -O3 instead of -O0.`,
    expected: 'Exit status 3. The parameter is a reference to the whole array of three ints.',
    actual: 'Both builds succeeded without diagnostics. Both executables returned 2.',
    control: `On 0.5.1, replace the return line in main with:
  const Beacons route{1, 2, 3};
  return extent(route);
Both builds now return 3. FTLC 0.5.5 and GCC 16.2.1 return 3 with either source at both settings.`
  };

  // Logs and source can themselves contain Markdown fences. Never trim indentation.
  function block(text) {
    let width = 3;
    for (const [run] of text.matchAll(/`+/g)) width = Math.max(width, run.length + 1);
    const fence = '`'.repeat(width);
    return `${fence}text\n${text}${text.endsWith('\n') ? '' : '\n'}${fence}`;
  }
  function refresh() {
    const [category, tip, control] = prompts[kind.value];
    if (get('tip').textContent !== tip) {
      get('tip').textContent = tip;
      document.getElementById('control-note').textContent = control;
    }
    status.textContent = '';
    const parts = [];
    for (const { key, label, input, state } of fields) {
      const value = input.value;
      const present = Boolean(value.trim());
      state.textContent = present ? 'Present' : 'Empty';
      state.classList.toggle('filled', present);
      if (!present) continue;
      if (key === 'title') {
        parts.push('# ' + value.trim().replace(/[\\!`*_{}[\]<>|~]/g, '\\$&'));
      } else {
        parts.push(`## ${label}\n\n${block(value)}`);
      }
    }
    const empty = !parts.length;
    if (!empty) parts.splice(get('title').value.trim() ? 1 : 0, 0, `**Type:** ${category}`);
    preview.textContent = parts.join('\n\n');
    get('empty').hidden = !empty;
    get('save').disabled = get('copy').disabled = empty;
  }
  lab.addEventListener('input', refresh);
  kind.addEventListener('change', refresh);
  get('example').addEventListener('click', () => {
    const saved = { kind: kind.value };
    kind.value = other.kind;
    for (const { key, input } of fields) {
      saved[key] = input.value;
      input.value = other[key];
    }
    other = saved;
    const practice = get('sample').hidden;
    get('sample').hidden = !practice;
    get('example').textContent = practice ? 'Back to my draft' : 'Try the #246 example';
    get('output').textContent = practice ? 'Markdown draft / Example' : 'Markdown draft';
    refresh();
    status.textContent = practice
      ? 'Practice example #246 loaded. Your draft is set aside. Do not file this example.'
      : 'Your draft is restored.';
  });
  get('copy').addEventListener('click', async () => {
    const text = preview.textContent;
    try {
      await navigator.clipboard.writeText(text);
      if (preview.textContent === text) status.textContent = 'Markdown copied.';
    } catch {
      if (preview.textContent !== text) return;
      preview.focus();
      window.getSelection().selectAllChildren(preview);
      status.textContent = 'Auto-copy unavailable. Use Copy on the selected text or download instead.';
    }
  });
  get('save').addEventListener('click', () => {
    const file = new Blob([preview.textContent, '\n'], { type: 'text/markdown;charset=utf-8' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(file);
    link.download = get('sample').hidden ? 'ftlc-issue.md' : 'ftlc-example-246.md';
    link.hidden = true;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 30000);
    status.textContent = `Download requested: ${link.download}`;
  });
  refresh();
  lab.hidden = false;
})();
