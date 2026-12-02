# A helix on the unit cylinder, starting on the y-axis
size 2.6 3.2
window x -1.2..1.2 y -1.2..1.2 z 0..2.2
aspect equal
curve x = -sin(t), y = cos(t), z = t/(2*pi) for t 0..4*pi
point 0,1,0
point 0,1,2
label "$t = 0$" at 0,1,0 left
label "$t = 4\pi$" at 0,1,2 right
