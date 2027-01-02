# AKANE · Neko Calculator

A retro-inspired pocket calculator for the web and Windows. Use it in any modern browser without installing anything, or run the native Windows version built with Python and Tkinter.

![AKANE Calculator now on Windows, switching between light and dark themes](docs/windows-themes.gif)

**Desktop previews:** [Light theme](docs/windows-claro.png) · [Dark theme](docs/windows-oscuro.png) · [Web version](docs/calculadora.png). The desktop previews are exported directly from the application renderer.

## Getting started

- **Try it online:** [AKANE Calculator](https://akane-ia.github.io/calculadora/).
- **Download:** [Project ZIP](https://github.com/AKANE-IA/calculadora/archive/refs/heads/main.zip).
- **Releases:** [GitHub Releases](https://github.com/AKANE-IA/calculadora/releases).

To use the web calculator offline, extract the ZIP and open `index.html` in your browser. Keep `motor.js` in the same folder. Both versions use Spanish labels.

### Windows desktop

**New in v1.1.0:** AKANE is now a native Windows app. Designed for 64-bit Windows 10 or 11 (tested on Windows 11); you do not need to install Python. Choose one of these files from [GitHub Releases](https://github.com/AKANE-IA/calculadora/releases):

- **Installer:** `AKANE-Calculadora-Setup-1.1.0.exe` installs the calculator for your user only, without administrator rights, in `%LOCALAPPDATA%\Programs\AKANE Calculadora`. It adds a Start menu shortcut.
- **Portable:** extract `AKANE-Calculadora-windows.zip` and open `AKANE-Calculadora.exe`.

To remove the installed version, close the calculator and use **Settings > Apps > Installed apps**. Your theme preference is kept. To remove it too, delete the `%LOCALAPPDATA%\AKANE Calculadora` folder.

The app is not code-signed, so Windows SmartScreen may show a warning. You can compare your download with `SHA256SUMS.txt`:

```powershell
Get-FileHash .\AKANE-Calculadora-Setup-1.1.0.exe
```

The calculator floats on the desktop without a Windows title bar and adapts to the Windows display scale:

- Drag the top of the calculator to move it.
- Drag the dotted corner at the bottom right to resize it.
- Use **−** to minimize it to the taskbar, and **✕** or Alt + F4 to close it.

### Run the Windows version from source

The desktop version is a native Tkinter window, not a web view. Install [Python 3.14](https://www.python.org/downloads/windows/) with Tcl/Tk support and run this from the project folder. No additional packages are needed.

```powershell
py -3.14 desktop\main.py
```

### Build a portable Windows executable

```powershell
powershell -ExecutionPolicy RemoteSigned -File desktop\build.ps1
```

The script needs Python 3.14 and, to download the build tools, an internet connection. If the `py` launcher is unavailable, add `-Python C:\path\to\python.exe`.

It creates an isolated environment in `desktop\.venv-build`, installs the PyInstaller version pinned in `desktop\requirements-build.txt`, runs the tests, generates the icon, and checks that the finished executable starts and calculates. The output is written to `desktop\dist`:

- `AKANE-Calculadora.exe`, which runs without installing Python.
- `LICENSE.txt`, the license of this project.
- `third-party-licenses`, with the license notices for the bundled Python, Tcl, Tk, and PyInstaller components.
- `AKANE-Calculadora-windows.zip`, which contains all of the above.
- `SHA256SUMS.txt`, with the checksums of the executable and the ZIP.

To share the calculator, use the ZIP or the complete `dist` folder so that the license notices stay with the executable.

The versions of all build packages are recorded in `desktop\build\build-environment.txt`.

### Build the Windows installer

Build the portable executable first, then run:

```powershell
powershell -ExecutionPolicy RemoteSigned -File desktop\installer\prepare-inno.ps1
powershell -ExecutionPolicy RemoteSigned -File desktop\installer\build-installer.ps1
```

The first script downloads the official [Inno Setup](https://jrsoftware.org/isinfo.php) 6.7.3 compiler, checks its SHA-256 and digital signature, and extracts it in portable mode to `desktop\.inno`. If you already have Inno Setup, skip it and add `-Iscc C:\path\to\ISCC.exe` to the second command.

The second script writes the installer to `desktop\dist` and adds its checksum to `SHA256SUMS.txt`. The installer also includes the Inno Setup license notice.

## Features

- Light and dark themes. Select **☾** or **☀** next to **Historial** to switch.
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
| `x` | Multiply |
| Tab, Shift + Tab | Move between buttons |
| Space | Press the focused button |

The **±** button changes the sign of the last number.

### Examples

| Expression | Result |
| --- | ---: |
| 2 + 3 × 4 | 14 |
| 200 − 10 % | 180 |
| 200 × 10 % | 20 |
| 0.1 + 0.2 | 0.3 |

## Privacy and precision

Read the [Privacy Policy](https://akane-ia.github.io/calculadora/privacy.html) for the web, Windows desktop and Microsoft Store versions.

Calculations run entirely in your browser or on your PC and require no external services. Neither version sends expressions or results to a server, and the desktop version makes no network connections. History is kept in memory only. It is cleared when you reload the page, close the desktop window, or select **Borrar historial** (Clear history).

The theme is the only saved preference:

- **Web:** the `akane-tema` entry in the browser's `localStorage`.
- **Windows:** `%LOCALAPPDATA%\AKANE Calculadora\preferencias.json`.

If the preference cannot be saved, the calculator still works and the selected theme lasts until you close it.

Both calculation engines use double-precision numbers and display up to 12 significant digits. Results may be rounded.

## Tests

### Windows desktop

```powershell
py -3.14 -m unittest discover -s desktop\tests -t desktop
```

The tests cover the same 20 arithmetic cases as the web version, number formatting, input, history, themes, and keyboard and mouse control. The interface tests briefly open calculator windows.

To test installing, reinstalling, and uninstalling:

```powershell
powershell -ExecutionPolicy RemoteSigned -File desktop\installer\test-installer.ps1
```

This uses a separate QA identity and a temporary folder inside `desktop\build\qa`. It briefly adds an **AKANE Calculadora QA** entry to the Start menu and the installed apps list, and checks that any real installation and your preferences stay unchanged.

### Web

Open `pruebas.html` in your browser with `motor.js` in the same folder. The 20 tests cover arithmetic operations, signs, precedence, percentages, decimal numbers, and invalid input.

To check the interface, calculate 2 + 2, multiply the result by 3, and retrieve the first result from **Historial** (History).

## License and credits

Released under the [MIT License](LICENSE).

Built by **AKANE & Miquiliztli**. The black cat icon in `desktop/akane/assets` is original artwork by AKANE & Miquiliztli, released under the same MIT License.
