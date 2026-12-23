# Be Bold TikTok (@bebold_2023) — daily carousel pipeline

Owner rules (standing): 3 posts a day at 9:00 AM, 4:30 PM, 8:00 PM America/Chicago, Buffer REMINDER posts
(schedulingType "notification"), never automatic. Topics ONLY: Machiavelli, Chinese philosophy, Japanese philosophy
(no Babylon, no holidays). Every post a completely new subject: never reuse a topic, idea, image or slide line
(check used_topics.json). Images may show hands but check them for defects three times.

## Daily slots
- 9:00 AM  Machiavelli  -> style "engraving" (framed 19th-century steel engraving, Playfair caps headline, Lora body, page counter, source "— The Prince, ch. N" / Discourses)
- 4:30 PM  Chinese philosophy (Sun Tzu, Lao Tzu, Confucius, Zhuangzi, Mencius, Han Feizi, 36 Stratagems, Chinese proverbs...) -> style "ink" (shan shui)
- 8:00 PM  Japanese philosophy (Musashi, bushido, Zen, Japanese words/proverbs, Hagakure, ikigai...) -> style "ink" (sumi-e)

## Format (8 slides, 1080x1920)
1 cover hook (number + promise, red accent words) · 6 items (label "I · NAME", short title, one italic support line) · 8 CTA "Which one ...? Comment the number."
Caption: hook line / "Number N is the one ..." / "Which one ...? Comment the number 👇" / blank / "(AI-generated images)" / 5 hashtags ending #bebold.
metadata {"tiktok": {"title": <cover idea, <= 90 chars>, "isAiGenerated": true}}.
Accuracy: every quote or rule must be a real, correctly attributed line (chapter for Machiavelli). No invented quotes.

## OpenAI budget rule (owner, Dec 23)
- OpenAI is used ONLY for the 3 covers a day (MC, SC, UC; quality "medium"). Every other image uses engine "cloudflare".
- Fix and redo jobs (any job name containing "fix") use "cloudflare" for every image, covers too. Never re-run an image on OpenAI.
- Never set "allow_openai_fallback" in Be Bold jobs. Expected cost: about 3 images a day, roughly $5 a month.
- If an image fails because a quota ran out, wait for the reset (Cloudflare resets daily at 00:00 UTC) and re-run it
  on Cloudflare; don't move it to OpenAI.

## Build steps
1. Images: write bebold/jobs/YYYY-MM-DD-bb.json (24 images: cover of each post on engine "openai" quality medium,
   the rest "cloudflare"; size 1024x1536). Prompt prefixes: see bebold/jobs/2026-12-16-bb.json (ENG / CN / JP).
   Push to main; GitHub Action "Generate Be Bold images" writes bebold/raw/<id>/ (~5-8 min; poll `git fetch` for status.json).
2. QA every image at full size: no letters, fake characters, signatures, seal stamps; normal anatomy. Fix small marks
   with cv2.inpaint (keep fixed copies in bebold/raw/<id>-fixed/), or regenerate via a new job.
3. Spec JSON per post (see bebold/carousel/2026-12-16/*/spec.json), render:
   `FONTS=<node_modules/@fontsource> python3 tools/bebold/carousel.py spec.json out/<name>`
   Fonts: `npm i @fontsource/playfair-display @fontsource/oswald` (Lora comes from system google-fonts).
4. QA every slide at full size (text inside frame, no orphan words, accents red, correct spelling).
5. Copy to bebold/carousel/YYYY-MM-DD/<name>/, commit, push, check raw.githubusercontent URLs = 200,
   upload_asset each slide (org 6ae0b218d80ec8b0dcbab2ef), create_post on channel 6ae0b3b92f1f5ed648eb056c.
6. Add the topics + items to used_topics.json.
