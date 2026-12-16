"""Offline check, standard library only: file hashes, every verdict in every result file, and the published numbers. usage: python3 -B verify.py"""
import gzip, hashlib, os, shutil, subprocess, sys, tempfile
os.chdir(os.path.dirname(os.path.abspath(__file__))); bad = 0
def say(ok, m):
    global bad; bad += not ok; print('PASS' if ok else 'FAIL', m)
for f in ('MANIFEST.sha256', 'AUDIT_FROZEN.sha256'):
    L = [l.split(None, 1) for l in open(f)]; say(all(hashlib.sha256(open(p.strip().lstrip('*'), 'rb').read()).hexdigest() == h for h, p in L), f'{f}: {len(L)} files match')
with tempfile.TemporaryDirectory() as t:
    for n in ('fresh', 'same', 'extra'):
        with gzip.open(f'results/{n}.jsonl.gz', 'rb') as a, open(f'{t}/{n}.jsonl', 'wb') as b: shutil.copyfileobj(a, b)
        o = subprocess.run([sys.executable, '-B', 'rescore.py', f'{t}/{n}.jsonl', f'{t}/{n}_ov.json'], capture_output=True, text=True).stdout
        say("'verdict_mismatches': 0, 'label_mismatches': 0" in o, f'{n}: every program re-run with the separate interpreter')
    for n in ('fresh', 'same'):
        o = subprocess.run([sys.executable, '-B', 'analyze_audit.py', f'{t}/{n}.jsonl', f'{t}/{n}_ov.json'], capture_output=True, text=True).stdout
        say(o == open(f'results/{n}_analysis.txt').read(), f'{n}: analysis reproduces exactly')
    o = subprocess.run([sys.executable, '-B', 'analyze_extra.py', f'{t}/fresh.jsonl', f'{t}/extra.jsonl'], capture_output=True, text=True).stdout
    say(o == open('results/extra_analysis.txt').read(), 'extra control: analysis reproduces exactly')
    o = subprocess.run([sys.executable, '-B', 'sensitivity_extra.py', f'{t}/fresh.jsonl', f'{t}/extra.jsonl'], capture_output=True, text=True).stdout
    say(o == open('results/sensitivity_extra.txt').read(), 'learning-cost comparison reproduces exactly')
print('OVERALL', 'FAIL' if bad else 'PASS'); sys.exit(bool(bad))
