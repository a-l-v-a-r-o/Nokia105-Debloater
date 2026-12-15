"""Validate or apply a Nokia 105 TA-1684 (21.04.17.00) menu edit."""

import argparse
import hashlib
import importlib.util
import time
from contextlib import contextmanager
from pathlib import Path

from debloat import APPS, menus, patch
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
    return [APPS[item] for item in active if item in hidden]


def transfer(phone, original, edited, *, write=False):
    validate(original, edited)

    def read(offset, size):
        count, data = phone.read_flash(0x80000003, offset, size)
        if count != size or len(data) != size:
            raise OSError("Incomplete flash read.")
        return bytes(data)

    print("Reading the full flash twice. Keep the phone connected.")
    current = read(0, FLASH_SIZE)
    if current != read(0, FLASH_SIZE):
        raise ValueError("Inconsistent device reads.")
    if current == edited:
        print("The phone already matches the edited image. No write needed.")
        return
    if current != original:
        raise ValueError("Phone differs from the original. Make a fresh backup and edit it again.")
    if not write:
        print("Phone matches the original. No flash writes performed.")
        return
    for offset in OFFSETS:
        block = edited[offset:offset + SECTOR]
        if current[offset:offset + SECTOR] == block:
            continue
        print(f"Writing and verifying sector {offset:#x}...", flush=True)
        phone.write_flash(BASE + offset, block, fw_addr=BASE, secure_boot=True)
        if read(offset, SECTOR) != block:
            raise OSError(f"Verification failed at {offset:#x}.")
    if read(0, FLASH_SIZE) != edited:
        raise OSError("Full flash verification failed.")
    print("Verified all 4 MiB against the edited image.")


def load_protocol():
    for name, digest in HASHES.items():
        data = (TOOLS / name).read_bytes()
        if name.endswith(".py"):
            data = data.replace(b"\r\n", b"\n")
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Unexpected {name}. See README step 6 for the tested versions.")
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
    parser = argparse.ArgumentParser(description=__doc__,
                                     epilog="Default: validate files offline, without USB.")
    parser.add_argument("original", type=Path, help="Original 4 MiB backup")
    parser.add_argument("edited", type=Path, help="Output from debloat.py")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check-device", action="store_true", help="Compare over USB without writing flash")
    mode.add_argument("--write", action="store_true", help="Confirm, compare, write and verify menu sectors")
    args = parser.parse_args()
    try:
        original = read_image(args.original)
        edited = read_image(args.edited)
        names = validate(original, edited)
        print("TA-1684 21.04.17.00 | Hide:", ", ".join(names))
        print("Original SHA-256:", hashlib.sha256(original).hexdigest())
        print("Edited SHA-256:  ", hashlib.sha256(edited).hexdigest())
        if not (args.check_device or args.write):
            print("Files verified offline. No USB access.")
            return
        if args.write:
            print("An interrupted write can prevent booting. Keep your original backup.")
            if input("Type WRITE to apply this edit: ") != "WRITE":
                parser.exit(1, "Cancelled before USB access.\n")
        with connect() as phone:
            transfer(phone, original, edited, write=args.write)
    except (OSError, ValueError, RuntimeError, ImportError, KeyboardInterrupt, EOFError) as error:
        parser.exit(1, f"Stopped: {error or 'interrupted'}. Keep your backups. "
                    "If writing started, do not retry blindly.\n")


if __name__ == "__main__":
    main()
