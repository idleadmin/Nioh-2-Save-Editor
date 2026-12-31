# Nioh 2 Save Editor

A modern, self-contained Python/Tkinter save editor for **Nioh 2** supporting **PS4 / PS5 (`APP.BIN`)** and **decrypted PC (`SAVEDATA.BIN` / `decr_SAVEDATA.BIN`)** save files, featuring dedicated editors for **Storehouse**, **Storehouse Gear**, **Inventory**, **Weapons**, **Armor**, **Accessories**, **Soul Cores**, **Scrolls**, **Character Stats**, and **Skill Points**.

---

## Features

- **Storehouse & Carried Inventory Editors**: View, search, category-filter, checkbox multi-select, edit quantities (with quick presets `10`, `99`, `500`, `999`, `9999`), delete, max selected/all non-Key items to `9999`, or open the **`+ Add Item...`** modal to add **Smithing Materials**, **Smithing Texts**, **Usable Items**, **Key Items**, and **Projectiles**.
- **Dedicated Gear Tabs (`Storehouse Gear`, `Weapons`, `Armor`, `Accessories`, `Soul Cores`)**:
  - Edit carried gear (`700` slots) and **Storehouse Gear** (`4,000` slots) with rarity color-coding, slot usage counters, and relevant fields (`Level`, `Base Level`, **`+ Value`**, `Rarity`—omitted on Soul Cores, `Familiarity`, `Yokai Gauge`, `Attempts`).
  - **`+ Add ...`** modal per tab (with `Ctrl`/`Shift`-click multi-select and **Select All**) to add new Weapons, Armor pieces, Accessories, or Soul Cores with clean slot initialization.
  - Lock slot `#1` (internal header/seed) to prevent accidental corruption, while editing slots `#2`–`#7` with **tab-scoped effects** (toggleable to **All Effects**), **`[Cap: ...]`** labels, a **`Search...`** effect picker modal, duplicate-effect protection, and a **live decoded value preview** (`-8.0%`, `B-`, `+4`).
- **Scrolls Editor**: Edit Demon Parade / Demon / Wise / Nioh / Damned scrolls (`48` slots), levels, tier, lock state, attempts remaining, and 7 special effects (with **`Search...`** modal).
- **Character Stats Editor**: Edit Amrita, Gold, Player Level, Core Attributes (Constitution through Magic), and all weapon/magic/ninjutsu/Shiftling proficiencies.
- **Skill Points Editor**: Edit or bulk-add **Skill Pts**, **Bonus**, **Proficiency**, **Prof Lv**, and **Cap** across all **11 weapons** (including Spear, Switchglaive, Splitstaff, and Fists), **Samurai**, **Ninjutsu**, **Onmyo Magic**, and **Shiftling**.
- **Clean Filtering & Self-Contained DB**: Automatically skips empty (`0x0000`), sentinel (`0xFFFF`), and unknown IDs; embeds **2,491 items** and **1,970 special effects** with no external JSON/Excel files required.
- **Automatic Backups**: Creates a `.bak` backup before overwriting any save file.

---

## Supported Save Formats

| Platform | Supported File | Notes |
| :--- | :--- | :--- |
| **PS4 / PS5** | `APP.BIN` | Plaintext `APP.BIN` (starts with `00 00 00 00`), or container-decrypted `APP.BIN` from PS4/PS5 (e.g., via Save Wizard, Apollo Save Tool, or PS5 save decryption tools) when `ps4.exe` is placed at `assets/ps4/ps4.exe`. |
| **PC** | Decrypted `SAVEDATA.BIN` / `decr_SAVEDATA.BIN` | Plaintext PC save (`00 00 00 00` at offset `0x148` / `328`). |

> **Note on Encrypted Saves & `ps4.exe`**: PlayStation `APP.BIN` saves use both console/PFS container encryption and Nioh 2's own game-level encryption. If your `APP.BIN` has been extracted from a decrypted PS4 or PS5 save container but still has Nioh 2's game-level encryption (it does not start with `00 00 00 00`), place `ps4.exe` from the upstream **[alfizari/Nioh-2-Save-Editor](https://github.com/alfizari/Nioh-2-Save-Editor)** repository at `assets/ps4/ps4.exe`. The editor will automatically decrypt `APP.BIN` on load and re-encrypt it on save. Otherwise, decrypt the save with your platform's Nioh 2 save decryptor before opening it here (and re-encrypt/re-sign it afterward before transferring back to your console or game).

---

## How to Run the App

### Requirements
- **Python 3.10+** (tested on Python 3.14) with standard-library `tkinter` (included with standard Windows Python installations; no `pip install` required).

### Option 1: Double-Click `run.bat` (Windows)
Double-click [run.bat](run.bat) in the project folder—it automatically switches to the script's directory and launches the editor.

### Option 2: Run via Terminal
```powershell
python nioh2_save_editor.py
```

---

## How to Use

1. **Open a Save**: Click **Open Save...** (`Ctrl+O`) and select your `APP.BIN` (PS4 / PS5) or decrypted `SAVEDATA.BIN` (PC).
2. **Edit Storehouse / Inventory**:
   - Use **Search** (`Ctrl+F`) to filter by item name, hex ID, or category.
   - Click a row to edit its quantity in the right panel, or tick checkboxes to **Max Selected** / **Delete**.
   - Click **`+ Add Item...`** in the toolbar to open the modal and add Smithing Materials, Smithing Texts, or Usables (supports **`Ctrl`/`Shift`-click** multi-select or **Select All** to add multiple items at once).
3. **Edit Weapons / Armor / Accessories / Soul Cores**:
   - Switch to the matching tab in the left navigation rail, select an item to edit **Level**, **`+ Value`**, **Rarity** (not applicable to Soul Cores), **Familiarity**, or effects `#2`–`#7` (click **`Search...`** beside any effect slot to search scoped effects or switch **Scope** to **All Effects**), then click **Apply Changes**.
   - **Effect Value Guide**: Watch the live preview beside each value box—`%` and decimal caps use `×10` (`80` → `8.0%`), letter-grade effects map `0=D-`, `6=B-`, `11=A+`, `14=AA+`, and flat integer effects are `1:1`.
   - Click **`+ Add ...`** in the toolbar to add one or multiple new gear items at once.
4. **Edit Scrolls / Character Stats / Skill Points**:
   - Switch to the corresponding tab, adjust values (or use **`+N All Skill Pts`** / **`Max Skill Pts (9999)`** on **Skill Points**), and click **Apply**.
5. **Save**:
   - Click **Save** (`Ctrl+S`, creates a `.bak` backup) or **Save As...** (`Ctrl+Shift+S`).

---

## Beginner's Guide to Effect IDs & Values

If you type a number (like `10` or `12`) and see a different number in-game (like `+50` or `+9`), here is why:

1. **Always check the `[Cap: ...]` tag when picking an effect:**
   - The game has multiple IDs with the **same name** but different caps—for example, `Imbue Purity` has `[Cap: 8]` (`6BDA`), `[Cap: 10]` (`B0F1`), `[Cap: 12]` (`9951`), `[Cap: 50]` (`04E3`), and `[Cap: 100]` (`A7BF`).
   - High-cap IDs like `[Cap: 50]` or `[Cap: 100]` are special/scaled effects: entering `10` on `04E3 [Cap: 50]` will show **`+50`** in-game, not `+10`.
   - For normal weapon effects, pick an ID whose `[Cap: ...]` matches a normal weapon range (e.g. `B0F1 [Cap: 10]` or `9951 [Cap: 12]` for Purity).
2. **How the number box maps to in-game values:**
   - **`%` and decimal effects** use `×10`: type `80` for `8.0%`, `25` for `2.5%`.
   - **Letter-grade effects** (`D-` to `AAA`) use index numbers: `0 = D-`, `3 = C-`, `6 = B-`, `9 = A-`, `11 = A+`, `14 = AA+`.
   - **Flat integer effects** (like `Imbue` or `Break`) are usually close to `1:1`, **but** Nioh 2 still scales `Imbue [Element]` and some stats by **Item Level** and **Familiarity**—so at lower weapon levels (e.g. level `42`), typing `12` on `Imbue Fire [Cap: 15]` may display as `+9` in-game.
3. **Avoid conflicting effects:**
   - The editor blocks duplicate effects on the same gear piece or scroll (since Nioh 2 re-rolls conflicting duplicates on load) and warns if you select more than one `Imbue [Element]` effect on a weapon.

---

## Technical Reference (Padded / PC Offsets)

All offsets below are in PC (`SAVEDATA.BIN`) space. Decrypted PS4 `APP.BIN` files are padded with `328` leading zero bytes in memory on load and stripped back to `2,715,104` bytes on save.

| Section | Start Offset | Slot Size | Slots |
| :--- | :--- | :--- | :--- |
| **Carried Gear** (`Weapons`, `Armor`, `Accessories`, `Soul Cores`) | `972040` (`0xED508`) | `144` bytes | `700` |
| **Carried Inventory** | `1072840` (`0x105EC8`) | `136` bytes | `900` |
| **Storehouse Gear** | `1195240` (`0x123B28`) | `136` bytes | `4000` |
| **Storehouse Items** | `1739240` (`0x1A89E8`) | `136` bytes | `400` |
| **Skill Points Table** (`11` weapons + Samurai/Ninjutsu/Onmyo/Shiftling) | `1853744` (`0x1C4930`) | `16` bytes | `20` |
| **Proficiency Table** | `1854092` (`0x1C4A8C`) | `12` bytes | `20` |
| **Scrolls** | `2703488` (`0x294080`) | `248` bytes | `48` |

---

## Credits

- **[alfizari/Nioh-2-Save-Editor: Save editor for PC and PS4](https://github.com/alfizari/Nioh-2-Save-Editor)** — Original save editor from which logic was adapted, and upstream source of the optional `ps4.exe` game-level decryptor/re-encryptor binary (`assets/ps4/ps4.exe`, not bundled in this repository).
- **[Nioh 2 Item List Google Sheet](https://docs.google.com/spreadsheets/d/1FWRe5tWXELL5C5rgvbfOC3sabHFFQ7Fy_q1jic_QEX4/edit?gid=70779755#gid=70779755)** — Reference for the item and special effect ID sheet.
