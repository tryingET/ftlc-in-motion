// The three lights depict a count. No particular array element is known to be lost.
// Time in seconds; the whole chart has a 1920 × 1080 viewBox.
window.channel = function channel(g, coast, t, count, {numbers = 0, arrivals = [1, 1, 1]} = {}) {
  const {sin, cos, PI} = Math, tau = PI * 2;
  const gold = '#ffcb78', paper = '#fff2d6', ink = '#041f35', vermilion = '#ed5428';
  const stations = [[369, 654], [862, 539], [1355, 506]];
  const line = (x, y, a, b, colour, w) => {
    g.strokeStyle = colour; g.lineWidth = w;
    g.beginPath(); g.moveTo(x, y); g.lineTo(a, b); g.stroke();
  };
  const oval = (x, y, w, h, fill, stroke, weight = 1) => {
    g.beginPath(); g.ellipse(x, y, w, h, 0, 0, tau);
    if (fill) {g.fillStyle = fill; g.fill();}
    if (stroke) {g.strokeStyle = stroke; g.lineWidth = weight; g.stroke();}
  };
  function beam() {
    g.save(); g.translate(1768, 553); g.rotate(.20 + .29 * sin(t * .62));
    const fade = g.createLinearGradient(-1650, 0, 0, 0);
    fade.addColorStop(0, '#ffdc7600'); fade.addColorStop(1, '#fff0b83b');
    g.fillStyle = fade; g.beginPath(); g.moveTo(0, 0); g.lineTo(-1650, -117);
    g.lineTo(-1650, 117); g.closePath(); g.fill();
    oval(0, 0, 6, 6, paper); g.restore();
  }
  function course() {
    g.save(); g.strokeStyle = '#b9dfdcaa'; g.lineWidth = 3;
    g.setLineDash([14, 14]); g.lineDashOffset = (-t * 15) % 28;
    g.beginPath(); g.moveTo(-50, 811);
    g.bezierCurveTo(118, 795, 178, 684, 369, 654);
    g.bezierCurveTo(651, 628, 639, 574, 862, 539);
    g.bezierCurveTo(1083, 505, 1151, 478, 1355, 506);
    g.quadraticCurveTo(1551, 519, 1705, 618); g.stroke(); g.restore();
  }
  function station([x, y], i) {
    const phase = t * 2.4 - i * 1.7, lit = i < count;
    const c = lit ? vermilion : '#356580', light = lit ? gold : '#abc7cf';
    g.save(); g.translate(x, y);
    const size = 1.12 - i * .06;
    g.scale(size, size);
    // Expanding rings, then fragmented reflections on the sea.
    for (let k = 0; k < 3; k++) {
      const p = ((t * .36 + i * .17 + k / 3) % 1);
      g.globalAlpha = (1 - p) * .75;
      oval(0, 0, 66 + 102 * p, 10 + 22 * p, null, '#b8e4de', 2);
    }
    for (let k = 1; k < 23; k++) {
      const a = 26 * sin(k * 8 + phase) + k * .5;
      g.globalAlpha = (1 - k / 24) * (lit ? .72 : .17);
      line(a - 20, k * 5, a + 15 + 13 * cos(k * 3.2 + t), k * 5, k % 5 ? light : c, 2.5);
    }
    g.globalAlpha = 1;
    g.translate(0, 4 * sin(phase)); g.rotate(sin(phase - .1) * .042);
    // Riveted float and its two handrails.
    oval(0, -7, 67, 14, ink); oval(0, -16, 63, 13, c, paper, 2);
    for (const side of [-1, 1]) {
      line(24 * side, -18, 12 * side, -93, paper, 8);
      line(43 * side, -14, 20 * side, -92, c, 5);
      line(37 * side, -43, 13 * side, -43, light, 3);
    }
    g.fillStyle = ink; g.fillRect(-18, -80, 36, 57);
    g.fillStyle = c; g.fillRect(-15, -80, 30, 53);
    g.fillStyle = paper; g.fillRect(-15, -63, 30, 15);
    oval(0, -92, 29, 6, ink, light, 2);
    if (lit) {
      const glow = g.createRadialGradient(0, -124, 9, 0, -124, 111);
      glow.addColorStop(0, '#fffacbfa'); glow.addColorStop(.22, '#ffba5fc2');
      glow.addColorStop(1, '#ff882000');
      oval(0, -124, 111, 111, glow);
      const flash = Math.pow(.5 + .5 * sin(phase), 3);
      for (let j = 0; j < 8; j++) {
        const u = j * PI / 4, reach = 53 + (j % 2 ? 0 : 28) + 10 * flash;
        line(35 * cos(u), -124 + 35 * sin(u), reach * cos(u), -124 + reach * sin(u), gold, 3);
      }
    }
    oval(0, -124, 22, 22, lit ? '#fffcec' : ink, light, 5);
    if (!lit) line(-14, -110, 14, -138, light, 4);
    if (numbers) {
      g.globalAlpha = numbers;
      oval(-102, -85, 37, 37, ink, light, 2);
      g.fillStyle = paper; g.textAlign = 'center'; g.textBaseline = 'middle';
      g.font = 'bold 43px sans-serif'; g.fillText(String(i + 1), -102, -83);
    }
    g.restore();
  }
  g.save(); g.drawImage(coast, 0, 0, 1920, 1080);
  beam(); course();
  stations.forEach((point, i) => {if (arrivals[i]) station(point, i);});
  g.restore();
};
