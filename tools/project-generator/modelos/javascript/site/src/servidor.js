import { readFile } from "node:fs/promises";
import { createServer } from "node:http";

/** @type {Map<string, [string, string]>} */
const rotas = new Map([
  ["/", ["index.html", "text/html"]],
  ["/style.css", ["style.css", "text/css"]],
  ["/contador.js", ["contador.js", "text/javascript"]],
]);

export function criarServidor() {
  return createServer(async (req, res) => {
    const arquivo = rotas.get(req.url ?? "");
    if (!arquivo || req.method !== "GET") {
      res.writeHead(404).end();
      return;
    }
    const [nome, mime] = arquivo;
    try {
      const conteudo = await readFile(new URL(nome, import.meta.url));
      res.writeHead(200, { "content-type": `${mime}; charset=utf-8` });
      res.end(conteudo);
    } catch {
      res.writeHead(500).end();
    }
  });
}
