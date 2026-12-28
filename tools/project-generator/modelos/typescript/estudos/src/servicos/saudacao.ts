import type { Pessoa } from "../modelos/pessoa.js";

export function saudar(pessoa: Pessoa): string {
  return `Olá, ${pessoa.nome}!`;
}
