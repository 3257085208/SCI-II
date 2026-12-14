"""Synthetic tests for the quota adapter. No host cgroup is touched."""
import tempfile
from pathlib import Path
from adapter import QuotaAdapter, QuotaError, CANDIDATES

def fake_tree(tmp):
    r = Path(tmp) / 'study11'
    r.mkdir()
    (r / 'cpu.max').write_text('max 100000\n')
    return r

with tempfile.TemporaryDirectory() as tmp:
    r = fake_tree(tmp)
    with QuotaAdapter(r, dry_run=True) as a:
        assert a.apply('H5') == 'H5'
        assert (r / 'cpu.max').read_text().strip() == CANDIDATES['H5']
        a.apply('H100')
        assert (r / 'cpu.max').read_text().strip() == CANDIDATES['H100']
        try:
            a.apply('H7')
        except QuotaError:
            pass
        else:
            raise AssertionError('out-of-range setting accepted')
    assert (r / 'cpu.max').read_text().strip() == 'max 100000', 'restore on exit failed'

with tempfile.TemporaryDirectory() as tmp:
    r = fake_tree(tmp)
    try:
        with QuotaAdapter(r, dry_run=True) as a:
            a.apply('H25')
            raise RuntimeError('simulated failure')
    except RuntimeError:
        pass
    assert (r / 'cpu.max').read_text().strip() == 'max 100000', 'rollback on exception failed'

with tempfile.TemporaryDirectory() as tmp:
    r = fake_tree(tmp)
    (r / 'cpu.max').write_text('2550 5000\n')
    try:
        QuotaAdapter(r, dry_run=True).__enter__()
    except QuotaError:
        pass
    else:
        raise AssertionError('adapter accepted an already limited subtree')

print('PASS: apply, verify, reject, restore on exit, rollback on exception, limited-subtree guard')
