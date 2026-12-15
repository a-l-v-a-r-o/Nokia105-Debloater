"""Inspect a local Nokia 105 firmware backup without accessing the phone."""

import argparse
import hashlib
import struct
from pathlib import Path

from firmware_labels import read_firmware_labels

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
DEFAULT_HIDDEN = frozenset({29, 30, 31, 32, 33, 34})


def menu_label(item, labels=None):
    if labels and item in labels:
        return labels[item]
    return GAMES.get(item, f"ID {item}")


def read_record(image, offset, tag, size):
    if struct.unpack_from("<H2xHH", image, offset) != (tag, tag, size):
        raise ValueError(f"Registro de menú desconocido en {offset:#x}")
    return image[offset + 8 : offset + 8 + size]


def visible_menu_ids(image):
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
    return [GAMES[item] for item in visible_menu_ids(image) if item in GAMES]


def main():
    parser = argparse.ArgumentParser(description="Inspecciona una copia local del Nokia 105.")
    parser.add_argument("firmware", type=Path)
    parser.add_argument("--copia", type=Path, help="Guarda una copia verificada en un archivo nuevo")
    parser.add_argument("--menu", action="store_true", help="Muestra todas las entradas visibles")
    parser.add_argument("--fphelper", type=Path, help="Ubicación de fphelper.exe")
    args = parser.parse_args()
    try:
        with args.firmware.open("rb") as source:
            image = source.read(FLASH_SIZE + 1)
        entries = visible_menu_ids(image)
        games = [GAMES[item] for item in entries if item in GAMES]
        digest = hashlib.sha256(image).hexdigest()
        if args.copia:
            backup = args.copia.open("xb")
            try:
                with backup:
                    backup.write(image)
                if hashlib.sha256(args.copia.read_bytes()).hexdigest() != digest:
                    raise OSError("La copia guardada no coincide con la imagen analizada")
            except OSError:
                args.copia.unlink(missing_ok=True)
                raise
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")
    print("Nokia 105 TA-1684 · firmware 21.04.17.00")
    print(f"SHA-256: {digest}")
    print("Juegos visibles:", ", ".join(games) or "ninguno")
    proposed = [menu_label(item) for item in entries if item in DEFAULT_HIDDEN]
    print("Selección propuesta:", ", ".join(proposed) or "ninguna")
    if args.menu:
        helper = args.fphelper or args.firmware.with_name("fphelper.exe")
        labels = {}
        if args.fphelper or helper.is_file():
            try:
                labels = read_firmware_labels(image, helper)
            except (OSError, ValueError) as error:
                print(f"No se pudieron cargar los nombres del firmware. {error}")
        print("Entradas del menú:")
        for item in entries:
            mark = "x" if item in DEFAULT_HIDDEN else " "
            print(f"[{mark}] {menu_label(item, labels)}")


if __name__ == "__main__":
    main()
