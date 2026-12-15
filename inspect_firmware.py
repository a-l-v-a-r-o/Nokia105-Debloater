"""Inspect a local Nokia 105 firmware backup without accessing the phone."""

import argparse
import hashlib
import struct
from pathlib import Path

FLASH_SIZE = 4 * 1024 * 1024
GAMES = {
    28: "Snake",
    29: "Arrow Master",
    30: "Blackjack",
    31: "Football Cup",
    32: "Doodle Jump",
    33: "Racing Attack",
    34: "Crossy Road",
}


def read_record(image, offset, tag, size):
    if struct.unpack_from("<H2xHH", image, offset) != (tag, tag, size):
        raise ValueError(f"Registro de menú desconocido en {offset:#x}")
    return image[offset + 8 : offset + 8 + size]


def visible_ids(image):
    if len(image) != FLASH_SIZE:
        raise ValueError("Se esperaba una copia completa de 4 MiB")
    if image[0x3D8664:0x3D866B] != b"TA-1684" or b"21.04.17.00\0" not in image[0x3D866B:0x3D8690]:
        raise ValueError("Solo se reconoce el TA-1684 con firmware 21.04.17.00")

    order = struct.unpack("<50I", read_record(image, 0x3B15D4, 713, 200))
    count, = struct.unpack("<H", read_record(image, 0x3B1AF4, 706, 2))
    grid = list(struct.iter_unpack("<II", read_record(image, 0x3B195C, 707, 400)))
    visible = order[:count]
    if (
        not 0 < count <= 50
        or any(not 1 <= item <= 35 for item in visible)
        or len(set(visible)) != count
        or any(order[count:])
        or grid[:count] != [(3, item) for item in visible]
        or any(entry != (0, 0) for entry in grid[count:])
    ):
        raise ValueError("Las tablas de orden y cuadrícula no coinciden")
    return visible


def inspect(image):
    return [GAMES[item] for item in visible_ids(image) if item in GAMES]


class Argumentos(argparse.ArgumentParser):
    def __init__(self, description):
        super().__init__(description=description, add_help=False, allow_abbrev=False)
        self.add_argument("-h", "--ayuda", "--help", action="help",
                          help="Muestra esta ayuda / Show this help")
        self.add_argument("firmware", type=Path, help="Copia completa de 4 MiB / Full 4 MiB dump")

    def format_usage(self):
        return super().format_usage().replace("usage: ", "Uso: ", 1)

    def format_help(self):
        return (super().format_help().replace("usage: ", "Uso: ", 1)
                .replace("positional arguments:", "Argumentos:")
                .replace("options:", "Opciones:"))

    def error(self, message):
        message = (message.replace("the following arguments are required:", "Faltan argumentos:")
                   .replace("unrecognized arguments:", "Argumentos desconocidos:")
                   .replace("expected one argument", "se necesita un valor")
                   .replace("argument ", "argumento ")
                   .replace("ignored explicit argument", "valor no admitido"))
        super().error(message)


def main():
    parser = Argumentos("Inspecciona una copia local del Nokia 105.")
    parser.add_argument("--copia", "--backup", type=Path,
                        help="Guarda una copia verificada / Save a verified backup to a new file")
    args = parser.parse_args()
    try:
        with args.firmware.open("rb") as source:
            image = source.read(FLASH_SIZE + 1)
        games = inspect(image)
        digest = hashlib.sha256(image).hexdigest()
        if args.copia:
            with args.copia.open("xb") as backup:
                backup.write(image)
            if hashlib.sha256(args.copia.read_bytes()).hexdigest() != digest:
                raise OSError("La copia guardada no coincide con la imagen analizada")
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")
    print("Nokia 105 TA-1684 · firmware 21.04.17.00")
    print(f"SHA-256: {digest}")
    print("Juegos visibles:", ", ".join(games) or "ninguno")
    print("Selección propuesta:", ", ".join(game for game in games if game != "Snake") or "ninguna")


if __name__ == "__main__":
    main()
