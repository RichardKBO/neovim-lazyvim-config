import assert from "node:assert/strict";
import { once } from "node:events";
import { test } from "node:test";
import { criarServidor } from "../src/servidor.js";

test("responde à rota de saúde e retorna 404 para uma rota ausente", async (t) => {
  const servidor = criarServidor();
  t.after(() => servidor.close());
  servidor.listen(0, "127.0.0.1");
  await once(servidor, "listening");
  const endereco = servidor.address();
  assert(endereco && typeof endereco !== "string");

  const base = `http://127.0.0.1:${endereco.port}`;
  const saude = await fetch(`${base}/saude`);
  assert.equal(saude.status, 200);
  assert.deepEqual(await saude.json(), { status: "ok" });
  const ausente = await fetch(`${base}/ausente`);
  assert.equal(ausente.status, 404);
  await ausente.text();
});
