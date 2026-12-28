export function soma(valores: readonly number[]): number {
  return valores.reduce((total, valor) => total + valor, 0);
}
