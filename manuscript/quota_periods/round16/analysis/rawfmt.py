"""Independent reader for the R16RAW1 gzip request-record archive format (no dependency on harness or stats)."""
import gzip, json
RAW_MAGIC = b"R16RAW1\n"


class _Reader:
    def __init__(self, f):
        self.f = f
        self.buf = b""
        self.pos = 0

    def _fill(self):
        b = self.f.read(1 << 20)
        if not b:
            return False
        self.buf = b
        self.pos = 0
        return True

    def byte(self):
        if self.pos >= len(self.buf):
            if not self._fill():
                raise EOFError("unexpected end of R16RAW1 stream")
        v = self.buf[self.pos]
        self.pos += 1
        return v

    def varint(self):
        shift = 0
        val = 0
        while True:
            b = self.byte()
            val |= (b & 127) << shift
            if b < 128:
                return val
            shift += 7
            if shift > 70:
                raise ValueError("varint too long")


def read_raw(path):
    """Return (header_dict, stages) where stages[si] is a list of (conn, sched_us, sent_us, done_us)."""
    with gzip.open(path, "rb") as g:
        magic = g.read(len(RAW_MAGIC))
        if magic != RAW_MAGIC:
            raise ValueError("bad magic %r" % magic)
        header = json.loads(g.readline().decode("ascii"))
        rd = _Reader(g)
        stages = []
        for si in range(len(header["stages"])):
            n = rd.varint()
            recs = []
            prev = 0
            for _ in range(n):
                conn = rd.byte()
                a = prev + rd.varint()
                s = a + rd.varint()
                d = s + rd.varint()
                recs.append((conn, a, s, d))
                prev = a
            stages.append(recs)
    return header, stages


def iter_raw(path):
    """Streaming variant: yields (si, conn, sched_us, sent_us, done_us)."""
    h, st = read_raw(path)
    for si, recs in enumerate(st):
        for r in recs:
            yield (si,) + r
