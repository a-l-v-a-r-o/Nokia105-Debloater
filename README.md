# Nokia105-Debloater

Hide apps on a **Nokia 105 (2024), TA-1684, firmware 21.04.17.00**.
The editor reads the menu order from your own 4 MiB flash dump and saves
a new image. Hidden apps stay installed. No firmware is included.

The editor works entirely offline. Use [spd_dump](https://github.com/ilyakurdyukov/spreadtrum_flash)
for USB transfers. See [Dumping and writing firmware](docs/DUMPING.md)
for Windows drivers, the boot key and both transfer commands.

## Getting started

1. Install [Python for Windows](https://www.python.org/downloads/windows/)
   (3.11 or later). Make sure the `python` command works in a new terminal.
   No Python packages are required.
2. [Download the build_simple ZIP](https://github.com/a-l-v-a-r-o/Nokia105-Debloater/archive/refs/heads/build_simple.zip)
   and extract it to a local folder. Open the folder containing `ocultar.py`
   in File Explorer.
   Open `powershell` in the same folder.
3. Run these commands from that folder.

```powershell
python --version
python .\ocultar.py --ayuda
python .\inspeccionar.py --ayuda
New-Item -ItemType Directory -Force backups, out, tools
```

## DUMPING

If you have a complete dump from your phone, place it in
`backups\original.bin`. Otherwise, follow [steps 1 to 3 of the dumping guide](docs/DUMPING.md)
to create it. Keep a second copy somewhere private. Never publish dumps,
which may contain messages, contacts and device identifiers.

## Choose apps and save the edited firmware

List the menu first. The CLI currently prints Spanish labels and prompts.

```powershell
python .\ocultar.py .\backups\original.bin --listar
```

Use the **ID next to the app name**, even if another phone displays the
same apps in a different order. The editor recognizes ten apps and seven
games. Unknown entries such as IDs 10 and 11 are preserved. Leave at least
one recognized app visible. Hiding `Ajustes` removes Settings from the menu.

Run the interactive editor with an explicit destination:

```powershell
python .\ocultar.py .\backups\original.bin --salida .\out\edited.bin
```

Enter comma-separated IDs, for example `33,30` for Racing Attack and
Blackjack if listed. Press Enter without IDs to cancel. Review the names
and destination, then type **s** (Spanish for yes) and press Enter to save.
Without `--salida`, the editor puts `original-mod.bin` **beside the input file**
in `backups`. It refuses to overwrite an existing file.

For scripts and agents, use this **instead of** the interactive command.
It saves immediately without confirmation. Only use IDs requested by the user.

```powershell
python .\ocultar.py .\backups\original.bin --ocultar 33,30 --salida .\out\edited.bin
```

Check the saved menu. Confirm that only the requested apps disappeared
and the others kept their order. To change the selection, start from the
original again and choose a new output name.

```powershell
python .\ocultar.py .\out\edited.bin --listar
```

## Put the edited menu back on the phone

Follow [step 4 of the transfer guide](docs/DUMPING.md#4-write-the-menu-and-verify-it)
with the same phone and the fresh backup used for this edit. The command
reads the result back to `out\readback.bin` for comparison with `out\edited.bin`.

On one TA-1684, the owner confirmed that the preinstalled games disappeared. The current editor reproduces that image
byte for byte with `--ocultar 29,30,31,32,33,34`.

## Development

See [AGENTS.md](AGENTS.md) for the code layout and tests. The workflow
draws on [nokia105-emu's dumping guide](https://github.com/rohit746/nokia105-emu/blob/main/docs/DUMPING.md).
That repository targets a different Nokia 105 variant but it still works for the one described here.

## Legal

This project contains no firmware or code from Nokia, HMD Global or UNISOC. It was written by observing how the phone behaves. Nokia is a trademark of Nokia Corporation; this project is not affiliated with or endorsed by Nokia, HMD Global or UNISOC.
