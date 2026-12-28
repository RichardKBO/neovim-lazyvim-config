import assert from "node:assert/strict";
import { once } from "node:events";
import { test } from "node:test";
import { criarServidor } from "../src/servidor.js";

test("entrega a página e o módulo JavaScript", async (t) => {
  const servidor = criarServidor();
  t.after(() => servidor.close());
  servidor.listen(0, "127.0.0.1");
  await once(servidor, "listening");
  const endereco = servidor.address();
  assert(endereco && typeof endereco !== "string");

  const base = `http://127.0.0.1:${endereco.port}`;
  const pagina = await fetch(base);
  assert.equal(pagina.status, 200);
  assert.match(await pagina.text(), /<h1>Contador<\/h1>/);
  const modulo = await fetch(`${base}/contador.js`);
  assert.match(modulo.headers.get("content-type") ?? "", /text\/javascript/);
  await modulo.text();
});
