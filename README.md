# Nokia105-Debloater

Hide unwanted apps on a **Nokia 105 (2024), TA-1684, firmware 21.04.17.00**.
The editor reads the menu order from your own 4 MiB flash dump and saves
a new image. Hidden apps stay installed. No firmware is included.

The editor works entirely offline. Use [spd_dump](https://github.com/ilyakurdyukov/spreadtrum_flash)
for backups and `flash.py` to write the edited menu. See [Dumping and writing firmware](docs/DUMPING.md)
for Windows drivers, the boot key and both transfer commands.

## Getting started

1. Install [Python for Windows](https://www.python.org/downloads/windows/)
   (3.11 or later). Make sure the `python` command works in a new terminal.
   The offline editor needs no extra packages. The USB writer requires PyUSB.
2. Choose **Code → Download ZIP** and extract it to a local folder.
   Open the folder containing `debloat.py` and `flash.py` in File Explorer.
   Open **Command Prompt (CMD)** or **PowerShell** in the same folder.
4. Run these checks in either terminal. All Python examples below work in both.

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

## Get your firmware

Follow [steps 1 to 3 of the dumping guide](docs/DUMPING.md) to save a fresh
4 MiB dump. Keep these files private. They may contain contacts and messages.

| Step | File |
| --- | --- |
| Read the phone | `backups\current.bin` |
| Read again while `current.bin` exists | The dumping guide archives the previous dump as `backups\previous-edited-HHmmss-DDMMYYYY.bin` after a successful read. |
| Edit the menu | `out\edited.bin` |
| First verified write | `backups\current.bin` becomes `backups\original.bin` automatically. |

Keep `original.bin` for future restores. Later writes preserve it and rename
the latest dump to a dated `backups\previous-*.bin`. Use a separate project
folder for each phone.

## Choose apps and save the edited firmware

Start in the project folder. List the apps on your phone:

```console
python .\debloat.py .\backups\current.bin --list
```

Choose apps by **ID**. The order can differ between phones. Run the editor:

```console
python .\debloat.py .\backups\current.bin
```

Enter the IDs to hide, separated by commas. Review the names and press
**y** to save or Enter to cancel. Add `--lang es` for Spanish. Unknown
entries stay in the menu. Leave at least one recognized app visible.

For example, to hide the six games below and keep Snake, use this command
instead of the interactive editor. It saves immediately. Check that all
six IDs appear in your list first.

```console
python .\debloat.py .\backups\current.bin --hide 29,30,31,32,33,34
```

The commands above create **`out\edited.bin`** and leave the input untouched.
If `edited.bin` already exists, the editor automatically saves the previous
version in the same folder as `previous-edited-YYYYMMDD-HHMMSS-ffffff.bin`.
Cancelling leaves the previous file untouched. Verify the new result:

```console
python .\debloat.py .\out\edited.bin --list
```

## Put the edited menu back on the phone

Follow [step 4 of the transfer guide](docs/DUMPING.md#4-write-the-menu-and-verify-it)
to install the dependencies and write the menu.

```console
python .\flash.py .\backups\current.bin .\out\edited.bin
```

Review the changes and type `WRITE` with the phone off and disconnected.
Hold `*` while connecting USB until reading begins. Keep the cable connected
through verification. If the phone has changed, take a fresh dump and edit it again.

After verification, `flash.py` prints the backup path. If it skips the write,
you cancel or verification fails, `current.bin` stays in place.

## Optional: restore hidden apps

Restoration is available only when the original menu has **more entries**
than the current menu and the two menus are compatible. With an equal or
shorter original list, you can still hide apps from the current menu.

```console
python .\debloat.py .\backups\current.bin --original .\backups\original.bin
```

Enter IDs to toggle visibility. `[x]` means visible and `[ ]` means hidden.
For a non-interactive edit, add `--show 29,30` to restore selected apps,
or `--restore-all` to restore all missing apps. If a new `out\edited.bin`
was created, use the same write command above. See [restore details](docs/DUMPING.md#5-optional-restore-hidden-apps).

## Development

**Next features:**
 - Better designed Interface to facilitate usage
 - Better file management

See [AGENTS.md](AGENTS.md) for the code layout and tests. The workflow
draws on [nokia105-emu's dumping guide](https://github.com/rohit746/nokia105-emu/blob/main/docs/DUMPING.md).
That repository targets a different Nokia 105 variant but it still works for the one described here.

## Legal

This project contains no firmware or code from Nokia, HMD Global or UNISOC. It was written by observing how the phone behaves. Nokia is a trademark of Nokia Corporation; this project is not affiliated with or endorsed by Nokia, HMD Global or UNISOC.
