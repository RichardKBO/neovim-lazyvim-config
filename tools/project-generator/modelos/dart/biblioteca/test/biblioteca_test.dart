import 'package:@PACOTE@/biblioteca.dart';
import 'package:test/test.dart';

void main() {
  test('soma todos os valores', () {
    expect(soma([2, 3, 5]), 10);
  });
}
