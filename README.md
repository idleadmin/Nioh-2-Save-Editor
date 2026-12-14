# Nioh 2 Save Editor

A modern, self-contained Python/Tkinter save editor for **Nioh 2** supporting **decrypted PS4 (`APP.BIN`)** and **decrypted PC (`SAVEDATA.BIN` / `decr_SAVEDATA.BIN`)** save files, featuring a dedicated **Storehouse** editor alongside Inventory, Weapons, Scrolls, and Character Stats.

---

## Features

- **Storehouse Editor**: View, search, edit quantities (with quick presets `10`, `99`, `500`, `999`, `9999`), delete, max all to `9999`, or add new items to your Storehouse (`400` slots).
- **Carried Inventory Editor**: Manage all carried consumable/usable items and materials (`900` slots) with live search and bulk maxing.
- **Weapons Editor**: Edit weapon IDs, level, base level, tier, familiarity, yokai weapon gauge, remodeling attempts, and all 7 special effect slots with searchable effect dropdowns.
- **Scrolls Editor**: Edit Demon Parade / Demon / Wise / Nioh / Damned scrolls (`48` slots), levels, tier, lock state, attempts remaining, and 7 special effects.
- **Character Stats Editor**: Edit Amrita, Gold, Player Level, Core Attributes (Constitution through Magic), and Ninjutsu/Onmyo/Weapon Proficiencies.
- **Clean Filtering**: Automatically skips empty (`0x0000`), sentinel (`0xFFFF`), and unknown/garbage IDs so only valid recognized items and scrolls are displayed.
- **Self-Contained Database**: Includes an embedded, compressed database of **2,491 items** and **1,970 special effects**—no external `.json` or `.xlsx` files required at runtime.
- **Automatic Backups**: Creates a `.bak` backup before overwriting any save file.

---

## Supported Save Formats

| Platform | Supported File | Notes |
| :--- | :--- | :--- |
| **PS4** | Decrypted `APP.BIN` | Plaintext PS4 save (starts with `00 00 00 00`, e.g., exported via Apollo Save Tool or Save Wizard). |
| **PC** | Decrypted `SAVEDATA.BIN` / `decr_SAVEDATA.BIN` | Plaintext PC save (`00 00 00 00` at offset `0x148` / `328`). |

> **Note on Encrypted Saves**: This editor works on **decrypted** saves. If your `APP.BIN` or `SAVEDATA.BIN` is still encrypted, decrypt it first using your platform's Nioh 2 save decryptor before opening it here (and re-encrypt/re-sign it afterward before transferring back to your console or game).

---

## Requirements & Running

- **Python 3.10+** (tested on Python 3.14) with standard-library `tkinter` (included with standard Windows Python installations; no `pip install` required).

Run the editor from the project folder:

```powershell
python nioh2_save_editor.py
```

---

## How to Use

1. **Open a Save**: Click **Open Save...** in the top-right bar and select your decrypted `APP.BIN` (PS4) or `SAVEDATA.BIN` (PC).
2. **Edit Storehouse / Inventory**:
   - Use the **Search** bar to filter by item name, hex ID, or category (e.g., `Elixir`).
   - Click an item row to load it into the **Selected Item** panel on the right.
   - Enter a new quantity (or click a preset like `999` / `9999`) and click **Apply Changes**.
   - To add an item not yet in your Storehouse/Inventory, pick it from the **Add New Item** searchable dropdown, set the quantity, and click **Add Item**.
3. **Edit Weapons / Scrolls / Character Stats**:
   - Switch to the corresponding tab, edit fields, and click **Apply Weapon** / **Apply Scroll** / **Apply Stats**.
4. **Save**:
   - Click **Save** (overwrites the opened file after creating a `.bak` backup) or **Save As...** to write to a new file.

---

## Technical Reference (Padded / PC Offsets)

All offsets below are in PC (`SAVEDATA.BIN`) space. Decrypted PS4 `APP.BIN` files are padded with `328` leading zero bytes in memory on load and stripped back to `2,715,104` bytes on save.

| Section | Start Offset | Slot Size | Slots |
| :--- | :--- | :--- | :--- |
| **Carried Weapons** | `972040` (`0xED508`) | `144` bytes | `700` |
| **Carried Inventory** | `1072840` (`0x105EC8`) | `136` bytes | `900` |
| **Storehouse Items** | `1739240` (`0x1A89E8`) | `136` bytes | `400` |
| **Scrolls** | `2703488` (`0x294080`) | `248` bytes | `48` |

---

## Credits

- **[alfizari/Nioh-2-Save-Editor: Save editor for PC and PS4](https://github.com/alfizari/Nioh-2-Save-Editor)** — Original save editor from which logic was adapted.
- **[Nioh 2 Item List Google Sheet](https://docs.google.com/spreadsheets/d/1FWRe5tWXELL5C5rgvbfOC3sabHFFQ7Fy_q1jic_QEX4/edit?gid=70779755#gid=70779755)** — Reference for the item and special effect ID sheet.
