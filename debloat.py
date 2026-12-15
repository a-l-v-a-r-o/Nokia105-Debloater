"""Oculta aplicaciones del menú de una copia local del Nokia 105 TA-1684."""

import struct
from pathlib import Path

from inspect_firmware import Argumentos, FirmwareError, FLASH_SIZE, GAMES, read_record, visible_ids

APPS = {
    1: "Registro de llamadas",
    2: "Contactos",
    3: "Alarma",
    4: "Radio",
    5: "Mensajes",
    6: "Linterna",
    7: "Calculadora",
    8: "Calendario",
    9: "Ajustes",
    17: "Archivos",
    **GAMES,
}


def menus(image):
    active = visible_ids(image)
    count, *slots = struct.unpack("<51I", read_record(image, 0x3D851A, 680, 204))
    defaults = tuple(slots[:count])
    if (not 1 <= count <= 50 or any(slots[count:])
            or len(set(defaults)) != count or not set(active).issubset(defaults)
            or any(not 1 <= item <= 35 for item in defaults)):
        raise FirmwareError("Unsupported default menu", "Menú predeterminado incompatible")
    return active, defaults


def patch(image, hidden):
    active, defaults = menus(image)
    if not hidden or not hidden <= (set(active) & APPS.keys()):
        raise FirmwareError("Select only apps from the list", "Selecciona solo aplicaciones de la lista")
    remaining = tuple(i for i in active if i not in hidden)
    if not any(i in APPS for i in remaining):
        raise FirmwareError("Keep at least one recognized app visible", "Deja al menos una aplicación conocida en el menú")
    preset = tuple(i for i in defaults if i not in hidden)
    result = bytearray(image)

    def replace(offset, data):
        # El resto del registro no cambia. Ajustar la suma por la diferencia.
        old = image[offset + 8:offset + 8 + len(data)]
        check, = struct.unpack_from("<H", image, offset + 2)
        struct.pack_into("<H", result, offset + 2, (check + sum(data) - sum(old)) & 0xffff)
        result[offset + 8:offset + 8 + len(data)] = data

    def order(ids):
        return struct.pack(f"<{len(ids)}I", *ids).ljust(200, b"\0")

    replace(0x3B15D4, order(remaining))
    grid = b"".join(struct.pack("<II", 3, item) for item in remaining)
    replace(0x3B195C, grid.ljust(400, b"\0"))
    replace(0x3B1AF4, struct.pack("<H", len(remaining)))
    replace(0x3D851A, struct.pack("<I", len(preset)) + order(preset))
    if menus(result) != (remaining, preset):
        raise FirmwareError("Could not verify the edited menu", "No se pudo verificar el menú modificado")
    return bytes(result)


ENGLISH_APPS = {
    1: "Call logs", 2: "Contacts", 3: "Alarm", 4: "Radio", 5: "Messages",
    6: "Flashlight", 7: "Calculator", 8: "Calendar", 9: "Settings", 17: "Files",
    **GAMES,
}


def main(default_language="en"):
    parser = Argumentos("Hide apps in a local Nokia 105 TA-1684 firmware dump.", __doc__, default_language)
    t = parser.text
    labels = t(ENGLISH_APPS, APPS)
    parser.add_argument("-o", "--output", "-s", "--salida", dest="salida", type=Path,
                        metavar=t("FILE", "ARCHIVO"), help=t("New output file", "Archivo nuevo de destino"))
    parser.add_argument("--list", "--listar", dest="listar", action="store_true",
                        help=t("List apps without writing", "Mostrar sin escribir"))
    parser.add_argument("--hide", "--ocultar", dest="ocultar", metavar="IDs",
                        help=t("Hide comma-separated IDs without prompting", "IDs separados por comas, sin diálogo"))
    args = parser.parse_args()
    if args.listar and (args.ocultar is not None or args.salida):
        parser.error(t("Use --list without --hide or --output", "--listar se usa sin --ocultar ni --salida"))
    source = args.firmware
    target = args.salida or source.with_name(source.stem + "-mod.bin")
    try:
        with source.open("rb") as stream:
            image = stream.read(FLASH_SIZE + 1)
        active, _ = menus(image)
        print("TA-1684 · 21.04.17.00\nID  " + t("Application", "Aplicación"))
        for item in active:
            if item in APPS:
                print(f"{item:2}  {labels[item]}")
            else:
                print(f"{item:2}  " + t("[Unknown, kept]", "[Sin identificar, se conserva]"))
        if args.listar:
            return
        selection = args.ocultar
        if selection is None:
            selection = input(t("IDs to hide, separated by commas (Enter cancels): ", "IDs a ocultar separados por comas (Intro cancela): "))
            if not selection.strip():
                return
        try:
            hidden = {int(value) for value in selection.split(",")}
        except ValueError:
            raise FirmwareError("Enter comma-separated IDs", "Introduce IDs separados por comas") from None
        modified = patch(image, hidden)
        print(t("Hide:", "Ocultar:"), ", ".join(labels[i] for i in active if i in hidden))
        print(t("Output:", "Destino:"), target)
        prompt = t("Save? [y/N] ", "¿Guardar? [s/N] ")
        if args.ocultar is None and input(prompt).strip().lower() != t("y", "s"):
            return
        output = target.open("xb")
        try:
            with output:
                output.write(modified)
            if target.read_bytes() != modified:
                raise FirmwareError("File verification failed", "La verificación del archivo ha fallado")
        except BaseException:
            target.unlink(missing_ok=True)
            raise
        print(t("File saved and verified.", "Archivo guardado y verificado."))
    except (EOFError, KeyboardInterrupt):
        parser.exit(1, t("\nCancelled\n", "\nOperación cancelada\n"))
    except (OSError, ValueError) as error:
        parser.fail(error)


if __name__ == "__main__":
    main()
