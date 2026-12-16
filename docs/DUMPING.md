# Dumping and writing firmware

> [!WARNING]
> **Hold the asterisk key (`*`) until data transfer starts.** Press it before
> plugging in the powered-off phone. Keep holding it after Windows detects
> the device. For `flash.py`, release it when you see `Reading the full flash twice.`

**Nokia 105 (2024) · TA-1684 · firmware `21.04.17.00` · 64-bit Windows**

[Setup](#1-install-the-dumper) · [Read](#3-read-the-flash) · [Write](#4-write-the-menu-and-verify-it) · [Restore](#5-optional-restore-hidden-apps) · [Troubleshooting](#troubleshooting)

Check the model under the battery. Use a charged battery, a USB data cable
and a separate [project folder](../README.md#getting-started) for each phone.
Keep dumps private. They can contain messages, contacts and device identifiers.

| What you want to do | Where to start |
| --- | --- |
| Connect this phone for the first time | Install the tools and driver in steps 1 and 2. |
| Read the phone again | Start at [step 3](#3-read-the-flash). |
| Edit an existing 4 MiB dump offline | [Choose apps in the editor](../README.md#choose-apps-and-save-the-edited-firmware). |
| Write a new edit from a fresh dump | Start at [step 4](#4-write-the-menu-and-verify-it). |

## 1. Install the dumper

Download **spd_dump64.zip** and **nor_fdl1.bin** from
[Spreadtrum Flash 1.20260403](https://github.com/ilyakurdyukov/spreadtrum_flash/releases/tag/1.20260403).
Extract the ZIP into `tools` and place the NOR loader beside the executable.
Use the SC6531E loader. The T117 release is for a different chipset.

Check the folder layout before connecting the phone.

```text
tools/
├── spd_dump.exe
├── libusb-1.0.dll
└── nor_fdl1.bin
```

<details>
<summary>Check the three files from your terminal</summary>

Run the command for your shell in the folder containing `debloat.py`.
If a file is missing, check whether the ZIP created a nested directory.

**CMD**

```bat
dir .\tools\spd_dump.exe .\tools\libusb-1.0.dll .\tools\nor_fdl1.bin
```

**PowerShell**

```powershell
Get-Item .\tools\spd_dump.exe, .\tools\libusb-1.0.dll, .\tools\nor_fdl1.bin
```

</details>

## 2. Install WinUSB with Zadig

Skip this step if WinUSB is already active for USB ID `1782:4D00`.

1. Disconnect other Spreadtrum devices. Switch off the Nokia, unplug it,
   remove the battery for ten seconds and put it back. Leave the phone off.
2. Run [Zadig](https://zadig.akeo.ie/) as administrator. Select
   **Options → List All Devices**.
3. Hold `*` and plug the phone into the PC. For this driver setup only,
   release the key when the boot device appears. If it disappears, repeat
   the battery and connection steps.
4. Check the USB ID before selecting **WinUSB**. Click **Install Driver**
   or **Replace Driver**. Once installation finishes, unplug the phone
   and close Zadig.

> [!CAUTION]
> Proceed only if Zadig shows **1782:4D00**. Replacing the driver for a
> different device can disable that device.

## 3. Read the flash

The following PowerShell block saves the phone's 4 MiB flash to
**`backups\current.bin`**. The editor needs only this file. You can skip the
boot ROM and unpacking steps in the [nokia105-emu guide](https://github.com/rohit746/nokia105-emu/blob/main/docs/DUMPING.md),
which targets the TA-1423.

**Using CMD?** Run this once to start PowerShell in the same folder.
Skip it if you already see a `PS` prompt. Type `exit` afterwards to return to CMD.

```bat
powershell.exe -NoProfile
```

1. Start with the phone off and disconnected. Remove the battery for ten
   seconds and reinsert it. Leave the phone off.
2. Paste the entire block below into PowerShell and run it.
3. When the dumper is waiting, hold `*` and plug in the USB cable.
   Release the key once the transfer starts.
4. Wait for the SHA-256 hash and the PowerShell prompt before unplugging.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $folder = (Resolve-Path .\backups).Path
    $current = Join-Path $folder 'current.bin'
    $temp = Join-Path $folder "dump-$([guid]::NewGuid()).partial"
    .\tools\spd_dump.exe --wait 600 end_data 0 fdl .\tools\nor_fdl1.bin 0x40004000 read_flash 0x80000003 0 0x400000 $temp
    if ($LASTEXITCODE -ne 0 -or (Get-Item -LiteralPath $temp).Length -ne 4194304) {
        throw "Incomplete dump. Do not use $temp"
    }
    if (Test-Path -LiteralPath $current -PathType Leaf) {
        $archive = Join-Path $folder "previous-edited-$(Get-Date -Format HHmmss-ddMMyyyy).bin"
        if (Test-Path -LiteralPath $archive) { throw "Archive exists. New dump kept at $temp" }
        [IO.File]::Replace($temp, $current, $archive)
        Write-Output "Previous dump: $archive"
    } else {
        [IO.File]::Move($temp, $current)
    }
    Get-FileHash -LiteralPath $current
}
```

### Check the dump and edit the menu

The block checks the exit code and requires exactly **4,194,304 bytes**.
After a successful read, any previous `current.bin` becomes
`backups\previous-edited-HHmmss-DDMMYYYY.bin`. An incomplete read leaves
the previous dump in place. Never use a `.partial` file.

Keep the phone off. Save a private copy of the first unmodified dump.
Run these commands one at a time to inspect the menu, choose the apps
to hide and check the new image:

```console
python .\debloat.py .\backups\current.bin --list
python .\debloat.py .\backups\current.bin
python .\debloat.py .\out\edited.bin --list
```

Check that the editor reported `File saved and verified.` and only the
selected apps disappeared. A cancelled edit can leave an older
`out\edited.bin` in place. See [the editor walkthrough](../README.md#choose-apps-and-save-the-edited-firmware)
for examples and [backup locations](../README.md#where-your-files-go).

## 4. Write the menu and verify it

> [!WARNING]
> A wrong image or an interrupted write can prevent the phone from booting.
> Use the same phone, its fresh dump and the edit made from that dump.
> If the phone has booted since the read, repeat step 3 and regenerate the
> edit. Agents need the owner's explicit permission before writing.

### Install the writer dependencies once

Use 64-bit Python 3.11 or later. Keep the loader and DLL from step 1.
Run this in PowerShell to install PyUSB and download the
[pinned protocol module](https://github.com/mabuie-test/spd_dump_gui/blob/5bcab63d1d3292ec831646941a5b903c04a77286/spd_protocol.py)
into `tools`. The writer checks the SHA-256 hashes of the module, DLL and loader.

```powershell
python -m pip install pyusb==1.3.1
if (!(Test-Path .\tools\spd_protocol.py)) {
    Invoke-WebRequest -UseBasicParsing -Uri 'https://raw.githubusercontent.com/mabuie-test/spd_dump_gui/5bcab63d1d3292ec831646941a5b903c04a77286/spd_protocol.py' -OutFile .\tools\spd_protocol.py
}
```

### Apply the edit

1. Unplug the powered-off phone, remove the battery for ten seconds and
   reinsert it. Leave the phone off and disconnected.
2. Run the command below in CMD or PowerShell. The **first** file is the
   current phone dump. The **second** is the edited image.

```console
python .\flash.py .\backups\current.bin .\out\edited.bin
```

3. Review the app names. Type `WRITE` and press Enter to confirm.
   Any other response cancels before USB access.
4. When prompted, hold `*` and connect the phone within 60 seconds.
   Release the key when the full flash reads start.
5. Keep the cable connected until the program exits.

### Confirm the result

The writer checks the chip ID and reads the phone twice. Both reads must
match the fresh dump before writing. It verifies each changed 4 KiB menu
sector immediately, then compares the full image in memory.

| Terminal message | What to do |
| --- | --- |
| `Verified all 4 MiB against the expected image.` | Wait for the backup path and program exit. Unplug, reseat the battery and check the menu. |
| `Already at the requested menu. No sectors written.` | The phone already matches the edit. The dump stays in place. |
| `Phone write verified. Backup archival failed` | The phone write succeeded. Preserve `current.bin` and resolve the local file error without flashing again. |

After the first verified write, `backups\current.bin` becomes
`backups\original.bin`. Keep that file. Later writes preserve it and archive
the latest dump as `backups\previous-*.bin`. Skipped, cancelled or failed
writes leave the dump in place.

The original prototype was tested on one physical TA-1684. The standalone
writer and restore workflow have been tested with simulated hardware.

## 5. Optional: restore hidden apps

Read the phone again using step 3. Use the fresh dump of the shortened
menu and the unmodified backup from the same phone. The original menu
must be longer and compatible. For example, 19 original entries and
13 current entries leave six apps available to restore.

[Choose individual apps](../README.md#optional-restore-hidden-apps) or
restore all missing apps with this command, which saves immediately:

```console
python .\debloat.py .\backups\current.bin --original .\backups\original.bin --restore-all
```

For individual IDs, replace `--restore-all` with `--show 29,30` if those
apps are missing. If no file was created, stop. Otherwise, check the new
menu and follow [step 4](#4-write-the-menu-and-verify-it).

## Troubleshooting

| Symptom | Next step |
| --- | --- |
| No phone detected or `ver expected` before transfer | Check the data cable and WinUSB. Reseat the battery, start the command first and hold `*` through connection. |
| Incomplete dump | Keep the old dump. Repeat step 3 and wait for the full read to finish. |
| Unexpected loader, DLL or module | Check the versions and paths in steps 1 and 4. |
| Phone differs from the current dump | Take a fresh dump and regenerate the edit. |
| Unexpected chip ID, inconsistent reads or failed verification | Stop. Preserve the files and terminal output. Never force a write or erase the flash. |

## Optional fallback if flash.py cannot connect

> [!CAUTION]
> **Use at your own risk.** Only consider this if the primary method
> failed before any write. Never bypass a failed image, chip or device
> comparison. This alternative skips the two live backup comparisons and
> verifies the full image only after writing. The exact command has not
> been tested on hardware.

<details>
<summary>Show the direct spd_dump procedure for the TA-1684</summary>

The [spd_dump implementation](https://github.com/ilyakurdyukov/spreadtrum_flash/blob/master/spd_dump.c)
takes a destination address, source offset, length and filename for
`write_data`. The block writes the active and default menu sectors
(4 KiB each), then saves a full readback to `out\readback.bin`.

1. Move any previous readback aside. Unplug the powered-off phone,
   remove the battery for ten seconds and reinsert it. Leave the phone off.
2. Run the entire PowerShell block with the phone disconnected. Review
   both menus. Type `WRITE` to confirm.
3. When the dumper starts waiting, hold `*` and plug in the phone.
   Release the key when the transfer starts.
4. Keep the cable connected through both writes and the full readback.
   Wait for the PowerShell prompt.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $current = '.\backups\current.bin'
    $edited = '.\out\edited.bin'
    $readback = '.\out\readback.bin'
    if (Test-Path $readback) { throw 'Move the previous readback first.' }
    python .\debloat.py $current --list
    if ($LASTEXITCODE -ne 0) { throw 'Invalid current dump.' }
    $currentHash = (Get-FileHash $current).Hash
    python .\debloat.py $edited --list
    if ($LASTEXITCODE -ne 0) { throw 'Invalid edit.' }
    $targetHash = (Get-FileHash $edited).Hash
    if ((Read-Host 'Check both menus. Type WRITE to continue') -cne 'WRITE') { return }
    .\tools\spd_dump.exe --wait 600 end_data 0 fdl .\tools\nor_fdl1.bin 0x40004000 end_data 1 `
        write_data fw+0x3B1000 0x3B1000 0x1000 $edited `
        write_data fw+0x3D8000 0x3D8000 0x1000 $edited `
        read_flash 0x80000003 0 0x400000 $readback
    if ($LASTEXITCODE -ne 0 -or (Get-FileHash $readback).Hash -ne $targetHash) {
        throw 'Verification failed. Stop and keep all files.'
    }
    Write-Output 'Verified all 4 MiB.'
    if ((Get-FileHash $current).Hash -ne $currentHash) { throw 'Backup changed. Check files manually.' }
    $name = 'original.bin'
    if (Test-Path .\backups\original.bin) { $name = "previous-$(Get-Date -Format yyyyMMdd-HHmmss-ffffff).bin" }
    Rename-Item -LiteralPath $current -NewName $name
    Write-Output "Pre-write backup: backups\$name"
}
```

After successful verification, unplug, reseat the battery and check the
menu. If a write fails, preserve the original, readback and terminal output.
Do not retry blindly or erase the flash.

</details>
