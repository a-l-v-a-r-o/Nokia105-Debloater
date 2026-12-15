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


MENU_RECORDS = tuple(slice(offset, offset + 8 + size) for offset, size in (
    (0x3B15D4, 200), (0x3B195C, 400), (0x3B1AF4, 2), (0x3D851A, 204),
))


def missing_apps(original, edited):
    active, _ = menus(original)
    remaining, _ = menus(edited)
    missing = tuple(item for item in active if item not in remaining)
    expected = patch(original, set(missing)) if missing else original
    if any(expected[record] != edited[record] for record in MENU_RECORDS):
        raise FirmwareError("The edited menu does not match this original.",
                            "El menú editado no corresponde a este original.")
    return missing


def restore_apps(original, edited, selected):
    missing = set(missing_apps(original, edited))
    if not selected or not selected <= missing:
        raise FirmwareError("Select only missing apps.", "Selecciona solo aplicaciones ausentes.")
    hidden = missing - selected
    reference = patch(original, hidden) if hidden else original
    result = bytearray(edited)
    for record in MENU_RECORDS:
        result[record] = reference[record]
    if menus(result) != menus(reference):
        raise FirmwareError("Menu verification failed.", "No se pudo verificar el menú.")
    return bytes(result)


def read_image(path):
    with path.open("rb") as stream:
        return stream.read(FLASH_SIZE + 1)


def main(default_language="en"):
    parser = Argumentos("Hide or restore apps in a local Nokia 105 TA-1684 firmware dump.",
                        "Oculta o restaura aplicaciones en una copia local del Nokia 105 TA-1684.", default_language)
    t = parser.text
    labels = t(ENGLISH_APPS, APPS)
    parser.add_argument("-o", "--output", "-s", "--salida", dest="salida", type=Path,
                        metavar=t("FILE", "ARCHIVO"), help=t("New output file", "Archivo nuevo de destino"))
    parser.add_argument("--list", "--listar", dest="listar", action="store_true",
                        help=t("List apps without writing", "Mostrar sin escribir"))
    parser.add_argument("--hide", "--ocultar", dest="ocultar", metavar="IDs",
                        help=t("Hide comma-separated IDs without prompting", "IDs separados por comas, sin diálogo"))
    parser.add_argument("--restore", "--restaurar", type=Path, metavar=t("EDITED", "EDITADO"),
                        help=t("Compare the original with this edit and restore apps to out/restored.bin",
                               "Compara el original con esta edición y restaura apps en out/restored.bin"))
    parser.add_argument("--show", "--mostrar", metavar="IDs",
                        help=t("With --restore, restore comma-separated IDs without prompting",
                               "Con --restaurar, recupera los IDs separados por comas sin preguntar"))
    args = parser.parse_args()
    if args.restore and args.ocultar is not None:
        parser.error(t("Cannot hide and restore together", "No se puede ocultar y restaurar a la vez"))
    if args.show is not None and not args.restore:
        parser.error(t("--show requires --restore", "--mostrar requiere --restaurar"))
    if args.listar and (args.ocultar is not None or args.show is not None or args.salida):
        parser.error(t("Use --list without editing options", "Usa --listar sin opciones de edición"))
    source = args.firmware
    target = args.salida or (Path("out/restored.bin") if args.restore else source.with_name(source.stem + "-mod.bin"))
    try:
        image = read_image(source)
        if args.restore:
            edited = read_image(args.restore)
            active = missing_apps(image, edited)
            if not active:
                print(t("No apps to restore.", "No hay aplicaciones que restaurar."))
                return
            print(t("Available to restore", "Disponibles para restaurar"))
        else:
            active, _ = menus(image)
        print("TA-1684 · 21.04.17.00\nID  " + t("Application", "Aplicación"))
        for item in active:
            if item in APPS:
                print(f"{item:2}  {labels[item]}")
            else:
                print(f"{item:2}  " + t("[Unknown, kept]", "[Sin identificar, se conserva]"))
        if args.listar:
            return
        selection = args.show if args.restore else args.ocultar
        interactive = selection is None
        if interactive:
            action = t("IDs to restore", "IDs a restaurar") if args.restore else t("IDs to hide", "IDs a ocultar")
            selection = input(action + t(", separated by commas (Enter cancels): ", " separados por comas (Intro cancela): "))
            if not selection.strip():
                return
        try:
            selected = {int(value) for value in selection.split(",")}
        except ValueError:
            raise FirmwareError("Enter comma-separated IDs", "Introduce IDs separados por comas") from None
        if args.restore:
            modified = restore_apps(image, edited, selected)
            action = t("Restore:", "Restaurar:")
        else:
            modified = patch(image, selected)
            action = t("Hide:", "Ocultar:")
        print(action, ", ".join(labels[i] for i in active if i in selected))
        print(t("Output:", "Destino:"), target)
        prompt = t("Save? [y/N] ", "¿Guardar? [s/N] ")
        if interactive and input(prompt).strip().lower() != t("y", "s"):
            return
        if args.restore and not args.salida:
            target.parent.mkdir(exist_ok=True)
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
