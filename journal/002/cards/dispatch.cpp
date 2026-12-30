// Two doors: raw pointer or generic cursor. Both have to reach parcel 7.
#include <iostream>
#include <string>
#include <type_traits>
#include <vector>

void door(int *p) { std::cout << "pointer " << *p << '\n'; }
void door(char *p) { std::cout << "pointer " << *p << '\n'; }

template <class Cursor> void door(Cursor p) { std::cout << "cursor " << *p << '\n'; }

template <class T> void classify() {
  std::cout << std::is_pointer_v<T> << ' ' << std::is_class_v<T> << '\n';
}

int main() {
  std::vector<int> numbers{7, 8, 9};
  std::string letters("789");
#if CASE == 1
  door(numbers.begin());
#elif CASE == 2
  door(numbers.data());
#elif CASE == 3
  door(letters.begin());
#elif CASE == 4
  door(letters.data());
#elif CASE == 5
  int *it = numbers.begin();
  door(it);
#elif CASE == 6
  char *it = letters.begin();
  door(it);
#elif CASE == 7
  classify<decltype(numbers.begin())>();
#elif CASE == 8
  classify<decltype(letters.begin())>();
#elif CASE == 9
  door(&*numbers.begin());
#elif CASE == 10
  door(&*letters.begin());
#else
#error Select CASE 1 through 10
#endif
}
