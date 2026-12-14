"""Collect only known Round 7/8 ZIPs. No network access or source changes."""
from pathlib import Path
import csv, hashlib, sys, zipfile, tempfile

def collect(root, manifest, destination):
    wanted = {row['sha256']:row for row in manifest}
    found = {}
    for path in root.rglob('*.zip'):
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 25*1024**2:
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest in wanted:
            found[digest] = path
    print(f'匹配 {len(found)}/{len(wanted)}')
    if not found:
        return
    folder = Path(tempfile.mkdtemp(prefix='SCI-II-',dir=destination))
    print(folder)
    for group in ('main','other8','round7'):
        rows = [x for x in manifest if x['group']==group]
        valid = [x for x in rows if x['sha256'] in found]
        print(group,len(valid),'/',len(rows))
        if not valid:
            continue
        with zipfile.ZipFile(folder/(group+'.zip'),'x') as archive:
            for row in valid:
                data=found[row['sha256']].read_bytes()
                if hashlib.sha256(data).hexdigest()!=row['sha256']:
                    raise ValueError('source changed')
                archive.writestr(row['path'],data)
    (folder/'missing.txt').write_text(''.join(x['path']+'\n' for x in manifest if x['sha256'] not in found))
    (folder/'SHA256SUMS.txt').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in sorted(folder.glob('*.zip'))))

if __name__=='__main__':
    root=Path(sys.argv[1]).expanduser() if len(sys.argv)>1 else Path.home()/'Desktop'/'论文'/'SCI-II'
    if not root.is_dir():
        sys.exit('请指定包含 round7_dist 和 round8_dist 的目录')
    with Path(__file__).with_name('missing.csv').open() as source:
        collect(root,list(csv.DictReader(source)),root)
