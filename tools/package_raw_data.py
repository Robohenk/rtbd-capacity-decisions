#!/usr/bin/env python3
"""Pack the raw simulation data of a campaign folder for Zenodo.

    python tools/package_raw_data.py C:\\Users\\...\\RTBD_Study_2404_3 OUTPUT_DIR

Writes OUTPUT_DIR/rtbd_raw_runs.zip (ZIP64) with runs/, reference/, journal.jsonl and
provenance.json, plus rtbd_raw_runs.zip.sha256. Extracting the archive into data/raw lets
`reproduce.py analysis` re-run the full analysis. Raw Siemens logs are stored as recorded.
"""
import hashlib, sys, zipfile
from pathlib import Path

def main(src, out):
    src, out = Path(src), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    z = out / 'rtbd_raw_runs.zip'
    files = sorted(p for d in ('runs', 'reference') if (src / d).exists() for p in (src / d).rglob('*') if p.is_file())
    files += [src / n for n in ('journal.jsonl', 'provenance.json') if (src / n).exists()]
    print(f'Packing {len(files)} files from {src} ...', flush=True)
    with zipfile.ZipFile(z, 'w', compression=zipfile.ZIP_STORED, allowZip64=True) as f:
        for i, p in enumerate(files, 1):
            f.write(p, p.relative_to(src).as_posix())
            if i % 2000 == 0: print(f'  {i}/{len(files)}', flush=True)
    h = hashlib.sha256()
    with open(z, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''): h.update(chunk)
    (out / 'rtbd_raw_runs.zip.sha256').write_text(f'{h.hexdigest()}  rtbd_raw_runs.zip\n')
    print(f'Wrote {z} ({z.stat().st_size/1e9:.2f} GB), sha256 {h.hexdigest()}')

if __name__ == '__main__':
    if len(sys.argv) != 3: sys.exit(__doc__)
    main(*sys.argv[1:])
