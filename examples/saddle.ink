# The saddle z = x^2 - y^2. The window is larger than the surface, so the
# axes stick out past it.
size 3.2 3.0
window x -2.3..2.3 y -2.3..2.3 z -2.6..2.6
surface z = x^2 - y^2 over x -1.5..1.5 y -1.5..1.5 mesh=20
point 0,0,0
