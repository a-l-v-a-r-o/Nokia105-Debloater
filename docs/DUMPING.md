# Dumping and writing firmware

> [!WARNING]
> **Hold the asterisk key (`*`) until the firmware transfer starts.**
> For both reading and writing, press and hold `*` before connecting the
> powered-off phone to USB. Keep holding it even after Windows detects the
> phone. Release it only when the tool starts transferring data.

For **Nokia 105 TA-1684, firmware 21.04.17.00**, on 64-bit Windows.
Check the model under the battery. Start in the [project folder](../README.md#getting-started)
with CMD or PowerShell. Use a charged battery and a USB data cable.

The [nokia105-emu guide](https://github.com/rohit746/nokia105-emu/blob/main/docs/DUMPING.md)
describes the TA-1423. We use the same flash read command. The menu editor
only needs the 4 MiB flash image, so you can skip the boot ROM and unpacking.

## 1. Install the dumper

From [Spreadtrum Flash 1.20260403](https://github.com/ilyakurdyukov/spreadtrum_flash/releases/tag/1.20260403),
download **spd_dump64.zip** and **nor_fdl1.bin** from the same release.
Extract the ZIP into `tools` and place the loader there too. No installer
is needed. Check that the files are directly inside `tools`:

**CMD**

```bat
dir .\tools\spd_dump.exe .\tools\libusb-1.0.dll .\tools\nor_fdl1.bin
```

**PowerShell**

```powershell
Get-Item .\tools\spd_dump.exe, .\tools\libusb-1.0.dll, .\tools\nor_fdl1.bin
```

If any file is missing, check for a nested folder. Use the NOR loader for
SC6531E. The T117 loader is for a different chipset.

## 2. Install WinUSB with Zadig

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

## 3. Read the flash

**Starting from CMD?** Run this once in your project folder to open Windows
PowerShell in the same window and directory. The dump and fallback commands use PowerShell
for file checks and error handling. Skip this if you already see a `PS` prompt.

```bat
powershell.exe -NoProfile
```

Stay in PowerShell through step 4. Type `exit` afterwards to return to CMD.
You can run the Python editor in either shell.

Start with the phone unplugged. Run the block first, then connect while
holding **\*** as above.
Release the key when the transfer starts. Wait for the command to finish.

The block reads into a temporary file first. Once the dumper succeeds and
the file is exactly 4 MiB, the previous `backups\current.bin` is archived
as `backups\previous-edited-HHmmss-DDMMYYYY.bin`. The new dump takes its
place. A failed or incomplete read leaves the existing dump untouched.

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

If you see `ver expected`, unplug, reseat the battery and repeat the boot
sequence. Check WinUSB and the cable. Keep incomplete files separate.

Disconnect and keep the phone off. Leave `backups\current.bin` in place.
[Choose the apps to hide](../README.md#choose-apps-and-save-the-edited-firmware).
The editor saves `out\edited.bin` by default for this input path.
When you save another edit, the previous image is archived automatically
as `out\previous-edited-YYYYMMDD-HHMMSS-ffffff.bin`. Use the new
`out\edited.bin` for step 4.

## 4. Write the menu and verify it

**Writing the wrong data or interrupting power can prevent booting.**
Only use the same phone, with a fresh backup and the file just created by
the editor. If the phone has booted since the dump, start over with a new
dump. Agents need the owner's explicit permission before writing.

### Install the writer dependencies once

Use 64-bit Python on Windows. Keep WinUSB from step 2 and the loader
and DLL from step 1. In PowerShell, install PyUSB and download the
[protocol module used by the prototype](https://github.com/mabuie-test/spd_dump_gui/blob/5bcab63d1d3292ec831646941a5b903c04a77286/spd_protocol.py).

```powershell
python -m pip install pyusb==1.3.1
if (!(Test-Path .\tools\spd_protocol.py)) {
    Invoke-WebRequest -UseBasicParsing -Uri 'https://raw.githubusercontent.com/mabuie-test/spd_dump_gui/5bcab63d1d3292ec831646941a5b903c04a77286/spd_protocol.py' -OutFile .\tools\spd_protocol.py
}
```

The writer verifies all three files in `tools` against their expected
SHA-256 hashes. If a check fails, verify the versions and paths above.

### Apply the edit with flash.py

1. Unplug the powered-off phone, remove the battery for ten seconds and
   reinsert it. Leave the phone off.
2. Run the command below in CMD or PowerShell. Review the apps to hide and restore.
   Type `WRITE` and press Enter to confirm. Any other response cancels.
3. When prompted, hold `*` and plug in the phone within 60 seconds.
   Release the key once the full flash reads start.
4. Keep the cable connected until the program exits.

```console
python .\flash.py .\backups\current.bin .\out\edited.bin
```

The writer checks the chip ID and reads the phone twice. If both reads
already match the edited image, it skips writing. Otherwise both must match
the fresh current dump. The writer verifies each changed 4 KiB menu sector
immediately after writing, then compares all 4 MiB in memory.

After a verified write, `flash.py` automatically renames `backups\current.bin`
to `backups\original.bin`. If the original already exists, it keeps it and
uses a dated `previous-*.bin` for the latest backup. Cancelled, failed or
skipped writes leave the dump in place. If only the rename fails, keep
the dump and resolve the file error without repeating the phone write.

After successful verification, unplug the phone, reseat the battery and
check the menu. The original transfer routine worked on one physical
TA-1684. This standalone adaptation has been tested with simulated USB.

### Optional fallback if flash.py cannot connect (use at your own risk)

> [!WARNING]
> Only consider this alternative if the main method failed **before any
> write**. Never use it to bypass a failed image, chip or device comparison.
> If a write started or verification failed, stop and preserve the original
> backup and terminal output. The command below skips the two live backup
> comparisons and verifies the full image only after writing.

The [spd_dump command implementation](https://github.com/ilyakurdyukov/spreadtrum_flash/blob/master/spd_dump.c)
takes a destination address, source file offset, length and filename for
`write_data`. The two writes below cover the active and default menu sectors
(4 KiB each). The original hardware test verified these sectors using a
Python prototype. The exact command below was not part of that test.

**Enter download mode again for the write.** The TA-1684 uses the same
asterisk key (`*`) for reading and writing. Do not run this on another model.

1. With the phone off and unplugged, remove the battery for 10 seconds.
   Reinsert it without turning the phone on.
2. Run the entire PowerShell block below with the phone still disconnected.
   Review both menus. Type `WRITE` and press Enter to confirm.
3. When `spd_dump` starts waiting, hold `*` and plug the phone into the PC.
   The download-mode USB ID is `1782:4D00`. If WinUSB is already installed
   for that ID, you can reuse it.
4. Release `*` when the transfer starts. Keep the cable connected through
   both sector writes and the full readback. Wait for the command to finish.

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

After successful verification, unplug, reseat the battery and check the menu
on the phone. If a write fails, preserve the original, readback and terminal
output. Do not retry blindly or erase the flash.

## 5. Optional: restore hidden apps

Here `current.bin` is a fresh dump of the **already edited phone**.
`original.bin` is the backup from before you hid any apps. For example,
19 original entries and 13 current entries give you 6 apps to restore.
The editor compares visible menu counts. It only offers missing apps
when the original list is longer and the menu records match the expected
edit. If the original is shorter or equal, `--restore-all` writes nothing.

```console
python .\debloat.py .\backups\current.bin --original .\backups\original.bin --restore-all
```

For individual apps, replace `--restore-all` with `--show 29,30` using
the missing IDs you want. Check the newly generated `out\edited.bin`
and follow step 4. Never flash an old output after a skipped restoration.
Restoration has been tested with simulated hardware only.
