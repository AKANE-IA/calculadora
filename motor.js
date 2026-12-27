// Calcula sin ejecutar texto como código. Redondea solo al mostrar el resultado.
function calcular(texto) {
  function invalida() {
    throw new Error("Expresión inválida");
  }
  if (typeof texto !== "string") invalida();

  const numero = /[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?/y;
  let i = 0;

  function siguiente() {
    while (i < texto.length && /\s/.test(texto[i])) i++;
    return texto[i];
  }

  function factor() {
    siguiente();
    numero.lastIndex = i;
    const captura = numero.exec(texto);
    if (!captura) invalida();
    i = numero.lastIndex;
    const valor = Number(captura[0]);
    if (!Number.isFinite(valor)) invalida();
    const porcentaje = siguiente() === "%";
    if (porcentaje) i++;
    return { valor: porcentaje ? valor / 100 : valor, porcentaje };
  }

  function termino(base) {
    const primero = factor();
    let valor = primero.valor;
    let op = siguiente();
    // En suma o resta, un porcentaje aislado se aplica al acumulado.
    if (primero.porcentaje && op !== "*" && op !== "/") return base * valor;
    while (op === "*" || op === "/") {
      i++;
      const otro = factor().valor;
      if (op === "/" && otro === 0) throw new Error("División por cero");
      valor = op === "*" ? valor * otro : valor / otro;
      op = siguiente();
    }
    return valor;
  }

  let total = termino(1);
  while (i < texto.length) {
    const op = texto[i++];
    if (op !== "+" && op !== "-") invalida();
    const valor = termino(total);
    total += op === "+" ? valor : -valor;
  }
  if (!Number.isFinite(total)) invalida();
  return String(Number(total.toPrecision(12)));
}
