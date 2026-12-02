# Left Riemann sum, n = 4, for x^2 on [0, 2]
window  x 0..2.2  y 0..4.6
ticks   x 0 0.5 1 1.5 2
riemann left n=4 of x^2 on 0..2
curve   y = x^2  from 0 to 2.1
label   "$y = x^2$" at 1.86,3.8 left
