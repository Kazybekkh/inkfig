# Signed area: the part below the axis is hatched
window  x 0..7  y -1.3..1.4
ticks   x pi/2:"$\frac{\pi}{2}$" pi:"$\pi$" 3*pi/2:"$\frac{3\pi}{2}$" 2*pi:"$2\pi$"
ticks   y -1 1
shade   under sin(x) from 0 to 2*pi signed
curve   y = sin(x)  from 0 to 2*pi
label   "$+$" at pi/2,0.35
label   "$-$" at 3*pi/2,-0.6
