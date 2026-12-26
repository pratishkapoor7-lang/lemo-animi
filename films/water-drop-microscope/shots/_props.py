import lib, props, math
def build():
    lib.workshop(); lib.world(); lib.studio_lights()
    lib.camera((0, -11, 7), (0, 0, 0.6), 62)
    p = props.phone(); p['root'].location = (-0.2, -0.2, 0.1)
    d = props.drop(parent=p['root']); d.location = (*props.LENS_XY, props.LENS_TOP)
    g = props.glass_of_water(); g.location = (1.8, 1.2, 0)
    c = props.coin(); c.location = (1.6, -1.6, 0)
    l = props.leaf(); l.location = (-2.0, 0.3, 0); l.rotation_euler.z = 0.4
    t = props.toothpick(); t.location = (0.9, -0.3, 0.05); t.rotation_euler = (math.radians(70), 0, math.radians(30))
    return lambda t: None
