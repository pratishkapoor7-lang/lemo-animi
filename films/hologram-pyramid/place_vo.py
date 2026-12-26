"""Put each voiceover line on its script beat (45 s). Writes audio/vo_timed.mp3."""
import subprocess
LINES = [(0.00, 2.91, 0), (3.54, 7.10, 3), (7.75, 13.42, 7), (13.83, 16.57, 14), (17.72, 20.72, 19),
         (21.73, 25.36, 26), (26.42, 28.34, 31), (29.30, 33.24, 35), (34.16, 35.63, 42)]  # (start, end in vo.wav, beat)
f = [f"[0]atrim={max(a-0.08,0)}:{b+0.12},asetpts=PTS-STARTPTS,adelay={int((t+0.15)*1000)}:all=1[a{i}]" for i, (a, b, t) in enumerate(LINES)]
g = ";".join(f) + ";" + "".join(f"[a{i}]" for i in range(len(LINES))) + f"amix=inputs={len(LINES)}:normalize=0,apad=whole_dur=45,loudnorm=I=-16:TP=-1.5"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "audio/vo.wav", "-filter_complex", g, "-t", "45", "-ar", "48000", "-b:a", "160k", "audio/vo_timed.mp3"], check=True)
