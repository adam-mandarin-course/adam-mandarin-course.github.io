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
- Chunk upload loop details (how chunks were fed to execute-js) not documented yet; document on next upload.

## REQUIRED encode rule (found Dec 2): every published mp4 must have the moov atom FIRST (ffmpeg -movflags +faststart, or /tmp/fix98/faststart.js)
The Android app (WebView plus custom file server) fails to play videos whose moov atom is at the END. Lessons 1-6 and 9-20 were published that way and did not play; 7, 8 and 21+ (moov first) are fine. mkfull.py now adds +faststart on the final concat. Check before upload: ffprobe -v trace FILE 2>&1 | grep -m3 "type:'moov'\|type:'mdat'" , moov must come before mdat (or use the first-atom check in /tmp/fix98).

## Upload notes (learned Dec 2)
- GitHub web upload commits fail ("file is too large") when one commit is too big (119 MB failed). Keep each commit under about 25 MB total: batch videos with their pages, put lessons.json in the LAST commit.
- The github.com page cannot fetch from the Pages domain (CSP) but CAN fetch from raw.githubusercontent.com (same repo, main). To rename or remux files already in the repo, fetch them from raw inside the upload page and attach with DataTransfer. Scripts: /tmp/fix98/up3.js, b0..b5.js, runb.sh (tools box /tmp/runb.sh), faststart.js (pure JS moov relocation).
- Pages publish lags 2 to 5 min after commit. Raw lags too but flips sooner.
- Verify step (every release): lessons.json v bumped; every URL in pages+videos+assets returns 200; every manifest video has moov first (first-atoms check by range request); each lesson page references the manifest video; ffmpeg -f null decode ok on a sample.
- The app only downloads names it does not already have, so a changed file MUST get a new name. Quiz assets (qz*) overwritten in place are stale on phones that already have them.
- Manifest assets must list EVERY file a page uses (quiz mp3/webp, bgm, icons); the app deletes any unlisted mp3/webp/mp4 from phone storage after Update.
