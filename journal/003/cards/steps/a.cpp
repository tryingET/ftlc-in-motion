#include <cstdio>
#define RATE 1
#include "steps.h"
int east();
int main() {
  int a = next();
  int b = east();
  int c = next();
  int d = east();
  std::printf("%d %d %d %d\n", a, b, c, d);
}
