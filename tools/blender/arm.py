"""Makes claw-arm.webp from claw-open.webp: the upper arm down to the elbow, plus its mirror image. Repeats without a seam, so the arm can be any length.
   python tools/blender/arm.py   (needs Pillow and numpy)"""
import os, numpy as np
from PIL import Image, ImageOps
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../assets/crab/')
im = Image.open(A + 'claw-open.webp').convert('RGBA'); wide = (np.array(im)[..., 3] > 128).sum(1)
J = 200 + int(wide[200:480].argmin())                      # the elbow: the narrowest row
top = im.crop((0, 0, im.width, J)); t = Image.new('RGBA', (im.width, 2 * J)); t.paste(top, (0, 0)); t.paste(ImageOps.flip(top), (0, J))
t.save(A + 'claw-arm.webp', quality=86, method=6)
