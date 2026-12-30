# Taiyang course: build recipe (keep updated)

Repo: adam-mandarin-course/adam-mandarin-course.github.io (GitHub Pages). Live manifest: /lessons.json (keys v, pages, videos, assets).
Working dir on the build box: /tmp. Sandbox can restart; /tmp files survive, shell state does not.

## Per-lesson spec: /tmp/lN.json
{lesson, title, scenes:[{name, img, lines:[[SPEAKER, zh, pinyin, en]], per_line_imgs:[path per line]}], words:[[zh,py,en]], practice:[[img|null, "zh with ___", "en with ___", ["word (meaning)", ...]]]}
Speakers: TAIYANG, ZOZO, WAITER/SHOP/CLERK (third speaker). Optional "images" map swaps image paths.
/tmp/l20.json is the finished template.

## Steps
1. Spec: mkjson.py N rep.json extracts the live lesson (story, words, practice) from /tmp/v50full/lessonN.html into /tmp/lN.json; rep.json {"all_scenes":[{name, images:[...], lines:[...]}]} replaces all scenes, or {"scene":k,"name","images","lines"} replaces one scene.
2. Pictures: `tools image create` (saves to /downloads/lN_pXX.png). Soft hand-painted warm style, no text in image, Taiyang blue t-shirt, Zozo pink sweater, own face per third speaker. One new picture per place/object/speaker change. 8+ distinct. Phone scan for payment. Check whole body (hands, arms, shoulders) full size before use. Re-do with names like lN_pXXr.png.
3. Video: VER=v13 python3 mkfull.py /tmp/lN.json -> /tmp/lN/lessonNN-VER.mp4 (6 parts: story, words, say it, swap, role play, recap). Uses mk26b.py (edge_tts voices Yunyang=Taiyang, Xiaoxia=others, PIL frames, ffmpeg concat). Env: WP, SAY, PAIRS.
4. Page: pagegen2.py /tmp/lN.json patches /tmp/v50full/lessonN.html (dialogue, words, practice, timing marks from order.txt).
5. Quiz: qzgen.py N -> /tmp/qzN/ assets + patches the quiz block. Quiz images must match video images.
6. Publish: GitHub web upload page (Add file > Upload files) on the repo, files: lessonNN-VER.mp4, lessonN.html, lessons.json (update videos entry + bump v), quiz webp/mp3 assets. Browser upload uses mkbatch.py (args: outdir listfile; list lines are name<TAB>mime<TAB>path; writes NNNN.js chunks plus make.js that fills the file input). Run each chunk via execute-js, then make.js, then commit.
7. Verify: Pages build lags about 2 to 5 minutes. curl -I the mp4 (200), grep lessonN.html for the new mp4 name, sample frames full size.
8. Audit before next lesson: full-size pictures, outfits, third speaker visible, swap options are sayable sentences, no text in images.

## Quality bar (stated by Mohamed)
6 parts, 8 to 11 min, 15 to 26 words all used in lines, 8+ distinct pictures, same outfits, no text in images, phone scan for payment, every swap option a sentence he could actually say.
Slow and steady, correctness over speed. Tell him when each update is live.

## Known gaps (fill in as rediscovered)
- Exact image prompt wording used for L11 to L20 (not saved). Write each lesson's prompts to /tmp/lN/prompts.txt and copy here.

## Chunk upload loop (documented Dec 3, L21)
1. List file: one line per file, `name<TAB>mime<TAB>path` (e.g. /tmp/lst2.txt).
2. `python3 /tmp/mkchunks.py OUTDIR LISTFILE 240000` -> NNNN.js chunks + make.js. Chunk size must stay under 240000 chars because `execute-js --script-file` reads at most 256 KB. make.js builds a DataTransfer from window.__b and fires the file input's change event.
3. In the upload page: `execute-js` with `window.__b=[];return 1` FIRST. Chunks accumulate across calls, and one duplicate push makes the joined blob invalid JSON (symptom: "Unexpected token" / JSON.parse failure).
4. Run each NNNN.js in order (returns 1), then make.js once. make.js reports `N files 0`; the trailing 0 is normal (the page consumes the FileList).
5. Read the page (format=text) and count the listed names before committing. If the count is short, wait a few seconds and read again (the list renders progressively).
6. Fill the commit summary and click Commit changes. Read the page after: a redirect to the repo root means the commit landed; /upload with "Processing your files..." means it is still working.

## Pitfall: upload-file prefixes the staged filename (found Dec 3, L21)
`tools cloud_browser upload-file` on the GitHub upload page staged a 14 MB mp4 as `1-lesson21-v11.mp4` (leading index). The commit landed with that name, so the manifest pointed at a 404 for a couple of minutes.
- Always verify the exact committed name: `curl -sI raw.githubusercontent.com/.../main/<expected name>` (raw flips first) before declaring a release done.
- Fix without re-uploading bytes: on the upload page, `execute-js` fetch the committed file from raw, keep the ArrayBuffer on `window`, then attach `new File([ab], "<exact name>", {type:"video/mp4"})` through a DataTransfer. Commit that, confirm raw 200, then delete the misnamed file (blob page -> More file actions -> Delete file -> commit).
- Prefer fetch-from-raw + DataTransfer with an explicit File name for large media; use upload-file only for small files you verify afterwards.
- Old leftovers of the same bug exist in the repo from lesson 11: `1-qz11b_l0.mp3` ... `24-qz11b_w9.mp3` (24 files, unlisted, harmless).

## Duration knob (L22, Dec 3)
A lesson with ~20 lines builds at about 7.6 min, under the 8-min floor. `WP` controls the word-card hold: `VER=vNN WP=5.5 python3 mkfull.py /tmp/lN.json` (default 4.0) adds ~1.5s per word; 24 words gave +36s (7.6 -> 8.2 min). Delete /tmp/lN/seg first, or the old word segments are reused with their old lengths.

## Zero-byte voice file (L25, Dec 3)
edge_tts occasionally writes a 0-byte mp3 (seen at /tmp/lN/aud/pr01_1.mp3). The build then dies in mk26b.dur with `could not convert string to float: ''`. Fix: `find /tmp/lN -name '*.mp3' -size -2k` , delete the empties, rerun mkfull (it regenerates only what is missing).

## Upload page notes
- Uploading the mp4 through the same chunk + make.js route as the quiz files keeps exact filenames (no index prefix). 13 MB of video is 75 chunks at 240000 chars; the loop takes about 20s.
- Once files are attached the accessibility tree truncates and no longer shows the commit form; use `tools cloud_browser find` (query "commit summary text input" / "Commit changes button") to get refs.
- The page's own file list can lag a few seconds behind make.js; 56 attached files showed 51 listed on the first read and 56 on the second.

## REQUIRED encode rule (found Dec 2): every published mp4 must have the moov atom FIRST (ffmpeg -movflags +faststart, or /tmp/fix98/faststart.js)
The Android app (WebView plus custom file server) fails to play videos whose moov atom is at the END. Lessons 1-6 and 9-20 were published that way and did not play; 7, 8 and 21+ (moov first) are fine. mkfull.py now adds +faststart on the final concat. Check before upload: ffprobe -v trace FILE 2>&1 | grep -m3 "type:'moov'\|type:'mdat'" , moov must come before mdat (or use the first-atom check in /tmp/fix98).

## Upload notes (learned Dec 2)
- GitHub web upload commits fail ("file is too large") when one commit is too big (119 MB failed). Keep each commit under about 25 MB total: batch videos with their pages, put lessons.json in the LAST commit.
- The github.com page cannot fetch from the Pages domain (CSP) but CAN fetch from raw.githubusercontent.com (same repo, main). To rename or remux files already in the repo, fetch them from raw inside the upload page and attach with DataTransfer. Scripts: /tmp/fix98/up3.js, b0..b5.js, runb.sh (tools box /tmp/runb.sh), faststart.js (pure JS moov relocation).
- Pages publish lags 2 to 5 min after commit. Raw lags too but flips sooner.
- Verify step (every release): lessons.json v bumped; every URL in pages+videos+assets returns 200; every manifest video has moov first (first-atoms check by range request); each lesson page references the manifest video; ffmpeg -f null decode ok on a sample.
- The app only downloads names it does not already have, so a changed file MUST get a new name. Quiz assets (qz*) overwritten in place are stale on phones that already have them.
- Manifest assets must list EVERY file a page uses (quiz mp3/webp, bgm, icons); the app deletes any unlisted mp3/webp/mp4 from phone storage after Update.

## Reusing a version name after a partial publish (found Dec 3, L26)
L26 had been half published by an earlier attempt: `lesson26-v11.mp4` and `lesson26-v12.mp4` were already live, a page pointing at v12 was live, and the manifest listed 37 stale `qz26_*` quiz files but no lesson26 video. Rebuilding with the same VER would have shipped a video the app refuses to re-download.
- Before publishing, range-request the name you plan to use: `curl -s -o /dev/null -w '%{http_code}' -r 0-0 https://<site>/lessonNN-vNN.mp4`. 206 means it exists; pick the next unused VER (L26 shipped as v13).
- Also grep the live page and the live manifest for the lesson before building, so a partial publish is known up front instead of discovered at verify time.

## raw.githubusercontent serves a stale page after a commit (Dec 3, L26)
After the page+quiz commit, `raw.githubusercontent.com/.../main/lesson26.html` kept returning the OLD page for several minutes (etag/content-length of the previous file) while the new quiz assets next to it were already live. The authoritative check is the contents API:
`curl -s https://api.github.com/repos/<owner>/<repo>/contents/lessonN.html?ref=main` -> base64 `content`, `size`, `sha`. Grep the decoded content for the video name.
- Do not "fix" a page that looks stale on raw; confirm through the API first, then wait for Pages.

## Lesson block L34-L39 (Dec 4)
- Per-lesson recipe as of L34-L39: extract.py N (reads /tmp/v50full/lessonN.html), plan one picture per line, `tools image edit` with reference /downloads/lNN_p01.png for scenes with the third speaker and /downloads/l34_p01.png for the outdoor two-character scenes, aspect 3:2, then mkfull (VER=vNN WP=5.6, foreground `timeout 110`, rerun to resume), pagegen2, qzgen SUF=t, manifest v+1 from live, mkchunks 240000, three web-upload commits (video / page+quiz / lessons.json).
- Pictures come back at 1536x1024 (3:2) even when the reference is a different shape; `M.base()` covers to the frame so 3:2 keeps everything.
- The upload page heading always reads "Uploading files to ..." even after the files are attached and the commit form is ready. Judge readiness by the file count in the page text and by the Commit button's `disabled` flag, not by the heading.
- `make.js` reports "<n> files 0": `dt.files.length` reads 0 because GitHub's change handler consumes the DataTransfer. Confirm attachment from the page's file list instead.
- Image jobs launched with --async sometimes return "done" while the file is not written; check `ls /downloads/lNN_p*.png` and relaunch the missing numbers.
- A generated picture can carry a letter on a distant sign (L38 p04: an "M" on the metro sign). Say "no text, no letters, no numbers anywhere" in every prompt, including signage, phone screens, number plates and fare meters, and audit at full size.
- Live pages can list words that no line ever speaks (L38: 左边/很近/学得快, L39: 打车). Swap each for a word that appears verbatim in a line (L38: 一直走/不远/学得真快, L39: 小路) so the "every word is used" bar holds, and report the swap.

## v130 update (Dec 5)
Shipped in one update, all previewed and approved by Mohamed:
- Menu animation at the bottom of the main menu, below the Update button: two silent loops built from the same two paintings, `/menu-play-v1.mp4` (20 s, chip "Music on") and `/menu-mute-v1.mp4` (8 s, chip "Muted", they look at each other and smile). Both muted+playsinline+loop, cross-faded over 0.7 s by the music toggle; the app's own player carries the sound, so there is never a second audio source. Frames: /tmp/anim/frames_v4 (p* playing cycle, m* muted cycle); scripts /tmp/anim/anim4.py (cycles) and /tmp/anim/trans.py (dissolves for the standalone film).
- Real Update button in the menu (`#mupd`, states Update / Updating... N% / Up to date - Version N), manifest fetch with an 8 s timeout and 3 tries, mirrors the hidden `#offbtn` progress, cache-busting reload with `?u=`.
- About screen (`#abtcard` + `#abt`): description, credits with "Made by Taiyang.", music credit, progress note, version, Close. Solid backdrop, first-open popup gated on `about_seen`.
- Menu music is `/bgm-v5.mp3` (Pixabay ChineseZenMusic track, 200.8 s, looped).
- Ting Ting: Lesson Words tab (55 lessons, word counts, lesson id is a string so use `+w.lesson`), hidden 5-tap tester switch on `#ttl` (`tt_unlock`), example sentence card with zh/pinyin/en and tap-to-hear.
- Word voices: 2551 `ttw_*.mp3` + 100 `tt_*.mp3` + `tt-v2.json`; example sentences in `tt-v3.json` (`ex:{zh,py,en,audio}`) with `tex_tt_*.mp3` / `tex_ttw_*.mp3`.
- Pinyin fixes applied in the word data (16 fields) and the 更/打/几 everyday readings.
- lessons.json: lesson 4 now lists `/lesson04-v115.mp4` and lesson 21 `/lesson21-v11.mp4` (the files their pages actually use; the old entries stayed listed so no phone deletes a file a cached page might ask for), plus `/bgm-v5.mp3` and the two menu loops.
- Rule that keeps biting: the app only downloads file names it does not have, so a changed file needs a new name, and every file a page uses must be in the manifest or it is never saved offline.

## v131 update (Dec 5)
- Bug from Mohamed's phone on v130: after pressing mute then unmute, the menu music did not come back, and unmute restarted instead of resuming.
- Cause: the menu animation videos are muted loops, but the music engine counted any playing media element as "something else is playing". So the animation paused the music whenever it ran, and on unmute `startBg()` returned early because a video was "playing", so `play()` was never called.
- Fix in index.html (menu music engine): silent media (muted or volume 0) no longer counts as playback, so the animation can never duck or stop the music; a stuck duck flag (`bg.__down`) is cleared on every start; the mute button records the exact position, pauses, then restores that position, so unmute resumes at the same moment; if `play()` is refused, the next tap retries.
- Version 131 in the menu footer, the About card and lessons.json. Verified on a live preview in a real browser: mute at 17.55 s, unmute resumed at 17.55 s and kept playing 4.2 s with the animation video running, volume back to full.

## v132 update (Dec 5)
- Ting Ting "Could not load the word list" on his phone: `tt-v3.json` was not in lessons.json, so Update never saved it; opening Ting Ting depended on a live fetch, and sw.js gave an uncached file only 9 s, then returned a text "Offline" page, which the game could not parse. On slow 4G the word list (488 KB) lost that race.
- Fix: `/tt-v3.json` added to lessons.json `pages` (Update now saves it for offline); sw.js wait for an uncached file raised 9 s to 30 s; tingting.html loads with 4 tries (30 s each), shows "Slow signal, trying again", falls back to any cached copy, and ends with a tap-to-retry link.
- Not offline yet: the word voices and sentence audio (`ttw_*.mp3`, `tex_*.mp3`, `tt_*.mp3`, about 3600 files) are not in the manifest, so they still need a connection.
- Main-menu Update button (`#mupd`) now mirrors the real downloader state from the Lessons-screen card (file counts, Fully downloaded, Checking) every 1.2 s and its tap runs the real update.
- v133 (same day): the first v132 menu button never refreshed because its sync loop waited for a click handler that was only set when a newer version existed; fixed, verified on a preview (button reads "Update - 3470 files", tap starts the real update). Version 133 in footer, About and lessons.json.

## v134 update (Dec 5): whole app offline
- FOUND: sw.js never served videos or audio from the saved-files cache (it returned early for mp4/mp3/webp, so every media request went to the network), and its activate step deleted the cache "mandarin-v1" that Update fills. So "Fully downloaded, works offline" was not true for media, and any sw.js change (v132 included) emptied the cache on phones that took it.
- Fix sw.js: media is served cache-first from "mandarin-v1" by pathname, with Range support (206 slices from the saved Blob, needed for video seeking and iOS/Chrome audio), falling back to the network when not saved; activate now keeps both "mandarin-v1" and "pages-v2".
- Manifest: lessons.json assets now list every word voice and sentence audio (3545 added, 17.6 MB; assets 6938). Word data /tt-v3.json is in pages.
- Downloader (index.html, runs from both the Lessons card and the main-menu button): small files download 6 at a time, videos one at a time; no HEAD request per small file (was 3600 extra requests); 4 tries per file with a 20 s stall timeout; each file is saved the moment it finishes, so a stopped update resumes where it stopped; failure stops all workers and shows "Update stopped".
- Test harness (local Chrome over a throttled server, /tmp/t1.js, /tmp/swserver.py): server blocked mid-update left 290 files saved, second tap fetched only the rest (624), final 914/914; with the server returning 500 for everything: Ting Ting loaded, word audio played, video seek worked, Range request returned 206 with the right Content-Range; cache survived SW re-activation.
- Version 134 in footer, About and lessons.json.

## v140 and v141 (Dec 5): credits, and the music that would not start
- About sheet now opens with a Credits block: "Made by Mohamed Ossama, also known as Taiyang." and the two lines about him. The old separate "Made by Taiyang." line is gone. Lessons card corrected to "55 lessons, 1 to 55".
- Music fault found and fixed in the page script (59 pages carry it):
  - Cold open: the browser refuses the first automatic play with no touch. The old code only wrote a message into the loading screen, which is removed moments later, so the refusal was invisible, and lesson pages had no retry at all. Now every touch (pointerdown and touchstart, capture phase) retries until the music plays, and a pill "Tap anywhere to start the music" shows while it is refused.
  - The fade-down flag (`bg.__down`) could stay set for good if another volume ramp started during the 400-500 ms fade, and then `tick` never resumed the music. It now clears itself after 1.2 s, and the flag is stamped with `bg.__dt` wherever it is set.
  - A missing or partial track file now falls back to the next track (`bg.onerror`), instead of failing silently forever.
  - The speaking-practice counter (`rec`) expired only on the recorder's stop event; if that never came the player treated the mic as busy and stayed silent. It now expires after 90 s.
  - `visibilitychange` to visible resumes the music after the app returns to the foreground.
  - Default volume 35% to 60%; inside a lesson the music sits at 35% of the slider (was 20%). Music screen slider default 60.
- Tested in headless Chrome with autoplay blocked: cold start refused and hint shown; one tap started the music and faded it up to 0.21; a deliberately wrong saved track name fell back to the real track and played; 75 pages, 0 script errors.

## v142 to v144 (Dec 5): lessons 9-16, the Ting Ting word list, pinyin under the practice sentences
- v142: lessons 9 to 16 shipped with the rebuilt story page, video, word list, Ting Ting list, quiz, sentences and voices (110 files, 16.7 MB).
- v143 (fix for a fault I introduced): the batch build rewrote tt-v3.json from the lesson lists only and dropped its `levels` part, which Ting Ting refuses to open without, and it dropped 731 of the level audio files from the app list so the app deleted them from the phone. Restored both: `levels` is back byte-identical to 138, and every level audio file is listed again (assets 6962).
- v144: every practice sentence ("Practice: swap one word") now carries its own pinyin line under the Chinese, with the blank kept in place (Jīn tiān hěn ___。). Generated from a pinyin engine over each segment of the sentence, so a two-blank sentence keeps both blanks. Also moved the "Tap anywhere to start the music" pill to the bottom left so it stops covering page content.

## Music engine (v147)
Every page carries one inlined engine: a script block starting `<script>(function(){var S=new Set(),bg=null,...` and ending `startBg()})()</script>`.
It lives in index.html, tingting.html, all 56 lesson pages and music.html (music.html got it in v147; before that it had none, which is why the tune died on the Music tab). unit*.html and s1_*.html still have no engine.
To change it everywhere: edit one copy, then replace the whole block in every page with a regex on the start and end markers above (DOTALL). The block is self-contained; page code never calls into it, so a wholesale swap is safe.
Rules the engine follows since v147:
- A clip playing (sentence, word, video) does NOT pause the tune. It drops to 14% of its level and comes back in about half a second. Pausing is reserved for recording.
- Volume: full on /, /index.html and /music.html; 35% of that inside a lesson. Source is localStorage bgvol (default 60).
- Position: localStorage bgt, written every second and on pagehide/hidden, so the next page starts at the same spot.
- Public API for the music page: window.__mz.track(file), .volume(v), .pause(), .resume(), .playing().
- The round button (#mtog) and the "Tap anywhere to start the music" pill come from this engine, so a page without the engine has neither.

## Menu card arrows (v147)
a.sec (Lessons, Games) and a.card (About) share one arrow rule: margin-left auto, 26px, colour #c0623f, min-width 14px, centred, plus margin-right 8px on the card arrow so it sits the same distance from the card edge on every row. Before v147 the a.card arrow had no rule at all and fell back to the default colour and size.

## Correction: v148 rollback and v149 (same day)
The v147 "duck by volume" engine described above was rolled back in v148 after it killed all clip playback on the phone (music kept playing, sentences, words and quiz audio were silent). Do not put that version back.
What is live now, v149, is the v146 engine with exactly three additions:
- `rs()` next to `up()`, and in `onPlay` an `ended`/`pause` listener on the clip element that calls it, so the music returns the moment a clip ends instead of after the tick watchdog and a 2.5s fade.
- the `visibilitychange` handler pauses the music and every playing video/audio when the page goes hidden, and resumes the music when it comes back (the "sound stops when the app is not in front" requirement).
- a `pagehide` listener that stores the position in localStorage bgt.
The clip play path itself (the patched HTMLMediaElement.play, the pause-the-music-on-clip rule, the tick loop) is byte-identical to v146. Keep it that way: any change there risks the silent-clip fault again.
music.html carries the same engine (it had none before v149) with the idx regex widened to `/(index.html|music.html)` so the Music page plays at the chosen volume instead of 35%.

## v150: lost-file restore and lesson 1 on its own files
Two things in this release.

**Restore.** The v138 story-only rebuild dropped 882 file references across 55 lessons (734 distinct files: 720 mp3, 14 webp). v150 restores the 249 of them that pages still reference, under new names with the suffix `_r150`, and rewires every page and the manifest to the new names. Old names are gone from `lessons.json`, so the app stops expecting them.
Rule to keep: a file whose bytes change must get a new name. The app's `have()` counts APK-bundled names as present and never re-fetches them, so reusing a name leaves the phone on the old, shadowed copy. Any rename must also be added to `lessons.json` `assets` in the same commit, or the app deletes the file on the next check.

**Lesson 1 plays from its own audio.** Lesson 1 no longer seeks the video for anything:
- 21 dialogue sentences: `l01_s0_r150.mp3` ... `l01_s20_r150.mp3`, cut from `/lesson01-s1.mp4` at the page's own `S` sentence timings (mono 24 kHz, 48 kbps). `pclip(i)` plays `AF[i]` and never touches the video.
- 21 word rows: the existing Ting Ting word voices, renamed `_r150`, listed in each row's `data-a`.
- 2 practice prompts: `l01_p0_r150.mp3`, `l01_p1_r150.mp3`, generated with edge_tts (zh-CN-YunyangNeural, the Taiyang voice) from the completed example sentence, because the prompts exist only as text with a blank. Rows carry `onclick="pplay(k)"`.
- 16 quiz hear-its: `qz1_l*_r150.mp3`, `qz1_w*_r150.mp3`, `tt_*_r150.mp3`, `ttw_*_r150.mp3`, plus the 8 `qz1_p*_r150.webp` pictures.

**Bug found in v150:** every lesson 1-16 word row called `window.pword(name, row)`, and no page or script in the site defined `pword`. Word taps did nothing. v150 adds a real `pword` on lesson 1 that plays the row's `data-a` file and highlights the row. Lessons 2-16 still have the dead handler; fixing them is a separate change.
**Also fixed:** the rename pass had produced 13 `_r150_r150` names in `lesson1.html` and a matching set in `lessons.json`; both are corrected.

## v151: lessons 1-8 fully file-based
Lessons 1-8 no longer seek the video for any item:
- dialogue sentences `lNN_s{i}_r151.mp3`, cut from that lesson's own mp4 at its `S` timings; `pclip(i)` plays `AF[i]` and never touches the video element;
- word rows play their `data-a` file through a real `pword` handler (the dead handler from v150 is gone on these eight lessons);
- practice prompts `lNN_p{k}_r151.mp3`, generated with edge_tts zh-CN-YunyangNeural from the row's own sentence with the first option filled in;
- quiz hear-its already had their own files.
Checked item by item: 269 items across the seven new lessons (sentences, practice prompts, quiz audio) plus 136 word files, all load and decode, and playback moves the video 0.00 s.

## v152, v153: the rest of the story lessons
v152 covers lessons 9-16, v153 covers lessons 17-30. Same shape as v151: `lNN_s{i}_r151.mp3` sentence clips cut from that lesson's own mp4 at its `S` timings, `lNN_p{k}_r151.mp3` practice prompts from edge_tts, `pword` handler live, and `AF`/`AC`/`PF`/`PC` exposed on `window` so the pages can be checked from outside.
On lessons 17 and up the word rows sit on the same timeline as the dialogue (`data-c` continues past the dialogue), so the one clip set covers words too; there is no separate `data-a` on those lessons.
Checked: v152 328 items, v153 892 items, all load and decode, no video seek left in `pclip`, and live playback on lessons 12, 16, 20 and 30 plays each item from its own file with the video at 0.00 s.
Remaining: lessons 31-55 in two releases, about 11 MB each.

## v154, v155: the rest of the course
v154 covers lessons 31-42, v155 covers lessons 43-55. Same shape as v151-v153. Lessons 44 and 46 are the long ones: 122 timeline segments each, so they carry the largest clip sets.
Checked: v154 773 items, v155 910 items, all load and decode, no video seek left in `pclip`, sampled playback at 0.00 s video movement, and every page reference present on disk and in the manifest.
Both were built and verified while the live site was still v153, so they are staged only. Push them as one update: the app sizes every missing file before downloading, so one jump of ~1,280 files costs one check pass instead of two.
## v156: the Music page's track list was being wiped by the music engine
The music engine on every page does `TRACKS=[TRK,"/bgm-v6.mp3","/bgm-v5.mp3","/music-1.mp3"]...` on a bare global, to build its fallback list. The Music page also uses the global name `TRACKS` for its table of five tracks (name + length). The engine script runs after the page's script, so it replaced that table with an array of file-name strings. The first paint was correct; every later `draw()` read `t.n` and `t.s` off a string and rendered "undefined", and tapping a row stored the string "undefined" as the saved track.

Fixes:
- The engine's list is now `MTRK`, so it can no longer overwrite a page's own table. The engine's play path is untouched.
- The engine only accepts a stored track that looks like a plain `/name.mp3` path; anything else falls back to `/bgm-v6.mp3`. It also rewrites the stored value when a track fails to load, so a bad save heals itself.
- The Music page checks the saved track against its table on load and falls back to the first track.
Checked: names render on first paint, after a redraw and after tapping a row (5 rows, real names); a poisoned saved track still starts music; menu to lesson and back keeps the music playing, ducking and resuming around a clip; the mute button still works both ways; no script errors on index, Music, Ting Ting, lessons 1, 30, 55 or a unit quiz.

## v157: the music fades between pages, and gets out of the way of the voice faster
Every page builds its own audio element, so a page change ends the old one and the new one started at volume 0 and climbed to the page's level over 2.5 s. Entering a lesson is 0.60 -> 0.21, which sounds like the music stopped and then came back quieter.

- The level he is hearing is now saved continuously (`bglvl`, next to the saved position). A new page starts at that level and ramps to its own target over 600 ms, so going into a lesson is a real fade down and coming back is a real fade up. Measured: 0.60 -> 0.21 in 690 ms, and 0.21 -> 0.60 in 810 ms.
- The ramp steps every 25 ms instead of 50 ms.
- The music duck when a voice clip starts is 150 ms instead of 400 ms, so the music is out of the way of the first syllable.
- The clip play path itself is untouched: clips still play (measured 0.87 s of a 0.9 s clip), the music still pauses under them and comes back after.

Voice quality measured for this release: no clipping anywhere (video audio peaks -0.1 to -2.5 dBFS, clips -3.4 to -5.4 dBFS, zero full-scale samples, no DC offset). The clips are 24 kHz mono MP3 at 48 kbps cut from 24 kHz AAC sources at 25-60 kbps, so each word carries two lossy passes. Encoder noise measured against the source: 18 dB below the signal at 48 kbps, 21.5 dB at 64 kbps, 25.5 dB at 96 kbps. Lessons 44 and 46 play videos whose audio is only 12 kbps.

## v158: cleaner voice clips, and lessons 44 and 46 moved to the better audio track
Every lesson voice clip was re-cut from its own source video at VBR q0 instead of 48 kbps CBR. Same format (24 kHz mono MP3), so the app needs no change: its MIME list only knows .mp3/.mp4/.webp/.png/.js/.json/.html, which is also why an .m4a copy was rejected.
Measured encode noise against each clip's source: 18.0 -> 34.8 dB (lesson 1, clip 1), 19.8 -> 30.3 dB (lesson 1, clip 6), 15.2 -> 22.9 dB (lesson 20), 22.0 -> 32.9 dB (lesson 44). 2,208 clips, 46.23 MB against 37.96 MB before.
Lessons 44 and 46 played `lessonNN-v10.mp4`, whose audio track is 12.4 / 12.7 kbps, while the same narration sits in the story video at 28.0 / 29.3 kbps (the two decode to the same waveform). Both pages now play `lessonNN-v11.mp4`: v10's video stream with the story video's audio stream copied in, no re-encode, so every segment timing is unchanged. Their 244 clips were re-cut from it.
The old clip names were dropped from the manifest, so the app deletes them from the phone on the next update.

## v159: every lesson opens with the intro line, and 17-55 are story only
Each of the 55 lesson videos now starts with the title card, then Taiyang saying "Today we will learn Lesson N: <the lesson's English name from the index card>" in zh-CN-YunyangNeural, then 2.35 s of quiet, then the story. The line was built by mk159.py (card frame + edge_tts mp3 + 1.45 s tail, adelay 0.2 s) and concatenated with the old s1 from 2.5 s, dropping the old title card. crf 28, 12 fps, 720x588, aac 64k, faststart. 55 files, 80.7 MB.
Pages: video src is lessonNN-s2.mp4 everywhere; the S arrays are story-only and re-measured per line (2.5 + sum(dur+0.35) of the line mp3s in /tmp/lN/aud, cross-checked against speech onsets). Lessons 17-55 lost the chapter row except Story and Quiz.
Clips: lessons 17-55 re-cut as l{N}_s{i}_r159.mp3 from the story-only video, story lines cut from the measured onset minus 0.12 s, words trimmed to the same 0.12 s lead that lessons 1-16 use (17-55 used to start 0.24 s in on average, a tenth of them near 0.5 s: that was the lag he heard). 1,865 clips, 60.0 MB.
Lessons 44 and 46 had 34 silent clips each (the v10 audio track they were cut from); their word rows are regenerated with the course word voice (zh-CN-XiaoxiaoNeural) and their story rows re-cut from the story video. Lesson 2's 0.12 s broken clip was replaced.
lessons.json v159: videos is now the 55 s2 files plus the two menu videos; the long lesson videos and the s1 files are gone from the manifest, so the app deletes them (1,924 names in updates/159.json's del list).

## Fast updates (app 1.4): change lists instead of a HEAD per file
The old updater sent one HEAD request per missing file before it downloaded anything, so a big release meant minutes of "Checking for new lessons..." with no progress. The new one never sends a HEAD.
- `updates/<version>.json` carries `{"v":N,"files":{name:bytes},"del":[names]}`: everything that release added and everything it removed. The app reads its own stored version from `contentver.txt`, walks the change lists up to the current version, and downloads only files it does not already have, sized from those lists.
- `sizes.json` holds the size of every file in the current manifest, so even a phone with no version record (or one older than the oldest change list) skips the HEAD pass.
- Downloads run four at a time instead of one, and progress starts with the first byte.
- The app no longer wipes the content folder when its own version number changes, so installing a new APK keeps every downloaded lesson and all quiz progress.
Release step from now on: after bumping `lessons.json`, regenerate `updates/<new version>.json` (diff of the media list against the previous release) and refresh `sizes.json`. Without that file the app still updates correctly, it just falls back to `sizes.json` for the whole manifest.

## App 1.5: an update survives a slow or dropping line
App 1.4 paused the whole update as soon as one file failed, and said the line was slow or lost. 1.5 keeps going instead:
- Read timeout per socket raised 20 s -> 60 s, connect 15 s -> 20 s, so a stall mid-file no longer counts as a failure.
- Every file gets 12 attempts with backoff (1.5 s rising to 8 s), each resuming from the `.part` file with `Range: bytes=<already>-`. A file that still will not come down is set aside, not fatal: the other workers carry on, then up to 8 more passes retry the stragglers with 2.5 s gaps.
- Only "no space left on the device" stops the run (and says so). Everything else retries.
- Nothing is written to `contentver.txt` unless every file of the release is on disk, so a half-finished download is picked up again next time instead of leaving a lesson broken.
- The pause message no longer blames the connection: "Update paused. Tap Update to carry on from here. Your lessons work meanwhile." The unreachable-server message reads "Can't reach the course right now. Your lessons still work. Tap Update again in a minute."
- The page (HTML) loop went from 3 attempts to 8 with a 2.5 s gap.
Built as versionCode 6 / versionName 1.5 from the same `www-slim` starter set as 1.4, same keystore. Release `v1.5`, asset `Taiyang.apk`, 9,674,867 bytes, sha256 48fc4dc10e597efa73bad5965d807ecd7f7049acf0ee3201b5998f87acad525c.

## v161: music picks itself, and music survives the lesson sections
- The Music screen has no Save button. Tapping a track row writes `bgtrack` (and `bgm=1`, `bgt=0`) and calls the live engine's `window.__bgmSet(file)`, which swaps `bg.src` and plays it straight away, so playback continues on the new track on the same screen. The old flow saved the choice and then navigated back to the menu, where the reloaded page had to start the audio from scratch, which is why the music appeared to stop after saving.
- Volume has no Save either: the slider calls `window.__bgmVol(v)`, which updates the engine's `VOL` and ramps to it while dragging.
- Why music stopped when moving to Words or Quiz: tapping Story starts the lesson video, and while any video or clip plays the engine ducks the music to silence on purpose. Scrolling to another section left the video playing, so `playing()` stayed true and the music never came back. Lesson pages now pause the video when it scrolls out of view (IntersectionObserver on `#pl`, 0.15 threshold) and when `go(id)` jumps to a section.
- Engine fixes on all 59 pages that carry it: dead elements are swept out of the playing set every tick, a `pause`/`ended` listener removes an element from the set for good, and the resume check now waits 0.3 s after the last sound instead of 1.2 s. The `HTMLMediaElement.play` wrapper, the duck ramp and the tick loop itself are unchanged (v147's rewrite of those killed all clip audio).
- New globals from the engine block: `window.__bgmSet(file)`, `window.__bgmVol(percent)`, `window.__bgmOn()`.
- Content only: `lessons.json` v=161 with an empty `updates/161.json` change list; the app refreshes pages by ETag, so no media is re-downloaded.

## v162: music under a notification (ducking)
- The app never asks Android for audio focus (no AudioManager call anywhere in MainActivity; only `setMediaPlaybackRequiresUserGesture(false)` and `wv.onPause`/`wv.onResume`), so a notification ducks the WebView's media stream while the page keeps trying to play. The old tick loop called `bg.play()` every 300 ms whenever the element was paused, so a framework pause turned into a burst of start/stop attempts: the ticking and static he hears, and a decoder left in a bad state on restore.
- Engine change: the resume path now goes through `bgOK()`, which refuses while `held` is set and backs off after a failed play (1.5 s, doubling to 20 s). A real tap or returning to the app clears the backoff. Only the resume path changed; the `HTMLMediaElement.play` wrapper, the duck ramp and the tick's own duck branch are untouched.
- New hooks for app code: `window.__bgmDuck(f)` (ramps the music to f x the set volume over 250 ms, sample-smooth), `window.__bgmPause()` (fades out, pauses, and holds so the tick loop will not fight it) and `window.__bgmResume()` (fades back in, clears the backoff).
- Still needed in the app for a full fix: request audio focus and answer AUDIOFOCUS_LOSS_TRANSIENT_CAN_DUCK with `__bgmDuck(0.25)` instead of letting the framework duck the stream. That is APK work, queued for 1.6 with the update-screen time estimate.

## Transfer packs (app 1.7): a catch-up is ~29 downloads, not 9,656
A full catch-up was 9,656 separate requests for 227 MB, median file 11 KB, so almost all of the time went on per-request round trips instead of payload. Measured from a fast line: 156 ms per small file one at a time, 56 ms per file with the app's four workers, against 8 MB/s of raw bandwidth.
- `mkbundles.py` packs the media from `lessons.json` into ~8 MB zip bundles (`ZIP_STORED`, media is already compressed), 29 packs for today's 225 MB, and writes `bundles.json`: `{"v":<content version>,"base":<release download base>,"bundles":[{"f":name,"n":bytes,"h":sha256,"files":[names]}]}`.
- Packs are content addressed: `b07-<sha256 first 8>.zip`. A pack never changes under the same name, so the rule that changed bytes need a new name still holds.
- Packs live as assets on the `packs` release, not in the repo, so regenerating them does not grow git history by 225 MB per release. `mkbundles.py --publish <token>` uploads new packs and deletes assets no longer in the index.
- App 1.7: when a press needs 200 or more files, it reads `bundles.json`, downloads only the packs that hold missing files (sequential, Range resume, 20 s stall timeout, `Connection: close` retries), then unpacks just the members it needs and deletes the pack. Anything a pack could not deliver falls back to the per-file path, so a bad pack costs time, never correctness. Presses under 200 files behave exactly as before.
- Release step, now part of every release that changes media: run `python3 mkbundles.py --publish <token>` before pushing, so `bundles.json` and the assets match the new `lessons.json` version.

## Release step: every publish that changes lessons.json
1. Build the pages and the media, then run `python3 pageguard.py <page> [--template <page>]` on every page you touched. A new page is checked against its template's sections; an existing page is compared with the live one. Do not push a page that fails.
2. Add every new page and media name to `lessons.json` (`pages`, `assets`, leading slash, append only) and bump `v` in the same commit. A published path that 404s stalls the whole app update, and the phone never re-downloads a name it already has.
3. Push, and wait until the live `lessons.json` serves the new `v`.
4. Run `python3 gen-sizes.py` (the copy in the repo root). It sizes every file in both repos from the public GitHub trees and checks the live manifest, printing `vNNN: N entries, X MB total` and `every manifest name sized`. It exits 1 if any manifest name has no size: do not publish on that, fix the manifest first. Commit and push the regenerated `sizes.json`. Without it the app counts 500 KB for every file it cannot size, so the Update screen shows a download many times the real size (it read 1,234 MB for a 310 MB update in December).
5. Run `python3 mkbundles2.py --publish <token>` so `bundles.json` and the `packs` release match the new manifest, and check the printed pack list covers the new files. A stale index sends the phone back to thousands of single requests.

## App 1.8 / v163: the music player lives in the app, not in the page
Static on every screen change and on coming back to the app was two players overlapping: each page load built a fresh `new Audio()`, the old document's element was not stopped before the new one started, and `wv.onPause()`/`wv.onResume()` restarted the WebView's audio output underneath it.
- The app now owns one `MediaPlayer`, playing the track from the phone's own content folder (or the copy shipped in the APK), looping, position and volume in SharedPreferences. Page loads, navigations and WebView pause/resume can no longer create, duplicate or restart it.
- Audio focus is handled natively: duck sets the player to 25% and restores, transient loss pauses, gain resumes. `onPause` saves position and stops, `onResume` resumes. No music goes through the WebView audio pipeline any more.
- Bridge: `musicState()`, `musicSet(track)`, `musicOn(bool)`, `musicVol(pct)`, `musicDuck(bool)`.
- Pages (v163) detect the bridge and stand down: no HTML audio for music in the app, the on/off button drives `musicOn`, a clip or video starting calls `musicDuck(true)` and its end calls `musicDuck(false)`, the picker calls `musicSet`, the volume slider calls `musicVol`. In a browser, without the bridge, everything works as before.
- `www-slim` starter pages were refreshed from the repo in the same build, so a fresh install cannot run the old page engine next to the native player. Note the assets root is `assets/<file>`, not `assets/www/<file>`: `musicFile()` tries both.

## App 1.9 / v164: every line twice, cards retimed to the voice
- Content: each story line and word row now plays twice in one clip, slow first (`atempo=0.85`), a 0.45 s gap, then the same line at natural speed, then a 0.35 s tail. 2,523 clips, names ending `_r164.mp3`; the old `_r157`/`_r159`/`_r160` story clips and `_r150` word clips were removed and are listed in `updates/164.json` `del`.
- Videos: each lesson video is rebuilt as the same cards, re-timed. `_v164b.py` finds every card boundary from the bottom text strip of the current video, reuses each card's own frame at full resolution, and holds it for that line's new pair clip. Title/part-header cards hold 2.2 s. Output `lessonNN-s3.mp4`, audio = the concatenated pair clips, so a card appears exactly when its line starts and stays through both passes. 54 of 55 rebuilt; lesson 2 still plays `lesson02-s2.mp4` because its card count does not match its page yet.
- `_rel164.py` rewires the pages (clip names, video names) and `_rel164b.py` prunes replaced media, rebuilds `sizes.json`, `lessons.json` (v=164) and `updates/164.json`.
- Packs: `mkbundles2.py` replaces `mkbundles.py`. One pack per lesson (its video, its line clips, its pictures) plus shared packs, so a lesson can be fetched on its own. 60 packs, 290.8 MB, per-lesson pack 2.1-6.6 MB (median 4.3 MB). Content addressed as before. Release step: `python3 mkbundles2.py --publish <token>`.
- App 1.9 fixes the resume path: `onResume` used to take focus (whose GAIN callback started the player) and then start it a second time, and it seeked to the saved position on every return, which restarts the MP3 decoder mid-frame - the click/burst on coming back. Now `musicResume()` is the single entry point, `musicPlay()` returns early if the player is already playing, and the saved position is restored only after a fresh load (`mpSeekPending`).
- Ting Ting keeps its own single-pass word audio: lesson word rows point at the new `_r164` clips, `tt-v3.json` still points at the original `tt_*.mp3`, so the game is unchanged.


## Course v233
Lessons 56–60 and two unit quizzes. Stories have their own videos and separate word and sentence clips. Meaning questions are on, picture questions stay off.

## Before every publish: run pageguard.py
`python3 pageguard.py` compares every lesson page with the live one and refuses the publish if a page lost a section, a quiz question, a word row or a line. Exit 1 means do not publish; it lists the pages. This exists because v281 rebuilt the lesson pages from a template and emptied every one of them without anything noticing.

## Rule: the videos list only ever grows
`lessons.json` "videos" must always be cumulative: every lesson video from lesson 1 up to the newest one, plus the menu videos, never a subset of them. After every clean update the app lists the top level of the content folder and deletes any .mp4/.mp3/.webp whose name is not in the manifest, so a release that lists only its own new lessons deletes the earlier waves from his phone. Add to the list, never rewrite it smaller. (Set by main, 28 Dec.)
