# Nokia105-Debloater

Oculta aplicaciones del menú del **Nokia 105 (2024, TA-1684)** con firmware
**21.04.17.00**. El programa lee el menú de tu copia, muestra las aplicaciones
en su orden real y guarda un archivo nuevo. Las aplicaciones siguen instaladas.

**No se incluye firmware.** Necesitas un volcado completo de 4 MiB de tu
propio teléfono. La extracción y la escritura en el dispositivo quedan fuera
de esta herramienta. Conserva el original para poder recuperar el menú.

## Uso rápido

Con Python 3.11 o posterior, abre una terminal en la carpeta del proyecto.
No hace falta instalar paquetes ni conectar el teléfono.

```console
python debloat.py "mi copia.bin"
```

1. Busca los nombres en la lista. El número de la izquierda es el ID de la
   aplicación y se mantiene aunque cambie su posición.
2. Escribe los IDs separados por comas. Por ejemplo, con `33,30` ocultas
   Racing Attack y Blackjack si ambos aparecen. Intro sin selección cancela.
3. Comprueba los nombres y el destino. Pulsa `s` e Intro para guardar
   `mi copia-mod.bin` junto al original. Si el destino existe, elige otro con `-o`.

## Uso sin diálogo

```console
python debloat.py "mi copia.bin" --listar
python debloat.py "mi copia.bin" --ocultar 33,30 -o salida.bin
python debloat.py salida.bin --listar
python debloat.py --help
```

`--ocultar` escribe directamente. Usa solo IDs presentes en la lista de esa
copia. Para recuperar aplicaciones ocultas, vuelve a partir del original.

## Estado

- Se reconocen diez aplicaciones y siete juegos. Las entradas 10 y 11
  observadas en los volcados siguen sin identificar. Se conservan, igual que
  cualquier otra entrada del perfil sin nombre confirmado.
- El programa exige que quede al menos una aplicación conocida. Ocultar
  Ajustes puede impedir acceder a la configuración desde el menú.
- Se actualizan el orden, la cuadrícula, el contador y el menú predeterminado.
  El programa comprueba las tablas y relee el archivo guardado. Esta verificación
  no garantiza el arranque en el teléfono. Otros modelos y versiones quedan fuera.
- Para colaborar, consulta [AGENTS.md](AGENTS.md). El proyecto sigue el estilo
  de [nokia105-emu](https://github.com/rohit746/nokia105-emu).

## Legal

This project contains no firmware or code from Nokia, HMD Global or UNISOC. It was written by observing how the phone's firmware uses its hardware. Nokia is a trademark of Nokia Corporation; this project is not affiliated with or endorsed by Nokia, HMD Global or UNISOC.
