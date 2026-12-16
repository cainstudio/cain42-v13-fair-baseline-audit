"""Compares rerun rows with V13's published raw rows. usage: repro_check.py v13_raw.jsonl rerun.jsonl"""
import json,sys,collections
P={}
for l in open(sys.argv[1]):
    r=json.loads(l); P[r['domain'],r['arm'],r['seed'],r['task_id']]=(r['status'],r['expanded_ast'],r['search_ops'])
n=collections.Counter(); d=collections.Counter(); st=collections.Counter(); seeds=collections.defaultdict(set)
for l in open(sys.argv[2]):
    r=json.loads(l)
    if 'arm' not in r: continue
    a=r['arm'].replace('PLAIN_EQ','G0_EQ_LEDGER'); k=(r['domain'],a,r['seed'],r['task_id'])
    if k in P:
        q=(r['domain'],a); n[q]+=1; v=(r['status'],r['expanded_ast'],r['search_ops'])
        if v!=P[k]: d[q]+=1; st[q]+=v[0]!=P[k][0]; seeds[q].add(r['seed'])
for q in n: print(*q,'rows',n[q],'different',d[q],'verdict different',st[q],'seeds',sorted(seeds[q]))
