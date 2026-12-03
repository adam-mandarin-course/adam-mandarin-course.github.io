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

## L31 notes (Dec 3)
- Image budget: the image generator stops at 210 images per day and resets at the user local midnight (Africa/Cairo). Plan a block of lessons around that budget instead of discovering it mid-lesson.
- Verify live assets from a tab on the Pages origin, not from github.com. A github.com page cannot fetch the Pages domain, and the moov check needs a same-origin Range request. Navigate the tab to https://adam-mandarin-course.github.io/lessons.json, then fetch "/lessonNN-vNN.mp4" with header Range: bytes=0-63. 206 plus boxes ftyp@0,moov@32 is the faststart proof; content-length is the byte count to compare with the build.
- tools cloud_browser execute-js rejects a nested await (await fetch(u)).json() with SyntaxError: missing ) after argument list. Assign the response first, then await r.json().
- /tmp is wiped between runs. Keep anything a later run must re-check (built mp4, generated page html, quiz dir) in /downloads.

## pagegen2 defaults to VER=v12 (found Dec 4, L32)
pagegen2.py takes the video name from `VER = os.environ.get('VER','v12')`. Building with mkfull under a different VER and running pagegen2 without VER leaves the page pointing at a video that does not exist. L32 shipped a page pointing at lesson32-v12.mp4 and needed a follow-up commit to fix it. Always run `VER=vNN python3 pagegen2.py /tmp/lNN.json` with the same VER as the build, and grep the generated page for the mp4 name before uploading.

## Never build the new manifest from a local copy (found Dec 4, L33)
/tmp/lessons.json on disk is whatever was last fetched, not the live manifest. Building L33 from it produced a v112 file that was missing L32's video and its 67 quiz files; publishing it would have made the app delete them from every phone. Always start from the live file: `curl -s -o /tmp/lessons_live.json "https://adam-mandarin-course.github.io/lessons.json?cb=$RANDOM"`, check it prints the previous lesson's video name, then add the new lesson and bump v. Verify after the commit that the previous lesson is still listed.

## Wait for the upload to finish before clicking Commit (found Dec 4, L33)
Clicking Commit while the page still says "Uploading N of 68 files" navigates to chrome-error://chromewebdata and nothing is committed. After make.js, sleep 25-30 seconds, confirm the page text no longer shows "Uploading", then fill the summary and click. If a click lands on chrome-error, check the commits API before re-uploading: the commit usually did not happen.
