# Working on Nokia105-Debloater

This guide is for agents and contributors working on the **Nokia 105
(2024), TA-1684, firmware 21.04.17.00**. The editor works offline on a
4 MiB image. USB access belongs in the separate writer.

[Start here](#before-you-edit) · [Code map](#code-map) · [Menu rules](#menu-rules) · [Tests](#verify-your-change)

> [!WARNING]
> Use the simulated phone for development. A request to change or test
> the software does not authorize a physical write. Obtain explicit owner
> permission before writing to a phone. Preserve the interactive `WRITE`
> confirmation and all device checks.

## Before you edit

1. Read the [README](README.md) and run `git status --short --branch`.
   Confirm the intended branch and preserve unrelated local changes.
2. Work on one improvement at a time. Identify the expected behavior and
   how you will verify it. For a bug, reproduce it with a synthetic image.
3. For changes involving transfers or backup paths, review the
   [USB guide](docs/DUMPING.md). Keep driver installation and firmware
   acquisition outside the editor.

## Code map

| File | Where to work |
| --- | --- |
| [inspect_firmware.py](inspect_firmware.py) | `read_record` and `visible_ids` validate the profile and active menu. Preserve read-only inspection and the optional verified copy. |
| [debloat.py](debloat.py) | `menus` validates both lists. `patch` hides apps, `edit_apps` changes visibility and `encode_menu` rebuilds the records. Keep prompts and file handling separate from byte transformations. |
| [ocultar.py](ocultar.py) and [inspeccionar.py](inspeccionar.py) | Spanish entry points for the editor and inspector. Keep shared behavior in the underlying modules. |
| [flash.py](flash.py) | `validate_request` checks the image pair, `connect` handles USB, `transfer` writes and verifies sectors, and `archive_backup` preserves the pre-write dump. |
| [tests/test_debloat.py](tests/test_debloat.py) | Use `sample()` to build synthetic images. Cover menu order, invalid inputs, language selection and file handling. |
| [tests/test_flash.py](tests/test_flash.py) | Use `Phone` to simulate reads, writes, mismatches and failures without USB. |

## Menu rules

**Identify apps by ID.** Menu positions vary across phones. Before adding
a name, match the ID to a firmware resource or an observed emulator menu.
Document the evidence in the change. Keep `APPS` and `ENGLISH_APPS` aligned
and preserve unknown entries. At least one recognized app must stay visible.

| Record | Purpose | Invariant |
| --- | --- | --- |
| 713 | Active order | Preserve the relative order of retained IDs. |
| 707 | Grid | Match the active order and clear unused slots. |
| 706 | Visible count | Match the number of active entries. |
| 680 | Default menu | Filter separately. Its order can differ and it can contain extra IDs. |

Update each changed record's checksum. Preserve all bytes outside these
four records. Test other firmware versions with independent profiles before
accepting them. Keep the existing size, model, version and layout checks.

### Restoring apps

Use the current dump as the base. The original supplies the menu order.
Offer restoration only if its visible list is longer and the current menu
matches the expected filtered records. A longer list alone cannot establish
that two dumps came from the same phone.

Test a mixed edit that hides one app and restores another. Verify the
active and default orders independently and preserve unrelated changes
made since the phone booted.

## Files and device safety

> [!IMPORTANT]
> Keep firmware dumps, extracted resources, personal identifiers and phone
> screenshots containing private data out of commits, test fixtures and
> public reports.

- Preserve both inputs. Use fresh destinations for tests. Keep the documented
  [archive behavior](README.md#where-your-files-go) for repeated edits and
  dumps. Never overwrite the first `backups\original.bin`.
- Keep USB dependencies optional for offline editing and testing. Verify
  the loader, library, protocol module and chip before accessing flash.
- Require two consistent full reads. Skip writing if the phone already
  matches the target. Otherwise require an exact match to the current dump.
- Limit writes to changed 4 KiB sectors at `0x3B1000` and `0x3D8000`. Verify
  each immediately, then compare the entire 4 MiB image. Stop on failure.
  Archive the current dump only after a successful, verified write.

## Verify your change

From the repository root, run the offline suite and check the diff:

```console
python -m unittest discover -s tests -v
git diff --check
git status --short --branch
```

For CLI changes, check the help and both languages. These commands do
not require a connected phone:

```console
python debloat.py --help
python debloat.py --lang es --help
python inspect_firmware.py --help
python flash.py --help
```

For a manual editor check, use a disposable local copy. List its menu
first and replace the example ID with a known visible app. Choose an
unused output path.

```console
python debloat.py sample.bin --list
python debloat.py sample.bin --hide 33 --output check.bin
python debloat.py check.bin --list
```

Confirm that only the requested ID disappeared, the remaining order is
unchanged and the source is byte-for-byte intact. Include tests for invalid
inputs and reordered menus. For writer changes, simulate interrupted reads,
verification failures and attempts to write an already applied image.

Update CLI help and the [README](README.md) when commands change. Update
[the USB guide](docs/DUMPING.md) when transfer steps change. In the handoff,
distinguish synthetic tests, local dump comparisons, emulator observations
and physical device results. State what remains unverified.
