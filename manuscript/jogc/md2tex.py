#!/usr/bin/env python3
"""Markdown -> LaTeX for the JoGC manuscript.

Only the constructs used by the manuscript are supported: decimal headings
(3 levels), paragraphs, bullet/ordered lists, block quotes, fenced pseudocode,
pipe tables, image figures, inline maths, bold/italic/code and numeric
citations.  Deterministic on purpose: the same markdown always yields the same
.tex, so the DOCX and the PDF cannot drift apart.
"""
import os, re

MAXREF = 22
BT = chr(96)
FENCE = BT * 3
SPECIAL = ("&", "%", "#", "_", "$", chr(123), chr(125))

UNI = [
    ("\u2014", "---"), ("\u2013", "--"), ("\u2212", "-"),
    ("\u00b1", r"$\pm$"), ("\u2265", r"$\geq$"), ("\u2264", r"$\leq$"),
    ("\u2248", r"$\approx$"), ("\u00d7", r"$\times$"), ("\u2192", r"$\to$"),
    ("\u221d", r"$\propto$"), ("\u2208", r"$\in$"), ("\u2261", r"$\equiv$"),
    ("\u221e", r"$\infty$"), ("\u220e", r"$\blacksquare$"),
    ("\u00a7", r"\S "), ("\u03c1", r"$\rho$"), ("\u03ba", r"$\kappa$"),
    ("\u03c6", r"$\varphi$"), ("\u03b8", r"$\theta$"), ("\u03b5", r"$\epsilon$"),
    ("\u03bb", r"$\lambda$"), ("\u03c3", r"$\sigma$"), ("\u0394", r"$\Delta$"),
    ("\u00b7", r"$\cdot$"),
]

ESC = [("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("#", r"\#"),
       ("_", r"\_"), (chr(123), r"\{"), (chr(125), r"\}"),
       ("~", r"\textasciitilde{}"), ("^", r"\textasciicircum{}")]


def esc(t):
    for a, b in ESC:
        t = t.replace(a, b)
    return t


def esc_code(t):
    out = []
    for ch in t:
        if ch in SPECIAL:
            out.append("\\" + ch)
        elif ch == "\\":
            out.append(r"\textbackslash{}")
        elif ch == "~":
            out.append(r"\textasciitilde{}")
        elif ch == "^":
            out.append(r"\textasciicircum{}")
        else:
            out.append(ch)
    s = "".join(out)
    s = s.replace("/", "/\\allowbreak{}").replace("\\_", "\\_\\allowbreak{}")
    return s


def quotes(t):
    out, open_ = [], True
    for ch in t:
        if ch == '"':
            out.append(BT * 2 if open_ else "''")
            open_ = not open_
        else:
            out.append(ch)
    return "".join(out)


class Renderer:
    def __init__(self, keymap):
        self.keymap = keymap
        self.cited = set()

    def cite(self, m):
        body = m.group(1)
        nums = []
        for part in re.split(r"\s*,\s*", body):
            rng = re.match(r"^(\d+)\s*[-\u2013]\s*(\d+)$", part)
            if rng:
                nums.extend(range(int(rng.group(1)), int(rng.group(2)) + 1))
            elif part.isdigit():
                nums.append(int(part))
            else:
                return m.group(0)
        if not nums or max(nums) > MAXREF:
            return m.group(0)
        keys = []
        for n in nums:
            keys.append(self.keymap.get(n, "ref%d" % n))
            self.cited.add(n)
        return "\\cite{" + ",".join(keys) + "}"

    def inline_plain(self, t):
        t = esc(t)
        for a, b in UNI:
            t = t.replace(a, b)
        t = quotes(t)
        t = re.sub(r"\[(\d+(?:\s*[,\u2013-]\s*\d+)*)\]", self.cite, t)
        t = re.sub(r"\*\*([^*]+?)\*\*", r"\\textbf{\1}", t)
        t = re.sub(r"(?<![*\w])\*([^*]+?)\*(?![*\w])", r"\\emph{\1}", t)
        # keep LaTeX from adding sentence spacing after abbreviations
        t = re.sub(r"\b(Sect|Figs|Fig|Ch|pp|vol|No)\.\s+", lambda m: m.group(1) + ".\\ ", t)
        # give TeX a break opportunity after slashes in prose (paths, ratios)
        t = t.replace("/", "/\\allowbreak{}")
        return t

    def inline(self, t):
        """Render inline markup.  Code spans and maths are stashed first so that bold or
        italic markers may span them (e.g. **Hence ... $N$**)."""
        tokens = []

        def stash(latex):
            tokens.append(latex)
            return "\x01%d\x01" % (len(tokens) - 1)

        def repl(m):
            seg = m.group(0)
            if seg.startswith(BT):
                return stash("\\texttt{" + esc_code(seg[1:-1]) + "}")
            return stash(seg)

        pat = re.compile("(" + BT + "[^" + BT + "]*" + BT + r"|\$\$[^$]*\$\$|\$[^$]*\$)")
        t2 = pat.sub(repl, t)
        out = self.inline_plain(t2)
        return re.sub("\x01(\\d+)\x01", lambda m: tokens[int(m.group(1))], out)

    def heading(self, level, text):
        text = self.inline(text)
        if level == 1:
            return "\\section{" + text + "}"
        if level == 2:
            return "\\subsection{" + text + "}"
        return "\\subsubsection{" + text + "}"

    def paragraph(self, lines):
        return self.inline(" ".join(l.strip() for l in lines))

    def bullets(self, items, ordered=False, start=1):
        env = "enumerate" if ordered else "itemize"
        out = ["\\begin{" + env + "}"]
        if ordered and start > 1:
            out.append("  \\setcounter{enumi}{%d}" % (start - 1))
        for it in items:
            out.append("  \\item " + self.inline(" ".join(x.strip() for x in it)))
        out.append("\\end{" + env + "}")
        return "\n".join(out)

    def quote(self, lines):
        return "\\begin{quote}\n\\noindent " + self.paragraph(lines) + "\n\\end{quote}"

    def code(self, lines):
        map_ = [("≈", "~"), ("≥", ">="), ("≤", "<="),
                ("–", "-"), ("—", "-"), ("→", "->"),
                ("×", "x"), ("±", "+/-"), ("ρ", "rho"),
                ("φ", "phi"), ("κ", "kappa"), ("§", "Sect.")]
        clean = []
        for l in lines:
            for a, b in map_:
                l = l.replace(a, b)
            clean.append(l.rstrip())
        body = "\n".join(clean)
        return "\\begin{lstlisting}\n" + body + "\n\\end{lstlisting}"

    def table(self, caption, header, aligns, rows, num):
        ncol = len(header)
        lens = [max([len(r[i]) if i < len(r) else 0 for r in rows] + [len(header[i])])
                for i in range(ncol)]
        spec = []
        for i in range(ncol):
            a = aligns[i] if i < len(aligns) else "l"
            spec.append("X" if lens[i] >= 26 else {"c": "c", "r": "r"}.get(a, "l"))
        size = r"\small" if ncol <= 5 else r"\footnotesize"
        if "X" in spec:
            head = "\\begin{tabularx}{\\textwidth}{@{}" + "".join(spec) + "@{}}"
            close = "\\end{tabularx}"
        else:
            head = "\\begin{tabular}{@{}" + "".join(spec) + "@{}}"
            close = "\\end{tabular}"
        body = ["\\toprule",
                " & ".join(self.inline(c) for c in header) + " \\\\",
                "\\midrule"]
        for r in rows:
            cells = [self.inline(c) for c in r] + [""] * (ncol - len(r))
            body.append(" & ".join(cells[:ncol]) + " \\\\")
        body.append("\\bottomrule")
        cap = re.sub(r"^\*\*Table\s+\d+\*\*\s*", "", caption)
        cap = re.sub(r"^Table\s+\d+[.:]?\s*", "", cap).strip()
        cap = self.inline_plain(cap)
        return "\n".join(["\\begin{table}[htbp]", "\\centering",
                          "\\caption{" + cap + "}", "\\label{tab:%d}" % num, size,
                          head] + body + [close, "\\end{table}"])

    def figure(self, caption, path, num):
        caption = re.sub(r"^Fig\.?\s*\d+\s*", "", caption).strip()
        return "\n".join([
            "\\begin{figure}[htbp]", "\\centering",
            "\\includegraphics[width=0.85\\linewidth,height=0.32\\textheight,keepaspectratio]{" + path + "}",
            "\\caption{" + caption + "}", "\\label{fig:%d}" % num, "\\end{figure}"])


def parse(md, rnd):
    lines = md.split("\n")
    out, i, ntab, nfig = [], 0, 0, 0
    pending_caption = None
    stop = r"(#|\||>|!\[|" + FENCE + r"|\d+\. |[-*] |---$)"
    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if not s:
            i += 1
            continue
        if s in ("---", "***"):
            i += 1
            continue
        if s.startswith("<!--"):
            while i < len(lines) and "-->" not in lines[i]:
                i += 1
            i += 1
            continue
        if s.startswith("#"):
            lvl = len(s) - len(s.lstrip("#"))
            out.append(rnd.heading(lvl, s[lvl:].strip()))
            i += 1
            continue
        if s.startswith(FENCE):
            i += 1
            buf = []
            while i < len(lines) and not lines[i].strip().startswith(FENCE):
                buf.append(lines[i])
                i += 1
            i += 1
            out.append(rnd.code(buf))
            continue
        if s.startswith("!["):
            m = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", s)
            nfig += 1
            cap = re.sub(r"^Fig\.?\s*\d+\s*", "", m.group(1)).strip()
            out.append(rnd.figure(rnd.inline(cap), m.group(2), nfig))
            i += 1
            continue
        if s.startswith("|"):
            block = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                block.append(lines[i].strip())
                i += 1
            header = [c.strip() for c in block[0].strip("|").split("|")]
            aligns = []
            for c in block[1].strip("|").split("|"):
                c = c.strip()
                if c.startswith(":") and c.endswith(":"):
                    aligns.append("c")
                elif c.endswith(":"):
                    aligns.append("r")
                else:
                    aligns.append("l")
            rows = [[c.strip() for c in r.strip("|").split("|")] for r in block[2:]]
            ntab += 1
            out.append(rnd.table(pending_caption or "", header, aligns, rows, ntab))
            pending_caption = None
            continue
        if re.match(r"^\*\*Table \d+\*\*", s):
            pending_caption = s
            i += 1
            continue
        if s.startswith(">"):
            buf = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip().lstrip(">").strip())
                i += 1
            out.append(rnd.quote(buf))
            continue
        if re.match(r"^[-*] ", s):
            items = []
            while i < len(lines) and re.match(r"^[-*] ", lines[i].strip()):
                items.append([re.sub(r"^[-*] ", "", lines[i].strip())])
                i += 1
                while (i < len(lines) and lines[i].strip() and
                       not re.match(r"^([-*] |\d+\. |#|\||>|!\[|" + FENCE + r"|\*\*Table)", lines[i].strip())):
                    items[-1].append(lines[i].strip())
                    i += 1
            out.append(rnd.bullets(items))
            continue
        if re.match(r"^\d+\. ", s):
            items = []
            first = int(re.match(r"^(\d+)\. ", s).group(1))
            while i < len(lines) and re.match(r"^\d+\. ", lines[i].strip()):
                items.append([re.sub(r"^\d+\. ", "", lines[i].strip())])
                i += 1
                while (i < len(lines) and lines[i].strip() and
                       not re.match(r"^(\d+\. |[-*] |#|\||>|!\[|" + FENCE + r")", lines[i].strip())):
                    items[-1].append(lines[i].strip())
                    i += 1
            out.append(rnd.bullets(items, ordered=True, start=first))
            continue
        buf = []
        while i < len(lines) and lines[i].strip() and not re.match(stop, lines[i].strip()):
            buf.append(lines[i])
            i += 1
        out.append(rnd.paragraph(buf))
    return "\n\n".join(out), ntab, nfig
