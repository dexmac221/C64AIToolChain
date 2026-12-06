"""retro.py: reading SpritePad files, the Koala viewer, and (when
retropixels is installed) a real conversion."""
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import retro  # noqa: E402


class SpritePad(unittest.TestCase):
    def test_multicolour(self):
        """Bit pairs 00 01 10 11 across a row -> ' ', '.', '#', '+'."""
        raw = bytearray(63)
        raw[0], raw[1], raw[2] = 0b00011011, 0b11100100, 0
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "s.spd")
            pathlib.Path(p).write_bytes(bytes([0, 11, 1]) + bytes(raw) + bytes([0x80 | 7]))
            bg, mc1, mc2, sprites = retro.read_spd(p, False)
        self.assertEqual((bg, mc1, mc2), (0, 11, 1))
        rows, own, multi = sprites[0]
        self.assertEqual((own, multi), (7, True))
        self.assertEqual(retro.ascii_rows(rows, multi)[0], " .#++#. " + "    ")

    def test_hires(self):
        raw = bytearray(63)
        raw[0] = 0b10000001
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "s.spd")
            pathlib.Path(p).write_bytes(bytes([0, 0, 0]) + bytes(raw) + bytes([5]))
            _, _, _, sprites = retro.read_spd(p, True)
        rows, own, multi = sprites[0]
        self.assertEqual((own, multi), (5, False))
        self.assertEqual(retro.ascii_rows(rows, multi)[0], "#      #" + " " * 16)


class Viewer(unittest.TestCase):
    def test_koala_prg(self):
        """The picture lands at $6000 as drawn, the code at $0801."""
        kla = bytes([0x00, 0x60]) + bytes(range(256)) * 39 + bytes(17)
        with tempfile.TemporaryDirectory() as d:
            src, prg = os.path.join(d, "p.kla"), os.path.join(d, "p.prg")
            pathlib.Path(src).write_bytes(kla)
            retro.koala_prg(src, prg)
            data = pathlib.Path(prg).read_bytes()
        self.assertEqual(data[:2], b"\x01\x08")
        at = 0x6000 - 0x0801 + 2
        self.assertEqual(data[at:at + 10001], kla[2:])


@unittest.skipUnless(os.path.exists(retro.TOOL), "retropixels not installed")
class Convert(unittest.TestCase):
    def run_retro(self, img, *args):
        with tempfile.TemporaryDirectory() as d:
            src, txt = os.path.join(d, "in.png"), os.path.join(d, "out.txt")
            img.save(src)
            r = subprocess.run([sys.executable, os.path.join(os.path.dirname(retro.__file__),
                                                             "retro.py"), "sprite", src,
                                "--ascii", txt] + list(args), capture_output=True, text=True)
            return r, pathlib.Path(txt).read_text() if os.path.exists(txt) else ""

    def test_sprite(self):
        """A shaded red ball on grey: the grey goes (background black), a
        12x21 multicolour sprite comes back with its colours named."""
        img = Image.new("RGB", (96, 84), (150, 150, 150))
        px = img.load()
        for y in range(84):
            for x in range(96):
                d = ((x - 48) ** 2 + (y - 42) ** 2) ** 0.5
                if d < 30:
                    k = 1 - d / 40
                    px[x, y] = (int(255 * k), int(60 * k), int(40 * k))
        r, text = self.run_retro(img)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("background 0 black", r.stderr)
        rows = [l.strip().strip('",') for l in text.splitlines() if l.startswith('    "')]
        self.assertEqual((len(rows), len(rows[0])), (21, 12))
        self.assertTrue(any(c != " " for r_ in rows for c in r_))

    def test_flat_picture(self):
        """Fewer than three colours: retropixels' bug, explained."""
        img = Image.new("RGB", (96, 84), (150, 150, 150))
        img.paste((180, 30, 30), (24, 21, 72, 63))
        r, _ = self.run_retro(img, "--dither", "none")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("img2sprite.py", r.stderr)


if __name__ == "__main__":
    unittest.main()
