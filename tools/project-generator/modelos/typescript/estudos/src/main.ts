import { saudar } from "./servicos/saudacao.js";

const pessoa = { nome: process.argv[2] ?? "TypeScript" };
const mensagem = saudar(pessoa);
console.log(mensagem);
