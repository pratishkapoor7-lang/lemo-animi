"""Shot boundaries in seconds, from the script's beats. Do not change."""
FPS = 24
SHOTS = {
    "s01": (0, 3),    # hook: "Your phone can see things your eyes can't."  close-up of a phone over a leaf
    "s02": (3, 7),    # "All you need is your phone and one drop of water."  phone + glass of water on the desk
    "s03": (7, 12),   # "Take off the case and lay the phone flat, camera facing up."  case off, phone flips onto its back
    "s04": (12, 18),  # "Dip a toothpick in water and place one tiny drop right on the main camera lens."  slow zoom, drop is a dome
    "s05": (18, 24),  # "Now flip it over, slowly, so the drop stays put."  phone turns, drop hangs under the lens
    "s06": (24, 30),  # "Hold it about a centimetre above anything and tap to focus."  phone hovers over a coin
    "s07": (30, 40),  # "And just like that, you're looking at a whole new world."  leaf veins, salt, fabric, PIXELS LAST
    "s08": (40, 43),  # "Wipe the lens dry when you're done."
    "s09": (43, 46),  # "Follow for more stuff you can build with things at home."
}
def frames(shot):
    a, b = SHOTS[shot]
    return range(round(a * FPS), round(b * FPS))
