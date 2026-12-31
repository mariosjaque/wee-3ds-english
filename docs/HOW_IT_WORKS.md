# How it works

`wee3ds.py` runs the scripts in `steps/` in this order. Each can be run alone; its first lines say how.

| Step | What it does |
|---|---|
| `ctr.py` | Reads a decrypted dump: `.code` (unpacked), extended header, RomFS files |
| (in `wee3ds.py`) | Takes the English and Japanese texts and the title logo out of the Unity files |
| `steam_logo.py` | Cuts "episode.0N" out of Steam's library logo |
| `make_tsv.py` | Pairs Japanese and English lines |
| `build_patch.py` | Lines up the PC and 3DS scripts by their Japanese text, puts the English in, and breaks lines and pages (`layout.py`) |
| `build_images.py` | Redraws menu graphics (ETC1A4, only the changed blocks: `bflim.py`, `etc1enc.py`), adds two accented letters and narrow long names to the font (`longnames.py`), enlarges text buffers |
| `build_code.py` | Translates strings in the program and patches a few instructions; writes `code.ips`. `tips.py` moves ep. 3's glossary to a roomier place |
| `ep3_backgrounds.py`, `title_logo.py` | Title screen |
| `video/` | Credits and captions |

## Script format

Records in Shift-JIS, separated by `,,\0`. The first byte is the command: `\0` text, `\xfd` speaker name, `\xfc` wait for a new page. All other
commands are copied unchanged, and `build_patch.py` checks that. The message box holds 3 lines of 360 pixels.

A text that ends in a comma needs a space after it: the reader stops at the first empty field, and a comma would shift everything that follows.

## Program patches

- `w` and `W` are pause commands in the text printer. No Japanese line uses them, so both branches are removed.
- The backlog counts 26 characters per row. English needs up to about 60, so the limit is 64 and the stack buffer grows with it.
- ep. 3 keeps its 44 glossary entries inside the program. English does not fit there, so one of the 100 steps of a cross-fade table gives up its 64 KB.
- ep. 1's `icon.arc` must not be replaced: the console crashes.
- Luma3DS writes the 39-byte path of the patch folder right after the program's read-only data, after `code.ips`. Moved texts start after that.

## Videos

Only ep. 1 (ending) and ep. 2 (opening and ending). The videos of ep. 3 are Japanese in the Steam version too and are left alone.

The Japanese text is measured across many frames, removed by borrowing pixels from neighbouring frames, and the English is drawn at the same
speed and place. Each video is encoded at several qualities. `pick.py` mixes them so that no short stretch needs more data than the busiest
stretch of the original, which the console is known to manage. `wmux.py` rebuilds the container with the original sound untouched.

They are not offered as xdelta files because almost every frame is encoded again: a delta comes to 80-87 % of the finished video and would
consist of the game's footage.
