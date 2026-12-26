"""Put each voiceover line at its script beat. Line boundaries come from the pauses in audio/vo.wav
(inferred from silence detection, not transcribed). Writes audio/vo_timed.wav and audio/words.json.
Caption word times are estimated by word length within each line."""
import json, subprocess, timeline
LINES = [  # (start, end in vo.wav, shot, text)
    (0.00, 2.36, "s01", "Your phone can see things your eyes can't."),
    (2.80, 5.95, "s02", "All you need is your phone and one drop of water."),
    (6.78, 10.04, "s03", "Take off the case and lay the phone flat, camera facing up."),
    (10.79, 15.79, "s04", "Dip a toothpick in water and place one tiny drop right on the main camera lens."),
    (16.37, 20.01, "s05", "Now flip it over, slowly, so the drop stays put."),
    (20.69, 25.35, "s06", "Hold it about a centimetre above anything and tap to focus."),
    (25.84, 29.79, "s07", "And just like that, you're looking at a whole new world."),
    (30.76, 31.83, "s08", "Wipe the lens dry when you're done."),
    (32.51, 34.66, "s09", "Follow for more stuff you can build with things at home."),
]
words, filters = [], []
for i, (a, b, shot, text) in enumerate(LINES):
    at = timeline.SHOTS[shot][0] + 0.2
    filters.append(f"[0]atrim={max(a-0.05,0)}:{b+0.1},asetpts=PTS-STARTPTS,adelay={int(at*1000)}:all=1[a{i}]")
    ws = text.split(); total = sum(len(w)+2 for w in ws); t = at + 0.05
    for w in ws:
        d = (b - a) * (len(w)+2) / total; words.append([w, round(t, 3), round(t + d, 3)]); t += d
dur = timeline.SHOTS["s09"][1]
graph = ";".join(filters) + ";" + "".join(f"[a{i}]" for i in range(len(LINES))) + f"amix=inputs={len(LINES)}:normalize=0,apad=whole_dur={dur}"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "audio/vo.wav", "-filter_complex", graph, "-t", str(dur), "audio/vo_timed.wav"], check=True)
json.dump(words, open("audio/words.json", "w"))
for (a, b, shot, _) in LINES: print(shot, f"line {b-a:.2f}s in a {timeline.SHOTS[shot][1]-timeline.SHOTS[shot][0]}s beat")
