# Nokia105-Debloater

Hide apps on a **Nokia 105 (2024), TA-1684, firmware 21.04.17.00**.
The editor reads the menu order from your own 4 MiB flash dump and saves
a new image. Hidden apps stay installed. No firmware is included.

This guide uses **64-bit Windows and PowerShell**. The editor works offline.
[Spreadtrum Flash](https://github.com/ilyakurdyukov/spreadtrum_flash)
handles the USB backup separately. If you already have a complete dump, put
it in `backups\original.bin` after step 1 and skip to step 5.

**Before you start**, check the model under the battery. Do not use these
commands on another variant. Writing the wrong image or losing power during
a write can leave the phone unable to boot. Keep a second copy of the
original somewhere private. Dumps can contain contacts, messages and device
identifiers. Never upload them to GitHub or send them to an agent.

## 1. Download the editor

1. Install [Python for Windows](https://www.python.org/downloads/windows/)
   (3.11 or later). Make sure the `python` command works in a new terminal.
   Only the optional USB writer in step 6A requires a Python package.
2. [Download the build_simple ZIP](https://github.com/a-l-v-a-r-o/Nokia105-Debloater/archive/refs/heads/build_simple.zip)
   and extract it to a local folder. Open the folder containing `debloat.py`
   in File Explorer, type `powershell` in the address bar and press Enter.
3. Run these commands. Stay in this folder for the entire guide.

```powershell
python --version
python .\debloat.py --help
New-Item -ItemType Directory -Force backups, out, tools
```

| Path relative to this folder | Contents |
| --- | --- |
| `tools\` | External USB tools and loader |
| `backups\original.bin` | First full read from the phone |
| `backups\check.bin` | Second read for comparison |
| `backups\original-mod.bin` | Default output of the interactive editor |
| `out\edited.bin` | Edited image when using the explicit output path below |

## 2. Install the dumper

From [Spreadtrum Flash 1.20260403](https://github.com/ilyakurdyukov/spreadtrum_flash/releases/tag/1.20260403),
download **spd_dump64.zip** and **nor_fdl1.bin** from the same release.
Extract the ZIP into `tools` and place the loader there too. No installer
is needed. Check that the files are directly inside `tools`:

```powershell
Get-Item .\tools\spd_dump.exe, .\tools\libusb-1.0.dll, .\tools\nor_fdl1.bin
```

If any file is missing, check for a nested folder. Use the NOR loader for
SC6531E. The T117 loader is for a different chipset.

## 3. Install WinUSB with Zadig

1. Charge the phone, switch it off and unplug it. Use a USB **data** cable.
   Disconnect other Spreadtrum devices.
2. Download [Zadig](https://zadig.akeo.ie/), run it as administrator and
   select **Options → List All Devices**.
3. Remove the battery for ten seconds, put it back and leave the phone off.
   Hold the **asterisk (\*)** key while plugging the phone into the PC.
   Keep holding it until the boot device appears.
4. In Zadig, check that the USB ID is **1782:4D00**. If it disappears,
   repeat step 3. Stop if the ID differs. Replacing another device's
   driver can disable it.
5. Select **WinUSB** as the target driver and click **Install Driver** or
   **Replace Driver**. Skip this if WinUSB is already active. After
   installation, unplug the phone and close Zadig.

## 4. Read the phone twice

These two independent reads are an extra check. The prototype performed its
pre-write comparison within one USB session (see step 6).

Run the following block once to define a PowerShell function for this
session. It refuses to overwrite a previous dump.

```powershell
function Read-NokiaImage([string]$Path) {
    if (Test-Path -LiteralPath $Path) { throw "File already exists: $Path" }
    .\tools\spd_dump.exe --wait 60 end_data 0 fdl .\tools\nor_fdl1.bin 0x40004000 read_flash 0x80000003 0 0x400000 $Path
    if ($LASTEXITCODE -ne 0 -or (Get-Item -LiteralPath $Path).Length -ne 4194304) {
        throw "Incomplete read. Do not use this file."
    }
}
```

Run the first command, then connect the powered-off phone while holding
**\*** as in step 3. Release the key once the transfer starts. Wait for
PowerShell to return before unplugging.

```powershell
Read-NokiaImage .\backups\original.bin
```

Unplug, reseat the battery and repeat with the second command. Do not
boot the phone normally between reads.

```powershell
Read-NokiaImage .\backups\check.bin
```

Disconnect after the read. Compare both SHA-256 hashes.

```powershell
Get-FileHash .\backups\original.bin, .\backups\check.bin
```

**Stop if either read failed or the hashes differ.** For `ver expected`
or a timeout, check the cable and driver, reset the battery and repeat
the connection sequence. Move failed files aside before retrying.
Keep an independent backup of the matching original.

## 5. Choose apps and save the edited firmware

List the menu first. The CLI currently prints Spanish labels and prompts.

```powershell
python .\debloat.py .\backups\original.bin --listar
```

Use the **ID next to the app name**, even if another phone displays the
same apps in a different order. The editor recognizes ten apps and seven
games. Unknown entries such as IDs 10 and 11 are preserved. Leave at least
one recognized app visible. Hiding `Ajustes` removes Settings from the menu.

Run the interactive editor with an explicit destination:

```powershell
python .\debloat.py .\backups\original.bin -o .\out\edited.bin
```

Enter comma-separated IDs, for example `33,30` for Racing Attack and
Blackjack if listed. Press Enter without IDs to cancel. Review the names
and destination, then type **s** (Spanish for yes) and press Enter to save.
Without `-o`, the editor puts `original-mod.bin` **beside the input file**
in `backups`. It refuses to overwrite an existing file.

For scripts and agents, use this **instead of** the interactive command.
It saves immediately without confirmation. Only use IDs requested by the user.

```powershell
python .\debloat.py .\backups\original.bin --ocultar 33,30 -o .\out\edited.bin
```

Check the saved menu. Confirm that only the requested apps disappeared
and the others kept their order. To change the selection, start from the
original again and choose a new output name.

```powershell
python .\debloat.py .\out\edited.bin --listar
```

## 6. Write the menu to the same phone (optional)

**Choose one method only.** Option A checks the connected phone before
writing. Option B uses the external dumper directly and has fewer checks.
The original Python prototype worked on one TA-1684. Neither the new
standalone writer nor the direct command has been tested on hardware.

If you started with an existing file, first complete steps 2–5 with fresh
backups from this phone. Do not boot the phone normally between the backup
and the write. Keep the battery charged, prevent sleep on the PC and use
a stable cable. Never erase the flash or use another phone's dump.
Agents must have explicit permission from the owner before writing.

Start with the phone **disconnected**. Check the two files offline:

```powershell
python .\flash_firmware.py .\backups\original.bin .\out\edited.bin
```

Check the app names and hashes. The tool reconstructs the edit from the
original and rejects any other change. Without a flag it never opens USB.
If any check fails, stop. The examples assume you used the explicit
`-o` path in step 5.

### Option A — Python writer (recommended)

Use 64-bit Python on Windows. Keep the DLL and loader from step 2 in
`tools`. Install [PyUSB](https://github.com/pyusb/pyusb) and download the
[pinned SPD Dump GUI protocol module](https://github.com/mabuie-test/spd_dump_gui/blob/5bcab63d1d3292ec831646941a5b903c04a77286/spd_protocol.py)
once. You do not need to launch the GUI.

```powershell
python -m pip install pyusb==1.3.1
if (!(Test-Path .\tools\spd_protocol.py)) {
    Invoke-WebRequest -UseBasicParsing -Uri 'https://raw.githubusercontent.com/mabuie-test/spd_dump_gui/5bcab63d1d3292ec831646941a5b903c04a77286/spd_protocol.py' -OutFile .\tools\spd_protocol.py
}
```

The writer verifies the protocol module, loader and DLL against the
versions used by the prototype. If a hash differs, check your downloads.

**Optional USB comparison.** This loads the NOR loader into RAM and reads
the phone twice without writing flash. Run the command, then hold **\***
and plug in the powered-off phone when prompted. Release the key once
reading starts. After the command exits, unplug and reseat the battery.

```powershell
python .\flash_firmware.py .\backups\original.bin .\out\edited.bin --check-device
```

**Apply the edit.** Start disconnected. Run the following command and
review the app names. Type `WRITE` to confirm. When prompted, hold **\***
and connect the powered-off phone within 60 seconds.

```powershell
python .\flash_firmware.py .\backups\original.bin .\out\edited.bin --write
```

The writer checks the chip ID and repeats both full reads in the same
session. If the phone already matches the target, it skips writing. If
either read differs from the original otherwise, it stops. Make a new
backup and regenerate the edit if the phone has changed since step 4.

Each changed menu sector is verified immediately. Wait for
`Verified all 4 MiB against the edited image.` and for the process to exit.
Verification happens in memory. Skip option B and continue to step 7.

### Option B — Direct spd_dump commands (experimental)

This method uses the [external command-line tool](https://github.com/ilyakurdyukov/spreadtrum_flash/blob/master/spd_dump.c)
from step 2. It does **not** check the live chip ID against the tested ID,
compare the phone in the same session before writing, or verify each sector
separately. Use option A if you need those checks.

Take one last independent read with the function from step 4. Connect
while holding **\***, then unplug after the read and reseat the battery.
Keep the phone off. Do not switch phones or cables.

```powershell
Read-NokiaImage .\backups\before-write.bin
```

Run the entire block together. It checks all three backups and the edit,
then asks for confirmation. After typing `WRITE`, connect while holding
**\*** when the dumper starts waiting. Keep the cable connected until the
full readback has finished.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $original = '.\backups\original.bin'
    $edited = '.\out\edited.bin'
    $readback = '.\out\readback.bin'
    if (Test-Path $readback) { throw 'Readback file already exists.' }
    $hash = (Get-FileHash $original).Hash
    foreach ($copy in '.\backups\check.bin', '.\backups\before-write.bin') {
        if ((Get-FileHash $copy).Hash -ne $hash) { throw 'Backups differ. Stop.' }
    }
    python .\flash_firmware.py $original $edited
    if ($LASTEXITCODE -ne 0) { throw 'Invalid edit. Stop.' }
    $targetHash = (Get-FileHash $edited).Hash
    if ((Read-Host 'Type WRITE to update this phone') -cne 'WRITE') { return }
    .\tools\spd_dump.exe --wait 60 end_data 0 fdl .\tools\nor_fdl1.bin 0x40004000 end_data 1 `
        write_data fw+0x3B1000 0x3B1000 0x1000 $edited `
        write_data fw+0x3D8000 0x3D8000 0x1000 $edited `
        read_flash 0x80000003 0 0x400000 $readback
    if ($LASTEXITCODE -ne 0 -or (Get-FileHash $readback).Hash -ne $targetHash) {
        throw 'Write or verification failed. Stop and keep all files.'
    }
    Write-Output 'Verified. The full readback matches the edited image.'
}
```

## 7. Check the result

After successful verification, unplug the phone, reseat the battery, power
on and check the menu. If a write starts and fails, preserve the files and
terminal output. Do not retry blindly, switch methods or use a partial dump.
This release has no recovery mode. Matching bytes alone cannot guarantee
that the phone will boot.

## Hardware test record (original prototype)

1. The prototype checked the SHA-256 of the original 4 MiB dump against
   the known backup for that phone. It also checked the expected menu
   layout. The test removed IDs 29–34 and kept Snake (28).
2. The local script `menu_snake.py` rebuilt the active order, grid, count
   and default menu, adjusted the four checksums and saved
   `TA1684-con-Snake.bin`. It also compared a separate build without any
   games against the image used in the emulator.
3. The prototype's write mode was `python menu_snake.py --aplicar`.
   Its USB adapter in `restaurar.py` used [PyUSB](https://github.com/pyusb/pyusb),
   libusb and the [SPD Dump GUI protocol module](https://github.com/mabuie-test/spd_dump_gui/blob/5bcab63d1d3292ec831646941a5b903c04a77286/spd_protocol.py).
   For a fresh connection it loaded the NOR loader and checked chip ID
   `0x65620001`. It could also reuse an open session with
   `--sesion-abierta`. The test notes do not identify which mode was used.
4. Before writing, the prototype read the entire flash twice. Both reads
   had to match each other and the expected original. If the target was
   already present, it skipped writing.
5. The prototype called `write_flash` for each changed 4 KiB sector and
   immediately read that sector back for a byte-by-byte comparison.

   | Offset in the dump | Contents |
   | --- | --- |
   | `0x3B1000` | Active order, grid and visible count |
   | `0x3D8000` | Default menu |

6. Before closing the USB session, the prototype read all 4 MiB again
   and compared them with the edited image. The owner then confirmed on
   the phone that Snake remained visible and the six other games were gone.

### What else has been checked?

| Check | Evidence and limits |
| --- | --- |
| USB backup | A full physical backup matched the original byte for byte. The original reader checked the loader hash and file length and used a timestamped filename. Step 4 uses a different PowerShell wrapper and two separate connections. That exact sequence has not been tested end to end. |
| Offline editor | On the original dump, selecting IDs 29–34 in the current editor reproduces the prototype image byte for byte. Only the two sectors above differ from the original. |
| Emulator | Removing IDs 28–34 reproduces the separate emulator image byte for byte. The physical test kept Snake. |
| Later USB backup | Both menu sectors still matched the edited image. Eleven other sectors differed. The cause was not established. A later dump cannot substitute for the immediate full readback after writing. |
| Other selections and recovery | Automated tests cover reordered menus and invalid input. Other app selections, restoring the original, interrupted writes and a second handset have not been verified on hardware. |

## Development

See [AGENTS.md](AGENTS.md) for the code layout and tests. The workflow
draws on [nokia105-emu's dumping guide](https://github.com/rohit746/nokia105-emu/blob/main/docs/DUMPING.md).
That emulator targets a different Nokia 105 variant.

## Legal

This project contains no firmware or code from Nokia, HMD Global or UNISOC. It was written by observing how the phone's firmware uses its hardware. Nokia is a trademark of Nokia Corporation; this project is not affiliated with or endorsed by Nokia, HMD Global or UNISOC.
