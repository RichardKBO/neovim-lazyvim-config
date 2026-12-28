project('@PROJETO@', 'cpp', default_options: ['cpp_std=c++20'])

headers = include_directories('include')
saudacao = static_library('saudacao', 'src/saudacao.cpp', include_directories: headers)
library = declare_dependency(link_with: saudacao, include_directories: headers)

executable('app', 'src/main.cpp', dependencies: library)
test('saudacao', executable('test_saudacao', 'tests/test_saudacao.cpp', dependencies: library))
