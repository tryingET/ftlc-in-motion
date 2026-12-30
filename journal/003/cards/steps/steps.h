#pragma once
#if CASE == 1 || CASE == 2
namespace {
enum class Ticket { step = RATE };
}
#define ADD static_cast<int>(Ticket::step)
#elif CASE == 3
#define ADD 1
#else
#error Select CASE 1 through 3
#endif
#if CASE == 2
static int tally;
static int next() { return tally += ADD; }
#else
template <class T> static int tally;
static int next() { return tally<int> += ADD; }
#endif
