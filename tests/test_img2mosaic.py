"""img2mosaic.py: exact on exact pictures, for both targets."""
import json
import os
import random
import sys
import tempfile
import unittest

from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import img2mosaic as im  # noqa: E402


def picture(t, w, h, rnd):
    """A random mosaic: a code and a colour (not the background) a cell."""
    codes = [rnd.choice(t.codes) for _ in range(w * h)]
    colours = [rnd.randrange(1, 16) for _ in range(w * h)]
    return codes, colours


def draw(t, w, h, codes, colours, px=3):
    """The blocks as an RGBA image, off blocks transparent, px x px a block."""
    cw, ch = t.cell
    img = Image.new("RGBA", (w * cw * px, h * ch * px), (0, 0, 0, 0))
    for i, (code, colour) in enumerate(zip(codes, colours)):
        cy, cx = divmod(i, w)
        mask = t.codes.index(code)
        for bit in range(cw * ch):
            if mask >> bit & 1:
                x, y = (cx * cw + bit % cw) * px, (cy * ch + bit // cw) * px
                img.paste(t.palette[colour] + (255,), (x, y, x + px, y + px))
    return img


class RoundTrip(unittest.TestCase):
    def check_target(self, name):
        t, rnd = im.TARGETS[name], random.Random(name)
        w, h = 13, 6
        codes, colours = picture(t, w, h, rnd)
        p = im.convert(draw(t, w, h, codes, colours), name, cells=(w, h), crop=False,
                       stretch=True)
        self.assertEqual((p.w, p.h), (w, h))
        self.assertEqual(p.codes, codes)
        empty = t.codes[0]
        self.assertEqual([c for c, k in zip(p.colours, p.codes) if k != empty],
                         [c for c, k in zip(colours, codes) if k != empty])

    def test_vdc(self):
        self.check_target("vdc")

    def test_c64(self):
        self.check_target("c64")

    def test_c64_rom_render(self):
        """The preview draws PETSCII from the character ROM: same blocks."""
        if im.rom_font() is None:
            self.skipTest("no C64 character ROM")
        t, rnd = im.TARGETS["c64"], random.Random(3)
        codes, colours = picture(t, 5, 3, rnd)
        p = im.Picture(t, 5, 3, codes, colours)
        shown = im.render(p, scale=1).resize((5 * 8, 3 * 8), Image.NEAREST).convert("RGB")
        want = draw(t, 5, 3, codes, colours, px=4)
        bg = Image.new("RGB", want.size, t.palette[0])
        bg.paste(want, mask=want)
        self.assertEqual(shown.tobytes(), bg.tobytes())


class Choices(unittest.TestCase):
    def test_keep_wins(self):
        """An eye (one block of red) in a grey cell: grey by error, red if kept."""
        t = im.TARGETS["vdc"]
        img = Image.new("RGBA", (2, 4), t.palette[14] + (255,))
        img.putpixel((0, 1), t.palette[9] + (255,))
        kw = dict(blocks=(2, 4), bg="none", crop=False, stretch=True)
        self.assertEqual(im.convert(img, "vdc", **kw).colours, [14])
        self.assertEqual(im.convert(img, "vdc", keep=[9], **kw).colours, [9])

    def test_background_blocks_are_off(self):
        """Black on a black screen is no block at all."""
        t = im.TARGETS["vdc"]
        img = Image.new("RGBA", (2, 4), t.palette[7] + (255,))
        for y in range(2):
            img.putpixel((0, y), (0, 0, 0, 255))
        p = im.convert(img, "vdc", blocks=(2, 4), bg="none", crop=False, stretch=True)
        self.assertEqual(p.codes, [0b11111010])

    def test_dark_to(self):
        """Or a dark outline stays, in the colour given."""
        t = im.TARGETS["vdc"]
        img = Image.new("RGBA", (2, 4), t.palette[1] + (255,))
        img.putpixel((0, 0), (0, 0, 0, 255))
        p = im.convert(img, "vdc", blocks=(2, 4), bg="none", crop=False, stretch=True,
                       dark_to=1)
        self.assertEqual((p.codes, p.colours), ([255], [1]))

    def test_shadow(self):
        """A grey backdrop, a darker grey shadow touching it, a red disc ringed
        in black: with shadow the shadow goes, the subject stays."""
        from PIL import ImageDraw
        img = Image.new("RGB", (64, 64), (150, 150, 150))
        d = ImageDraw.Draw(img)
        d.ellipse((10, 44, 54, 60), fill=(90, 90, 90))            # the shadow
        d.ellipse((14, 8, 50, 50), fill=(0, 0, 0))                 # outline
        d.ellipse((17, 11, 47, 47), fill=(230, 40, 40))
        _, plain = im.subject(img, crop=False)
        _, clean = im.subject(img, crop=False, shadow=0.35)
        self.assertEqual(plain.getbbox()[3], 61)                    # the shadow is in
        self.assertEqual(clean.getbbox(), (14, 8, 51, 51))          # just the disc

    def test_smooth(self):
        """One odd cell among grey ones goes grey if that is near enough."""
        t = im.TARGETS["vdc"]
        img = Image.new("RGBA", (6, 12), t.palette[14] + (255,))
        img.paste(t.palette[15] + (255,), (2, 4, 4, 8))           # the middle cell
        kw = dict(blocks=(6, 12), bg="none", crop=False, stretch=True)
        self.assertEqual(im.convert(img, "vdc", **kw).colours[4], 15)
        self.assertEqual(im.convert(img, "vdc", smooth=True, **kw).colours[4], 14)
        self.assertEqual(im.convert(img, "vdc", smooth=True, keep=[15], **kw).colours[4], 15)

    def test_pattern(self):
        """A light grey cell with a black outline down its left: plain lights
        all of it grey; pattern keeps the outline dark (those blocks off)."""
        t = im.TARGETS["vdc"]
        img = Image.new("RGBA", (2, 4), t.palette[14] + (255,))
        for y in range(4):
            img.putpixel((0, y), (20, 20, 20, 255))
        kw = dict(blocks=(2, 4), bg="none", crop=False, stretch=True)
        self.assertEqual(im.convert(img, "vdc", dark_to=1, **kw).codes, [255])
        p = im.convert(img, "vdc", pattern=True, **kw)
        self.assertEqual((p.codes, p.colours), ([0b10101010], [14]))

    def test_shape_kept(self):
        """A 2:1 picture 20 blocks wide keeps its shape on screen: 20 x 10/0.83."""
        img = Image.new("RGB", (200, 100), (255, 255, 255))
        p = im.convert(img, "vdc", blocks=(20, 0), crop=False)
        bh = round(20 * im.TARGETS["vdc"].aspect / 2)
        self.assertEqual((p.w, p.h), (10, (bh + 3) // 4))

    def test_corner_background(self):
        """No alpha: the corners' colour is the background, cropped away."""
        img = Image.new("RGB", (100, 100), (30, 200, 30))
        img.paste((255, 255, 255), (40, 40, 60, 60))
        p = im.convert(img, "vdc", blocks=(4, 8), stretch=True)
        self.assertTrue(all(k == 255 for k in p.codes))
        self.assertEqual(set(p.colours), {15})


class Output(unittest.TestCase):
    def test_writers(self):
        t = im.TARGETS["vdc"]
        p = im.Picture(t, 2, 1, [1, 255], [7, 9])
        with tempfile.TemporaryDirectory() as d:
            im.write_json(p, os.path.join(d, "p.json"), colmajor=True)
            def read(name):
                with open(os.path.join(d, name)) as f:
                    return f.read()
            self.assertEqual(json.loads(read("p.json"))["codes"], [1, 255])
            im.write_asm(p, "PIC", os.path.join(d, "p.s"))
            self.assertIn("PIC_CODES:\n        .byte $01,$ff", read("p.s"))
            im.write_c(p, "PIC", os.path.join(d, "p.h"))
            self.assertIn("PIC_colours[2] = {\n    7, 9,", read("p.h"))


if __name__ == "__main__":
    unittest.main()
