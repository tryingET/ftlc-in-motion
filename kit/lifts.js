// Edition 003. Both games read the printed answers. They hold no results, compile nothing and fetch nothing.
(() => {
  'use strict';
  const chosen = (root, name) => root.querySelector(`input[name="${name}"]:checked`).value;
  const numbers = text => (text.match(/\d+/g) || []).map(Number);
  const plural = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`;

  function lifts(lab) {
    const game = lab.querySelector('.liftplay');
    const answers = lab.querySelector('.liftanswers');
    const house = game.querySelector('.house');
    const rows = [...game.querySelectorAll('.liftcalls li')];
    const [call, rest, again, onward] = ['.callbutton', '.callrest', '.callagain', '.callnext'].map(s => game.querySelector(s));
    const says = game.querySelector('.liftsays');
    const cells = new Map([...answers.querySelectorAll('[data-floors]')].map(cell => [cell.dataset.floors, cell]));
    const names = ['a', 'b'];
    let run = [], right = [], next = 0;

    const part = (kind, i) => house.querySelector(`.${kind}-${names[i]}`);
    function move(i, floor) {
      house.style.setProperty(`--${names[i]}`, floor);
    }
    function mark(i, printed, expected) {
      const wrong = printed !== expected;
      const flag = part('flag', i), ghost = part('ghost', i);
      flag.toggleAttribute('hidden', printed === null);
      flag.classList.toggle('off', wrong);
      flag.querySelector('text').textContent = printed ?? '';
      house.querySelector(`.ride-${names[i]}:not(.flag)`).classList.toggle('worried', wrong);
      ghost.toggleAttribute('hidden', !wrong);
      ghost.querySelector('text').textContent = wrong ? expected : '';
      if (wrong) house.style.setProperty(`--ghost-${names[i]}`, expected);
    }
    // What the four numbers look like. A reading of the output, not of the compiler.
    function pattern() {
      const steps = [right[0], right[1]];
      const total = run.map((v, k) => v - (k ? run[k - 1] : 0));
      const own = run.map((v, k) => v - (k > 1 ? run[k - 2] : 0));
      const alike = list => list.every(v => v === list[0]);
      if (run.every((v, k) => v === right[k])) return 'Each lift kept its own count.';
      if (total.every((v, k) => v === steps[k % 2])) return 'Every step is right, but the lifts seem to share one count.';
      if (alike(total)) return `Every call adds ${total[0]}, as if both lifts shared one step and one count.`;
      if (alike(own)) return `Two counts, but both climb by ${own[0]}.`;
      return 'Compare the steps between the numbers.';
    }
    function label() {
      call.textContent = `Call ${names[next % 2]}.cpp`;
      call.hidden = rest.hidden = next > 3;
      call.disabled = rest.disabled = !run.length;
      rows.forEach((row, k) => row.classList.toggle('waiting', k === next && run.length > 0));
    }
    function begin() {
      const counter = chosen(game, 'lift-counter');
      const cell = cells.get(`${chosen(game, 'lift-tool')} ${counter} ${chosen(game, 'lift-build')}`);
      run = cell ? numbers(cell.textContent) : [];
      if (run.length !== 4) run = [];
      right = numbers(answers.querySelector(`[data-counter="${counter}"]`).dataset.right);
      next = 0;
      for (const picked of answers.querySelectorAll('.picked')) picked.classList.remove('picked');
      for (const i of [0, 1]) {
        move(i, 0);
        mark(i, null, null);
        house.querySelectorAll('.step')[i].textContent = `+${right[i]}`;
      }
      for (const row of rows) {
        row.querySelector('select').value = '';
        row.querySelector('select').disabled = !run.length;
        row.querySelector('.landed').textContent = '';
        row.classList.remove('hit', 'off');
      }
      again.hidden = onward.hidden = true;
      says.textContent = run.length ? 'Pick four floors. Then call the first lift.' : 'We didn’t record this combination. Choose another one.';
      label();
    }
    function press() {
      const row = rows[next], guess = row.querySelector('select');
      const printed = run[next], expected = right[next], i = next % 2;
      const wrong = printed !== expected;
      guess.disabled = true;
      move(i, printed);
      mark(i, printed, expected);
      const told = guess.value === '' ? '' : Number(guess.value) === printed ? ' You guessed it.' : ` You guessed ${guess.value}.`;
      row.classList.toggle('off', wrong);
      row.classList.toggle('hit', guess.value !== '' && Number(guess.value) === printed);
      row.querySelector('.landed').textContent = `Floor ${printed}.${wrong ? ` Should be ${expected}.` : ''}${told}`;
      next += 1;
      return `Call ${next}, ${names[i]}.cpp: ${row.querySelector('.landed').textContent}`;
    }
    function finish() {
      const guesses = rows.map(row => row.querySelector('select').value);
      const made = guesses.filter(g => g !== '').length;
      const hits = guesses.filter((g, k) => g !== '' && Number(g) === run[k]).length;
      const ideal = guesses.filter((g, k) => g !== '' && Number(g) === right[k]).length;
      const same = run.every((v, k) => v === right[k]);
      // Blank calls are not wrong guesses. Count only what the reader filled in.
      const score = !made ? '' : same ? ` You guessed ${plural(made, 'floor')}: ${hits} right.`
        : ` You guessed ${plural(made, 'floor')}: ${hits} matched the program, ${ideal} matched the right answer.`;
      says.textContent = `Printed: ${run.join(' ')}. ${same ? 'That’s right.' : `Right: ${right.join(' ')}.`} ${pattern()}${score}`;
      cells.get(`${chosen(game, 'lift-tool')} ${chosen(game, 'lift-counter')} ${chosen(game, 'lift-build')}`).classList.add('picked');
      again.hidden = false;
      const tools = [...game.querySelectorAll('input[name="lift-tool"]')];
      const following = tools[tools.findIndex(t => t.checked) + 1];
      onward.hidden = !following;
      if (following) onward.textContent = `Now with ${following.value} →`;
    }
    call.addEventListener('click', () => {
      says.textContent = press();
      label();
      if (next === 4) {
        finish();
        (onward.hidden ? again : onward).focus({preventScroll: true});
      }
    });
    rest.addEventListener('click', () => {
      while (next < 4) press();
      label();
      finish();
      (onward.hidden ? again : onward).focus({preventScroll: true});
    });
    const restart = () => {
      begin();
      rows[0].querySelector('select').focus({preventScroll: true});
    };
    again.addEventListener('click', restart);
    onward.addEventListener('click', () => {
      const tools = [...game.querySelectorAll('input[name="lift-tool"]')];
      tools[tools.findIndex(t => t.checked) + 1].checked = true;
      restart();
    });
    game.querySelector('.liftpanel').addEventListener('change', begin);
    answers.open = false;
    game.hidden = false;
    begin();
  }

  function quiet(lab) {
    const game = lab.querySelector('.quietplay');
    const answers = lab.querySelector('.liftanswers');
    const goods = game.querySelector('.goods');
    const buttons = [...game.querySelectorAll('.guesses button')];
    const [says, wanted, diagnostic, again, tally] =
      ['.quietsays', '.wanted', '.diagnostic', '.quietagain', '.tally'].map(s => game.querySelector(s));
    const cells = new Map([...answers.querySelectorAll('[data-build]')].map(cell => [cell.dataset.build, cell]));
    const tried = new Map();
    const words = {Stop: 'The build stopped.', Warn: 'It warned, and built the program.', Silent: 'It said nothing, and built the program.'};
    const key = () => `${chosen(game, 'quiet-check')} ${chosen(game, 'quiet-tool')}${chosen(game, 'quiet-flag')}`;

    function meaning(reject, word) {
      if (chosen(game, 'quiet-check') === 'Atomic load') {
        return word === 'Stop' ? 'The condition isn’t a constant, so stopping is right.'
          : word === 'Warn' ? 'The condition isn’t a constant. FTLC says that it didn’t check it. Now try the other setting.'
          : 'But the condition isn’t a constant, and nobody told you.';
      }
      if (!reject) return word === 'Silent' ? 'The load fits, so there was nothing to say.' : 'But the load fits. The build should have gone through quietly.';
      if (word === 'Stop') return 'The file is wrong, so that’s what you want.';
      if (word === 'Warn') return 'The file is wrong. At least you know that it wasn’t checked.';
      return 'But the file is wrong, and nobody told you. This isn’t a pass.';
    }
    function begin() {
      const check = chosen(game, 'quiet-check');
      const cell = cells.get(key());
      const reject = cell && cell.parentElement.dataset.want.startsWith('Reject');
      goods.dataset.load = check.split(' ')[1] === 'load' ? 'atomic' : check.split(' ')[1];
      goods.dataset.wrapped = String(check.startsWith('Nested'));
      delete goods.dataset.result;
      goods.classList.remove('worried');
      for (const picked of answers.querySelectorAll('.picked')) picked.classList.remove('picked');
      for (const button of buttons) {
        button.disabled = !cell;
        button.removeAttribute('aria-pressed');
      }
      wanted.textContent = !cell ? '' : !reject ? 'The load fits. This file is valid.'
        : check === 'Atomic load' ? 'The check needs a constant, but this value is read at run time. The file isn’t valid.' : 'Four bytes don’t fit. This file isn’t valid.';
      says.textContent = cell ? 'What will the compiler do?' : 'We didn’t record this one. That setting belongs to FTLC. Go back to default warnings.';
      diagnostic.hidden = again.hidden = true;
    }
    for (const button of buttons) button.addEventListener('click', () => {
      const cell = cells.get(key());
      const word = cell.textContent.trim();
      const hit = button.value === word;
      const message = cell.dataset.seen.replace(/^Exit \d\. (?:Warning|Error): /, '');
      if (!tried.has(key())) tried.set(key(), hit);
      for (const other of buttons) {
        other.disabled = true;
        other.setAttribute('aria-pressed', String(other === button));
      }
      goods.dataset.result = word;
      goods.classList.toggle('worried', word === 'Silent' && cell.parentElement.dataset.want.startsWith('Reject'));
      says.textContent = `${hit ? 'You guessed it.' : 'Not this time.'} ${words[word]} ${meaning(cell.parentElement.dataset.want.startsWith('Reject'), word)}`;
      diagnostic.querySelector('code').textContent = message;
      diagnostic.hidden = word === 'Silent';
      cell.classList.add('picked');
      const hits = [...tried.values()].filter(Boolean).length;
      tally.textContent = `First guesses: ${hits} right in ${plural(tried.size, 'build')}`;
      again.hidden = false;
      again.focus({preventScroll: true});
    });
    again.addEventListener('click', () => {
      begin();
      buttons[0].focus({preventScroll: true});
    });
    game.querySelector('.liftpanel').addEventListener('change', begin);
    answers.open = false;
    game.hidden = false;
    begin();
  }

  const first = document.querySelector('.liftlab');
  const second = document.querySelector('.quietlab');
  if (first) lifts(first);
  if (second) quiet(second);
})();
