"""Apply a Nokia 105 TA-1684 (21.04.17.00) menu edit."""

import argparse
import hashlib
import importlib.util
import os
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from debloat import ENGLISH_APPS, encode_menu, menus, patch
from inspect_firmware import FLASH_SIZE

TOOLS = Path(__file__).resolve().parent / "tools"
SECTOR = 4096
OFFSETS = (0x3B1000, 0x3D8000)
BASE = 0x10000000
HASHES = {
    "nor_fdl1.bin": "53a9c699d16b55413907d08b9c9a66899717b29c70b90113c22e2846970e29b1",
    "libusb-1.0.dll": "76055314e4e69641fb889e88b858bcc14b50aff06f197e5f8d5a112ba2e13ed7",
    "spd_protocol.py": "7de8dfd6f98e6a1ab6beafc76ff8a3d185023c8c05122fcf6a1642c31a0a5c83",
}


def validate(original, edited):
    active, _ = menus(original)
    remaining, _ = menus(edited)
    hidden = set(active) - set(remaining)
    if patch(original, hidden) != edited:
        raise ValueError("The edited file contains unexpected changes.")
    expected = bytearray(original)
    for offset in OFFSETS:
        expected[offset:offset + SECTOR] = edited[offset:offset + SECTOR]
    if expected != edited:
        raise ValueError("Changes outside the two menu sectors.")
    return [ENGLISH_APPS[item] for item in active if item in hidden]


def validate_request(current, edited):
    active, defaults = menus(current)
    target, preset = menus(edited)
    hide = set(active) - set(target)
    show = set(target) - set(active)
    if not show:
        return validate(current, edited), []
    # Both menus must retain the order of every unchanged entry.
    if not (hide | show) <= ENGLISH_APPS.keys():
        raise ValueError("Unknown menu entries cannot change.")
    if set(preset) - set(defaults) != show or set(defaults) - set(preset) != hide:
        raise ValueError("Active and default menu changes disagree.")
    for old, new in ((active, target), (defaults, preset)):
        if [i for i in old if i not in hide] != [i for i in new if i not in show]:
            raise ValueError("Unexpected menu reordering.")
    if encode_menu(current, target, preset) != edited:
        raise ValueError("Unexpected data or invalid menu checksums.")
    return ([ENGLISH_APPS[i] for i in active if i in hide],
            [ENGLISH_APPS[i] for i in target if i in show])


def transfer(phone, before, after):
    """Apply a verified debloat.py edit to the matching handset."""
    validate_request(before, after)
    print("Reading the full flash twice. Keep the phone connected.", flush=True)
    current = phone.read(0, FLASH_SIZE)
    if phone.read(0, FLASH_SIZE) != current:
        raise ValueError("Inconsistent device reads.")
    if current == after:
        print("Already at the requested menu. No sectors written.")
        return False
    if current != before:
        raise ValueError("Device differs from the current dump. Take a fresh dump and edit it again.")

    for offset in OFFSETS:
        block = after[offset:offset + SECTOR]
        if current[offset:offset + SECTOR] == block:
            continue
        print(f"Writing and verifying sector {offset:#x}...", flush=True)
        phone.write_flash(BASE + offset, block, fw_addr=BASE, secure_boot=True)
        if phone.read(offset, SECTOR) != block:
            raise OSError(f"Verification failed at {offset:#x}.")
    if phone.read(0, FLASH_SIZE) != after:
        raise OSError("Full flash verification failed.")
    print("Verified all 4 MiB against the expected image.")
    return True


def archive_backup(path, before):
    """Keep the first original and never replace an existing backup."""
    if path.name != "current.bin" or path.parent.name != "backups":
        return
    if path.is_symlink() or read_image(path) != before:
        raise OSError("Backup changed during transfer. Check current.bin manually.")
    destination = path.with_name("original.bin")
    if destination.exists():
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        destination = path.with_name(f"previous-{stamp}.bin")
    if os.name == "nt":
        path.rename(destination)  # Windows refuses an existing destination.
    else:
        os.link(path, destination)
        path.unlink()
    print("Pre-write backup:", destination)


def load_protocol():
    for name, digest in HASHES.items():
        data = (TOOLS / name).read_bytes()
        if name.endswith(".py"):
            data = data.replace(b"\r\n", b"\n")
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Unexpected {name}. See docs/DUMPING.md step 4 for the tested versions.")
    spec = importlib.util.spec_from_file_location("spd_protocol", TOOLS / "spd_protocol.py")
    protocol = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(protocol)
    return protocol


@contextmanager
def connect():
    import usb.backend.libusb1
    import usb.core

    protocol = load_protocol()

    class Nokia(protocol.SpdIO):
        def read(self, offset, length):
            count, data = self.read_flash(0x80000003, offset, length)
            if count != length or len(data) != length:
                raise OSError("Incomplete flash read.")
            return bytes(data)

        def send_buf(self, start_addr, data, **kwargs):
            # TA-1684 needs end_data 0 for FDL1 only.
            if start_addr == 0x40004000:
                kwargs["end_data"] = False
            super().send_buf(start_addr, data, **kwargs)

    backend = usb.backend.libusb1.get_backend(
        find_library=lambda _: str(TOOLS / "libusb-1.0.dll"))
    if backend is None:
        raise RuntimeError("Cannot load libusb. Use 64-bit Python on Windows.")
    print("Hold * and connect the powered-off phone now (60 seconds).", flush=True)
    deadline = time.monotonic() + 60
    while True:
        devices = list(usb.core.find(find_all=True, backend=backend,
                                     idVendor=0x1782, idProduct=0x4D00))
        if devices:
            break
        if time.monotonic() >= deadline:
            raise TimeoutError("No phone detected. Check WinUSB and the data cable.")
        time.sleep(0.25)
    if len(devices) != 1:
        raise ValueError("Connect only one phone.")
    phone = Nokia()
    try:
        phone.transport = protocol.UsbTransport.open(devices[0])
        phone.flags = protocol.FLAGS_TRANSCODE
        chip, _ = phone.load_fdl1(TOOLS / "nor_fdl1.bin")
        if chip != 0x65620001:
            raise ValueError("Unexpected chip ID.")
        yield phone
    except protocol.SpdError as error:
        raise OSError(str(error)) from error
    finally:
        phone.close()


def read_image(path):
    with path.open("rb") as stream:
        return stream.read(FLASH_SIZE + 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog=(
        "After a verified write, backups/current.bin becomes original.bin "
        "or a dated backup if original.bin already exists."))
    parser.add_argument("current", type=Path, help="Fresh 4 MiB dump from this phone")
    parser.add_argument("edited", type=Path, help="Edited copy saved by debloat.py")
    args = parser.parse_args()
    try:
        before = read_image(args.current)
        after = read_image(args.edited)
        hide, show = validate_request(before, after)
        if hide:
            print("Apps to hide:", ", ".join(hide))
        if show:
            print("Apps to restore:", ", ".join(show))
        print("Keep your backup. Interrupting a write may prevent booting.")
        if input("Type WRITE to continue: ") != "WRITE":
            parser.exit(1, "Cancelled before USB access.\n")
        with connect() as phone:
            written = transfer(phone, before, after)
        if written:
            try:
                archive_backup(args.current, before)
            except OSError as error:
                parser.exit(1, f"Phone write verified. Backup archival failed: {error}. "
                            "Check the backup folder. Do not repeat the write.\n")
    except (OSError, ValueError, RuntimeError, ImportError, KeyboardInterrupt, EOFError) as error:
        parser.exit(1, f"Stopped: {error or 'interrupted'}. Keep your backups. "
                    "If writing started, do not retry blindly.\n")


if __name__ == "__main__":
    main()
