// Compara a inferencia JS (index.html) com as probabilidades do Keras (casos_teste.json).
// Uso: node teste_paridade.js   (rodar na pasta simulador)
const fs = require("fs");
const path = require("path");

const dir = __dirname;
const html = fs.readFileSync(path.join(dir, "index.html"), "utf8");
const ini = html.indexOf("function conv(");
const fim = html.indexOf("  // ---- loop");
if (ini < 0 || fim < 0) throw new Error("marcadores nao encontrados em index.html");

const pesos = JSON.parse(fs.readFileSync(path.join(dir, "..", "modelo", "saida", "pesos.json"), "utf8"));
const casos = JSON.parse(fs.readFileSync(path.join(dir, "casos_teste.json"), "utf8"));

const fabrica = new Function("PESOS", "N", html.slice(ini, fim) + "\nreturn inferir;");
const inferir = fabrica(pesos, 96);

let maxDif = 0, acertos = 0;
for (const c of casos) {
  const p = inferir(Float32Array.from(c.x));
  maxDif = Math.max(maxDif, Math.abs(p - c.p_keras));
  if ((p >= 0.5) === (c.p_keras >= 0.5)) acertos++;
}
console.log(`casos: ${casos.length}`);
console.log(`diferenca maxima (JS vs Keras): ${maxDif.toExponential(2)}`);
console.log(`concordancia de classe: ${acertos}/${casos.length}`);
if (maxDif > 1e-3) { console.error("FALHA: divergencia acima de 1e-3"); process.exit(1); }
console.log("OK: inferencia JS bate com o Keras");
