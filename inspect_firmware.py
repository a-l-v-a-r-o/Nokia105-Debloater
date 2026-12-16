"""Inspect a local Nokia 105 firmware backup without accessing the phone."""

import argparse
import hashlib
import struct
import sys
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


class FirmwareError(ValueError):
    def __init__(self, english, spanish):
        super().__init__(english)
        self.spanish = spanish


def read_record(image, offset, tag, size):
    if struct.unpack_from("<H2xHH", image, offset) != (tag, tag, size):
        raise FirmwareError(f"Unknown menu record at {offset:#x}", f"Registro de menú desconocido en {offset:#x}")
    return image[offset + 8 : offset + 8 + size]


def visible_ids(image):
    if len(image) != FLASH_SIZE:
        raise FirmwareError("Expected a full 4 MiB dump", "Se esperaba una copia completa de 4 MiB")
    if image[0x3D8664:0x3D866B] != b"TA-1684" or b"21.04.17.00\0" not in image[0x3D866B:0x3D8690]:
        raise FirmwareError("Only TA-1684 firmware 21.04.17.00 is supported", "Solo se reconoce el TA-1684 con firmware 21.04.17.00")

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
        raise FirmwareError("Menu order and grid do not match", "Las tablas de orden y cuadrícula no coinciden")
    return visible


def inspect(image):
    return [GAMES[item] for item in visible_ids(image) if item in GAMES]


class Argumentos(argparse.ArgumentParser):
    def __init__(self, english, spanish, default_language):
        # Resolve the language before argparse handles --help or reports errors.
        probe = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
        probe.add_argument("--lang", "--idioma")
        selected, _ = probe.parse_known_args()
        for arg in sys.argv[1:]:
            if arg == "--":
                break
            if arg.split("=")[0] in {"--ayuda", "--copia", "--listar", "--ocultar", "--salida",
                                    "--idioma", "--restaurar", "--restaurar-todo", "--mostrar"}:
                default_language = "es"
        self.es = (selected.lang or default_language) == "es"
        super().__init__(description=self.text(english, spanish), add_help=False, allow_abbrev=False)
        self.add_argument("-h", "--help", "--ayuda", action="help",
                          help=self.text("Show this help", "Muestra esta ayuda"))
        self.add_argument("--lang", "--idioma", choices=("en", "es"),
                          help=self.text("Interface language", "Idioma de la interfaz"))
        self.add_argument("firmware", type=Path, help=self.text("Full 4 MiB dump", "Copia completa de 4 MiB"))

    def text(self, english, spanish):
        return spanish if self.es else english

    def fail(self, error):
        if self.es and isinstance(error, FirmwareError):
            error = error.spanish
        elif isinstance(error, FileExistsError):
            error = self.text("File already exists", "El archivo ya existe") + f": {error.filename}"
        elif isinstance(error, FileNotFoundError):
            error = self.text("File not found", "Archivo no encontrado") + f": {error.filename}"
        self.exit(1, f"Error: {error}\n")

    def format_usage(self):
        if not self.es:
            return super().format_usage()
        return super().format_usage().replace("usage: ", "Uso: ", 1)

    def format_help(self):
        if not self.es:
            return super().format_help()
        return (super().format_help().replace("usage: ", "Uso: ", 1)
                .replace("positional arguments:", "Argumentos:")
                .replace("options:", "Opciones:"))

    def error(self, message):
        if not self.es:
            return super().error(message)
        message = (message.replace("invalid choice:", "opción no válida:")
                   .replace("choose from", "elige entre")
                   .replace("the following arguments are required:", "Faltan argumentos:")
                   .replace("unrecognized arguments:", "Argumentos desconocidos:")
                   .replace("expected one argument", "se necesita un valor")
                   .replace("argument ", "argumento ")
                   .replace("ignored explicit argument", "valor no admitido"))
        super().error(message)


def main(default_language="en"):
    parser = Argumentos(__doc__, "Inspecciona una copia local del Nokia 105.", default_language)
    t = parser.text
    parser.add_argument("--backup", "--copia", dest="copia", metavar=t("FILE", "ARCHIVO"), type=Path,
                        help=t("Save a verified backup to a new file", "Guarda una copia verificada"))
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
                raise FirmwareError("Backup does not match the original", "La copia guardada no coincide con la imagen analizada")
    except (OSError, ValueError) as error:
        parser.fail(error)
    print("Nokia 105 TA-1684 · firmware 21.04.17.00")
    print(f"SHA-256: {digest}")
    print(t("Visible games:", "Juegos visibles:"), ", ".join(games) or t("none", "ninguno"))
    print(t("Suggested selection:", "Selección propuesta:"),
          ", ".join(game for game in games if game != "Snake") or t("none", "ninguna"))


if __name__ == "__main__":
    main()
