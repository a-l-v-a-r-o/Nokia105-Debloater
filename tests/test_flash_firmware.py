import unittest
from unittest.mock import patch as mock_patch

from debloat import patch
from flash_firmware import FLASH_SIZE, main, transfer
from test_debloat import sample


class Phone:
    def __init__(self, data):
        self.data = bytearray(data)
        self.writes = []
        self.reads = []

    def read_flash(self, mode, offset, size):
        assert mode == 0x80000003
        self.reads.append((offset, size))
        return size, self.data[offset:offset + size]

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
        transfer(self.phone, self.original, self.edited, write=True)
        sectors = [(0x3B1000, 4096), (0x3D8000, 4096)]
        full = [(0, FLASH_SIZE)]
        self.assertEqual(self.phone.writes, sectors)
        self.assertEqual(self.phone.reads, full * 2 + sectors + full)
        self.assertEqual(self.phone.data, self.edited)

    def test_check_only_and_already_applied(self):
        transfer(self.phone, self.original, self.edited)
        self.phone.data[:] = self.edited
        transfer(self.phone, self.original, self.edited, write=True)
        self.assertFalse(self.phone.writes)

    def test_invalid_images_never_touch_phone(self):
        for offset in (0, 0x3B1001, 0x3D8001, 0x3D8664):
            edited = bytearray(self.edited)
            edited[offset] ^= 1
            with self.assertRaises(ValueError):
                transfer(self.phone, self.original, edited, write=True)
        self.assertFalse(self.phone.reads)
        self.assertFalse(self.phone.writes)

    def test_stale_backup(self):
        self.phone.data[0] ^= 1
        with self.assertRaises(ValueError):
            transfer(self.phone, self.original, self.edited, write=True)
        self.assertFalse(self.phone.writes)

    def test_read_errors_stop_immediately(self):
        for fail_at, writes in ((1, 0), (2, 0), (3, 1), (4, 2), (5, 2)):
            phone = Phone(self.original)
            read = phone.read_flash

            def faulty(*args):
                size, data = read(*args)
                if len(phone.reads) == fail_at:
                    if fail_at == 1:
                        return size, data[:-1]
                    data[0] ^= 1
                return size, data

            phone.read_flash = faulty
            with self.assertRaises((OSError, ValueError)):
                transfer(phone, self.original, self.edited, write=True)
            self.assertEqual(len(phone.writes), writes)

    def test_offline_and_cancel_do_not_connect(self):
        for flags in ([], ["--write"]):
            with mock_patch("sys.argv", ["flash_firmware.py", "a", "b", *flags]), \
                    mock_patch("flash_firmware.read_image", side_effect=[self.original, self.edited]), \
                    mock_patch("flash_firmware.connect") as connect, \
                    mock_patch("builtins.input", return_value="no"):
                if flags:
                    with self.assertRaises(SystemExit):
                        main()
                else:
                    main()
                connect.assert_not_called()
