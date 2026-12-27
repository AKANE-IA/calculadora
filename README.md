# AKANE · Calculadora neko

Una calculadora de bolsillo con estética retro, diseñada para escritorio y móvil. Realiza operaciones cotidianas desde el navegador, sin instalar programas ni paquetes adicionales.

![Captura real de la calculadora AKANE, con pantalla verde, teclado numérico y botones de colores](docs/calculadora.png)

## Cómo empezar

- **Abrir en línea:** [AKANE · Calculadora](https://akane-ia.github.io/calculadora/) (dirección prevista de GitHub Pages, pendiente de publicación).
- **Descargar:** [ZIP del proyecto](https://github.com/AKANE-IA/calculadora/archive/refs/heads/main.zip).
- **Versiones:** [GitHub Releases](https://github.com/AKANE-IA/calculadora/releases) (las versiones estarán disponibles cuando se publiquen).

Para usarla sin conexión, extrae el ZIP y abre `index.html` en tu navegador. Mantén `motor.js` en la misma carpeta.

## Qué puedes hacer

- Sumar, restar, multiplicar y dividir respetando la precedencia de las operaciones.
- Calcular porcentajes, introducir números negativos y usar decimales con coma o punto.
- Usar el teclado del dispositivo o los botones de la calculadora.
- Consultar las últimas 30 operaciones desde **Historial** y tocar un resultado para reutilizarlo.

| Teclado | Acción |
| --- | --- |
| Enter | Calcular |
| Retroceso | Borrar el último carácter |
| Esc o Supr | Limpiar la pantalla |
| `.` o `,` | Separador decimal |
| `+`, `-`, `*`, `/`, `%` | Operaciones |

El botón **±** cambia el signo del último número.

### Ejemplos

| Operación | Resultado |
| --- | ---: |
| 2 + 3 × 4 | 14 |
| 200 − 10 % | 180 |
| 200 × 10 % | 20 |
| 0.1 + 0.2 | 0.3 |

## Privacidad y precisión

La aplicación es estática: el cálculo se ejecuta en tu navegador, sin servicios externos necesarios. No envía las operaciones a un servidor. El historial vive durante la sesión de la página y se borra al recargar o pulsar **Borrar historial**.

El motor utiliza números de JavaScript y muestra hasta 12 cifras significativas. Los resultados pueden incluir redondeos.

## Pruebas

Abre `pruebas.html` en el navegador con `motor.js` en la misma carpeta. Las 20 pruebas comprueban operaciones, signos, precedencia, porcentajes, decimales y entradas inválidas.

Para comprobar el flujo completo de la interfaz, calcula 2 + 2, multiplica el resultado por 3 y recupera el primer resultado desde **Historial**.
