# Left Riemann sum with n = 4; one of three side-by-side figures
size    2.0 2.2
window  x 0..2.2  y 0..4.6
ticks   x 0 1 2
riemann left n=4 of x^2 on 0..2
curve   y = x^2  from 0 to 2.1
label   "$n = 4$" at 0.9,3.6
