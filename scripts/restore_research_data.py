"""Restore verified research evidence from a private GitHub Release or local ZIP."""
import argparse,json,hashlib,subprocess,zipfile,shutil
from pathlib import Path,PurePosixPath
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--archive',type=Path);parser.add_argument('--verify-only',action='store_true');args=parser.parse_args()
    manifest=json.loads((ROOT/'data/RESEARCH_DATA_MANIFEST.json').read_text(encoding='utf-8'));entries=manifest['files']
    if args.verify_only:
        bad=[r['path'] for r in entries if not (ROOT/r['path']).is_file() or sha(ROOT/r['path'])!=r['sha256']]
        if bad:raise RuntimeError(f'{len(bad)} missing or changed evidence files; first: '+bad[0])
        print('Verified research evidence files:',len(entries));return
    archive=args.archive or ROOT/'data/downloads'/manifest['asset']
    if not archive.exists():
        if args.archive:raise FileNotFoundError(archive)
        archive.parent.mkdir(parents=True,exist_ok=True)
        subprocess.run(['gh','release','download',manifest['tag'],'--repo',manifest['repository'],'--pattern',manifest['asset'],'--dir',str(archive.parent)],check=True)
    if sha(archive)!=manifest['archive_sha256']:raise ValueError('Research archive SHA256 mismatch')
    allowed={r['path']:r for r in entries}
    with zipfile.ZipFile(archive) as z:
        if set(z.namelist())!=set(allowed):raise ValueError('Archive differs from declared evidence manifest')
        for name in z.namelist():
            relative=PurePosixPath(name);target=(ROOT/name).resolve()
            if relative.is_absolute() or '..' in relative.parts or not target.is_relative_to(ROOT.resolve()) or not name.startswith(('results/','datasets/')):raise ValueError('Unsafe evidence path')
            content=z.read(name)
            if hashlib.sha256(content).hexdigest()!=allowed[name]['sha256']:raise ValueError('Evidence hash mismatch: '+name)
            if target.exists() and sha(target)!=allowed[name]['sha256']:raise ValueError('Refusing to overwrite changed local evidence: '+name)
            if not target.exists():target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(content)
    print('Restored verified research evidence files:',len(entries))
if __name__=='__main__':main()
