import assert from "node:assert/strict";
import { test } from "node:test";
import { saudar } from "../src/servicos/saudacao.js";

test("saúda pelo nome", () => {
  assert.equal(saudar({ nome: "TypeScript" }), "Olá, TypeScript!");
});
