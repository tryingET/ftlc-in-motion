// THREE LIGHTS | FTLC in Motion | #246
// vittorioromeo: reduced, tested and written with OpenAI Codex.
// How many lights does this compiler see?
// Switch Array below the chart. The named array is the control.
Choice sample("Array", 0, {"Temporary", "Named"});
Knob tide("Tide", 0.3, 0, 1);

int lights() {
  using IDs = int[];
  auto count = [](const auto &a) { return sizeof(a) / sizeof(a[0]); };
  if (sample == 0)
    return count(IDs{1, 2, 3});
  const IDs named{1, 2, 3};
  return count(named);
}

// Chart below. Every lit station has a solid core and four rays.
constexpr int ink = 0x061d32, foam = 0xb7e6de, amber = 0xff8a36;

void island(float x, float y, float r) {
  // Survey contours, from deep water to exposed rock.
  for (int j = 0; j < 8; ++j) {
    float a = r + .02f * j - tide * .09f;
    float ox = x + a, oy = y;
    for (int i = 1; i <= 76; ++i) {
      float u = i * (2 * pi / 76);
      float b = a * (1 + .19f * sin(3 * u) + .05f * sin(9 * u));
      float nx = x + b * cos(u), ny = y + b * .7f * sin(u);
      line(ox, oy, nx, ny, j == 0 ? 0x489c96 : 0x11495e, 1);
      ox = nx;
      oy = ny;
    }
  }
}

void light(float x, float y, bool on, float phase) {
  if (!on) {
    disc(x, y, .06f, ink);
    ring(x, y, .06f, foam, 1.5f);
    return;
  }
  ring(x, y, .12f + .06f * sin(phase), 0x955337, 1);
  for (int i = -1; i <= 1; i += 2) {
    line(x, y + i * .06f, x, y + i * .10f, amber, 2);
    line(x + i * .06f, y, x + i * .10f, y, amber, 2);
  }
  disc(x, y, .06f, amber);
  disc(x, y, .03f, 0xffecb2);
}

// The web host draws a 3D layer first. Leave it empty.
Surface shape(Vec3) { return {}; }

// On pause, Live refines the same frame without calling live_draw.
// Keep its last 2D layer visible during those extra samples.
void live_build() {
  auto &s = *runtime().shared;
  if (s.req.kind == LIVE_RENDER)
    s.rep.draw_count = g_screen.draw_count;
}

void live_draw(double t) {
  disc(0, 0, 10, ink);
  for (int i = -20; i <= 20; ++i) {
    float p = .20f * i;
    line(p, -4, p, 4, 0x0c334b, 1);
    line(-4, p, 4, p, 0x0c334b, 1);
  }
  island(-.86f, .29f, .31f);
  island(.86f, -.67f, .39f);
  island(.56f, .61f, .19f);
  for (int i = 0; i < 80; ++i) {
    float angle = i * (pi / 40);
    float x = cos(angle), y = sin(angle);
    float r = i % 5 == 0 ? .73f : .76f;
    line(x * r, y * r, x * .78f, y * .78f, 0x408294, 1);
  }
  ring(0, 0, .78f, 0x408294, 1);
  line(-.024f, .74f, 0, .83f, foam, 2);
  line(.024f, .74f, 0, .83f, foam, 2);

  // From the inlet to the headland.
  constexpr float x[] = {-.54f, -.05f, .54f};
  constexpr float y[] = {-.27f, .38f, -.04f};
  int n = lights();
  for (int i = 0; i < 2; ++i) {
    for (int j = 0; j < 9; ++j) {
      float u = j / 9.f, v = u + .065f;
      line(x[i] + u * (x[i + 1] - x[i]), y[i] + u * (y[i + 1] - y[i]), x[i] + v * (x[i + 1] - x[i]),
           y[i] + v * (y[i + 1] - y[i]), i + 1 < n ? amber : 0x6593a6, 2);
    }
  }
  for (int i = 0; i < 3; ++i)
    light(x[i], y[i], i < n, float(t * 2.4 - i * 1.9));

  words(-.88f, .91f, "THREE LIGHTS", foam, 12);
  words(-.27f, -.28f, format("{} / 3 lit", n), 0xffe6bc, 21);
  words(-.27f, -.49f, sample == 0 ? "TEMPORARY" : "NAMED", foam, 12);
}
