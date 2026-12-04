"""Minimal line/step/bar charts with PIL (matplotlib is not installed). Used by make_plots.py."""
from PIL import Image, ImageDraw, ImageFont
import numpy as np

COL = [(31, 119, 180), (214, 39, 40), (44, 160, 44), (255, 127, 14), (148, 103, 189), (120, 120, 120)]


def _font(sz=13):
    for f in ('arial.ttf', 'DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(f, sz)
        except OSError:
            pass
    return ImageFont.load_default()


class Panel:
    def __init__(self, img, box, xlim, ylim, title='', xlabel='', ylabel=''):
        self.d = ImageDraw.Draw(img); self.box = box; self.xlim = xlim; self.ylim = ylim
        x0, y0, x1, y1 = box; f = _font(13); fs = _font(11)
        self.d.rectangle(box, outline=(0, 0, 0))
        self.d.text((x0, y0 - 18), title, fill=(0, 0, 0), font=f)
        self.d.text(((x0 + x1) // 2 - 40, y1 + 18), xlabel, fill=(0, 0, 0), font=fs)
        self.d.text((x0 - 55, y0 - 4), ylabel, fill=(0, 0, 0), font=fs)
        for v in np.linspace(*ylim, 5):
            y = self.Y(v); self.d.line([(x0, y), (x0 + 4, y)], fill=(0, 0, 0)); self.d.text((x0 - 38, y - 6), f'{v:.0f}', fill=(0, 0, 0), font=fs)
            self.d.line([(x0 + 5, y), (x1, y)], fill=(235, 235, 235))
        for v in np.linspace(*xlim, 7):
            x = self.X(v); self.d.line([(x, y1), (x, y1 - 4)], fill=(0, 0, 0)); self.d.text((x - 12, y1 + 3), f'{v:.4g}', fill=(0, 0, 0), font=fs)
        self.legend_n = 0

    def X(self, v):
        x0, _, x1, _ = self.box; return x0 + (v - self.xlim[0]) / (self.xlim[1] - self.xlim[0]) * (x1 - x0)

    def Y(self, v):
        _, y0, _, y1 = self.box; v = min(max(v, self.ylim[0]), self.ylim[1]); return y1 - (v - self.ylim[0]) / (self.ylim[1] - self.ylim[0]) * (y1 - y0)

    def line(self, xs, ys, c=0, w=2, label=None, step=False):
        pts = []
        for x, y in zip(xs, ys):
            if not np.isfinite(y) or x < self.xlim[0] or x > self.xlim[1]:
                if len(pts) > 1:
                    self.d.line(pts, fill=COL[c % len(COL)], width=w)
                pts = []; continue
            if step and pts:
                pts.append((self.X(x), pts[-1][1]))
            pts.append((self.X(x), self.Y(y)))
        if len(pts) > 1:
            self.d.line(pts, fill=COL[c % len(COL)], width=w)
        if label:
            self.label(label, c)

    def points(self, xs, ys, c=0, r=3, label=None):
        for x, y in zip(xs, ys):
            if np.isfinite(y):
                X, Y = self.X(x), self.Y(y); self.d.ellipse([X - r, Y - r, X + r, Y + r], fill=COL[c % len(COL)])
        if label:
            self.label(label, c)

    def bars(self, x0s, x1s, ys, c=0, label=None):
        for a, b, y in zip(x0s, x1s, ys):
            self.d.rectangle([self.X(a) + 1, self.Y(y), self.X(b) - 1, self.Y(self.ylim[0])], fill=tuple(int(v * 0.35 + 255 * 0.65) for v in COL[c % len(COL)]))
        if label:
            self.label(label, c)

    def vlines(self, xs, color=(190, 190, 190)):
        _, y0, _, y1 = self.box
        for x in xs:
            if self.xlim[0] <= x <= self.xlim[1]:
                self.d.line([(self.X(x), y0), (self.X(x), y1)], fill=color)

    def hspan(self, a, b, color=(255, 235, 235)):
        x0, _, x1, _ = self.box
        self.d.rectangle([x0 + 1, self.Y(b), x1 - 1, self.Y(a)], fill=color)

    def vspan(self, a, b, color=(255, 240, 220)):
        _, y0, _, y1 = self.box
        self.d.rectangle([self.X(a), y0 + 1, self.X(b), y1 - 1], fill=color)

    def label(self, text, c):
        x0, y0, x1, _ = self.box
        y = y0 + 6 + 16 * self.legend_n; self.legend_n += 1
        self.d.rectangle([x1 - 210, y + 4, x1 - 196, y + 10], fill=COL[c % len(COL)])
        self.d.text((x1 - 190, y), text, fill=(0, 0, 0), font=_font(11))


def canvas(w, h):
    return Image.new('RGB', (w, h), (255, 255, 255))
