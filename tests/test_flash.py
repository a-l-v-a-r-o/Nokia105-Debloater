import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch as mock_patch

from debloat import edit_apps, menus, patch
from flash import FLASH_SIZE, main, transfer
from test_debloat import sample


class Phone:
    def __init__(self, data):
        self.data = bytearray(data)
        self.writes = []
        self.reads = []

    def read(self, offset, size):
        self.reads.append((offset, size))
        return self.data[offset:offset + size]

    def write_flash(self, addr, data, *, fw_addr, secure_boot):
        assert fw_addr == 0x10000000 and secure_boot
        offset = addr - fw_addr
        self.writes.append((offset, len(data)))
        self.data[offset:offset + len(data)] = data


class FlashTests(unittest.TestCase):
    def setUp(self):
        self.original = sample((28, 10, 1, 33))
        self.edited = patch(self.original, {33, 28})
        self.phone = Phone(self.original)

    def test_backup_lifecycle(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        current = root / "backups/current.bin"
        original = current.with_name("original.bin")
        edited = root / "out/edited.bin"
        current.parent.mkdir()
        current.write_bytes(self.original)
        script = Path(__file__).resolve().parents[1] / "debloat.py"
        subprocess.run([sys.executable, script, current, "--hide", "28,33"], check=True)
        self.assertEqual(edited.read_bytes(), self.edited)

        def run(phone, answer="WRITE"):
            with mock_patch("sys.argv", ["flash.py", str(current), str(edited)]), \
                    mock_patch("flash.connect") as connect, mock_patch("builtins.input", return_value=answer):
                connect.return_value.__enter__.return_value = phone
                main()

        with self.assertRaises(SystemExit):
            run(self.phone, "no")
        run(Phone(self.edited))
        with self.assertRaises(SystemExit):
            with mock_patch.object(self.phone, "write_flash"):
                run(self.phone)
        self.assertEqual(current.read_bytes(), self.original)
        self.assertFalse(original.exists())
        run(self.phone)
        self.assertFalse(current.exists())
        self.assertEqual(original.read_bytes(), self.original)
        self.assertEqual(edited.read_bytes(), self.edited)

        current.write_bytes(self.edited)
        edited.write_bytes(edit_apps(self.original, self.edited, set(), {28}))
        run(self.phone)
        self.assertFalse(current.exists())
        self.assertEqual(original.read_bytes(), self.original)
        previous, = current.parent.glob("previous-*.bin")
        self.assertEqual(previous.read_bytes(), self.edited)

    def test_write_and_full_readback(self):
        transfer(self.phone, self.original, self.edited)
        sectors = [(0x3B1000, 4096), (0x3D8000, 4096)]
        full = [(0, FLASH_SIZE)]
        self.assertEqual(self.phone.writes, sectors)
        self.assertEqual(self.phone.reads, full * 2 + sectors + full)
        self.assertEqual(self.phone.data, self.edited)

    def test_already_applied(self):
        self.phone.data[:] = self.edited
        transfer(self.phone, self.original, self.edited)
        self.assertFalse(self.phone.writes)

    def test_successive_mixed_edits_and_full_restore(self):
        phone = Phone(self.edited)
        for hide, show in [({1}, {28}), ({28}, {33}), (set(), {1, 28})]:
            phone.data[0x38F000] += 1
            current = bytes(phone.data)
            edited = edit_apps(self.original, current, hide, show)
            transfer(phone, current, edited)
            self.assertEqual(phone.data, edited)
            self.assertEqual(phone.data[0x38F000], current[0x38F000])
        self.assertEqual(menus(phone.data), menus(self.original))

    def test_mixed_edits_refuse_invalid_changes(self):
        current = patch(self.original, {28})
        valid = edit_apps(self.original, current, {1}, {28})
        phone = Phone(current)
        for offset in (0x38F000, 0x3B15D6, 0x3D8001):
            bad = bytearray(valid)
            bad[offset] ^= 1
            with self.assertRaises(ValueError):
                transfer(phone, current, bad)
        with self.assertRaises(ValueError):
            transfer(phone, current, sample((1, 10, 28, 33)))
        self.assertFalse(phone.reads)
        self.assertFalse(phone.writes)

    def test_removed_options_stop_before_usb(self):
        for flag in ("--restore", "--restore-partial"):
            with mock_patch("sys.argv", ["flash.py", "a", "b", flag]), mock_patch("flash.connect") as connect:
                with self.assertRaises(SystemExit) as result:
                    main()
                self.assertEqual(result.exception.code, 2)
                connect.assert_not_called()

    def test_restore_uses_standard_write_command(self):
        phone = Phone(self.edited)
        for show in ({28}, {33}):
            current = bytes(phone.data)
            target = edit_apps(self.original, current, set(), show)
            with mock_patch("sys.argv", ["flash.py", "current.bin", "edited.bin"]), mock_patch(
                "flash.read_image", side_effect=[current, target]
            ), mock_patch("flash.connect") as connect, mock_patch("builtins.input", return_value="WRITE"):
                connect.return_value.__enter__.return_value = phone
                main()
            self.assertEqual(phone.data, target)
        self.assertEqual(phone.data, self.original)

    def test_invalid_images_never_touch_phone(self):
        for offset in (0, 0x3B1001, 0x3D8001, 0x3D8664):
            edited = bytearray(self.edited)
            edited[offset] ^= 1
            with self.assertRaises(ValueError):
                transfer(self.phone, self.original, edited)
        self.assertFalse(self.phone.reads)
        self.assertFalse(self.phone.writes)

    def test_stale_backup(self):
        self.phone.data[0] ^= 1
        with self.assertRaises(ValueError):
            transfer(self.phone, self.original, self.edited)
        self.assertFalse(self.phone.writes)

    def test_read_errors_stop_immediately(self):
        for fail_at, writes in ((1, 0), (2, 0), (3, 1), (4, 2), (5, 2)):
            phone = Phone(self.original)
            read = phone.read

            def faulty(*args):
                data = read(*args)
                if len(phone.reads) == fail_at:
                    if fail_at == 1:
                        return data[:-1]
                    data[0] ^= 1
                return data

            phone.read = faulty
            with self.assertRaises((OSError, ValueError)):
                transfer(phone, self.original, self.edited)
            self.assertEqual(len(phone.writes), writes)

    def test_cancel_before_usb(self):
        with mock_patch("sys.argv", ["flash.py", "a", "b"]), \
                mock_patch("flash.read_image", side_effect=[self.original, self.edited]), \
                mock_patch("flash.connect") as connect, \
                mock_patch("builtins.input", return_value="no"), self.assertRaises(SystemExit):
            main()
        connect.assert_not_called()
