# Two vectors, the parallelogram they span, and their cross product
size 3.0 3.0
window x 0..2 y 0..2 z 0..2
aspect equal
view elev=20 azim=25
polygon 0,0,0 1.6,0.3,0 1.9,1.8,0 0.3,1.5,0 filled dashed
arrow 0,0,0 to 1.6,0.3,0
arrow 0,0,0 to 0.3,1.5,0
arrow 0,0,0 to 0,0,1.6
label "$\mathbf{u}$" at 1.6,0.3,0 below
label "$\mathbf{v}$" at 0.3,1.5,0 right
label "$\mathbf{u} \times \mathbf{v}$" at 0,0,1.6 right
