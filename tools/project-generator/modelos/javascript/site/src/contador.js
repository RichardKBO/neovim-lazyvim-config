const total = document.querySelector("#total");
const botao = document.querySelector("#incrementar");
let valor = 0;

botao?.addEventListener("click", () => {
  if (total) total.textContent = String(++valor);
});
