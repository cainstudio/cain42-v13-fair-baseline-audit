"""Builds V13's learned string library for one seed and prints it. Run under different PYTHONHASHSEED values."""
import sys; sys.path.insert(0,'frozen_copy/engine')
from domains import STR_EDIT_DOMAIN as d
from v13_rsi_engine import *
s=int(sys.argv[1]); L,_=d.generate_procedural(seed=s,n_per_fam=2); a=discover_algebraic_laws(d)
l,_=mine_improved_library(d,L,3000,a,evaluator=None,prefix='m_g3',max_unary=3,max_binary=2,use_inverses=True)
print(sorted(map(str,l.all_defs().values())),l.discovery_ops)
