# Food Convention video: analysis aur recreation plan

Input: `1000522182.mp4` (ek vertical 3D animated story). Is analysis mein maine har second ka ek frame, file ke technical specs aur loudness dekhe hain. Video ko poora play karke ya audio sunke check **nahi** kiya, isliye motion aur voice par comments limited hain.

## 1. Detailed analysis

### Technical specs

| Cheez | Value |
| --- | --- |
| Resolution | 720×1280 (9:16 vertical) |
| Frame rate | 29.97 fps |
| Duration | 29.3 sec |
| Codec / bitrate | H.264 + AAC stereo, lagbhag 1.9 Mbps |
| Loudness | -14.1 LUFS (social media ke liye bilkul sahi), LRA 2.3 LU (voice kaafi compressed hai) |
| Style | Stylised-realistic 3D animation, story narration |
| Pacing | Lagbhag har 1 sec mein naya caption, aur 12-14 shots (1 fps sample se andaza) |

### Kahani (captions se)

Do aadmi McDonald's burgers ko chhote pieces mein kaat-te hain, fancy trays par sajate hain, ek food convention mein "Organic Food" stall lagate hain, logon ko sample khilaate hain. Log kehte hain ki yeh fresh, pure, healthy aur organic hai. Yeh 2014 ke ek Dutch prank video jaisi kahani hai; publish karne se pehle facts verify kar lijiye.

| Time | Scene |
| --- | --- |
| 0-6s | Cleaver aur knife se burger ki cutting, leaf-tray par skewers |
| 6-8s | Dono aadmi trays lekar chalte hain, convention hall |
| 8-13s | Stall setup, "Organic Food Here" sign |
| 13-20s | Sample khana, reactions (ladki, phir ladka) |
| 20-23s | Sawaal, "Organic vs McDonald's" speech bubble |
| 23-29s | Jawab: tasty, healthier, organic |

### Visual elements

- **Characters:** chef (grey cap, apron), blonde partner, curly hair wali ladki (red top), brown hair wala ladka (grey tee), background crowd.
- **Key objects:** grid-cut burger, leaf trays, skewers, McDonald's bag, wooden stall, green hedge wall, notepad, banner.
- **Colors:** teal wall aur blue table ke against warm orange skin, green leaves aur lal packaging. Palette consistent hai.
- **Lighting:** soft indoor light, contrast kam. Food shots achhe hain, faces flat aur kahin-kahin orange lagte hain.
- **Composition:** food ke liye close-up aur top angle, hall ke liye wide, reactions ke liye medium close-up.

### Strengths (inhe rakhna hai)

1. **Hook mazboot hai:** pehle hi second mein cleaver aur burger.
2. **Kahani bina awaaz ke bhi samajh aati hai.**
3. **Shot variety:** close, wide, over-the-shoulder, sab milta hai.
4. **"vs" speech bubble** comparison ko turant clear karta hai.
5. **Loudness** already platform-ready hai.

### Improvement opportunities

| Problem | Kahan | Fix |
| --- | --- | --- |
| **Payoff missing hai.** Video "it was organic" par khatam ho jaata hai; reveal dikhta hi nahi | 27-29s | 4-5 sec ka reveal: McDonald's bag dikhana, logon ke shocked faces, phir CTA |
| Aankhen alag-alag direction mein, expression ajeeb | ~20-22s, 27-29s | Eye bones par look-at target, facial shape keys |
| Skin plasticky aur orange | Faces | Subsurface scattering, roughness map, neutral key light |
| Captions bahut neeche (~78% height), app ke buttons/text ke peeche ja sakte hain | Poora video | ~68% height par, 2-3 words, active word highlight |
| Caption sign ke upar aa jaata hai | ~12s | Us shot mein sign ko upar frame karna |
| 720p | Poora video | 1080×1920 final |
| Burger aur bread mein texture detail kam | 0-6s | Sesame geometry, cheese ka SSS, crumbs, shallow depth of field |

## 2. Recreation aur enhancement strategy

**Rights note:** yeh video kisi aur ka lagta hai. Iske frames, characters ya voice copy mat kijiye; apne original characters aur apna script banaiye. McDonald's ka logo real brand hai; safe option ek original brand (jaise "Burger Junction") hai, ya sirf factual mention.

### AI agents ke tasks

| Agent | Kaam | Expected improvement |
| --- | --- | --- |
| Script agent | 30-35 sec Hinglish script, hook + reveal + CTA | Poori kahani, better retention |
| Modelling agent | Burger, trays, stall, hall props (Python se) | Reusable, sharp assets |
| Character agent | 4 original characters, rig aur face shape keys | Uncanny faces khatam |
| Shot agents (2) | Har shot ka camera, animation, lighting | Parallel kaam, jaldi |
| QA agent | Stills aur frames check: eyes, clipping, captions | Final render se pehle galtiyan pakdi jaati hain |
| Post agent | Voice timing, captions, SFX, music, encode | Consistent, platform-ready output |

### Code repositories

- **`lemo-animi`:** bottle projector wala pipeline seedha reuse ho sakta hai: `timeline.py` (beats), `lib.py` (materials, lights, camera), `render.py` (resumable render), `post.py` (captions, audio, encode).
- **`Molecular_Animation`:** Blender ke liye lint aur still → preview → final wala workflow (`pipeline.py`) ek achha model hai.
- **Blender add-ons:** Rigify (Blender ke saath aata hai) rigging ke liye; MPFB (MakeHuman) free human base ke liye, alag se install karna padega.
- **Assets:** Poly Haven ke CC0 HDRI aur textures. Is session ke network se download ho payega ya nahi, yeh check karna padega.

### Blender workflow, step by step

| Step | Action | Improvement |
| --- | --- | --- |
| 1. Previz | Grey boxes se 14 shots ka animatic, voice ke timing par | Timing pehle lock, render waste nahi |
| 2. Modelling | Burger layers alag meshes; boolean/bisect se grid cuts; Geometry Nodes se sesame aur crumbs | Food close-up appetising |
| 3. Materials | Principled BSDF: skin, cheese, bun mein subsurface; leaf mein translucency | Plasticky look khatam |
| 4. Rigging | Rigify body; face shape keys (smile, chew, surprise); eyes par damped-track target | Natural expressions |
| 5. Animation | Cut, eat aur thumbs-up key poses; walk cycle; camera par halka push-in | Zyada life |
| 6. Lighting | Warm key + cool fill + rim; hall ke liye area lights | Depth aur subject separation |
| 7. Camera | 50-85mm close-ups, shallow depth of field | Cinematic look |
| 8. Crowd | 3-4 low-poly characters ke instances, blur mein | Hall bhara lagta hai, render sasta |
| 9. Render | Cycles, low samples + OpenImageDenoise; 540×960 render, phir upscale | CPU par practical |
| 10. Post | Captions 68% height, "vs" bubble 2D overlay, SFX (chop, crunch), music ducking, -14 LUFS | Polished final |

### Hinglish script (dialogue aur narration)

| Time | Narration | Scene |
| --- | --- | --- |
| 0-4s | "Isne McDonald's ke burgers ko chhote-chhote pieces mein kaat diya!" | Cleaver hook |
| 4-7s | "Phir unhe fancy leaf trays par sajaya..." | Skewers |
| 7-12s | "...aur pahunch gaya ek food convention mein, 'Organic Food' ka stall lekar." | Hall, stall |
| 12-17s | "Logon ko free samples khilaye, aur poocha, kaisa laga?" | Sampling |
| 17-22s | Ladki: "Kitna fresh hai!" Ladka: "Ekdum pure aur tasty!" | Reactions |
| 22-27s | "McDonald's se compare karo? Jawab: 'Yeh usse bahut better hai, healthy hai, organic hai!'" | "vs" bubble |
| 27-31s | "Aur phir sach bataya... yeh McDonald's hi tha!" | Bag reveal, shocked faces |
| 31-33s | "Aap pakad paate? Comment karo!" | CTA |

## 3. Expected final output

| Cheez | Abhi | Target |
| --- | --- | --- |
| Resolution | 720×1280 | 1080×1920 |
| Kahani | Reveal ke bina | Hook, proof, reveal, CTA |
| Faces | Aankhen aur expression ajeeb | Controlled eyes aur shape keys |
| Captions | Plain, bahut neeche | Highlight wale, safe area mein |
| Duration | 29s | 33s |

**Realistic limits:** is session mein GPU nahi hai. 33 sec ≈ 800 frames (24 fps par); characters wale scenes mein 20-30 sec per frame maan kar chalein to render 4-7 ghante le sakta hai (andaza). Characters sabse mushkil hissa hain: result achha stylised cartoon hoga, film-studio level photoreal nahi.
