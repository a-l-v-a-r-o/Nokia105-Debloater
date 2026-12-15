# Nokia105-Debloater

Hide apps on a **Nokia 105 (2024), TA-1684, firmware 21.04.17.00**.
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

Open the folder containing `debloat.py` in File Explorer. The commands in
this guide save the **original phone dump in `backups`** and the **edited
firmware in `out`**. Each complete image is **4 MiB (4,194,304 bytes)**.

| File in the project folder | What creates it |
| --- | --- |
| `backups\original.bin` | `spd_dump` reads the original firmware from your phone. Keep this file unchanged. |
| `out\restored.bin` | The offline editor saves your selected apps back into a new firmware image. |
| `out\edited.bin` | The editor saves your changes here when you use `--output .\out\edited.bin`. This is the file the write guide uses. |
| `backups\original-mod.bin` | If you omit `--output`, the editor saves this file beside `original.bin` instead. |
| `out\readback.bin` | Only the optional direct `spd_dump` method saves this file. `flash.py` verifies in memory. |

If you saved the edit without `--output`, copy that edited file to
`out\edited.bin` before following the write guide. If a file already
exists there, move it aside first to avoid using an older edit.

## Get your firmware

If you have a complete dump from your phone, place it in
`backups\original.bin`. Otherwise, follow [steps 1 to 3 of the dumping guide](docs/DUMPING.md)
to create it. Keep a second copy somewhere private. Never publish dumps,
which may contain messages, contacts and device identifiers.

## Choose apps and save the edited firmware

The editor and inspector default to **English**. Add `--lang es` to any
command for Spanish help, app names, prompts and messages. The Spanish
command names and long options also select Spanish. An explicit `--lang en`
or `--lang es` takes priority for that command.

```console
python .\debloat.py .\backups\original.bin --list --lang es
python .\inspect_firmware.py --lang es --help
```

### 1. List the apps on your phone

```console
python .\debloat.py .\backups\original.bin --list
```

Use the **ID next to each app name**. Menu positions can vary across phones.
The editor recognizes ten apps and seven games. It preserves unidentified
entries such as IDs 10 and 11. Leave at least one recognized app visible.
Hiding Settings removes it from the menu.

### 2. Save an edited copy

**Interactive mode** lets you review the selection before saving.

```console
python .\debloat.py .\backups\original.bin --output .\out\edited.bin
```

Enter IDs separated by commas. For example, `33,30` selects Racing Attack
and Blackjack if both appear in your list. Press Enter without IDs to cancel.
At `Save? [y/N]`, type **y** and press Enter to save. In Spanish, type
**s** for yes. Pressing Enter alone cancels in either language.

**For scripts and agents**, skip the interactive command and use the following command.
It saves immediately. Replace the example IDs
with the ones you chose in step 1.

```console
python .\debloat.py .\backups\original.bin --hide 33,30 --output .\out\edited.bin
```

Both examples save `out\edited.bin`. If you omit `--output`,
the editor saves `backups\original-mod.bin` next to the original. Existing
files are never overwritten. To change your selection, start from the
original and choose a new output name.

### 3. Check the saved menu

```console
python .\debloat.py .\out\edited.bin --list
```

Compare this list with step 1. Only the selected apps should be missing.
The remaining apps should still appear in the same order.

### Optional verified backup

To save a verified copy of your original dump, run the following command.

```console
python .\inspect_firmware.py .\backups\original.bin --backup .\backups\copy.bin
```

## Restore selected apps to a new file

Use the original dump and the edited image from the same phone.
Run this from the project folder. No phone connection is needed.

```console
python .\debloat.py .\backups\original.bin --restore .\out\edited.bin
```

Only missing apps appear. Enter the IDs you want back, separated by commas,
and confirm with **y**. The others stay hidden. The editor preserves the
original menu order and creates `out\restored.bin` without changing either
input. **The output starts as a copy of `edited.bin`.** Only the four
menu records are rebuilt using the original as a reference. All other
bytes come from the edited image, even if they changed after booting.
Selecting every missing app restores the full original menu.
Use `--output` to choose another filename if the destination already exists.

Add `--list` to preview missing apps without saving. For a non-interactive
restore, replace the example IDs with ones from that list:

```console
python .\debloat.py .\backups\original.bin --restore .\out\edited.bin --show 29,30
python .\debloat.py .\out\restored.bin --list
```

### Apply the selected apps to the phone

If the phone still has the shortened menu, keep all three files and follow
the [partial restore guide](docs/DUMPING.md#6-restore-selected-apps).
With the phone off and disconnected, run:

```console
python .\flash.py .\backups\original.bin .\out\edited.bin --restore-partial .\out\restored.bin
```

Check the names and type `RESTORE`. When prompted, hold `*` while connecting
USB until reading begins. Wait for verification before disconnecting.
Unselected apps stay hidden. The separate `flash.py --restore` option
restores the entire original menu.

## Put the edited menu back on the phone

Follow [step 4 of the transfer guide](docs/DUMPING.md#4-write-the-menu-and-verify-it)
with the same phone and the fresh backup used for this edit.

After installing the writer dependencies in step 4, run:

```console
python .\flash.py .\backups\original.bin .\out\edited.bin
```

Keep the phone off and disconnected until you confirm with `WRITE`.
When prompted, hold the asterisk key (`*`) while connecting USB. Release
it when reading begins. Wait for verification to finish before unplugging.

On one TA-1684, the owner confirmed that six games disappeared and Snake remained visible. The current editor reproduces that image
byte for byte with `--hide 29,30,31,32,33,34`.

## Restore the original menu

You can undo the edit after using the phone. Keep **both files from the
original edit** and pass them in the same order as before. A new dump taken
after editing cannot replace the original backup.

```console
python .\flash.py --restore .\backups\original.bin .\out\edited.bin
```

Review the apps, type `RESTORE` and follow the
[restore instructions](docs/DUMPING.md#5-restore-the-original-menu).
This restores the menu only. The writer preserves current data outside the
two menu sectors and refuses unexpected changes inside them.

## Development

See [AGENTS.md](AGENTS.md) for the code layout and tests. The workflow
draws on [nokia105-emu's dumping guide](https://github.com/rohit746/nokia105-emu/blob/main/docs/DUMPING.md).
That repository targets a different Nokia 105 variant but it still works for the one described here.

## Legal

This project contains no firmware or code from Nokia, HMD Global or UNISOC. It was written by observing how the phone behaves. Nokia is a trademark of Nokia Corporation; this project is not affiliated with or endorsed by Nokia, HMD Global or UNISOC.
