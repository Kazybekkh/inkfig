# A cycloid traced by a point on a rolling circle
size 4.5 1.6
window x -0.3..13.4 y 0..2.5
aspect equal
curve x = t - sin(t), y = 1 - cos(t) for t 0..4*pi
circle 2*pi/3,1 r=1 dashed
line 2*pi/3,1 to 2*pi/3-sin(2*pi/3),1-cos(2*pi/3)
point 2*pi/3-sin(2*pi/3),1-cos(2*pi/3)
point 2*pi/3,1
label "$P$" at 2*pi/3-1.2*sin(2*pi/3),1-1.2*cos(2*pi/3) left
ticks x pi:"$\pi$" 2*pi:"$2\pi$" 3*pi:"$3\pi$" 4*pi:"$4\pi$"
