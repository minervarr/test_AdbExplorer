"""Unit/smoke tests for adbnav using a fake `adb` executable (no phone required)."""
import importlib.machinery
import importlib.util
import os
import stat
import subprocess
import sys
import tempfile
import unittest

SRC = os.environ.get("AE2_SRC_DIR") or os.path.join(os.path.dirname(__file__), "..", "..", "src-adb-explorer")
ADBNAV = os.path.abspath(os.path.join(SRC, "adbnav"))

LS_OUTPUT = """total 12
drwxrwx--x 2 u0_a1 media_rw 4096 2026-01-02 10:00 DCIM/
-rw-rw---- 1 u0_a1 media_rw 2048 2026-01-03 11:00 notes.txt
drwxrwx--x 2 u0_a1 media_rw 4096 2026-01-02 10:00 alpha/
lrwxrwxrwx 1 root  root       10 2026-01-02 10:00 link -> /storage/x
"""


def load():
    loader = importlib.machinery.SourceFileLoader("adbnav_mod", ADBNAV)
    spec = importlib.util.spec_from_loader("adbnav_mod", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


def make_fake_adb(directory, devices_out, shell_out=""):
    path = os.path.join(directory, "adb")
    with open(path, "w") as f:
        f.write("#!/bin/sh\n")
        f.write('case "$*" in\n')
        f.write('  *devices*) cat <<\'EOT\'\n%s\nEOT\n;;\n' % devices_out)
        f.write("  *shell*) cat <<'EOT'\n%sEOT\n;;\n" % shell_out)
        f.write("esac\n")
    os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR)


class AdbnavTests(unittest.TestCase):
    def setUp(self):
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

    def test_human(self):
        self.assertEqual(self.mod.human(0), "0B")
        self.assertEqual(self.mod.human(1536), "1.5K")
        self.assertEqual(self.mod.human(5 * 1024 ** 3), "5.0G")

    def test_pick_device_env(self):
        os.environ["ANDROID_SERIAL"] = "ABC123"
        self.assertEqual(self.mod.pick_device(), "ABC123")

    def test_pick_device_first_of_list(self):
        self.use_fake("List of devices attached\nSER1\tdevice\nSER2\toffline")
        self.assertEqual(self.mod.pick_device(), "SER1")

    def test_no_phone_exits(self):
        self.use_fake("List of devices attached")
        with self.assertRaises(SystemExit) as cm:
            self.mod.pick_device()
        self.assertIn("No phone found", str(cm.exception))

    def test_no_phone_as_script(self):
        self.use_fake("List of devices attached")
        env = dict(os.environ)
        r = subprocess.run([sys.executable, "-B", ADBNAV], capture_output=True, text=True, env=env)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("No phone found", r.stderr)

    def test_listdir_sorted_folders_first(self):
        self.use_fake("List of devices attached\nS\tdevice", LS_OUTPUT)
        self.mod.SERIAL = "S"
        items, err = self.mod.listdir("/sdcard")
        self.assertIsNone(err)
        self.assertEqual([i[0] for i in items], ["alpha", "DCIM", "link", "notes.txt"])
        self.assertTrue(items[0][1] and items[1][1])
        notes = [i for i in items if i[0] == "notes.txt"][0]
        self.assertFalse(notes[1])
        self.assertEqual(notes[2], 2048)


if __name__ == "__main__":
    unittest.main()
