# A weighted directed graph, as for Dijkstra's algorithm
size 3.6 2.4
node s at 0,0
node a at 2,1.2
node b at 2,-1.2
node t at 4,0
edge s -> a "$4$"
edge s -> b "$2$" swap
edge a -> b "$3$" bend=25
edge b -> a "$1$" bend=25
edge a -> t "$5$"
edge b -> t "$8$" swap
edge t -> t "$1$" right
