"""Read menu strings from the TA-1684 firmware resource segment."""

import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

# Resource offsets verified for TA-1684 firmware 21.04.17.00.
LABEL_OFFSETS = {
    1: 0xF9928,
    2: 0x1EDA0,
    3: 0x10F6E8,
    4: 0x1EC58,
    5: 0x1EDAC,
    6: 0x1EDB8,
    7: 0x1EDC4,
    8: 0x1EDD0,
    9: 0x1E91C,
    28: 0x1F2D0,
    29: 0x133750,
    30: 0x133964,
    31: 0x1217C4,
    32: 0x121498,
    33: 0x1217EC,
    34: 0x1215A0,
}


def read_firmware_labels(image, helper):
    with TemporaryDirectory(prefix="nokia-resources-") as directory:
        work = Path(directory)
        firmware = work / "flash.bin"
        firmware.write_bytes(image)
        try:
            subprocess.run(
                [str(helper.resolve()), str(firmware), "unpack"],
                cwd=work,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=True,
                timeout=15,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except subprocess.SubprocessError as error:
            raise ValueError("No se pudieron leer los recursos del firmware.") from error
        resources = (work / "rsrc.bin").read_bytes()

    if not resources.startswith(b"sres0001"):
        raise ValueError("Formato de recursos desconocido.")
    labels = {}
    for item, offset in LABEL_OFFSETS.items():
        if offset and resources[offset - 1:offset] != b"\0":
            continue
        end = resources.find(b"\0", offset, offset + 64)
        if end > offset:
            label = resources[offset:end].decode("latin-1")
            if label.isprintable():
                labels[item] = label
    return labels
