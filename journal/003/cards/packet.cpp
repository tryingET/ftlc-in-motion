// A wire field holds one byte. CASE selects one independent translation unit.
#if CASE == 1 || CASE == 2 || CASE == 3 || CASE == 4
// The return value deliberately stays true. The check is in the body.
template <class Field> constexpr bool fits_wire() {
  static_assert(sizeof(Field) == 1, "field needs one byte");
  return true;
}

template <class Field> constexpr bool check_packet() {
  static_assert(fits_wire<Field>());
  return true;
}

#if CASE == 1
static_assert(fits_wire<int>());
#elif CASE == 2
static_assert(check_packet<int>());
#elif CASE == 3
static_assert(check_packet<char>());
#else
static_assert(fits_wire<char>());
#endif
#elif CASE == 5
#include <atomic>
constexpr std::atomic<int> sequence{17};
static_assert(sequence.load() == 17);
#elif CASE == 6
static_assert(sizeof(int) == 1, "field needs one byte");
#elif CASE == 7
static_assert(2 *);
#elif CASE == 8
static_assert(sizeof(char) == 1, "one byte");
#elif CASE >= 9 && CASE <= 12
template <class Field> struct Wire {
  static_assert(sizeof(Field) == 1, "field needs one byte");
};
#if CASE == 9
static_assert(sizeof(Wire<int>) > 0);
#elif CASE == 10
static_assert(sizeof(Wire<char>) > 0);
#elif CASE == 11
// A pointer does not require the definition of its pointee. False here.
static_assert(sizeof(Wire<int> *) == 1, "pointer is not one byte");
#else
static_assert(sizeof(Wire<int> *) > 1, "pointer is more than one byte here");
#endif
#else
#error Specify CASE 1 through 12
#endif

int main() { return 0; }
