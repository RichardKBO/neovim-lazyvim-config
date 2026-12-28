#include "saudacao.hpp"

#include <iostream>

int main(int argc, char* argv[]) {
  std::cout << saudacao(argc > 1 ? argv[1] : "mundo") << '\n';
}
