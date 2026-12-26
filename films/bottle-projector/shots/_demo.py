import lib
def build():
    lib.workshop(); lib.world(); lib.studio_lights()
    lib.camera((0, -12, 3.2), (0, 0, 2.2), 62, 0.5)
    lib.lathe('t', [(0.001, 0), (0.7, 0), (0.75, 2.4), (0.3, 3.1), (0.3, 3.4)], lib.clear_plastic(), loc=(0, 0, 0))
    return lambda t: None
