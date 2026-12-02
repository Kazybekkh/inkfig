# Archimedes: a regular hexagon inscribed in a circle of radius r
size 2.2 2.2
circle 0,0 r=1
polygon 1,0 cos(pi/3),sin(pi/3) cos(2*pi/3),sin(2*pi/3) -1,0 cos(4*pi/3),sin(4*pi/3) cos(5*pi/3),sin(5*pi/3) filled
line 0,0 to 1,0 dashed
point 0,0
label "$r$" at 0.5,0 below
