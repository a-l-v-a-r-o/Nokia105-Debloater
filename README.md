# Nokia105-Debloater

Proyecto de una aplicación de escritorio para ocultar juegos preinstalados del menú del Nokia 105 y conservar Snake por defecto. El cambio modifica la configuración del menú. El código de los juegos sigue en el firmware.

## Estado y alcance

El prototipo detectó un Nokia 105 (2024) TA-1684 por USB, creó y verificó una copia completa, modificó el menú y comprobó la escritura mediante una lectura posterior. El usuario confirmó en el teléfono físico que Snake seguía visible y los otros seis juegos habían desaparecido. También se probó el cambio del menú en un emulador.

El prototipo depende de la imagen, la huella y la distribución de memoria de la unidad probada. Quedan pendientes la generalización, la restauración física, la interfaz gráfica y el instalador. La primera versión tendrá como objetivo Windows 10 y 11 de 64 bits, con interfaz en español e inglés.

## Compatibilidad

| Dispositivo | Estado |
|---|---|
| Nokia 105 (2024) TA-1684 | Una unidad probada con el prototipo |
| Nokia 105 (2024) TA-1627 y TA-1683 | Pendientes de validar |
| Nokia 105 (2023), Nokia 105 4G y Nokia 110 | Pendientes de investigación |

Cada perfil deberá identificar una variante de firmware, validar las tablas y sus límites y bloquear la escritura si la imagen resulta desconocida o incompatible. El nombre comercial o el identificador USB por sí solos son insuficientes para seleccionar un perfil de escritura.

## Flujo de la aplicación

1. Abrir la aplicación y comprobar WinUSB. Mostrar cómo conectar el teléfono apagado en modo de arranque. En el TA-1684 probado se mantiene pulsado el asterisco mientras se conecta el USB.
2. Leer el dispositivo, identificar la variante y comprobar si hay un perfil compatible.
3. Crear una copia de seguridad local y verificar su integridad antes de habilitar los cambios.
4. Mostrar los juegos detectados y permitir seleccionarlos individualmente.
5. Mostrar los cambios previstos y aplicar únicamente los sectores necesarios. Verificar cada escritura mediante lectura y comprobar la imagen resultante.
6. Guiar el reinicio y la comprobación del menú. Ofrecer la restauración desde una copia verificada de ese teléfono y documentar cómo actuar ante interrupciones.

| Juego | Ocultar por defecto |
|---|---|
| Snake | No |
| Racing Attack | Sí |
| Doodle Jump | Sí |
| Crossy Road | Sí |
| Football Cup | Sí |
| Arrow Master | Sí |
| Blackjack | Sí |

La interfaz mostrará los datos del dispositivo, el progreso, la ubicación de las copias y mensajes de error que permitan actuar sin incluir datos personales.

## Diseño técnico

- Python 3.12 y PySide6 para la aplicación. PyUSB y libusb con WinUSB para la conexión. PyInstaller para empaquetar y pytest para las pruebas.
- Separar interfaz, transporte USB, análisis del firmware, transformación del menú, copias, escritura, verificación y recuperación.
- Conservar el orden de las entradas restantes y actualizar la lista de aplicaciones, la cuadrícula, su contador y las sumas de comprobación correspondientes al perfil. Mantener todos los cambios dentro de los sectores autorizados.
- Mantener copias locales por dispositivo y comprobar su integridad. Verificar el comportamiento al repetir una operación y ante una escritura interrumpida.

### Código del prototipo que se puede adaptar

| Archivo del prototipo | Uso |
|---|---|
| `menu_snake.py` | Lógica de transformación y verificación de las tablas |
| `restaurar.py` | Transporte USB y lógica de recuperación |
| `Read-Nokia.ps1` | Lectura y diagnóstico de la memoria |
| `Inspect-Nokia.ps1` | Diagnóstico de conexión y controladores |
| `Abrir-Nokia.pyw` | Referencia para las pruebas locales en el emulador |

Estos archivos están en el proyecto privado del prototipo. Al adaptar el código, retirar las rutas, huellas e imágenes personales y usar entradas sintéticas en las pruebas públicas.

### Estructura prevista

```text
src/
  main.py
  ui/
  core/
  profiles/
tests/
docs/
  installation.md
  usage.md
  recovery.md
  supported-devices.md
assets/
.github/
  workflows/
  ISSUE_TEMPLATE/
pyproject.toml
THIRD_PARTY_NOTICES.md
```

## Plan de trabajo

1. **Preparar el repositorio.** Mantener `main` como rama de publicación y `develop` como rama de integración. Añadir instrucciones de desarrollo y documentar la procedencia y licencia de las dependencias.
2. **Generalizar el prototipo.** Separar la detección y la transformación del firmware. Eliminar las dependencias de imágenes privadas. Implementar el perfil TA-1684, la selección individual y la validación previa a la escritura.
3. **Implementar la interfaz y la recuperación.** Añadir el asistente USB, la selección de juegos, el progreso y el gestor de copias.
4. **Probar el flujo completo.** Usar datos sintéticos, emulador y teléfonos físicos. Probar restauración, desconexiones, firmware desconocido, una segunda unidad TA-1684 y la conservación de contactos, mensajes y ajustes.
5. **Publicar una versión experimental.** Compilar para Windows con GitHub Actions y distribuir por GitHub Releases. Incluir guía de uso, recuperación, variantes verificadas y plantilla de solicitudes de compatibilidad que evite pedir volcados completos.

| Hito propuesto | Entrega |
|---|---|
| `v0.1.0-alpha` | Prototipo generalizado para TA-1684 |
| `v0.2.0-alpha` | Interfaz gráfica |
| `v0.3.0-beta` | Restauración comprobada en hardware |
| `v0.4.0-beta` | Pruebas en varias unidades |
| `v1.0.0` | Primera versión estable para las variantes verificadas |
| `v1.1.0` | Ampliación de compatibilidad |

## Contenido del repositorio público

Publicar código propio, perfiles sin datos personales, pruebas sintéticas, documentación y recursos gráficos propios. Mantener fuera del repositorio las imágenes de firmware, las copias personales, los recursos extraídos, los estados del emulador y los binarios de terceros con permisos pendientes de verificar. Los volcados pueden incluir mensajes, contactos, IMEI y otros identificadores.

## Herramientas de referencia

- Lectura de memoria y referencias del SC6531E. [Spreadtrum Flash](https://github.com/ilyakurdyukov/spreadtrum_flash)
- Referencia del transporte USB del prototipo. Su copia local carecía de un archivo de licencia visible en la raíz. Aclarar los permisos antes de incorporar o redistribuir su código. [SPD Dump GUI](https://github.com/mabuie-test/spd_dump_gui)
- Pruebas de arranque y menú con copias locales. [Nokia105-emu](https://github.com/rohit746/nokia105-emu)
- Instalación de WinUSB y acceso USB desde Python. [Zadig](https://zadig.akeo.ie/) y [PyUSB](https://github.com/pyusb/pyusb)
