cmake_minimum_required(VERSION 3.20)
project(@PROJETO@ LANGUAGES CXX)

add_library(saudacao src/saudacao.cpp)
target_include_directories(saudacao PUBLIC include)
target_compile_features(saudacao PUBLIC cxx_std_20)

add_executable(app src/main.cpp)
target_link_libraries(app PRIVATE saudacao)

enable_testing()
add_executable(test_saudacao tests/test_saudacao.cpp)
target_link_libraries(test_saudacao PRIVATE saudacao)
add_test(NAME saudacao COMMAND test_saudacao)
