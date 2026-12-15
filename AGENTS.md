# Desarrollo de Nokia105-Debloater

## Antes de cambiar código

Lee README.md y ejecuta `git status --short --branch`. Respeta los cambios
locales. Trabaja en una mejora por vez y define cómo comprobarla.
Mantén `debloat.py` limitado a archivos locales. La descarga de firmware y
los controladores son externos. Aísla el acceso USB en `flash_firmware.py`.

## Recorrido del código

- `python debloat.py --help` muestra el contrato de la CLI. Empieza con
  `python debloat.py copia.bin --listar`. Para automatizar una prueba usa
  `--ocultar` con IDs conocidos de esa copia y `-o` con una ruta nueva.
  Vuelve a listar el resultado y comprueba el orden de las entradas restantes.
- `inspect_firmware.py` valida modelo, versión, registros y cuadrícula.
  Conserva su interfaz de inspección de solo lectura.
- `debloat.py` vincula IDs a nombres en APPS. `menus` valida ambas listas
  y `patch` genera bytes nuevos. Los registros 713, 707 y 706 describen el
  menú activo. El 680 tiene su propio orden y puede incluir entradas extra.
  Filtra cada lista por separado y actualiza la suma de cada registro.
- `tests/test_debloat.py` construye imágenes sintéticas. Usa estas imágenes
  para reproducir fallos sin depender de datos privados.
- `python flash_firmware.py original.bin edited.bin` valida sin USB.
  `--check-device` carga el lector en RAM y compara sin escribir la flash.
  `--write` requiere autorización explícita del propietario y confirmación
  interactiva. Para desarrollo usa el teléfono simulado de
  `tests/test_flash_firmware.py`. No pruebes escrituras en hardware por defecto.

## Añadir funciones

Para identificar una app, contrasta su ID con recursos del firmware o con
el menú observado en el emulador. Documenta la evidencia en el cambio.
Nunca deduzcas un nombre por posición. Conserva los IDs desconocidos.
Para otra versión, define y prueba su perfil de forma independiente antes
de aceptar imágenes nuevas. No relajes las comprobaciones del perfil actual.

Mantén separadas la transformación y la interacción. No sobrescribas archivos.
No publiques volcados, recursos extraídos, identificadores personales ni
capturas con datos del teléfono.

## Comprobaciones

Ejecuta `python -m unittest discover -s tests -v` y `git diff --check`.
Incluye pruebas de orden variable, entradas inválidas y conservación del
original. Actualiza README.md y la ayuda si cambia la CLI. Indica qué se
verificó con datos sintéticos, imágenes locales, emulador o hardware.
