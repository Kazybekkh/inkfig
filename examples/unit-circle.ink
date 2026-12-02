# The unit circle and the point (cos θ, sin θ)
size 3.0 3.0
window x -1.4..1.5 y -1.3..1.4
aspect equal
circle 0,0 r=1
line 0,0 to cos(pi/3),sin(pi/3)
line cos(pi/3),0 to cos(pi/3),sin(pi/3) dashed
angle at 0,0 from 1,0 to cos(pi/3),sin(pi/3) "$\theta$"
angle at cos(pi/3),0 from cos(pi/3),sin(pi/3) to 0,0 right
point cos(pi/3),sin(pi/3)
label "$(\cos\theta,\,\sin\theta)$" at cos(pi/3),sin(pi/3) right
label "$1$" at cos(pi/3)/2,sin(pi/3)/2 left
ticks x -1 1
ticks y -1 1
