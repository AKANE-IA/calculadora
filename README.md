# AKANE · Neko Calculator

A retro-inspired pocket calculator for desktop and mobile. Perform everyday calculations in your browser without installing any software or additional packages.

![Screenshot of the AKANE calculator, showing its green display, number pad, and colorful buttons](docs/calculadora.png)

## Getting started

- **Try it online:** [AKANE Calculator](https://akane-ia.github.io/calculadora/).
- **Download:** [Project ZIP](https://github.com/AKANE-IA/calculadora/archive/refs/heads/main.zip).
- **Releases:** [GitHub Releases](https://github.com/AKANE-IA/calculadora/releases).

To use the calculator offline, extract the ZIP and open `index.html` in your browser. Keep `motor.js` in the same folder. The current calculator interface uses Spanish labels.

## Features

- Addition, subtraction, multiplication, and division, following the standard order of operations.
- Percentages, negative numbers, and decimals using either a comma or a period.
- Input via your device's keyboard or the on-screen buttons.
- History of the last 30 calculations. Open **Historial** (History) and select a result to use it again.

| Keyboard | Action |
| --- | --- |
| Enter | Calculate |
| Backspace | Delete the last character |
| Esc or Delete | Clear the display |
| `.` or `,` | Decimal separator |
| `+`, `-`, `*`, `/`, `%` | Operations |

The **±** button changes the sign of the last number.

### Examples

| Expression | Result |
| --- | ---: |
| 2 + 3 × 4 | 14 |
| 200 − 10 % | 180 |
| 200 × 10 % | 20 |
| 0.1 + 0.2 | 0.3 |

## Privacy and precision

This is a static application. Calculations run entirely in your browser and require no external services. It does not send expressions or results to a server. History is kept in memory for the current page session and is cleared when you reload the page or select **Borrar historial** (Clear history).

The calculation engine uses JavaScript numbers and displays up to 12 significant digits. Results may be rounded.

## Tests

Open `pruebas.html` in your browser with `motor.js` in the same folder. The 20 tests cover arithmetic operations, signs, precedence, percentages, decimal numbers, and invalid input.

To check the interface, calculate 2 + 2, multiply the result by 3, and retrieve the first result from **Historial** (History).

## License and credits

Released under the [MIT License](LICENSE).

Built by **AKANE & Miquiliztli**.
