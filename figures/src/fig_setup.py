# Fig. setup: (a) overview, common 3-cm heat sink; (b) 1 pad per tab; (c) 4 pads per tab.
# Photos by the author (17 and 20 Nov 2026), cropped only.
import os
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'photos')
ov = Image.open(f'{D}/kit_4pads_3.jpeg').crop((240, 180, 1100, 720))
p1 = Image.open(f'{D}/kit_1pad_2.jpeg').crop((400, 40, 800, 440))
p4 = Image.open(f'{D}/kit_4pads_1.jpeg').crop((480, 20, 880, 420))
plt.rcParams.update({'font.family': 'serif', 'font.size': 8, 'pdf.fonttype': 42})
fig = plt.figure(figsize=(3.45, 3.55))
ga = fig.add_axes([0, 0.50, 1, 0.50]); gb = fig.add_axes([0, 0, 0.495, 0.48]); gc = fig.add_axes([0.505, 0, 0.495, 0.48])
for ax, im, lab in [(ga, ov, '(a)'), (gb, p1, '(b) 1 pad'), (gc, p4, '(c) 4 pads')]:
    ax.imshow(im); ax.set_axis_off()
    ax.text(0.02, 0.97, lab, transform=ax.transAxes, va='top', ha='left', color='k',
            bbox=dict(boxstyle='square,pad=0.2', fc='white', ec='none', alpha=0.85))
out = os.path.join(os.path.dirname(D), '..', 'fig_setup.pdf')
fig.savefig(out, dpi=300)
print(os.path.abspath(out))
