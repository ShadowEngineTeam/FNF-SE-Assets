import os
import struct
import tempfile
import unittest
from pathlib import Path

import build


def png(path, width):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(bytes(16) + struct.pack(">II", width, 1))


class Changes(unittest.TestCase):
    def test_only_changed_textures(self):
        before = os.getcwd()
        with tempfile.TemporaryDirectory() as folder:
            os.chdir(folder)
            try:
                names = ["shared/images-png/a.png", "mobile-images/png/b.png"]
                build.HASHES.parent.mkdir(parents=True)
                os.environ["OUT"] = "out"
                for width, name in enumerate(names, 1):
                    png(name, width)
                    for kind in build.FORMATS:
                        new = Path("out") / build.target(name, kind)
                        new.parent.mkdir(parents=True, exist_ok=True)
                        new.write_bytes(b"texture")
                self.assertEqual(len(build.changed("bc")), 2)
                build.collect()
                self.assertEqual(build.changed("bc") + build.changed("astc"), [])
                self.assertEqual(build.split(names, 2), [[names[1]], [names[0]]])
                png(names[0], 5)
                self.assertEqual(build.changed("astc"), [names[0]])
                Path(names[1]).unlink()
                os.environ["OUT"] = "nothing"
                build.collect()
                self.assertFalse(Path("mobile-images/astc/b.astc").exists())
                self.assertTrue(Path("shared/images-astc/a.astc").exists())
                self.assertEqual(build.changed("astc"), [names[0]])
            finally:
                os.chdir(before)


if __name__ == "__main__":
    unittest.main()
