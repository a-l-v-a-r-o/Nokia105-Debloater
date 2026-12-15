# Nokia105-Debloater

Hide apps on a **Nokia 105 (2024), TA-1684, firmware 21.04.17.00**.
The editor reads the menu order from your own 4 MiB flash dump and saves
a new image. Hidden apps stay installed. No firmware is included.

This guide uses **64-bit Windows and PowerShell**. The editor works offline.
[Spreadtrum Flash](https://github.com/ilyakurdyukov/spreadtrum_flash)
handles USB transfers separately. If you already have a complete dump, put
it in `backups\original.bin` after step 1 and skip to step 5.

**Before you start**, check the model under the battery. Do not use these
commands on another variant. Writing the wrong image or losing power during
a write can leave the phone unable to boot. Keep a second copy of the
original somewhere private. Dumps can contain contacts, messages and device
identifiers. Never upload them to GitHub or send them to an agent.

## 1. Download the editor

1. Install [Python for Windows](https://www.python.org/downloads/windows/)
   (3.11 or later). Make sure the `python` command works in a new terminal.
   No Python packages are needed.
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
| `out\readback.bin` | Full read after writing |

## 2. Install the dumper

From [Spreadtrum Flash releases](https://github.com/ilyakurdyukov/spreadtrum_flash/releases),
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
boot the phone normally between reads or before writing.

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

## 6. Write the edited menu back to the same phone (experimental)

**This is a separate hardware operation.** The two-sector approach was
tested on one TA-1684 using a prototype. The exact
[`spd_dump write_data` sequence](https://github.com/ilyakurdyukov/spreadtrum_flash/blob/master/spd_dump.c)
below has not been tested on hardware. If you need a hardware-verified
procedure, stop here. Agents should stop after step 5 unless the owner
explicitly requests a device write.

Use only the same phone and a fresh pair of matching dumps from step 4.
If you started with an existing file, first perform steps 2–4 in a fresh
folder and regenerate the edit from those reads. Keep the battery charged
and prevent the PC from sleeping. Do not erase the flash or write a full
image. Only two 4 KiB sectors contain the menu changes for this profile.

With the phone unplugged, paste the **entire block** into PowerShell.
It checks both backups and reconstructs the expected edit before starting
the external writer. When prompted, type `WRITE` only if you intend to
modify the phone. Once the tool is waiting, connect it while holding **\***.
Leave the cable connected through the final read.

```powershell
& {
    $original = '.\backups\original.bin'
    $edited = '.\out\edited.bin'
    $readback = '.\out\readback.bin'
    if (Test-Path $readback) { throw 'Readback file already exists.' }
    if ((Get-FileHash $original).Hash -ne (Get-FileHash .\backups\check.bin).Hash) {
        throw 'Backups differ. Stop.'
    }
    python -c "from pathlib import Path; from debloat import menus, patch; import sys; a,b=[Path(p).read_bytes() for p in sys.argv[1:]]; hidden=set(menus(a)[0])-set(menus(b)[0]); sys.exit(0 if patch(a,hidden)==b else 1)" $original $edited
    if ($LASTEXITCODE -ne 0) { throw 'Unexpected changes. Stop.' }
    if ((Read-Host 'Type WRITE to update this phone') -cne 'WRITE') { return }
    .\tools\spd_dump.exe --wait 60 end_data 0 fdl .\tools\nor_fdl1.bin 0x40004000 end_data 1 `
        write_data fw+0x3B1000 0x3B1000 0x1000 $edited `
        write_data fw+0x3D8000 0x3D8000 0x1000 $edited `
        read_flash 0x80000003 0 0x400000 $readback
    if ($LASTEXITCODE -ne 0 -or (Get-FileHash $readback).Hash -ne (Get-FileHash $edited).Hash) {
        throw 'Write or verification failed. Stop and keep all files.'
    }
    Write-Output 'Verified. The full readback matches the edited image.'
}
```

Only after verification succeeds, disconnect, reseat the battery, power on
and check the menu. If the write fails or the readback differs, preserve
the original, the readback and the tool log. Do not retry blindly or flash
another phone's backup. A matching readback verifies the bytes, but does
not guarantee the phone will boot.

## Development

See [AGENTS.md](AGENTS.md) for the code layout and tests. The workflow
draws on [nokia105-emu's dumping guide](https://github.com/rohit746/nokia105-emu/blob/main/docs/DUMPING.md).
That emulator targets a different Nokia 105 variant.

## Legal

This project contains no firmware or code from Nokia, HMD Global or UNISOC. It was written by observing how the phone's firmware uses its hardware. Nokia is a trademark of Nokia Corporation; this project is not affiliated with or endorsed by Nokia, HMD Global or UNISOC.
