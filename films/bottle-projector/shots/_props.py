import lib, props, math
def build():
    lib.workshop(); lib.world(); lib.studio_lights()
    lib.camera((0, -15, 5.2), (0, 0, 2.0), 58)
    b = props.bottle(); b.location = (-2.0, 0.5, 0)
    for i in range(2): lib.tube('c', props.circle_points(i), 0.025, lib.mat('ink', (0.01,0.01,0.012), 0.3), parent=b)
    l = props.lens(); l.location = (1.6, -1.0, 4.0)
    bx = props.cardboard_box(); bx['root'].location = (1.1, -0.2, 0); bx['root'].rotation_euler.z = math.radians(-25); bx['root'].scale = (0.75,)*3
    p = props.phone(); p['root'].location = (-0.3, -3.0, 0.8)
    return lambda t: None
