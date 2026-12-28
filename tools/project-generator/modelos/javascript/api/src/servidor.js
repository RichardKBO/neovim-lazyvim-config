import { createServer } from "node:http";

export function criarServidor() {
  return createServer((req, res) => {
    const rota = req.method === "GET" && req.url === "/saude";
    res.writeHead(rota ? 200 : 404, {
      "content-type": "application/json; charset=utf-8",
    });
    res.end(JSON.stringify(rota ? { status: "ok" } : { erro: "Rota ausente" }));
  });
}
