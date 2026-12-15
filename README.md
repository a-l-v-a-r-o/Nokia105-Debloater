# Nokia105-Debloater

Hide and restore apps on a **Nokia 105 (2024), TA-1684, firmware 21.04.17.00**.
The editor reads the menu order from your own 4 MiB flash dump and saves
a new image. Hidden apps stay installed. No firmware is included.

The editor works entirely offline. Use [spd_dump](https://github.com/ilyakurdyukov/spreadtrum_flash)
for backups and `flash.py` to write the edited menu. See [Dumping and writing firmware](docs/DUMPING.md)
for Windows drivers, the boot key and both transfer commands.

## Getting started

1. Install [Python for Windows](https://www.python.org/downloads/windows/)
   (3.11 or later). Make sure the `python` command works in a new terminal.
   The offline editor needs no extra packages. The USB writer requires PyUSB.
2. Select the `build_simple_trasnfer` branch on GitHub, choose **Code → Download ZIP**
   and extract it to a local folder. Open the folder containing `debloat.py` and `flash.py`
   in File Explorer.
   Open **Command Prompt (CMD)** or **PowerShell** in the same folder.
3. Run these checks in either terminal. All Python examples below work in both.

```console
python --version
python .\debloat.py --help
python .\inspect_firmware.py --help
```

Create the folders once using the commands for your terminal.

**CMD**

```bat
if not exist backups mkdir backups
if not exist out mkdir out
if not exist tools mkdir tools
```

**PowerShell**

```powershell
New-Item -ItemType Directory -Force backups, out, tools
```

## Where to find your firmware files

All paths below start in the project folder. Each complete dump is 4 MiB
(4,194,304 bytes). Keep these files private. They may contain contacts,
messages and device identifiers.

| File | Purpose |
| --- | --- |
| `backups\original.bin` | First unmodified dump from this phone. Keep it permanently as the menu reference. |
| `backups\current.bin` | Fresh dump of the phone as it is now. Use this as the base for every edit. |
| `out\edited.bin` | New image with the selected visibility changes. |
| `out\readback.bin` | Only the optional direct USB fallback saves this file. |

## Get your firmware

> [!IMPORTANT]
> **Keep the first unmodified `original.bin` permanently.** Save a second
> copy somewhere private. The tools use the paths you supply and cannot
> identify the first backup by date. Never replace it with a later dump.

Follow [steps 1 to 3 of the dumping guide](docs/DUMPING.md). On your first
run, save the unmodified dump as `backups\current.bin` and make a verified
copy **once**, before editing:

```console
python .\inspect_firmware.py .\backups\current.bin --backup .\backups\original.bin
```

If you already have `original.bin`, keep it. For each later session, move
the previous current dump and output to a private archive and read a fresh
`current.bin`. Leave the phone off until the write. A dump taken after hiding
apps cannot tell you which entries were originally present.

## Choose apps and save the edited firmware

The English interface is the default. Add `--lang es` for Spanish.
Use both files from the same phone and firmware version.

Even months later, put today's dump **first** and the first unmodified
backup **after `--original`**. The editor takes current data from
`current.bin` and uses `original.bin` to recover the full app list and order.

```console
python .\debloat.py .\backups\current.bin --original .\backups\original.bin
```

The editor displays the original order with the current visibility of each
app. For example:

```text
[x] visible  [ ] hidden
ID  Application
 1  [x] Call logs
28  [x] Snake
29  [ ] Arrow Master
30  [ ] Blackjack
```

Enter the IDs to toggle, separated by commas. In this example, entering
`28,29` hides Snake and brings back Arrow Master. Blackjack stays hidden.
Review the changes and type **y** to save or press Enter to cancel.
Unidentified entries are preserved. Keep at least one recognized app visible.

The editor creates **`out\edited.bin`**. Only the four menu records change.
All other bytes come from `current.bin`. The two inputs remain untouched.
Use `--output` to choose another destination. Existing files are never overwritten.

### Preview or automate an edit

Add `--list` to preview without saving. For scripts, use `--hide`, `--show`
or both. These flags save immediately. Only hide visible IDs and show
hidden IDs. Use one editing command per output file.

```console
python .\debloat.py .\backups\current.bin --original .\backups\original.bin --list
python .\debloat.py .\backups\current.bin --original .\backups\original.bin --hide 28 --show 29
python .\debloat.py .\out\edited.bin --original .\backups\original.bin --list
```

### Restore the original menu

To bring back all missing apps in one edit, use this **instead of** the
interactive editor. It saves immediately. If all apps are already visible,
the editor writes nothing.

```console
python .\debloat.py .\backups\current.bin --original .\backups\original.bin --restore-all
```

## Put the edited menu back on the phone

Follow [step 4 of the transfer guide](docs/DUMPING.md#4-write-the-menu-and-verify-it)
to install the dependencies. Use the same command for hiding, restoring
and mixed edits:

```console
python .\flash.py .\backups\current.bin .\out\edited.bin
```

Review the changes and type `WRITE` with the phone off and disconnected.
When prompted, hold `*` while connecting USB until reading begins. Keep the
cable connected through verification. If the phone has changed since the
dump, take a fresh dump and regenerate the edit.

The original prototype was tested on one TA-1684. Successive mixed edits
have been tested with simulated hardware only. The older two-file undo
command remains available [for the original workflow](docs/DUMPING.md#5-restore-the-original-menu).

## Development

See [AGENTS.md](AGENTS.md) for the code layout and tests. The workflow
draws on [nokia105-emu's dumping guide](https://github.com/rohit746/nokia105-emu/blob/main/docs/DUMPING.md).
That repository targets a different Nokia 105 variant but it still works for the one described here.

## Legal

This project contains no firmware or code from Nokia, HMD Global or UNISOC. It was written by observing how the phone behaves. Nokia is a trademark of Nokia Corporation; this project is not affiliated with or endorsed by Nokia, HMD Global or UNISOC.
