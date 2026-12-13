"""Finite candidate-space exact reference, with explicit enumeration cap."""
from itertools import permutations,product
from math import factorial
from backend.algorithms.nsga2 import Evaluator
from backend.optimization.pareto import archive

def exhaustive(city,lib,max_evaluations=100000):
    n=len(city.points)-1
    required=sum(__import__('math').prod(len(lib[a,b]) for a,b in zip([0]+list(o),list(o)+[0])) for o in permutations(range(1,n+1)))
    if required>max_evaluations: raise ValueError(f'Enumeration requires {required} evaluations')
    ev=Evaluator(city,lib,required)
    for order in permutations(range(1,n+1)):
        nodes=[0]+list(order)+[0]
        for choices in product(*(range(len(lib[a,b])) for a,b in zip(nodes[:-1],nodes[1:]))): ev.evaluate(order,choices)
    return {'solutions':archive(ev.all),'evaluations':ev.count}
