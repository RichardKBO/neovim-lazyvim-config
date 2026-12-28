import 'package:@PACOTE@/modelos/pessoa.dart';
import 'package:@PACOTE@/servicos/saudacao.dart';
import 'package:test/test.dart';

void main() {
  test('saúda pelo nome', () {
    expect(saudar(const Pessoa('Lia')), 'Olá, Lia!');
  });
}
