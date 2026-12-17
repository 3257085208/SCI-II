"""Tiny dependency-free vector figure library for Round 15: shared primitives rendered to
editable-text SVG and vector PDF (Times base-14 fonts). Coordinates are points, origin top-left, y down."""
import math


def _rgb(color):
    color = color.lstrip('#')
    return tuple(int(color[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def _pdf_esc(s):
    return s.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')


class Fig:
    def __init__(self, w, h):
        self.w = w; self.h = h; self.items = []

    def line(self, x1, y1, x2, y2, width=0.6, color='#000000', dash=None):
        self.items.append(('line', (x1, y1, x2, y2, width, color, dash)))

    def polyline(self, pts, width=0.8, color='#000000', dash=None, close=False, fill=None):
        self.items.append(('poly', (pts, width, color, dash, close, fill)))

    def rect(self, x, y, w, h, width=0.6, color='#000000', fill=None):
        self.items.append(('rect', (x, y, w, h, width, color, fill)))

    def circle(self, x, y, r, width=0.5, color='#000000', fill=None):
        self.items.append(('circle', (x, y, r, width, color, fill)))

    def text(self, x, y, s, size=9, color='#000000', anchor='start', weight='normal', style='normal', rotate=None):
        self.items.append(('text', (x, y, str(s), size, color, anchor, weight, style, rotate)))

    # ---------------- SVG
    def _svg(self):
        out = ['<svg xmlns="http://www.w3.org/2000/svg" width="%spt" height="%spt" viewBox="0 0 %s %s">' % (self.w, self.h, self.w, self.h)]
        out.append('<rect x="0" y="0" width="%s" height="%s" fill="#ffffff"/>' % (self.w, self.h))
        for kind, a in self.items:
            if kind == 'line':
                x1, y1, x2, y2, width, color, dash = a
                dn = ' stroke-dasharray="%s"' % ' '.join(str(v) for v in dash) if dash else ''
                out.append('<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" stroke="%s" stroke-width="%.2f"%s/>' % (x1, y1, x2, y2, color, width, dn))
            elif kind == 'poly':
                pts, width, color, dash, close, fill = a
                p = ' '.join('%.2f,%.2f' % (x, y) for x, y in pts)
                tag = 'polygon' if close else 'polyline'
                fl = 'fill="%s"' % fill if fill else 'fill="none"'
                dn = ' stroke-dasharray="%s"' % ' '.join(str(v) for v in dash) if dash else ''
                out.append('<%s points="%s" %s stroke="%s" stroke-width="%.2f"%s/>' % (tag, p, fl, color, width, dn))
            elif kind == 'rect':
                x, y, w, h, width, color, fill = a
                fl = 'fill="%s"' % fill if fill else 'fill="none"'
                out.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" %s stroke="%s" stroke-width="%.2f"/>' % (x, y, w, h, fl, color, width))
            elif kind == 'circle':
                x, y, r, width, color, fill = a
                fl = 'fill="%s"' % fill if fill else 'fill="none"'
                out.append('<circle cx="%.2f" cy="%.2f" r="%.2f" %s stroke="%s" stroke-width="%.2f"/>' % (x, y, r, fl, color, width))
            elif kind == 'text':
                x, y, s, size, color, anchor, weight, style, rotate = a
                tr = ' transform="rotate(%.2f %.2f %.2f)"' % (-rotate, x, y) if rotate else ''
                out.append('<text x="%.2f" y="%.2f" font-family="Times New Roman, Times, FreeSerif, DejaVu Serif, serif" font-size="%.2f" fill="%s" text-anchor="%s" font-weight="%s" font-style="%s"%s>%s</text>' % (x, y, size, color, anchor, weight, style, tr, _esc(s)))
        out.append('</svg>')
        return '\n'.join(out)

    # ---------------- PDF
    def _pdf(self):
        W, H = self.w, self.h
        Y = lambda y: H - y
        cmds = []
        for kind, a in self.items:
            if kind == 'line':
                x1, y1, x2, y2, width, color, dash = a
                r, g, b = _rgb(color)
                dn = '[%s] 0 d ' % ' '.join(str(v) for v in dash) if dash else '[] 0 d '
                cmds.append('%.3f %.3f %.3f RG %.2f w %s%.2f %.2f m %.2f %.2f l S' % (r, g, b, width, dn, x1, Y(y1), x2, Y(y2)))
            elif kind == 'poly':
                pts, width, color, dash, close, fill = a
                r, g, b = _rgb(color)
                dn = '[%s] 0 d ' % ' '.join(str(v) for v in dash) if dash else '[] 0 d '
                path = '%.2f %.2f m ' % (pts[0][0], Y(pts[0][1])) + ' '.join('%.2f %.2f l' % (x, Y(y)) for x, y in pts[1:]) + (' h' if close else '')
                if fill:
                    fr, fg, fb = _rgb(fill)
                    op = 'B' if width > 0 else 'f'
                    cmds.append('%.3f %.3f %.3f rg %.3f %.3f %.3f RG %.2f w %s%s %s' % (fr, fg, fb, r, g, b, width, dn, path, op))
                else:
                    cmds.append('%.3f %.3f %.3f RG %.2f w %s%s S' % (r, g, b, width, dn, path))
            elif kind == 'rect':
                x, y, w, h, width, color, fill = a
                r, g, b = _rgb(color)
                if fill:
                    fr, fg, fb = _rgb(fill); cmds.append('%.3f %.3f %.3f rg' % (fr, fg, fb))
                cmds.append('%.3f %.3f %.3f RG %.2f w %.2f %.2f %.2f %.2f re %s' % (r, g, b, width, x, Y(y + h), w, h, 'B' if fill else 'S'))
            elif kind == 'circle':
                x, y, r, width, color, fill = a
                k = 0.5523 * r
                cy = Y(y)
                path = '%.2f %.2f m %.2f %.2f %.2f %.2f %.2f %.2f c %.2f %.2f %.2f %.2f %.2f %.2f c %.2f %.2f %.2f %.2f %.2f %.2f c %.2f %.2f %.2f %.2f %.2f %.2f c h' % (
                    x + r, cy, x + r, cy + k, x + k, cy + r, x, cy + r,
                    x - k, cy + r, x - r, cy + k, x - r, cy,
                    x - r, cy - k, x - k, cy - r, x, cy - r,
                    x + k, cy - r, x + r, cy - k, x + r, cy)
                rr, gg, bb = _rgb(color)
                if fill:
                    fr, fg, fb = _rgb(fill); cmds.append('%.3f %.3f %.3f rg %.3f %.3f %.3f RG %.2f w %s %s' % (fr, fg, fb, rr, gg, bb, width, path, 'B'))
                else:
                    cmds.append('%.3f %.3f %.3f RG %.2f w %s S' % (rr, gg, bb, width, path))
            elif kind == 'text':
                x, y, s, size, color, anchor, weight, style, rotate = a
                r, g, b = _rgb(color)
                font = '/F2' if weight == 'bold' else ('/F3' if style == 'italic' else '/F1')
                # approximate Times widths (em units)
                wsum = 0.0
                for ch in s:
                    if ch in 'il.,:;|!\'': wsum += 0.28
                    elif ch in 'mwMW': wsum += 0.78
                    elif ch in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ': wsum += 0.67
                    elif ch in '0123456789': wsum += 0.50
                    elif ch == ' ': wsum += 0.25
                    else: wsum += 0.46
                width_pt = wsum * size
                dx = 0.0 if anchor == 'start' else (-width_pt / 2.0 if anchor == 'middle' else -width_pt)
                enc = s.encode('cp1252', errors='replace')
                lit = ''.join(('\\%03o' % byte) if (byte < 32 or byte > 126 or chr(byte) in '()\\') else chr(byte) for byte in enc)
                if rotate:
                    rad = math.radians(rotate); c = math.cos(rad); sn = math.sin(rad)
                    # PDF text matrix: rotate CCW (user y-up) -> our rotate is CCW visually on screen, maps to same sign in PDF y-up
                    cmds.append('BT %s %.2f Tf %.3f %.3f %.3f rg %.3f %.3f Td %.4f %.4f %.4f %.4f %.2f %.2f Tm (%s) Tj ET' % (font, size, r, g, b, x, Y(y), c, sn, -sn, c, dx, 0.0, lit))
                else:
                    cmds.append('BT %s %.2f Tf %.3f %.3f %.3f rg %.2f %.2f Td (%s) Tj ET' % (font, size, r, g, b, x + dx, Y(y), lit))
        stream = '\n'.join(cmds).encode('latin-1')
        objs = []
        objs.append(b'<< /Type /Catalog /Pages 2 0 R >>')
        objs.append(b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>')
        objs.append(('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %.2f %.2f] /Resources << /Font << /F1 4 0 R /F2 5 0 R /F3 6 0 R >> >> /Contents 7 0 R >>' % (W, H)).encode('ascii'))
        objs.append(b'<< /Type /Font /Subtype /Type1 /BaseFont /Times-Roman /Encoding /WinAnsiEncoding >>')
        objs.append(b'<< /Type /Font /Subtype /Type1 /BaseFont /Times-Bold /Encoding /WinAnsiEncoding >>')
        objs.append(b'<< /Type /Font /Subtype /Type1 /BaseFont /Times-Italic /Encoding /WinAnsiEncoding >>')
        objs.append(b'<< /Length ' + str(len(stream)).encode() + b' >>\nstream\n' + stream + b'\nendstream')
        out = bytearray(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n')
        offsets = []
        for i, o in enumerate(objs, 1):
            offsets.append(len(out))
            out += ('%d 0 obj\n' % i).encode() + o + b'\nendobj\n'
        xref = len(out)
        out += ('xref\n0 %d\n' % (len(objs) + 1)).encode()
        out += b'0000000000 65535 f \n'
        for off in offsets:
            out += ('%010d 00000 n \n' % off).encode()
        out += ('trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(objs) + 1, xref)).encode()
        return bytes(out)

    def save(self, stem):
        from pathlib import Path
        stem = Path(stem)
        stem.parent.mkdir(parents=True, exist_ok=True)
        stem.with_suffix('.svg').write_text(self._svg(), encoding='utf-8')
        stem.with_suffix('.pdf').write_bytes(self._pdf())
