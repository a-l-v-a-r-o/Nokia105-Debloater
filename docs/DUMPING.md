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

> [!IMPORTANT]
> Always dump to `backups\current.bin`. Before a new session, archive the
> previous `current.bin` and `out\edited.bin` together. Keep the first
> unmodified `backups\original.bin` in place, even months later.

**Starting from CMD?** Run this once in your project folder to open Windows
PowerShell in the same window and directory. The dump and fallback commands use PowerShell
for file checks and error handling. Skip this if you already see a `PS` prompt.

```bat
powershell.exe -NoProfile
```

Stay in PowerShell through step 4. Type `exit` afterwards to return to CMD.
You can run the Python editor in either shell.

Start with the phone unplugged. Use a new backup filename if one already
exists. Run the command first, then connect while holding **\*** as above.
Release the key when the transfer starts. Wait for the command to finish.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    if (Test-Path .\backups\current.bin) { throw 'Move the previous backup to a safe place first.' }
    .\tools\spd_dump.exe --wait 600 end_data 0 fdl .\tools\nor_fdl1.bin 0x40004000 read_flash 0x80000003 0 0x400000 .\backups\current.bin
    if ($LASTEXITCODE -ne 0 -or (Get-Item .\backups\current.bin).Length -ne 4194304) { throw 'Incomplete dump. Stop.' }
    Get-FileHash .\backups\current.bin
}
```

If you see `ver expected`, unplug, reseat the battery and repeat the boot
sequence. Check WinUSB and the cable. Keep incomplete files separate.

Disconnect and keep the phone off. On the first unmodified dump only,
make a verified reference copy using the command below. Skip this command
if you already have the original. Never replace it with a shortened menu.

```console
python .\inspect_firmware.py .\backups\current.bin --backup .\backups\original.bin
```

[Choose apps in the editor](../README.md#choose-apps-and-save-the-edited-firmware)
using the fresh dump first and the permanent backup after `--original`.
Check the resulting list before continuing.

```console
python .\debloat.py .\backups\current.bin --original .\backups\original.bin
```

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

Use the **same fresh dump** you just edited as the first argument and the
**new output from this session** as the second. Keep `original.bin` out of
this command, even when restoring apps with the universal editor.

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

Use the same command for every session, including mixed changes and
`--restore-all`. The editor uses the original backup to position returning
apps. The writer only receives the current and edited images, so it cannot
independently verify the original positions of previously hidden apps.
It checks the order of unchanged entries, checksum adjustments and all
bytes outside the four menu records. It checks the chip ID and reads
the phone twice. If both reads
already match the edited image, it skips writing. Otherwise both must match
the fresh current dump. The writer verifies each changed 4 KiB menu sector
immediately after writing, then compares all 4 MiB in memory.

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
    $original = '.\backups\current.bin'
    $edited = '.\out\edited.bin'
    $readback = '.\out\readback.bin'
    if (Test-Path $readback) { throw 'Move the previous readback first.' }
    python .\debloat.py $original --list
    if ($LASTEXITCODE -ne 0) { throw 'Invalid original.' }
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
}
```

After successful verification, unplug, reseat the battery and check the menu
on the phone. If a write fails, preserve the original, readback and terminal
output. Do not retry blindly or erase the flash.

## 5. Restore the original menu

For the universal editor, use `--restore-all` with a fresh current dump,
then apply `out\edited.bin` using step 4. For a partial restore, use
`--show` or the interactive menu and follow the same write procedure.

### Previous workflow with the original edit pair


Use this to undo a successful edit on the same TA-1684, even after booting
and using it. Keep the **original backup first** and the **exact edited file
you wrote second**. Do not swap them or replace either with a later dump.
If you take a fresh backup for safekeeping, use a different filename.

1. Use the same dependencies as step 4. Turn the phone off, unplug it,
   remove the battery for ten seconds and reinsert it. Leave it off.
2. With the phone disconnected, run the command below in CMD or PowerShell.
   Review the apps to restore. Type `RESTORE` and press Enter to confirm.
   Any other response cancels before USB access.
3. When prompted, hold `*` and plug in the phone within 60 seconds. Keep
   holding the key until the flash reads start.
4. Wait for verification to finish and the command to exit. After success,
   unplug, reseat the battery and check the menu on the phone.

```console
python .\flash.py --restore .\backups\original.bin .\out\edited.bin
```

The writer validates the file pair and reads the entire phone twice. If both
menu sectors already match the original, it writes nothing. Otherwise both
must match the saved edit byte for byte. It restores only those two 4 KiB
sectors, verifies each one and checks all 4 MiB against the live image with
the original menu restored. Other sectors retain their current contents.

> [!WARNING]
> If either menu sector has changed unexpectedly or a previous write was
> interrupted, stop. Keep both files and the terminal output. Do not use
> the direct write fallback to force a restore. This is a menu undo feature,
> not a full firmware recovery tool.

Restore has been tested with a simulated phone and a post-boot dump from
one TA-1684. Physical restoration remains unverified.
