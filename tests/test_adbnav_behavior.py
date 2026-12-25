"""More behavior tests of adbnav with a fake `adb`: error paths and odd listings (no phone required)."""
import os
import unittest

from test_adbnav import ADBNAV, load, make_fake_adb  # helpers only (the AdbnavTests class is not re-run)


class AdbnavBehaviorTests(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.tmp = tempfile.TemporaryDirectory()
        self.old_path = os.environ.get("PATH", "")
        self.old_serial = os.environ.pop("ANDROID_SERIAL", None)
        self.mod = load()

    def tearDown(self):
        os.environ["PATH"] = self.old_path
        os.environ.pop("ANDROID_SERIAL", None)
        if self.old_serial is not None:
            os.environ["ANDROID_SERIAL"] = self.old_serial
        self.tmp.cleanup()

    def use_fake(self, devices_out, shell_out=""):
        make_fake_adb(self.tmp.name, devices_out, shell_out)
        os.environ["PATH"] = self.tmp.name + os.pathsep + self.old_path

    def test_permission_denied_is_reported_not_listed(self):
        self.use_fake("List of devices attached\nS\tdevice",
                      "ls: /sdcard/Android/data/: Permission denied\n")
        self.mod.SERIAL = "S"
        items, err = self.mod.listdir("/sdcard/Android/data")
        self.assertIsNone(items)
        self.assertTrue(err and "Permission denied" in err[0], err)

    def test_name_with_spaces_and_symlink_to_folder(self):
        self.use_fake("List of devices attached\nS\tdevice",
                      "total 8\n"
                      "-rw-rw---- 1 u0_a1 media_rw 7 2026-01-03 11:00 my holiday photo.jpg\n"
                      "lrwxrwxrwx 1 root root 10 2026-01-02 10:00 sd -> /storage/emulated/0/\n")
        self.mod.SERIAL = "S"
        items, err = self.mod.listdir("/sdcard")
        self.assertIsNone(err)
        names = {i[0]: i for i in items}
        self.assertIn("my holiday photo.jpg", names)
        self.assertEqual(names["my holiday photo.jpg"][2], 7)
        self.assertTrue(names["sd"][1], "a symlink to a folder must be listed as a folder")

    def test_unauthorized_phone_is_not_picked(self):
        self.use_fake("List of devices attached\nSER1\tunauthorized")
        with self.assertRaises(SystemExit) as cm:
            self.mod.pick_device()
        self.assertIn("No phone found", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
