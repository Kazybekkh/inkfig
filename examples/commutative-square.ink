# A commutative square, with a dashed unique arrow
size 2.2 1.8
node A at 0,1.4 plain
node B at 2,1.4 plain
node C at 0,0 plain
node D at 2,0 plain
edge A -> B "$f$"
edge A -> C "$g$" swap
edge B -> D "$h$"
edge C -> D "$k$" swap
edge A -> D "$\exists!\,\varphi$" dashed
