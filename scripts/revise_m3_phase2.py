"""Retune only M3 on map71, then replace its affected validation runs.

Prior scored files and every original job checkpoint remain recoverable.
Common M4/M5 settings and their outputs are untouched.
"""
import json,shutil
from scripts.run_phase2 import execute,score_group,utility
from scripts.audit_phase2 import ROOT,OUT,dump

def main():
    frozen=json.loads((ROOT/'configs/phase2_frozen.json').read_text())
    previous=json.loads((OUT/'raw_data/sensitivity_scored.json').read_text())
    jobs=[dict(r['job'],weighted_seeded=True) for r in previous if r['job']['method']=='M3']
    revised=execute(jobs,4); updated=score_group([r for r in previous if r['job']['method']!='M3']+revised,'sensitivity_seeded_m3')
    oldpath=OUT/'raw_data/sensitivity_scored.json'; backup=OUT/'raw_data/sensitivity_before_m3_seeded.json'
    if not backup.exists(): shutil.copyfile(oldpath,backup)
    dump(oldpath,updated)
    reference=OUT/'raw_data/sensitivity_reference.json'; backup_ref=reference.with_name('sensitivity_reference_before_m3_seeded.json')
    if not backup_ref.exists(): shutil.copyfile(reference,backup_ref)
    shutil.copyfile(OUT/'raw_data/sensitivity_seeded_m3_reference.json',reference)
    mutation=max([.1,.2,.4],key=lambda v:utility([r for r in updated if r['job']['method']=='M3' and r['job']['label']=='mutation' and r['job']['mutation_probability']==v]))
    crossover=max([.7,.9,1.],key=lambda v:utility([r for r in updated if r['job']['method']=='M3' and r['job']['label']=='crossover' and r['job']['crossover_probability']==v]))
    frozen['M3']=dict(mutation_probability=mutation,crossover_probability=crossover,weighted_seeded=True)
    frozen['M3_revision']='nn-seeded-v2, 20% nearest-neighbor orders, remaining random; retuned on map71 only after debug baseline audit; shared budget/population unchanged'
    dump(ROOT/'configs/phase2_frozen.json',frozen)
    previous=json.loads((OUT/'raw_data/benchmarks_scored.json').read_text()); jobs=[]
    for r in previous:
        if r['job']['method']=='M3': jobs.append(dict(r['job'],**frozen['M3']))
    revised=execute(jobs,4)
    backup=OUT/'raw_data/benchmarks_before_m3_seeded.json'
    if not backup.exists(): shutil.copyfile(OUT/'raw_data/benchmarks_scored.json',backup)
    score_group([r for r in previous if r['job']['method']!='M3']+revised,'benchmarks')
    dump(OUT/'audit/M3_seeded_revision.json',dict(tuning_jobs=32,validation_jobs=len(jobs),parameters=frozen['M3'],note='All previous data retained. M4/M5 outputs not rerun or adjusted; metrics recomputed with a shared union reference.'))
    print('M3 revision completed',flush=True)
if __name__=='__main__': main()
