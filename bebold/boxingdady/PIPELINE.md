# Boxing Dady daily pipeline (owner-approved Dec 13, 2026)

Instagram @boxing_dady only (Buffer channel 6b19ee0c5ead0a865d77e8de, org 6ae0b218d80ec8b0dcbab2ef).
All times America/Chicago. Every post goes to Buffer as a REMINDER (schedulingType "notification"), never automatic.

## ASK FIRST before any Reel (owner, Dec 26 2026)
- Never build a Reel without the owner's answer. A scheduled run prepares the topic + script, then sends a push notification asking which image style to use, and stops. Build only after he answers.
- Two image styles to offer:
  1. Default: cinematic photoreal stills (current viralbio format).
  2. Graphic novel: append to every image prompt "gritty graphic novel illustration, fine ink cross-hatching, muted teal and burnt orange palette, film grain, cinematic light". Add a burned-in chapter title per era scene, e.g. "2004 · SIMFEROPOL · 17 YOSH". Fight scenes are drawn from a description only, never redrawn from press photos.

## Slots
- 7:00 PM — feature
  - Mon / Wed / Fri: champion biography REEL in the Usyk/Bivol "viralbio" format (owner, Dec 13: no biography carousels)
  - Tue / Thu / Sat: legend fight breakdown carousel (6-8 slides)
  - Sun: next unused post from the approved 30-day batch (caps2.json + 30days/DayNN.jpg, day 13 onward)
- 10:00 PM — daily boxing news card (single image, newscard.py)
  - NEWS LAYOUTS (owner approved Dec 27 2026): set "layout" in news.json by story type (keys documented at the top of tools/newscard.py):
    - "scoreboard": fight RESULTS (two names, VS, G'OLIB/MAG'LUB, records; judges' cards in "scores" for a decision, or "result" like "NOKAUT · 4-RAUND · 2:13" for a stoppage; "draw": true for a draw).
    - "breaking": shock news (upsets, knockouts of big names, records, sudden retirements): red SHOSHILINCH tape + one huge number in "big" (e.g. "12-3", "3 / 3", "2:59") + one headline line.
    - "classic" (default, no key): announcements, fight dates, callouts, everything else.
    - BOXER PHOTOS (owner approved Dec 27 2026; goal: zero copyright strikes): scoreboard ("winner_cut"/"loser_cut") and breaking ("cut") may show the fighters, ONLY from free Wikimedia Commons photos:
      1. Add bebold/commons_jobs/<fighter>.json {"category": "<Commons category>", "limit": 50, "download": 10}, push, wait for the fetch-commons workflow (it skips files tagged for deletion/copyright doubts), then add bebold/raw/commons/<fighter> to the sparse checkout.
      2. Run python3 -I tools/cutout.py bebold/raw/commons/<fighter> cNN.jpg daily/<date>/<fighter>.png --fighter "<Full Name>" (pip install --break-system-packages rembg onnxruntime first). It refuses non-free licences, unknown authors, agencies/TV/promoters/governments, the fighter's own uploads, stamps/belts/posters/ceremonies and small photos. Never bypass a REJECTED.
      3. Read the cutout at full size. Keep it only if: ONE person, clearly the right fighter, face visible, no second head/arm/shoulder from someone behind, no politician or political event, no big brand logo. Otherwise try the next file; if none passes, no photo (text-only card).
      4. Put the .credit.txt first line in "photo_credit" (two fighters: "Foto: A (licence), B (licence) / Wikimedia Commons (o'zgartirilgan)") and add the same credit as the last caption line. Save the Commons page URLs in sources.txt.
      5. NEVER: photos from Google, Instagram, Getty/AP/Reuters, TV, promoters or news sites, even cropped, recoloured, mirrored or "changed a little"; and no AI faces on news cards.
    - Never the same layout three nights in a row: if the last two news cards used one layout, pick the next best fit. Log the layout in content_log news entry.
- Batch days 6, 7, 9, 10, 11, 12 hold the 7 PM slot Dec 14, 15, 17, 18, 19, 20. Batch day 8 moved to Sun Dec 27 7 PM (that Sunday's batch post).
- Owner moved the Madrimov biography Reel to Wed Dec 16 7 PM (start building it in the Dec 14 run). Regular features start Mon Dec 21 (next biography: Jalolov).

## Topic queues (log every used topic in content_log.json; never repeat)
- Biographies: Israil Madrimov (Wed Dec 16, script ready, see below), Bakhodir Jalolov, Artur Beterbiev, Shakhram Giyasov, Murodjon Akhmadaliev, Terence Crawford, Naoya Inoue, Canelo Alvarez. Already posted: Usyk (Dec 9), Bivol (Dec 11), Hasanboy Dusmatov (owner posted it himself). Pacquiao edit was made Dec 6-8; skip him. Ruslan Chagaev: owner said Dec 21 do NOT build his Reel or anything about him; skip him. Tyson Fury: owner doesn't like him (Dec 21); never pick him.
- Legend breakdowns: Mike Tyson, Lennox Lewis, Andre Ward, Bernard Hopkins, Zab Judah, Kostya Tszyu, then Floyd Mayweather, Manny Pacquiao, Roy Jones Jr, Marvin Hagler.
- Madrimov script: Claude Doc "Boxing Dady: Madrimov biography and Bivol vs Smith breakdown" (verified facts table inside).

## Research first (owner, Dec 21 2026): replaces "take the next name in the queue"
Before every biography Reel, pick the topic from research and save it as research/<date>_reel_topics.md:
1. Trending: vidIQ instagram_tiktok_outlier_search (claim vidiq_daily_credits_claim first) for Uzbek/CIS boxing Reels and for global boxing Reels, last 30 days.
2. Our stats: views/shares/avg watch of our recent Reels (vidIQ once Instagram is connected; otherwise the stats in content_log notes).
3. News: fighters in the news this week (fight results, upcoming fights, callouts).
4. Comments: what fans say under the top Uzbek boxing Reels and under ours.
Rank 3 ideas with the evidence; build #1 unless the owner picked another. The biography list above is now a pool of candidates, not a fixed order.
Mix regions (owner, Dec 21): alternate Uzbek/Central Asia with US, Europe, Mexico, Japan/Asia; never two Central Asian biographies in a row.

## Rules
- STORY FOCUS (owner, Dec 24): every biography/feature is built around the fighter's struggle inside the sport: injuries, losses, bans, comebacks, sacrifices, fear, family support in training. Emotion comes from these obstacles, never from politics, immigration or nationality. Every fact still from opened sources.
- SPORTS ONLY, NO POLITICS (owner, Dec 24): the channel is about champions and the sport. Never mention immigration, parents' or family's home country, "immigrant", which country someone moved from, nationality politics, or anything political, in voice lines, on-screen text, callouts or captions. Keep birthplace to a city at most, and only if needed. Lopez v5 (voice job 2026-12-24_gl_l5_janob_uz): scene 2 "Ota-onasi Gondurasdan kelgan" and scene 5 "Gonduraslik muhojirlar: endi bizning ham chempionimiz bor, deyishdi" are BANNED; use eleven_out/2026-12-24_gl_l5_fix_janob_uz/s1 (scene 2) and s2 (scene 5) instead, and no Honduras text on screen. Teofimo Lopez v3: drop "Ota-onasi Gondurasdan kelgan" and "Gonduras nomidan" (Olympics: just "Rio Olimpiadasida ringga chiqdi").
- FOLLOW CTA = RED GLOVE, DEFAULT FOR ALL CONTENT (owner, Dec 27): every Reel shows the red boxing glove that punches in from the right with "OBUNA BO'LING / @boxing_dady" on its cuff (tools/boxingdady/viralbio5.py PILL), twice: once right after the hook (PILL '"s1"') and once in the last third, before the closing question (e.g. '"s13"'). It stays ~8 s each time (PILL_DUR=7.8, the default), with the same punch-in. Keep its top-right corner (y 210-370) free during those seconds: move that scene's callout lower with the 5th CALL value (e.g. [13,"BIG","small",0,1150]); never let it cover a face, a head or a callout. Carousels/news cards: no glove (static images).
- Editing (owner, Dec 17): use tools/boxingdady/viralbio4.py with HOOK_STYLE=cards and vary MOVE/TRANS per scene (roll, vertigo, crane, drone, handheld; iris, push, spin, glitch, flash, fade). Don't reuse the same opening every time.
- Fighter look (owner, Dec 17): match each fighter's real body type in every image prompt (e.g. Jalolov: 2.01 m, lanky, long arms, lean, no belly).
- Dates in voice (owner, Dec 18): write ordinal day words, e.g. "beshinchi dekabr", never "besh dekabr" (= 5-dekabr).
- SOUND = VOICE + SCENE EFFECTS, NO MUSIC (owner, Dec 19; replaces the voiceover-only rule): keep sound effects because they are copyright-free. Each Reel has his voice (including the approved subscribe line) plus one realistic sound per scene that fits it (crowd, glove hits, gym rope, camera clicks, wind, heartbeat). Effects must be generated with ElevenLabs Sound Effects via janob-voice- voice/sfx_jobs/<name>.json (covered by his paid ElevenLabs plan) or be CC0; never ripped from broadcasts, YouTube, TikTok or movies. Effects sit under the voice: the renderer ducks them automatically while he talks. No random whooshes/booms/stamps (Dec 18 rule still stands). No background music in the file: he adds music himself inside Instagram, so no music credit in the caption. Render with viralbio4.py, SOUND=scene (the default). Saved tracks in bebold/music/saved stay ON HOLD.
- SOUND-EFFECTS LIBRARY (owner, Dec 23): do NOT make a new sfx job per Reel. Use the shared library in Janob-Voice- voice/sfx/library/ (list in voice/sfx/library/INDEX.md; SFXD=that folder, SFX per slide = library file names). Only if no library sound fits a scene, add ONE line to voice/sfx_jobs/library.json (it then lands in the same folder and is reused forever). ElevenLabs credits go to the voice only.
- SAVED DEFAULT MUSIC, OFF UNLESS THE OWNER ASKS (owner, Dec 27): by default deliver the RAW edit (voice + scene sounds, no music). Only when the owner asks for music in that Reel, use these two Kevin MacLeod tracks, CC BY 4.0 (licence checked at incompetech.com), files in bebold/music/modern/energy/:
  - "Hitman" (hitman_by_kevin_macleod.mp3): the TRAGIC part at the beginning (loss, injury, defeat, the hook).
  - "Cool Hard Facts" (cool_hard_facts_isrc_usuan1100280.mp3): RESILIENCE, from the moment the fighter bounces back into life/the ring to the end. "Strength of the Titans" (strength_of_the_titans_by_kevin_macleod.mp3) is the alternative for a big comeback.
  - Render with viralbio5: MUSIC_ON=1 MUSIC_GAIN=0.22 MUSICSEG='[["<hitman>",0,<first comeback slide>],["<cool hard facts>",<first comeback slide>,-1]]' (the renderer ducks music under the voice and crossfades 1.5 s). Voice stays clearly on top; scene sounds stay.
  - Caption must carry the credit for every track used, e.g. Musiqa: "Hitman", "Cool Hard Facts" Kevin MacLeod (incompetech.com), CC BY 4.0 creativecommons.org/licenses/by/4.0
  - Full track info (creator, label/publisher, ISRC, licence + where checked, credit line, BPM/key estimates, length, source/download URL, Content ID note) is in bebold/music/owner_picks/catalog.json. Whenever the owner asks about a track or music is used, give him that info from the catalog.
  - Rejected by owner Dec 27: Touching Moments Three, The Distant Sun, Lightless Dawn, classical violin pieces (too classical/boring).
- BANNED music (owner, Dec 19): never use "Shadows of Destiny" (ai_musics_exploration_shadows_of_destiny.mp3). It was made with Suno AI and the CC BY licence can't be trusted.
- AI label (owner, Dec 19): every Reel or image with realistic AI visuals must have Instagram's "Add AI label" switched on when posting, and isAiGenerated true in Buffer. A caption line alone is not enough.
- Lighting (owner, Dec 18): LOOK=bright and auto-brighten every still before render (shadow lift + local contrast), so scenes have real light, not dark mud. Prompts should name a real light source per scene (window light, lamp, arena lights, sunrise).
- DEFAULT ENDING (owner approved Dec 23, Ummataliev Reel): every content ends with the question and "izohda yozing" in ONE sentence, said lightly and quickly, same sound and emotion as the approved take assets/ending_reference_izohda_yozing.wav ("Endi navbat Javohirgami, izohda yozing"). Voice job: write "<question>, izohda yozing" with a comma, no full stop or question mark before it and no full stop after it, same settings (Janob_Uzbek, eleven_v4, speed 0.95, stability 0.6, style 0.1). Never "...? Izohda yozing." as its own sentence (the voice stresses "yozing"). Then the standard subscribe recording.
- Place names (owner, Dec 17): the voice misreads Sariosiyo; in the VOICE job write "Sari Osiyo" (keep the correct spelling on screen).
- Production notes (Dec 24, Garcia/Lopez build): the image generator spends at most 8 OpenAI images per workflow run, so split a Reel's stills into job files of 8 and push the next one only after the previous run finishes. HOOK_STYLE=versus needs MONTAGE set too (e.g. VS='[3,4]' MONTAGE='[3,4]'), or the split-screen hook is skipped. Re-encode renders to CRF 24 (about 35-40 MB) before uploading to Buffer. Check a Commons photo's author/licence line: a file whose author is the fighter himself is likely a press photo, so do not use it.
- LOOKS + MOTION (owner, Dec 24, after the Garcia/Lopez v2 rejection): name each fighter's real ethnicity, skin tone and CURRENT haircut in every prompt (Garcia: Mexican-American Latino, light olive skin, short fade; Lopez: Honduran-American Latino, light-brown olive skin, short curls with faded sides, short beard). Faces fully turned away or in deep shadow, never in profile. Render with FLAT=1 and no IMPACT/KD/glitch/spin (the depth warp bent shoulders and merged heads). QA the finished video at 2-4 fps, not only the stills.
- VARIETY (owner, Dec 24): no two Reels may open or look the same. Rotate the hook (versus / cards / montage), open on different scenes, give each Reel its own LOOK (bright, cold, film, mono, dark) and vary MOVE/TRANS per scene. Keep the gloves-hanging-on-the-ropes ending (owner likes it).
- Red-team QA (owner, Dec 17): check every still at full size before render: count heads, arms, hands/fingers, legs/feet; no fused, glued, stretched or extra limbs; no blurry patches; gloves must read as a real left+right pair (or drop the shot); medals hang on the chest, not the back; no readable or fake text; no clear AI faces (keep faces in shadow); real flag designs; fighter's real body type in every shot.
- Voice pronunciation (owner, Dec 17): never leave "final" alone in a script (the voice reads it the English way). Always write it with the word for the bout: "final jangida", "chorak final jangida", "yarim final jangida".
- Latin Uzbek, natural spoken style (no robotic phrasing), ASCII apostrophe in o' g'.
- Facts only from pages actually opened; keep each source URL in the day's sources.txt. No invented quotes.
- assets/bg4.jpg has old reel text burned in (PANJA ISHI, timer): do NOT use it; rotate bg1-3 only.
- No copyrighted photos (no TV, Getty, AP, other pages). News cards and carousels use assets/bg*.jpg (own gym footage); biography Reels use AI stills + a freely licensed Commons cover.
- Caption: hook line, 2-4 short lines, one comment question, "🔔 ... @boxing_dady", max 5 hashtags.
- QA every image at full size: text inside frame, readable, Uzbek spelling, no overlap.
- Buffer free plan: max 10 scheduled posts on the channel.

## Files
- tools/newscard.py spec.json out.jpg — news card
- tools/carousel.py — carousel slides (create on first use in the same visual style, then reuse)
- daily/YYYY-MM-DD/ — that day's specs, images, sources.txt
- Images are served from raw.githubusercontent.com/beezy350/aaaa/main/bebold/boxingdady/...

## Biography Reel ("viralbio", same as Usyk and Bivol)
1. Script: 14-16 short Uzbek lines (one per slide), hook first, verified facts only, numbers written as words for the voice; English translation per line in subs_en.txt (same sentence split).
2. Voice: owner's ElevenLabs voice. Repo beezy350/janob-voice-: add voice/eleven_jobs/<date>_<name>_janob_uz.txt with first line `#voice=name:Janob_Uzbek model=eleven_v4 lang=uz speed=0.95 stability=0.6 style=0.1`, one line per slide; push; the eleven-voice workflow writes voice/eleven_out/<job>/s<line>_<n>.wav. Never use the Chatterbox Uzbek voice (owner: terrible).
3. Images: one cinematic photoreal still per line via beezy350/aaaa bebold/jobs/<name>-a.json (GitHub Actions gen_images, results in bebold/raw/<id>/). Fighters must look like themselves (hair, build, skin, real belt/robe colours); count heads, hands, arms; no fake text.
4. Cover photo: freely licensed Wikimedia Commons photo via bebold/commons_jobs/<name>.json (fetch-commons workflow, meta.json holds licence + author). Credit line in the caption.
5. Render: tools/boxingdady/viralbio4.py <slides_dir> lines_uz.txt <voice_dir> out.mp4 with env like tools/boxingdady/env.sh (HOOK_TXT, CTA, CALL number callouts; SOUND=scene with SFXD=<scene sounds dir> and SFX per slide, no MUSIC). Needs fonts in /home/claude/fonts (anton.ttf, barlow800.ttf) and /home/claude/models/midas_small.onnx (MiDaS v2.1 small).
6. QA: watch frames at 1 fps, check voice vs subtitles, then post as Instagram reel (metadata.instagram {type: reel, shouldShareToFeed: true}) with caption like the Usyk post: 2-4 line hook story, "oxirigacha ko'ring", one comment question, follow line, 5 hashtags, photo credit + "Videodagi tasvirlar sun'iy intellekt yordamida yaratilgan."

## Default subscribe line (ALWAYS use this recording, never generate a new one)
- Audio: bebold/boxingdady/assets/obuna_cta_boxing_daddy.wav (owner's own ElevenLabs voice, approved Dec 14 2026)
- Source: Janob-Voice- voice/eleven_out/2026-12-07_dady_variants/s1_1.wav
- Text: "Boshqa chempionlar hikoyalari uchun Boxing Dady sahifasiga obuna bo'ling." ("Dady" pronounced like English "Daddy")
- Do NOT use the Pacquiao recording (2026-12-07_pacquiao_janob_uz/s16_1.wav): it says "Dedi".
