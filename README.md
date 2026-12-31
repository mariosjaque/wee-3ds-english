# World End Economica: English for the 3DS versions

Builds an English patch for the Japan-only Nintendo 3DS versions of **World End Economica** episodes 1, 2 and 3, using the official
English text from **your own Steam copy** and the files of **your own 3DS copy**. The result is a `luma` folder for Luma3DS.

**This repository contains no text, images, sound, video or code from the games.** You need both versions of each episode you want to convert.

| | ep. 1 | ep. 2 | ep. 3 |
|---|---|---|---|
| Story text, speaker names, line and page breaks | yes | yes | yes |
| Menus, messages, music titles, title screen | yes | yes | yes |
| Glossary (TIPS) | - | - | yes |
| Story lines in the opening video | - | video step | - |
| Ending credits | video step | video step | stay Japanese, as on Steam |

The game code gets a few small fixes too: English letters print two per frame, the letter "w" is no longer swallowed, and the backlog
handles long rows.

## What you need

- Python 3.10 or newer
- The Steam version of the episode, installed (the current "HD" one, with a `WEE1_Data`, `WEE2_Data` or `WEE3_Data` folder)
- A **decrypted** dump of the 3DS version: `.cia`, `.3ds`/`.cci` or `.cxi`
- For the videos of ep. 1 and 2 only: [FFmpeg](https://ffmpeg.org/) on the PATH and [MoflexTool](https://github.com/koori0831/MoflexTool/releases) (the command-line version)

### Making the dump

You need the game installed on the console, [GodMode9](https://github.com/d0k3/GodMode9) and about 1 GB free on the SD card per episode.

1. Start GodMode9 (usually: hold **START** while turning the console on).
2. Press **HOME**, choose **Title manager**, then **[A:] SD CARD**.
3. Pick the title ID from the table below, then **Manage Title...** and **Build CIA (standard)**.
4. Go to **[0:] SDCARD** > **gm9** > **out** and press **A** on the new `.cia`.
5. Choose **CIA image options...** and the **Decrypt** option. Do not skip this one.
6. Copy the `.cia` to the PC.

The converter does no decryption and asks for no keys. It tells you if a dump is still encrypted, belongs to another game or was modified.

## Use

```
pip install -r requirements.txt

python wee3ds.py 1 --steam "C:\...\steamapps\common\WEE01" --dump ep1.cia
```

With the videos of ep. 1 or 2 (slow, several GB of scratch space):

```
python wee3ds.py 2 --steam "C:\...\WORLD END ECONOMiCA episode.02" --dump ep2.cia --moflex "C:\tools\moflex.exe"
```

The files appear in `output/luma/titles/<title id>/`. Run it once per episode; they share the `output` folder.

| Option | |
|---|---|
| `--moflex PATH` | ep. 1 and 2 only: also makes the videos |
| `--ep2-dump FILE` | ep. 3 only: takes the clean title background from your ep. 2 dump. Without it the background behind the logo is estimated |
| `--logo FILE` | Steam's `logo.png` of the game, if it is not found in Steam's cache or online |
| `--offline` | never download anything. If the logo is not in Steam's cache either, a bundled font is used for "episode.0N" |
| `--out`, `--work` | output and scratch folders |

## Install on the console

1. Delete any older `luma/titles/<title id>` folder of the same episode from the SD card. Some files keep the same size between versions, and copy tools may skip them.
2. Copy the `luma` folder to the root of the SD card.
3. Hold **SELECT** while turning the console on and enable **Enable game patching**.
4. Start a new game. Old saves may not line up with the new scripts.

| Episode | Title ID |
|---|---|
| 1 | `00040000001A4000` |
| 2 | `00040000001AC900` |
| 3 | `00040000001B1800` |


To go back to Japanese, delete the `luma/titles/<title id>` folder.

## Known gaps

- The "Kataruhito" label mark stays Japanese (brand name).
- ep. 3's opening and ending keep their Japanese credits. The Steam version never translated them either.
- The ending credits of ep. 1 and 2 use the English names from the Steam version. A few lines exist only on the 3DS, and those were
  written for this project. "Seeds Nest" and "Kodama Production" are best guesses.
- The story lines in ep. 2's opening are an unofficial translation, made for this project. The Steam version shows that video without any text.
- A few glossary, menu and music titles were shortened or worded for the small screen.

## Checking the result

At the end the converter compares every file with SHA-256 sums of the build it was developed with (`reference.json`). Text and program
files should be identical. Pictures and videos can differ slightly with other versions of Pillow, FFmpeg or MoflexTool; that is harmless.

Something failed? `work/epN/log.txt` has the details. Please do not attach game files to issues.

How it works: [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md).

## Legal

Unofficial and non-commercial. Not affiliated with or endorsed by Spicy Tails, Sekai Project, FuRyu, Nintendo or Valve. World End Economica
and its text, art and music belong to their owners. Do not share the converter's output or your dumps: they contain the games' data.

The code is under the [MIT License](LICENSE). The fonts in `fonts/` are under the SIL Open Font License 1.1 (see the `OFL-*.txt` files there).
