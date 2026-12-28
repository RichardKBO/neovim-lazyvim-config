import { criarPessoa } from "./modelos/pessoa.js";
import { saudar } from "./servicos/saudacao.js";

const pessoa = criarPessoa(process.argv[2] ?? "JavaScript");
const mensagem = saudar(pessoa);
console.log(mensagem);
