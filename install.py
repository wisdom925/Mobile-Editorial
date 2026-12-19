"""Install the complete skill for one or more agents without replacing existing files."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import venv

ROOT = Path(__file__).resolve().parent
HOME = Path.home()
TARGETS = {
    'claude': HOME / '.claude/skills',
    'muse': HOME / '.agents/skills',
    'hermes': Path(os.environ.get('HERMES_HOME') or HOME / '.hermes').expanduser() / 'skills',
}
ENV = HOME / '.local/share/mobile-editorial/venv'
PYTHON = ENV / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')


def payload():
    yield Path('SKILL.md')
    for folder in ('assets','agents','references','scripts'):
        for p in sorted((ROOT/folder).rglob('*')):
            if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.pyc','.pyo') and not p.name.startswith('.'):
                yield p.relative_to(ROOT)


def run(*args):
    subprocess.run([str(PYTHON), *map(str,args)], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('agent', nargs='+', choices=[*TARGETS,'all'])
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--files-only', action='store_true', help='Skip runtime setup and smoke test')
    args = parser.parse_args()
    targets = TARGETS if 'all' in args.agent else dict.fromkeys(args.agent)
    files = list(payload())
    pending = []
    for name in targets:
        dest = TARGETS[name] / 'mobile-editorial'
        print(name, dest, flush=True)
        if dest.exists() or dest.is_symlink():
            if not all((dest/p).is_file() and (dest/p).read_bytes()==(ROOT/p).read_bytes() for p in files):
                raise SystemExit(f'Existing installation differs. Back it up and move it aside first: {dest}')
            print('Already installed')
        else:
            pending.append(dest)
    if args.dry_run:
        return
    if not args.files_only:
        if not PYTHON.is_file():
            venv.create(ENV,with_pip=True)
        run('-m','pip','install','-r',ROOT/'scripts/requirements.txt')
        if not os.getenv('CHROMIUM_PATH'):
            run('-m','playwright','install','chromium')
        with tempfile.TemporaryDirectory() as tmp:
            run(ROOT/'scripts/publish.py', ROOT/'assets/example.json','--out',tmp)
    for dest in pending:
        dest.mkdir(parents=True,exist_ok=False)
        for p in files:
            (dest/p).parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(ROOT/p,dest/p)
        print('Installed',dest)
    if not args.files_only:
        print('Python:',PYTHON)


if __name__=='__main__':
    main()
