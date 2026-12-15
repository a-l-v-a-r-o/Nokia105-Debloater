import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from debloat import menus, patch


def sample(active=(33, 1, 10, 28)):
    image = bytearray(4194304)
    image[0x3D8664:0x3D866B] = b"TA-1684"
    image[0x3D8678:0x3D8684] = b"21.04.17.00\0"
    for offset, tag, length in ((0x3B15D4, 713, 200), (0x3B195C, 707, 400),
                                (0x3B1AF4, 706, 2), (0x3D851A, 680, 204)):
        struct.pack_into("<4H", image, offset, tag, 7, tag, length)
    struct.pack_into("<4I", image, 0x3B15DC, *active)
    for index, item in enumerate(active):
        struct.pack_into("<II", image, 0x3B1964 + index * 8, 3, item)
    struct.pack_into("<H", image, 0x3B1AFC, len(active))
    struct.pack_into("<6I", image, 0x3D8522, 5, 1, 28, 12, 33, 10)
    return bytes(image)


class MenuTests(unittest.TestCase):
    def test_orders_and_checksum(self):
        for active in ((33, 1, 10, 28), (28, 10, 33, 1)):
            image = sample(active)
            result = patch(image, {33})
            self.assertEqual(menus(result), (tuple(i for i in active if i != 33), (1, 28, 12, 10)))
            self.assertEqual(struct.unpack_from("<H", result, 0x3B15D6)[0], 65536 + 7 - 33)
            self.assertEqual(len(result), len(image))

    def test_invalid_selection(self):
        for hidden in (set(), {10}, {2}, {1, 28, 33}):
            with self.assertRaises(ValueError):
                patch(sample(), hidden)

    def test_corruption(self):
        for offset in (0x3D8664, 0x3B1968, 0x3D8522, 0x3D8526, 0x3D85ED):
            image = bytearray(sample())
            image[offset] = 255
            with self.assertRaises(ValueError):
                patch(image, {33})

    def test_spanish_commands(self):
        root = Path(__file__).resolve().parents[1]

        def run(script, *args):
            return subprocess.run([sys.executable, root / script, *args],
                                  capture_output=True, text=True)

        for script in ("ocultar.py", "inspeccionar.py"):
            help_text = run(script, "--ayuda")
            self.assertEqual(help_text.returncode, 0)
            self.assertIn("Opciones:", help_text.stdout)
            self.assertIn("Faltan argumentos:", run(script).stderr)
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "original.bin"
            target = Path(folder) / "salida.bin"
            source.write_bytes(sample())
            result = run("ocultar.py", source, "--ocultar", "33", "--salida", target)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(target.read_bytes(), patch(sample(), {33}))
            english = Path(folder) / "edited.bin"
            backup = Path(folder) / "backup.bin"
            result = run("debloat.py", source, "--hide", "33", "--output", english)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(english.read_bytes(), target.read_bytes())
            self.assertIn("Call logs", run("debloat.py", english, "--list").stdout)
            self.assertEqual(run("debloat.py", english, "--list", "--lang", "es").stdout,
                             run("ocultar.py", target, "--listar").stdout)
            self.assertIn("Application", run("ocultar.py", target, "--listar", "--lang=en").stdout)
            self.assertIn("Suggested selection:", run("inspect_firmware.py", source).stdout)
            self.assertIn("Juegos visibles:", run("inspect_firmware.py", source, "--lang", "es").stdout)
            self.assertIn("Select only", run("debloat.py", source, "--hide", "10").stderr)
            self.assertIn("Selecciona solo", run("debloat.py", source, "--lang", "es", "--hide", "10").stderr)
            self.assertEqual(run("inspect_firmware.py", source, "--backup", backup).returncode, 0)
            self.assertEqual(backup.read_bytes(), source.read_bytes())
            self.assertNotEqual(run("debloat.py", source, "--list", "--hide", "33").returncode, 0)
            self.assertNotIn("Racing Attack", run("ocultar.py", target, "--listar").stdout)
            self.assertIn("Snake", run("inspeccionar.py", target).stdout)
            self.assertEqual(source.read_bytes(), sample())

    def test_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "test.bin"
            source.write_bytes(sample())
            target = source.with_name("test-mod.bin")

            def run(*args, answers=""):
                return subprocess.run(
                    [sys.executable, str(Path(__file__).resolve().parents[1] / "debloat.py"),
                     str(source), *args], input=answers, capture_output=True, text=True,
                )

            listing = run("--listar")
            self.assertLess(listing.stdout.index("Racing Attack"), listing.stdout.index("Snake"))
            self.assertEqual(run(answers="33\nn\n").returncode, 0)
            self.assertFalse(target.exists())
            spanish = source.with_name("es.bin")
            result = run("--lang", "es", "--output", str(spanish), answers="33,28\ns\n")
            self.assertIn("Guardar? [s/N]", result.stdout)
            result = run(answers="33,28\ny\n")
            self.assertIn("Save? [y/N]", result.stdout)
            self.assertEqual(spanish.read_bytes(), target.read_bytes())
            self.assertEqual(run("--ocultar", "1").returncode, 1)
            self.assertEqual(target.read_bytes(), patch(sample(), {33, 28}))
            self.assertEqual(source.read_bytes(), sample())
