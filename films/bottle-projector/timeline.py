"""Shot boundaries in seconds, taken from the voiceover's word timings. Do not change."""
FPS = 24
SHOTS = {
    "s01": (0.00, 2.30),    # hook: "Turn an empty bottle into a projector!"
    "s02": (2.30, 8.00),    # "Draw two circles on the curved shoulder(3.7) of a clear plastic bottle(4.8-6.1), and carefully cut them out(6.3-7.7)"
    "s03": (8.00, 12.95),   # "Face the curves outward(8.15-9.6), and glue the edges together(9.7-11.2), leaving one tiny gap(11.3-12.65)"
    "s04": (12.95, 18.80),  # "With a syringe(13.1-14.0), fill the space with clean water(14.15-15.7), then seal it(15.8-16.6). You just made a convex lens(16.85-18.65)"
    "s05": (18.80, 22.70),  # "Now take a cardboard box(18.9-20.5), and cut a round hole in one end(20.6-22.5)"
    "s06": (22.70, 27.95),  # "Glue the lens over the hole(22.86-24.4), and paint the inside black(24.5-26.0), to kill stray reflections(26.2-27.8)"
    "s07": (27.95, 35.10),  # "Turn your phone's brightness all the way up(28.05-30.3), lock screen rotation(30.4-31.7), and set it in the box upside down(31.75-33.75), facing the lens(33.9-35.06)"
    "s08": (35.10, 41.80),  # "Lights off(35.2-36.0). Aim at a white wall(36.1-37.4), and slide the phone back and forth(37.5-39.25) until the picture snaps into focus(39.44-41.76)"
    "s09": (41.80, 46.00),  # "And that's your very own homemade projector!(41.9-44.5)" then 1.5 s hold
}
def frames(shot):
    a, b = SHOTS[shot]
    return range(round(a * FPS), round(b * FPS))
