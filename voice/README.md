# Voice work: the map and the tools

Kept here so a re-cut never depends on one agent's scratch space.

- `lines.json` - every live line in the course: page, speaker, characters, and both clip names
  (the slow `-v2s`/`-v3s` take and the normal take). 837 lines. This is the map for re-cutting any role.
- `presets.json` - all 30 roles: the voice each one uses, its pitch, the spectral distance to the
  nearest natural voice, and its line and clip counts.
- `revoice.py` - regenerate one role at any voice, pitch and rate. It reads `lines.json` from its own
  directory and writes the exact live file names, 24 kHz mono 48 kbps MP3. It only fills an output
  directory; it never touches the site. Tested, and it resumes if interrupted.
- `samples/` - three alternative female readings of 喂，一飞！ (HSK 1 lesson 3, 王一雪):
  A Xiaoxiao warm, B Xiaoyi lively, C Ava soft. C is the one in the course now, before the 8% pace lift.
- `STATE-2026-12-31.md` - the audit and what was replaced, written by the agent that did the work.

## The rule that makes a fix reach his phone
The app keeps a data file it already has, so replacing a clip under the same name never lands.
Every replacement must be renamed (`-v2` to `-v3`, `-v2s` to `-v3s`), the pages that play it must be
renamed too (`*-v3.html`), the other pages' links repointed, and `lessons.json` bumped in the same push.
Skipping the rename means the fix exists on the site and never arrives.

Nothing in this folder is in the manifest, so the app never downloads it.
