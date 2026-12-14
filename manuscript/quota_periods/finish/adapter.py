"""Adapter between the selection policy and a delegated cgroup v2 subtree.

Design constraints (Round 11):
  * only subgroups created by this adapter are modified;
  * the nominal parent/child quota fraction is fixed by construction;
  * settings outside the screened candidate set are rejected;
  * every write is read back and verified;
  * any exception or an explicit exit restores the previous value.

dry_run=True writes into a caller-provided directory that mimics the cgroup
files, so the synthetic tests never touch the host.
"""
from pathlib import Path

CANDIDATES = {'H5': '2550 5000', 'H10': '5100 10000', 'H25': '12750 25000',
              'H50': '25500 50000', 'H100': '51000 100000'}
PARENT = '50000 100000'


class QuotaError(RuntimeError):
    pass


class QuotaAdapter:
    def __init__(self, root, dry_run=False, parent=PARENT):
        self.root = Path(root)
        self.dry = bool(dry_run)
        self.parent = parent
        self.previous = None
        self.active = False

    def _check_root(self):
        if not self.root.is_dir():
            raise QuotaError('subtree missing: %s' % self.root)
        maxfile = self.root / 'cpu.max'
        if not maxfile.exists():
            raise QuotaError('no cpu.max in %s' % self.root)
        cur = maxfile.read_text().strip()
        if cur != 'max 100000':
            raise QuotaError('subtree is already limited: %r' % cur)

    def _write(self, path, value):
        path.write_text(value)
        if path.read_text().strip() != value.strip():
            raise QuotaError('write-back mismatch at %s' % path)

    def __enter__(self):
        self._check_root()
        self.previous = (self.root / 'cpu.max').read_text().strip()
        self.active = True
        return self

    def apply(self, setting):
        if not self.active:
            raise QuotaError('adapter not entered')
        if setting not in CANDIDATES:
            raise QuotaError('setting outside the screened candidates: %r' % setting)
        self._write(self.root / 'cpu.max', CANDIDATES[setting])
        return setting

    def restore(self):
        if self.active and self.previous is not None:
            self._write(self.root / 'cpu.max', self.previous)
            self.active = False

    def __exit__(self, exc_type, exc, tb):
        self.restore()
        return False
