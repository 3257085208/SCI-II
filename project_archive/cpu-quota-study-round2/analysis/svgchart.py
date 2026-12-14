#!/usr/bin/env python3
"""svgchart.py -- minimal dependency-free SVG chart primitives.

Everything the report needs (axes, bars, lines, scatters, heat maps) is
drawn as plain SVG so that figures can be regenerated with a bare python3
interpreter, on the measurement host as well as on a workstation.
"""
import math

PALETTE = ["#2f6fb3", "#d1495b", "#2a9d8f", "#e9a13b", "#7b5ea7",
           "#6a994e", "#bc6c25", "#4c78a8", "#a4243b", "#386641",
           "#8d6e63", "#0077b6", "#f4a261", "#264653"]


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def fmt(v, nd=2):
    if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
        return "n/a"
    if abs(v) >= 1000:
        return "%.0f" % v
    if abs(v) >= 100:
        return "%.0f" % v
    if abs(v) >= 10:
        return "%.1f" % v
    if abs(v) >= 1:
        return "%.2f" % v
    return "%.3g" % v


class Chart:
    """One panel: margins, axes, grid, legend, and drawing helpers."""

    def __init__(self, title, xlabel, ylabel, xlim, ylim, w=960, h=560,
                 logx=False, logy=False, legend=True, subtitle=None,
                 xticks=None, yticks=None, xticklabels=None):
        self.w, self.h = w, h
        self.l, self.r, self.t, self.b = 84, 34, 66 if not subtitle else 86, 74
        self.xlim, self.ylim = xlim, ylim
        self.logx, self.logy = logx, logy
        self.title, self.subtitle = title, subtitle
        self.xlabel, self.ylabel = xlabel, ylabel
        self.xticks, self.yticks = xticks, yticks
        self.xticklabels = xticklabels
        self.parts = []
        self._legend = []
        self.show_legend = legend
        self.pw = w - self.l - self.r
        self.ph = h - self.t - self.b

    # ---- coordinate transforms
    def _f(self, v, lim, log):
        if log:
            v = max(v, 1e-9)
            a, b = math.log10(max(lim[0], 1e-9)), math.log10(lim[1])
            return (math.log10(v) - a) / (b - a) if b > a else 0.0
        return (v - lim[0]) / (lim[1] - lim[0]) if lim[1] != lim[0] else 0.0

    def x(self, v):
        return self.l + self.pw * self._f(v, self.xlim, self.logx)

    def y(self, v):
        return self.t + self.ph * (1.0 - self._f(v, self.ylim, self.logy))

    # ---- primitives
    def add(self, s):
        self.parts.append(s)

    def rect(self, x, y, w, h, fill="none", stroke="none", sw=1, opacity=1.0, rx=0):
        self.add('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="%s" stroke="%s" stroke-width="%.2f" opacity="%.2f" rx="%d"/>'
                 % (x, y, max(w, 0.0), max(h, 0.0), fill, stroke, sw, opacity, rx))

    def line(self, x1, y1, x2, y2, stroke="#333", sw=1.4, dash=None, opacity=1.0):
        d = '' if not dash else ' stroke-dasharray="%s"' % dash
        self.add('<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" stroke="%s" stroke-width="%.2f" opacity="%.2f"%s/>'
                 % (x1, y1, x2, y2, stroke, sw, opacity, d))

    def polyline(self, pts, stroke="#333", sw=1.6, fill="none", opacity=1.0):
        s = " ".join("%.2f,%.2f" % (a, b) for a, b in pts)
        self.add('<polyline points="%s" fill="%s" stroke="%s" stroke-width="%.2f" opacity="%.2f" stroke-linejoin="round"/>'
                 % (s, fill, stroke, sw, opacity))

    def circle(self, x, y, r=2.4, fill="#333", stroke="none", sw=1, opacity=1.0):
        self.add('<circle cx="%.2f" cy="%.2f" r="%.2f" fill="%s" stroke="%s" stroke-width="%.2f" opacity="%.2f"/>'
                 % (x, y, r, fill, stroke, sw, opacity))

    def text(self, x, y, s, size=13, anchor="start", fill="#222", weight="normal", rotate=None):
        tr = ' transform="rotate(%s %.2f %.2f)"' % (rotate, x, y) if rotate else ''
        self.add('<text x="%.2f" y="%.2f" font-family="PingFang SC, Hiragino Sans GB, Noto Sans CJK SC, DejaVu Sans, Helvetica, Arial, sans-serif" font-size="%d" font-weight="%s" fill="%s" text-anchor="%s"%s>%s</text>'
                 % (x, y, size, weight, fill, anchor, tr, esc(s)))

    # ---- decorations
    def _nice_ticks(self, lim, log, count=6):
        if log:
            lo, hi = math.log10(max(lim[0], 1e-9)), math.log10(lim[1])
            step = max(1, int(round((hi - lo) / count)))
            return [10 ** e for e in range(int(math.floor(lo)), int(math.ceil(hi)) + 1, step)]
        span = lim[1] - lim[0]
        raw = span / count
        mag = 10 ** math.floor(math.log10(raw)) if raw > 0 else 1
        for m in (1, 2, 2.5, 5, 10):
            step = m * mag
            if span / step <= count * 1.6:
                break
        start = math.ceil(lim[0] / step) * step
        ticks = []
        v = start
        while v <= lim[1] + step * 1e-9:
            ticks.append(round(v, 10))
            v += step
        return ticks

    def axes(self):
        L, R, T, B = self.l, self.l + self.pw, self.t, self.t + self.ph
        xt = self.xticks if self.xticks is not None else self._nice_ticks(self.xlim, self.logx)
        yt = self.yticks if self.yticks is not None else self._nice_ticks(self.ylim, self.logy)
        for v in yt:
            if not (self.ylim[0] <= v <= self.ylim[1]):
                continue
            yy = self.y(v)
            self.line(L, yy, R, yy, "#dcdcdc", 1.0)
            self.text(L - 10, yy + 4, fmt(v), 12, "end", "#444")
        for i, v in enumerate(xt):
            if not (self.xlim[0] <= v <= self.xlim[1]):
                continue
            xx = self.x(v)
            self.line(xx, T, xx, B, "#efefef", 1.0)
            lab = fmt(v)
            if self.xticklabels and i < len(self.xticklabels):
                lab = self.xticklabels[i]
            self.text(xx, B + 20, lab, 12, "middle", "#444")
        self.line(L, B, R, B, "#333", 1.2)
        self.line(L, T, L, B, "#333", 1.2)
        self.text(L + self.pw / 2, self.h - 26, self.xlabel, 13, "middle", "#222")
        self.add('<text x="%.2f" y="%.2f" font-family="PingFang SC, Hiragino Sans GB, Noto Sans CJK SC, DejaVu Sans, Helvetica, Arial, sans-serif" font-size="13" fill="#222" text-anchor="middle" transform="rotate(-90 %.2f %.2f)">%s</text>'
                 % (22, T + self.ph / 2, 22, T + self.ph / 2, esc(self.ylabel)))
        self.text(24, 34, self.title, 19, "start", "#111", "bold")
        if self.subtitle:
            self.text(24, 56, self.subtitle, 12.5, "start", "#555")

    def legend(self, items, x=None, y=None, cols=4):
        """items: list of (label, colour)"""
        if not items:
            return
        cols = min(cols, len(items))
        x = self.l if x is None else x
        y = self.t + 14 if y is None else y
        cw = self.pw / max(cols, 1)
        for i, (label, colour) in enumerate(items):
            cx = x + (i % cols) * cw
            cy = y + (i // cols) * 18
            self.rect(cx, cy - 9, 11, 11, fill=colour)
            self.text(cx + 16, cy, label, 12, "start", "#333")

    def svg(self):
        head = ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
                'viewBox="0 0 %d %d"><rect width="100%%" height="100%%" fill="#ffffff"/>'
                % (self.w, self.h, self.w, self.h))
        return head + "".join(self.parts) + "</svg>\n"

    def save(self, path):
        with open(path, "w") as f:
            f.write(self.svg())


def ecdf(vals):
    v = sorted(vals)
    n = len(v)
    if not n:
        return [], []
    xs, ys = [], []
    for i, x in enumerate(v):
        xs.append(x)
        ys.append((i + 1) / n)
    return xs, ys


def hist(vals, bins, lo, hi, log_bins=False):
    """return list of (centre, count) for the given bin edges"""
    edges = []
    if log_bins:
        a, b = math.log10(lo), math.log10(hi)
        edges = [10 ** (a + (b - a) * i / bins) for i in range(bins + 1)]
    else:
        edges = [lo + (hi - lo) * i / bins for i in range(bins + 1)]
    counts = [0] * bins
    for v in vals:
        if v < edges[0] or v > edges[-1]:
            continue
        k = min(bins - 1, int((v - edges[0]) / (edges[-1] - edges[0]) * bins))
        counts[k] += 1
    centres = [(edges[i] + edges[i + 1]) / 2 for i in range(bins)]
    return list(zip(centres, counts)), edges
