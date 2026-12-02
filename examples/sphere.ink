# The unit sphere cut by the plane z = 1/2. Seen from azimuth 35 degrees,
# the circle's front half runs from t = -55 to 125 degrees; the back half is
# hidden, so it is dashed, as in a textbook.
size 3.0 3.0
window x -1.3..1.3 y -1.3..1.3 z -1.2..1.2
aspect equal
surface x = sin(u)*cos(v), y = sin(u)*sin(v), z = cos(u) for u 0..pi v 0..2*pi mesh=20
curve x = sqrt(3)/2*cos(t), y = sqrt(3)/2*sin(t), z = 1/2 for t -55*pi/180..125*pi/180
curve x = sqrt(3)/2*cos(t), y = sqrt(3)/2*sin(t), z = 1/2 for t 125*pi/180..305*pi/180 dashed
