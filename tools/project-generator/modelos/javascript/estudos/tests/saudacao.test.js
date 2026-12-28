import assert from "node:assert/strict";
import { test } from "node:test";
import { criarPessoa } from "../src/modelos/pessoa.js";
import { saudar } from "../src/servicos/saudacao.js";

test("saúda pelo nome", () => {
  assert.equal(saudar(criarPessoa("JavaScript")), "Olá, JavaScript!");
});
