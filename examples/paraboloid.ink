# The paraboloid z = x^2 + y^2 over the disc of radius 2
size 3.0 3.0
window x -2..2 y -2..2 z 0..5
surface x = u*cos(v), y = u*sin(v), z = u^2 for u 0..2 v 0..2*pi mesh=24
