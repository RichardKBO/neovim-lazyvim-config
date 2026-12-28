import { criarServidor } from "./servidor.js";

const host = "127.0.0.1";
const porta = Number(process.env.PORT ?? "3000");
const servidor = criarServidor();
servidor.listen(porta, host, () => {
  const endereco = servidor.address();
  if (endereco && typeof endereco !== "string") {
    console.log(`API em http://${host}:${endereco.port}/saude`);
  }
});
