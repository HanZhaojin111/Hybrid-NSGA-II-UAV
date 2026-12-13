"""Generator dependence evidence, recorded before statistical interpretation."""
from backend.optimization.artifacts import OUT,read_json,write_json
from scripts.run_phase3 import paths

def main():
    target=OUT/'audit/generator_seed_block_dependence.json'
    if target.exists(): return
    manifest=read_json(OUT/'manifest.json'); rows=[]
    for seed in range(201,211):
        specs=[s for s in manifest['maps'].values() if s['stage']=='formal' and s['map_seed']==seed]
        metas=[read_json(paths(s['map_id'])/'metadata.json') for s in specs]; prefixes=[v['environment']['obstacles'][:5] for v in metas]
        rows.append(dict(map_seed=seed,first_five_obstacle_primitives_identical=all(v==prefixes[0] for v in prefixes),map_ids=[s['map_id'] for s in specs]))
    write_json(target,dict(evidence=rows,consequence='Shared generator seed blocks; report block-aware sensitivity with map-wise preregistered analysis',formal_metric_statistics_generated=(OUT/'statistics/comparisons.json').exists()))
if __name__=='__main__': main()
