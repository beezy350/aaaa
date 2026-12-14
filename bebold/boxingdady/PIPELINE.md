# Boxing Dady daily pipeline (owner-approved Dec 13, 2026)

Instagram @boxing_dady only (Buffer channel 6b19ee0c5ead0a865d77e8de, org 6ae0b218d80ec8b0dcbab2ef).
All times America/Chicago. Every post goes to Buffer as a REMINDER (schedulingType "notification"), never automatic.

## Slots
- 7:00 PM — feature
  - Mon / Wed / Fri: champion biography carousel (6-8 slides)
  - Tue / Thu / Sat: legend fight breakdown carousel (6-8 slides)
  - Sun: next unused post from the approved 30-day batch (caps2.json + 30days/DayNN.jpg, day 13 onward)
- 10:00 PM — daily boxing news card (single image, newscard.py)
- Days 6-12 of the batch already hold the 7 PM slot Dec 14-20; features start Mon Dec 21.

## Topic queues (log every used topic in content_log.json; never repeat)
- Biographies: Israil Madrimov (script ready, see below), Bakhodir Jalolov, Hasanboy Dusmatov, Ruslan Chagaev, Artur Beterbiev, Dmitry Bivol, Shakhram Giyasov, Murodjon Akhmadaliev, Terence Crawford, Naoya Inoue, Canelo Alvarez. Usyk was already posted (Dec 9).
- Legend breakdowns: Mike Tyson, Lennox Lewis, Andre Ward, Bernard Hopkins, Zab Judah, Kostya Tszyu, then Floyd Mayweather, Manny Pacquiao, Roy Jones Jr, Marvin Hagler.
- Madrimov script: Claude Doc "Boxing Dady: Madrimov biography and Bivol vs Smith breakdown" (verified facts table inside).

## Rules
- Latin Uzbek, natural spoken style (no robotic phrasing), ASCII apostrophe in o' g'.
- Facts only from pages actually opened; keep each source URL in the day's sources.txt. No invented quotes.
- No copyrighted photos (no TV, Getty, AP, other pages). Backgrounds: assets/bg*.jpg (own gym footage) only.
- Caption: hook line, 2-4 short lines, one comment question, "🔔 ... @boxing_dady", max 5 hashtags.
- QA every image at full size: text inside frame, readable, Uzbek spelling, no overlap.
- Buffer free plan: max 10 scheduled posts on the channel.

## Files
- tools/newscard.py spec.json out.jpg — news card
- tools/carousel.py — carousel slides (create on first use in the same visual style, then reuse)
- daily/YYYY-MM-DD/ — that day's specs, images, sources.txt
- Images are served from raw.githubusercontent.com/beezy350/aaaa/main/bebold/boxingdady/...
