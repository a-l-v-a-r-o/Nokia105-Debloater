```text
  _   _  ___  _  _____    _      _  ___  ____
 | \ | |/ _ \| |/ /_ _|  / \    / |/ _ \| ___|
 |  \| | | | | ' / | |  / _ \   | | | | |___ \
 | |\  | |_| | . \ | | / ___ \  | | |_| |___) |
 |_| \_|\___/|_|\_\___/_/   \_\ |_|\___/|____/

 D E B L O A T E R                         v0.5
 -------------------------------------------------

  .--------.    .--------.    .--------.    .--------.    .--------.
 /   ----   \  /          \  / o  []  o \  / +  ||  - \  /   ----   \
 | .------. |  | .------. |  | .--.  :: |  |----------|  |          |
 | |      | |  | | [] []| |  | |##|  [] |  |          |  |          |    0000: 4D 5A 90 00
 | |      | |  | | [] []| |  | '--'  :: |  |          |  |          |    0010: 02 00 00 00
 | '------' |  | '------' |  | :: .---. |  |          |  |          |    0020: 53 43 36 35
 |          |  |          |  | [] |###| |  |          |  |          |    0030: 33 31 45 00
 | - [ ] -  |  '----.-----'  | :: '---' |  |          |  |          |    0040: 54 41 2D 31
 | +     -  |       |        | .------. |  |          |  |          |    0050: 36 38 34 00
 | 1  2  3  |     .-+-.      | |      | |  |          |  |          |    0060: FF FF 00 00
 | 4  5  6  |     |:::|      | '------' |  |          |  |          |    0070: 00 01 00 00
 | 7  8  9  |     '---'      | [] :: [] |  |----------|  |          |
 | *  0  #  |                | o      o |  |          |  |          |
 '----------'                '----------'  '----------'  '----------'

 --------------------------------------------------------------------
 TA-1684  //  SC6531E  //  4 MiB NOR FLASH  //  PYTHON 3.11+
 --------------------------------------------------------------------
 > Take control of your Nokia._
```
# Nokia 105 Debloater

Hide preinstalled apps from the **Nokia 105 (2024)** menu. You can keep
Snake, hide the other six games, or choose individual apps by name. The
editor keeps the remaining apps in their original order. Hidden apps stay
installed, so hiding them does not free up storage.

**Supported device** · TA-1684 · firmware `21.04.17.00` · 4 MiB flash dump

[Get started](#getting-started) · [Edit the menu](#choose-apps-and-save-the-edited-firmware) · [USB guide](docs/DUMPING.md) · [Restore apps](#optional-restore-hidden-apps)

> [!IMPORTANT]
> Check the model under the battery. Other Nokia 105 variants are unsupported.
> No firmware is included. Use your own phone's dump and keep it private.
> It may contain contacts, messages and device identifiers.

## Getting started

1. Install [Python 3.11 or later](https://www.python.org/downloads/windows/).
   Use 64-bit Python on 64-bit Windows for the USB steps.
2. On GitHub, choose **Code → Download ZIP** and extract the archive.
   Open CMD or PowerShell in the folder containing `debloat.py` and `flash.py`.
3. Check Python and create the working folders. Use a separate folder for
   each phone.

**PowerShell**

```powershell
python --version
New-Item -ItemType Directory -Force backups, out, tools
```

**Command Prompt (CMD)**

```bat
python --version
if not exist backups mkdir backups
if not exist out mkdir out
if not exist tools mkdir tools
```

All Python commands below work in either terminal. The offline editor
uses only the Python standard library. Add `--lang es` to the editor or
inspector for Spanish. Run `python .\debloat.py --help` for all options.

### Get a fresh dump

Already have a complete **4 MiB (4,194,304 bytes)** dump? Place a copy at
`backups\current.bin`. Otherwise, follow [steps 1–3 of the USB guide](docs/DUMPING.md#1-install-the-dumper)
to install `spd_dump`, configure WinUSB with Zadig and read the phone.

Keep a private copy of the first unmodified dump. If you plan to write
the edit back immediately, leave the phone powered off after reading it.

## Choose apps and save the edited firmware

List the menu in the order stored on your phone:

```console
python .\debloat.py .\backups\current.bin --list
```

Use the **ID beside the app name**. For example, in this excerpt from a
TA-1684 dump, Snake comes before Settings even though its ID is higher.

```text
ID  Application
 8  Calendar
28  Snake
 9  Settings
17  Files
33  Racing Attack
30  Blackjack
32  Doodle Jump
29  Arrow Master
34  Crossy Road
31  Football Cup
10  [Unknown, kept]
11  [Unknown, kept]
```

### Pick apps interactively

```console
python .\debloat.py .\backups\current.bin
```

Enter comma-separated IDs. For example, `33,30` hides Racing Attack and
Blackjack. Review the names and destination, then type **y** to save or
press Enter to cancel. The editor preserves unidentified entries and
requires at least one recognized app to remain visible.

<details>
<summary>Example for scripts and agents · Hide six games and keep Snake</summary>

Use this command **instead of** the interactive edit. It saves immediately.
First check that IDs 29–34 appear in your list and match the games you
want to hide. Snake is ID 28.

```console
python .\debloat.py .\backups\current.bin --hide 29,30,31,32,33,34
```

</details>

### Check the result

The editor leaves `backups\current.bin` untouched and saves a new 4 MiB
image at **`out\edited.bin`**. Compare its menu with the first listing:

```console
python .\debloat.py .\out\edited.bin --list
```

Only the selected apps should be missing. If you cancel or the edit fails,
an older `edited.bin` may still be present. Check that the editor reported
`File saved and verified.` before using the output.

## Write the menu to the phone

> [!WARNING]
> An interrupted write can prevent the phone from booting. Use the same
> phone and fresh dump. If the phone has booted since the dump, read it
> again and regenerate the edit.

Follow [step 4 of the USB guide](docs/DUMPING.md#4-write-the-menu-and-verify-it)
to install PyUSB and the protocol module. With the phone off and unplugged,
run:

```console
python .\flash.py .\backups\current.bin .\out\edited.bin
```

1. Check the app names. Type `WRITE` and press Enter to confirm.
2. When prompted, hold the asterisk key (`*`) and connect the USB cable.
   **Keep holding it until the flash reads begin**, even if Windows already
   detects the phone.
3. Leave the cable connected through verification. Wait for
   `Verified all 4 MiB against the expected image.` and for the command to exit.
4. Unplug the phone, reseat the battery and check the menu.

The writer reads the phone twice, checks the current dump, and verifies
each changed 4 KiB menu sector before comparing the full image. If the
phone already matches the edit, it skips writing. If verification fails,
keep the files and terminal output. Avoid repeating the write blindly.

### Where your files go

| File | When it changes |
| --- | --- |
| `backups\current.bin` | Each successful dump replaces this working copy. The guide archives the previous one as `backups\previous-edited-*.bin`. |
| `out\edited.bin` | Each saved edit archives the previous output as `out\previous-edited-*.bin`. |
| `backups\original.bin` | After the first verified write, `flash.py` renames the pre-write dump to this file. Keep it for restoration. |
| `backups\previous-*.bin` | Later verified writes archive the pre-write dump here and preserve `original.bin`. |

A cancelled, skipped or failed write leaves `current.bin` in place.
For another edit, start with a fresh dump.

## Optional: restore hidden apps

Use a fresh dump of the phone with the shortened menu and the original
backup from the same phone. The original menu must have **more entries**
and be compatible with the current one.

```console
python .\debloat.py .\backups\current.bin --original .\backups\original.bin
```

Enter IDs to toggle visibility. An `[x]` marks a visible app and `[ ]` marks
a hidden one. The editor uses the original menu order and preserves current
data outside the menu records.

For a non-interactive edit, append `--show 29,30` to restore selected apps
or `--restore-all` to recover all missing apps. If no apps can be restored,
no new output is created. [Check the result](#check-the-result) before using
the [same write command](#write-the-menu-to-the-phone).

## Next features

- [ ] Let users select apps by name in an interactive checklist.
- [ ] Preview the final menu order before saving an edit.
- [ ] List archived backups by date and show which apps were visible in each one.
- [ ] Warn users if their original backup has changed since it was saved.

## Development

The original prototype was tested on one physical TA-1684. The standalone
writer and restoration workflow have been tested with simulated hardware.
The USB guide draws on [nokia105-emu](https://github.com/rohit746/nokia105-emu/blob/main/docs/DUMPING.md),
which targets the TA-1423.

Run the offline tests from the project folder:

```console
python -m unittest discover -s tests -v
```

See [AGENTS.md](AGENTS.md) for the code layout and firmware validation
rules.

## Legal

This project contains no firmware or code from Nokia, HMD Global or UNISOC. It was written by observing how the phone behaves. Nokia is a trademark of Nokia Corporation; this project is not affiliated with or endorsed by Nokia, HMD Global or UNISOC.
