# Algorithm-to-source index

The frozen core remains 2.0.0. Entries describe actual code, not new theoretical claims. The current upper-bound local energy-proxy clarification in FINAL_ALGORITHM.md supersedes older historical wording.

|Concept|File|Actual function/class|
|---|---|---|
|model/grid/vehicle|backend/environment/city.py|City; generate|
|wind/risk fields|backend/environment/city.py|generate|
|distance/energy/risk|backend/objectives/evaluator.py|objectives|
|continuous air-speed bound|backend/objectives/evaluator.py|airspeed_bound|
|constraints|backend/objectives/evaluator.py|validate|
|continuous closed-cell collision|backend/environment/city.py|City.line_safe|
|directed A* and Dijkstra|backend/algorithms/astar.py|graph; search|
|candidate library|backend/algorithms/astar.py|build_library; WEIGHTS|
|dual-layer decoder/cache/budget|backend/algorithms/nsga2.py|Evaluator.leg; Evaluator.evaluate; repair|
|heuristic initialization|backend/algorithms/nsga2.py|nearest; optimize|
|OX and mutation|backend/algorithms/nsga2.py|crossover; mutate|
|NSGA-II / 2-opt proposal|backend/algorithms/nsga2.py|optimize|
|sorting/crowding/elitism/archive|backend/optimization/pareto.py|fronts; crowding; survivors; archive|
|safe smoothing|backend/objectives/evaluator.py|smooth|
|HV/IGD|backend/optimization/metrics.py|hypervolume; indicators|
|finite candidate exact search|backend/optimization/exact.py|exhaustive|
|independent scalar integration|backend/objectives/independent.py|independent_objectives; rectangle_clearance; audit_solution|
|independent continuous wind/route audit|scripts/phase3_support.py|IndependentRouteAudit.exact_air; segment; evaluate|
|frozen experiment manifest|scripts/run_phase3.py|make_manifest; frozen_source; execute_job; status|
|statistical inference|scripts/statistics_phase3.py|rank_test; holm; bootstrap_contrast; bootstrap_blocks; compare|
|derived map-level evidence|scripts/analyze_phase3.py|analyze_map|
|figure production|scripts/plot_phase3.py|main; save|
