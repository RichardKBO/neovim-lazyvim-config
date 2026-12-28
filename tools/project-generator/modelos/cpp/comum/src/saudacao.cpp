#include "saudacao.hpp"

std::string saudacao(std::string_view nome) {
  return "Olá, " + std::string(nome) + "!";
}
