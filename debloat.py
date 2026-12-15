"""Oculta aplicaciones del menú de una copia local del Nokia 105 TA-1684."""

import struct
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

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
    return encode_menu(image, remaining, preset)


def encode_menu(image, remaining, preset):
    """Rebuild the four menu records, preserving every other byte."""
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
    if len(active) <= len(remaining):
        return ()
    missing = tuple(item for item in active if item not in remaining)
    expected = patch(original, set(missing))
    if any(expected[record] != edited[record] for record in MENU_RECORDS):
        raise FirmwareError("The edited menu does not match this original.",
                            "El menú editado no corresponde a este original.")
    return missing


def edit_apps(original, current, hide, show):
    if not show:
        return patch(current, hide)
    missing = set(missing_apps(original, current))
    visible, _ = menus(current)
    if not show <= missing:
        raise FirmwareError("Select only missing apps to show.", "Selecciona solo aplicaciones ausentes.")
    if not hide <= (set(visible) & APPS.keys()):
        raise FirmwareError("Only visible, known apps can be hidden.", "Solo puedes ocultar apps visibles conocidas.")
    hidden = (missing - show) | hide
    reference = patch(original, hidden) if hidden else original
    return encode_menu(current, *menus(reference))


def restore_apps(original, edited, selected):
    if not selected:
        raise FirmwareError("No apps selected.", "No se han seleccionado aplicaciones.")
    return edit_apps(original, edited, set(), selected)


def parse_ids(value):
    if value is None:
        return set()
    try:
        return {int(item) for item in value.split(",")}
    except ValueError:
        raise FirmwareError("Enter comma-separated IDs", "Introduce IDs separados por comas") from None


def read_image(path):
    with path.open("rb") as stream:
        return stream.read(FLASH_SIZE + 1)


def save_image(target, data, inputs):
    if target.name == "edited.bin" and target.is_file() and not target.is_symlink():
        if any(path and target.samefile(path) for path in inputs):
            raise FirmwareError("Output cannot replace an input.", "La salida no puede sustituir una entrada.")
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        archive = target.with_name(f"previous-edited-{stamp}.bin")
        # Verify the new file before touching the previous edit.
        with NamedTemporaryFile(dir=target.parent, suffix=".bin", delete=False) as temp:
            staged = Path(temp.name)
        try:
            staged.write_bytes(data)
            if staged.read_bytes() != data:
                raise FirmwareError("File verification failed", "La verificación del archivo ha fallado")
            write_new(archive, target.read_bytes())
            staged.replace(target)
        finally:
            staged.unlink(missing_ok=True)
        return archive
    write_new(target, data)


def write_new(target, data):
    output = target.open("xb")
    try:
        with output:
            output.write(data)
        if target.read_bytes() != data:
            raise FirmwareError("File verification failed", "La verificación del archivo ha fallado")
    except BaseException:
        target.unlink(missing_ok=True)
        raise


def main(default_language="en"):
    parser = Argumentos("Hide or restore apps in a local Nokia 105 TA-1684 firmware dump.",
                        "Oculta o restaura aplicaciones en una copia local del Nokia 105 TA-1684.", default_language)
    t = parser.text
    labels = t(ENGLISH_APPS, APPS)
    parser.add_argument("--original", type=Path, metavar="FILE",
                        help=t("Use the original menu to toggle visibility in the current dump",
                               "Usa el menú original para cambiar la visibilidad en la copia actual"))
    parser.add_argument("--restore-all", "--restaurar-todo", action="store_true",
                        help=t("Restore only if the original menu has more entries",
                               "Restaura solo si el menú original tiene más entradas"))
    parser.add_argument("-o", "--output", "-s", "--salida", dest="salida", type=Path,
                        metavar=t("FILE", "ARCHIVO"), help=t("Output (existing edited.bin is archived with a timestamp)",
                                                           "Salida (se archiva el edited.bin anterior con fecha y hora)"))
    parser.add_argument("--list", "--listar", dest="listar", action="store_true",
                        help=t("List apps without writing", "Mostrar sin escribir"))
    parser.add_argument("--hide", "--ocultar", dest="ocultar", metavar="IDs",
                        help=t("Hide comma-separated IDs without prompting", "IDs separados por comas, sin diálogo"))
    parser.add_argument("--restore", "--restaurar", type=Path, metavar=t("EDITED", "EDITADO"),
                        help=t("Compare the original with this edit and restore apps to out/restored.bin",
                               "Compara el original con esta edición y restaura apps en out/restored.bin"))
    parser.add_argument("--show", "--mostrar", metavar="IDs",
                        help=t("Show hidden IDs with --original or --restore",
                               "Recupera IDs ocultos con --original o --restaurar"))
    args = parser.parse_args()
    if args.restore and args.ocultar is not None:
        parser.error(t("Cannot hide and restore together", "No se puede ocultar y restaurar a la vez"))
    if args.original and args.restore:
        parser.error(t("Choose --original or --restore", "Elige --original o --restaurar"))
    if args.restore_all and (not args.original or args.listar or args.show is not None or args.ocultar is not None):
        parser.error(t("Use --restore-all with --original alone", "Usa --restaurar-todo solo con --original"))
    if args.show is not None and not (args.restore or args.original):
        parser.error(t("--show requires --original or --restore", "--mostrar requiere --original o --restaurar"))
    if args.listar and (args.ocultar is not None or args.show is not None or args.salida):
        parser.error(t("Use --list without editing options", "Usa --listar sin opciones de edición"))
    source = args.firmware
    standard = source.name == "current.bin" and source.parent.name == "backups"
    if args.salida:
        target = args.salida
    elif args.restore:
        target = Path("out/restored.bin")
    elif standard:
        target = source.parent.parent / "out" / "edited.bin"
    elif args.original:
        target = Path("out/edited.bin")
    else:
        target = source.with_name(source.stem + "-mod.bin")
    try:
        image = read_image(source)
        missing = set()
        if args.original:
            original = read_image(args.original)
            missing = set(missing_apps(original, image))
            reference, _ = menus(original)
            current, _ = menus(image)
            print(t("Original", "Original"), len(reference), "|", t("Current", "Actual"), len(current))
            if not missing:
                print(t("The original has no more visible apps than the current dump. Restoration disabled.",
                        "El original no tiene más apps visibles que la copia actual. Restauración desactivada."))
            active = reference if missing else current
            print(t("[x] visible  [ ] hidden", "[x] visible  [ ] oculta"))
        elif args.restore:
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
                mark = ("[ ] " if item in missing else "[x] ") if args.original else ""
                print(f"{item:2}  {mark}{labels[item]}")
            else:
                print(f"{item:2}  " + t("[Unknown, kept]", "[Sin identificar, se conserva]"))
        if args.listar:
            return
        interactive = args.show is None and args.ocultar is None and not args.restore_all
        if interactive:
            action = t("IDs to restore", "IDs a restaurar") if args.restore else t("IDs to hide", "IDs a ocultar")
            if args.original:
                action = t("IDs to toggle", "IDs para cambiar la visibilidad")
            selection = input(action + t(", separated by commas (Enter cancels): ", " separados por comas (Intro cancela): "))
            if not selection.strip():
                return
            selected = parse_ids(selection)
            show = selected if args.restore else selected & missing
            hide = selected - show
        else:
            hide = parse_ids(args.ocultar)
            show = missing if args.restore_all else parse_ids(args.show)
        if args.original:
            if args.restore_all and not missing:
                print(t("No apps to restore.", "No hay aplicaciones que restaurar."))
                return
            modified = edit_apps(original, image, hide, show)
        elif args.restore:
            modified = restore_apps(image, edited, show)
        else:
            modified = patch(image, hide)
        for action, ids in ((t("Hide:", "Ocultar:"), hide), (t("Restore:", "Restaurar:"), show)):
            if ids:
                print(action, ", ".join(labels[i] for i in active if i in ids))
        print(t("Output:", "Destino:"), target)
        prompt = t("Save? [y/N] ", "¿Guardar? [s/N] ")
        if interactive and input(prompt).strip().lower() != t("y", "s"):
            return
        if (standard or args.restore or args.original) and not args.salida:
            target.parent.mkdir(exist_ok=True)
        archive = save_image(target, modified, (source, args.original, args.restore))
        if archive:
            print(t("Previous edit archived:", "Edición anterior archivada:"), archive)
        print(t("File saved and verified.", "Archivo guardado y verificado."))
    except (EOFError, KeyboardInterrupt):
        parser.exit(1, t("\nCancelled\n", "\nOperación cancelada\n"))
    except (OSError, ValueError) as error:
        parser.fail(error)


if __name__ == "__main__":
    main()
