from .astar import search

def dijkstra(city,start,goal,weights=(1.,0.,0.)):
    return search(city,start,goal,weights,True)
