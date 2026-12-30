// THE EXTRA PASSENGER | FTLC #681
// pakompom credits GPT-6.3 Astra
// for finding and writing up #681.
// Switch Base, then change Tickets.
// Both casts should keep n. For a
// real call, remove both aliases.
Choice extra("Base", 0, {"Added", "Removed"});
Choice tickets("Tickets", 2, {"1", "2", "3", "4"});

struct Dock {
  int Count(int n) { return n + 1; }
};
struct Empty {};
struct Ferry : Dock, Empty {
  int board(int n) {
    using Count = int;
    return Count(n);
  }
};
struct Control : Dock {
  int board(int n) {
    using Count = int;
    return Count(n);
  }
};

// A two-dimensional print. Keep it on screen during Live's paused redraws.
Surface shape(Vec3) { return {}; }
void live_build() {
  auto &s = *runtime().shared;
  if (s.req.kind == LIVE_RENDER)
    s.rep.draw_count = g_screen.draw_count;
}

constexpr int navy = 0x112f46, paper = 0xfff0ce, sun = 0xffb042, red = 0xdf482f;

// A strip tapers from its bottom edge to its top edge.
void strip(float left, float right, float bottom, float top, int color, float flare = 0) {
  for (float y = bottom; y < top; y += .003f) {
    float a = flare * (y - bottom) / (top - bottom);
    line(left - a, y, right + a, y, color, 2);
  }
}

void traveller(float x, float y, int coat, bool guest) {
  strip(x - .083f, x + .083f, y, y + .136f, coat, -.032f);
  disc(x, y + .182f, .059f, navy);
  disc(x + .012f, y + .174f, .043f, 0xffcb89);
  disc(x + .029f, y + .179f, .008f, navy);
  strip(x - .069f, x + .064f, y + .199f, y + .219f, navy);
  if (guest) {
    strip(x - .035f, x + .035f, y + .219f, y + .296f, navy, .014f);
    ring(x, y + .062f, .032f, paper, 2);
  } else {
    strip(x - .049f, x + .04f, y + .218f, y + .253f, coat, -.014f);
    line(x - .042f, y + .117f, x + .039f, y + .085f, paper, 2);
  }
}

void live_draw(double t) {
  int n = tickets + 1;
  int aboard = extra == 0 ? Ferry().board(n) : Control().board(n);
  float bob = .018f * sin(t * 2);
  disc(0, 0, 10, paper);
  disc(.48f, .216f, .354f, sun);
  // Gulls circling the sun.
  for (int i = 0; i < 3; ++i) {
    float x = -.65f + .24f * i, y = .4f + .093f * sin(1.7f * i);
    float flap = .03f + .028f * sin(t * 3 + i);
    line(x - .089f, y + flap, x, y, navy, 2);
    line(x, y, x + .089f, y + flap, navy, 2);
  }
  // Water, cabin and smokestack.
  strip(-4, 4, -1.08f, -.21f, 0x187883);
  strip(.32f, .67f, bob - .17f, bob + .125f, navy);
  strip(.39f, .54f, bob + .12f, bob + .348f, red);
  strip(.38f, .55f, bob + .31f, bob + .348f, navy);
  for (int i = 0; i < 3; ++i) {
    float f = float(i) + .21f * sin(t * 2 + i);
    disc(.426f - f * .113f, bob + .424f + .047f * f, .04f + .013f * f, 0xfff9ea);
    strip(.36f + i * .1f, .43f + i * .1f, bob - .044f, bob + .077f, paper);
  }
  strip(.276f, .723f, bob + .095f, bob + .133f, navy);
  for (int i = 0; i < aboard; ++i) {
    bool guest = i >= n;
    traveller(-.632f + i * .197f, bob - .146f, guest ? red : (i % 2 ? 0x15737c : navy), guest);
  }
  strip(-.60f, .65f, bob - .444f, bob - .146f, red, .166f);
  strip(-.762f, .815f, bob - .177f, bob - .139f, navy);
  for (int i = 0; i < 7; ++i) {
    float x = -.516f + i * .177f;
    disc(x, bob - .279f, .05f, paper);
    disc(x, bob - .279f, .035f, navy);
  }
  // Moving scallops cut into the waterline.
  for (int i = -26; i <= 26; ++i) {
    float x = i * .17f + .075f * sin(t * 1.7);
    disc(x, -.48f, .103f, 0x187883);
    line(x - .06f, -.51f, x + .043f, -.51f, 0x88d2be, 2);
    disc(x + .067f, -.73f, .126f, navy);
  }
  strip(-4, 4, -3, -.73f, navy);
  words(-.86f, .89f, "THE EXTRA PASSENGER", navy, 13);
  words(-.86f, .74f, format("Expected {}   /   Aboard {}", n, aboard), navy, 20);
  words(-.86f, -.72f, extra == 0 ? "EMPTY BASE ADDED" : "EMPTY BASE REMOVED", paper, 13);
  words(-.86f, -.85f, aboard == n ? "One passenger per ticket" : "Extra: look for the top hat", sun,
        13);
}
