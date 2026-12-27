# AKANE · Calculadora

Una calculadora de bolsillo para escritorio y móvil. Funciona sin conexión, sin instalar paquetes y sin enviar tus operaciones a ningún servidor.

## Abrir la calculadora

Descarga el [proyecto en ZIP](https://github.com/AKANE-IA/calculadora/archive/refs/heads/main.zip), extrae la carpeta y abre **index.html** en tu navegador. Mantén **motor.js** junto a la página.

Usa los botones o el teclado. Enter calcula, Retroceso elimina la última cifra y Esc limpia la pantalla. Puedes escribir decimales con coma o punto. El botón ± cambia el signo del último número.

## Ejemplos

| Operación | Resultado |
| --- | ---: |
| 2 + 3 × 4 | 14 |
| 200 − 10 % | 180 |
| 200 × 10 % | 20 |
| 0.1 + 0.2 | 0.3 |

El historial conserva las últimas 30 operaciones en la página. Toca un resultado para reutilizarlo. Se borra al recargar o pulsar «Borrar historial».

La calculadora usa números de JavaScript y muestra hasta 12 cifras significativas. Los resultados pueden incluir redondeos.

## Pruebas

Abre **pruebas.html** en el navegador. Las 20 comprobaciones cubren operaciones, signos, precedencia, porcentajes, decimales y entradas inválidas. Para comprobar la interfaz, calcula 2 + 2, multiplica el resultado por 3 y recupera el primer resultado desde el historial.
