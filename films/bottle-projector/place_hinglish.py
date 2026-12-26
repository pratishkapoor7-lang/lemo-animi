"""Put each Hinglish line on its shot -> audio/vo_hinglish.wav + audio/words_hinglish.json.
Line windows come from the pauses in the recording; word times are estimated from word length."""
import json, subprocess, timeline
P = lambda a, b, text: (a, b, text)
LINES = [  # one list per shot: (start, end in the recording, caption text) for each spoken stretch
 [P(0.00, 2.10, "Khaali bottle se banao ek projector!")],
 [P(2.56, 7.07, "Plastic bottle ke curved shoulder par do circle banao, aur dhyan se kaat lo.")],
 [P(7.55, 12.29, "Curves bahar ki taraf rakho, edges glue karo, bas ek chhota sa gap chhodo.")],
 [P(12.76, 17.44, "Syringe se saaf paani bharo, aur seal kar do. Ban gaya convex lens!")],
 [P(17.80, 20.78, "Ab cardboard box mein ek side gol hole kaato.")],
 [P(21.15, 25.43, "Lens ko hole par chipkao, aur andar black paint karo, taaki reflection na ho.")],
 [P(25.87, 31.57, "Phone ki brightness full karo, rotation lock karo, aur box mein ulta rakho, lens ki taraf.")],
 [P(32.09, 32.69, "Lights off."), P(33.09, 34.61, "Safed deewar par point karo,"),
  P(35.05, 38.10, "aur phone aage-peeche karo, jab tak picture clear na ho jaye.")],
 [P(38.49, 41.44, "Aur ye raha aapka ghar ka bana projector!")],
]
starts = [a for a, b in timeline.SHOTS.values()]
filters, words = [], []
for i, (start, parts) in enumerate(zip(starts, LINES)):
    a0, b0 = parts[0][0], parts[-1][1]; at = start + (0.1 if i else 0.0)
    filters.append(f"[0]atrim={max(a0 - 0.06, 0)}:{b0 + 0.1},asetpts=PTS-STARTPTS,adelay={int(at * 1000)}:all=1[a{i}]")
    lead = a0 - max(a0 - 0.06, 0)
    for a, b, text in parts:
        ws = text.split(); weight = [len(w.strip('.,!')) + 2 + 3 * (w[-1] in '.,!') for w in ws]
        t = at + lead + a - a0
        for w, k in zip(ws, weight):
            d = (b - a) * k / sum(weight); words.append([w, round(t, 2), round(t + d * 0.92, 2)]); t += d
    print(f"shot {i + 1}: {at:.2f}-{at + lead + b0 - a0:.2f} of shot end {list(timeline.SHOTS.values())[i][1]:.2f}")
graph = ";".join(filters) + ";" + "".join(f"[a{i}]" for i in range(len(LINES))) + f"amix=inputs={len(LINES)}:normalize=0,apad=whole_dur=46"
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'audio/vo_hinglish_raw.wav', '-filter_complex', graph, '-t', '46', '-ar', '48000', 'audio/vo_hinglish.wav'], check=True)
json.dump(words, open('audio/words_hinglish.json', 'w'))
