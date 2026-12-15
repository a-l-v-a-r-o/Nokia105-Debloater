import unittest
from unittest.mock import patch as mock_patch

from debloat import patch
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
