"""Run from any directory using the project virtual environment."""
import argparse, os, subprocess, sys, shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(); p.add_argument('--postgres',action='store_true'); p.add_argument('--browser',action='store_true'); a=p.parse_args()
    npm=shutil.which('npm.cmd' if os.name=='nt' else 'npm')
    if not npm: raise SystemExit('npm not found')
    def run(args,cwd): subprocess.run(args,cwd=ROOT/cwd,check=True)
    run([sys.executable,'-m','unittest','discover','-s','tests','-v'],'backend')
    if a.postgres: run([sys.executable,'-m','unittest','discover','-s','tests/postgres','-v'],'backend')
    for task in ('test','generate:api','typecheck','build'): run([npm,'run',task],'frontend')
    run(['git','diff','--exit-code','--','frontend/types/api.generated.ts'],'.')
    if a.browser: run([npm,'exec','--','playwright','test','--config=e2e/playwright.config.cjs'],'frontend')
if __name__=='__main__': main()
