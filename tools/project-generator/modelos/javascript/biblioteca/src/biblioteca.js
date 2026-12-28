/** @param {readonly number[]} valores */
export function soma(valores) {
  return valores.reduce((total, valor) => total + valor, 0);
}
