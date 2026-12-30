// Cargo Crane | #259 alexey-milovidov
// Found and reduced by GroeneAI.
// Both calls should lift 2 crates. Try changing manifest to 3.
Choice lookup("Call", 0, {"Plain", "Qualified"});
Knob lift("Lift", .6, 0, 1);
constexpr int manifest = 2;
static_assert(manifest >= 1 && manifest <= 3, "The sling has three slots");

// Hidden inside port:
int crates(std::string_view &) { return 1; }
namespace port {
int crates(const std::string_view &) { return manifest; }
int loaded(std::string_view bill) {
  if (lookup == 0)
    return crates(bill);
  return port::crates(bill);
}
} // namespace port

Surface shape(Vec3) { return {}; }
void live_build() {
  auto &s = *runtime().shared;
  if (s.req.kind == LIVE_RENDER)
    s.rep.draw_count = g_screen.draw_count;
}

constexpr int ink = 0x092e44, red = 0xc13e1d, gold = 0xffcc63, ivory = 0xfff5d2;

void paint(float x, float y, float w, float h, int colour) {
  for (int i = 0; i <= 160 * h; ++i)
    line(x, y + i / 160.f, x + w, y + i / 160.f, colour, 5);
}

void harbour(float t) {
  disc(0, 0, 10, 0xffd791);
  disc(.48, .33, .41, ivory);
  for (int i = 0; i < 24; ++i) {
    float x = -1.4f + .12f * i, h = .46f + .2f * sin(17 * x);
    paint(x, -.62, .08, h, 0xd99061);
    line(x + .04, -.62 + h, x + .04, -.52 + h, 0xd99061, 2);
  }
  paint(-3, -1.8, 6, 1.21, ink);
  for (int i = 0; i < 70; ++i) {
    float x = 1.4f * sin(8.f * i) + .05f * sin(t + i), y = -.61f - .026f * (i % 6);
    line(x, y, x + .095, y, i % 3 ? 0x218089 : gold, 2);
  }
  float y = -.57f + .01f * sin(t * 3);
  paint(.23, y, .41, .13, ivory);
  paint(.23, y + .08, .45, .014, red);
  paint(.33, y + .14, .06, .10, ink);
  for (int i = 0; i < 4; i++)
    disc(.30f + .09f * i, y + .045, .023, ink);
  for (int i = 0; i < 20; i++)
    line(.04 + i * .005, y - i * .005, .96 - i * .006, y - i * .005, i < 5 ? red : 0x287a84, 3);
}

void crane() {
  paint(-3, -.6, 2.77, .16, ink);
  for (int i = 0; i < 7; ++i) {
    float x = -.96f + i * .11f;
    line(x, -.56, x + .07, -.48, gold, 5);
  }
  for (int i = 0; i < 8; i++) {
    float y = -.44f + .135f * i;
    line(-.75, y, -.55, y + .135, red, 4);
    line(-.55, y, -.75, y + .135, red, 4);
  }
  line(-.75, -.44, -.75, .65, ink, 7);
  line(-.55, -.44, -.55, .65, ink, 7);
  line(-.74, .61, -.65, .90, red, 6);
  line(-.55, .61, -.65, .90, red, 6);
  for (int i = 0; i < 4; i++)
    line(-.65, .90, -.9 + .58 * i, .62, ink, 2);
  disc(-.65, .90, .04, red);
  paint(-.92, .52, 1.83, .11, red);
  for (int i = 0; i < 15; i++)
    disc(-.85f + .12f * i, .575, .025, ink);
  paint(-.69, .2, .39, .29, red);
  paint(-.65, .3, .31, .15, ink);
  line(-.48, .3, -.48, .45, red, 3);
}

void live_draw(double t) {
  harbour(t);
  crane();
  int n = port::loaded("dock 07");
  float y = -.35f + .44f * lift;
  line(.36, .6, .36, y + .33, ink, 4);
  disc(.36, .58, .087, ink);
  disc(.36, .58, .04, gold);
  line(-.06, y, .36, y + .33, ink, 3);
  line(.78, y, .36, y + .33, ink, 3);
  disc(.36, y + .33, .038, ink);
  paint(-.08, y - .04, .88, .04, ink);
  for (int i = 0; i < manifest; ++i) {
    float x = .10f + .26f * i;
    if (i < n) {
      paint(x - .12, y, .24, .20, 0x007579);
      paint(x - .11, y + .02, .22, .16, 0xffc35a);
      line(x - .09, y + .04, x + .09, y + .16, ink, 2);
      line(x + .09, y + .04, x - .09, y + .16, ink, 2);
    } else {
      ring(x, y + .10, .083, ink, 2);
      line(x - .045, y + .10, x + .045, y + .10, ink, 3);
    }
  }
  paint(-.07, .76, 1, .32, ink);
  words(.01, .94, format("{} / {} crates", n, manifest), ivory, 22);
  words(-.86, -.82, lookup == 0 ? "crates(bill)" : "port::crates(bill)", ivory, 18);
}
