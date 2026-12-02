# Changelog — A00220_BackupTool

## [01.25] - 2026-12-02
### Added
- **Marble: observation waveform** (user idea) — the observer eye's light that sweeps up and down at "now" leaves its trail as time flows
  left, so it draws a **sine curve** (a seismograph / oscilloscope trace) behind the marbles, and the curve reacts to the tool:
  - **watching** — a calm sine across all lanes; the **poll dots are now where the curve crosses each lane** (the observer sampling the files in turn,
    instead of a separate dot every second);
  - **save detected** — the curve **jolts and turns red** at that moment (a seismograph spike that scrolls away with the marble), together with the
    v01.24 screen flash;
  - **debounce waiting** — the curve runs faster by the waiting time still left (up to x1.9) and calms down as the clock ring fills; a re-save jolts it again;
  - **backup done** — a **gold pulse runs back along the curve** (0.9 s over the last 3 s of trace);
  - Auto Backup off (periodic) — half speed, a slow breathing wave; **stopped** — a flat line.
- The speed is set by the **on-screen wavelength** (30 % of the lane width, 36 - 80 px) divided by the scroll speed. A fixed 0.62 Hz made the
  curve a dense comb (11 px per cycle) in the shrunk window and hid the marbles.
- The plain part of the curve is drawn as one path; only red / gold parts are drawn segment by segment (about 2.8 ms/frame in the shrunk window,
  12 ms at 900 x 300).
- Verified offscreen: waveform 12/12 (samples only while running, spans the lanes, save jolt + red, faster while waiting and calm after,
  gold pulse start/end, flat when stopped, bounded history), Marble 20/20, width tracking 5/5. **Not yet checked in the real GUI.**

## [01.24] - 2026-12-02
### Fixed
- **The animation keeps growing when the shrunk window is widened** (user report). It grew only up to its preferred width (220 px for Marble)
  and every pixel after that went to the empty stretch in the header row. While shrunk the animation now has stretch 1 and the stretch 0
  (the same as A00240), so only the buttons' 100 px stay fixed: window 400 / 600 / 900 / 1400 -> animation 300 / 500 / 800 / 1300.
  It also follows the height. Back to normal the stretch pushes the buttons right again.
### Added
- **Marble: the whole panel flashes lightly at the moment of a save** (user request) — a pale mint-white overlay and brighter border that fade
  out over 0.45 s (`SCREEN_FLASH*` constants in `marble_widget.py`), on top of the red marble on the file lane. Measured average brightness
  47 -> 104 at the save, 82 / 59 / 47 at 0.1 / 0.25 / 0.5 s.
- Verified offscreen: width tracking 5/5, Marble 20/20, shrunk size 24/24. **Not yet checked in the real GUI.**

## [01.23] - 2026-12-02
### Changed
- **The shrunk window remembers its size** (user request). After `Shrink`, resizing the small window, opening it and shrinking again used to go
  back to 272 x 155 every time; now it shrinks to the **last shrunk size**. `resizeEvent` records the size while shrunk (size changes made by the
  shrink switch itself are skipped via `_shrink_switching`), and it is saved as `shrunk_size` in `prefs.json` when opening and on close, so it
  survives a restart. Opening still returns to the size before shrinking. Same fix in A00240 · A00210 and JUN_Memo · JUN_DeathCalendar · JUN_Library.
  Verified offscreen (24/24 for the three Maya_Python tools). **Not yet checked in the real GUI.**

## [01.22] - 2026-12-02
### Added
- **Status animation "Marble" — observer pattern + debounce as a ReactiveX marble diagram** (`app/ui/marble_widget.py`).
  The tool watches files and reacts to the save event, then waits for `Save Delay` of quiet before backing up — the diagram shows exactly that:
  - one **lane per watched file** (name on the left), time flows left, the **observer eye** at "now" sweeps the lanes and drops a faint poll dot every second;
  - **save detected** → a red marble flashes on that file's lane (expanding ring) and a wait bar + **clock ring** in the `debounce(Ns)` operator box fills over the Save Delay;
  - **saved again while waiting** → the earlier marble turns into a hollow **✕ (cancelled)** and the ring restarts (debounce, visible);
  - **backup done** → a **gold star falls onto the `backup` lane** (light beam + burst), linked to its save marble by a dotted line; the file lane flashes gold;
  - Auto Backup off → the operator reads `interval(m:ss)` and the ring shows progress to the next periodic backup; stopped → frozen and dimmed (`stopped`).
- **`View > Status Animation`** — `Marble` (default) / `Dino`. Both widgets live in one `QStackedWidget` that moves between the normal slot and the
  shrunk slot, and both always receive the same signals (`set_running` / `notify_save(path)` / `spin(paths)`), so switching keeps the state.
  Saved as `status_anim` in `prefs.json`. Dark forest-green panel (A00240 navy, A00210 plum). Overview: `docs/Shrink_Animations.md`.
- Verified offscreen (PySide6) 20/20: menu, default, lanes from the file list, start/stop, save → pending, re-save → cancel, backup → star linked
  to its save, Dino/Marble switch keeps running state, prefs save/restore, shrink 272 x 155, Pin toggle, interval progress, history pruning; about 1.2 ms/frame.
  **Not yet checked in the real GUI.**

## [01.21] - 2026-10-23
### Changed
- **`Pin` turns light red while pinned.** The checkable `Pin` button had only its label change to
  `Pinned`; now the button itself turns **light red** (dark text) while Always on Top is on, in every
  state (hover / pressed stay in the same red family), so the pinned state is visible at a glance.
  Shared rule `Framework/qt/pin_style.py` (`apply_pin_style`), the same color in `A00240_PathTool`,
  `A00220_BackupTool` and `A00370_ToolLauncher`. Only the `:checked` colors are set, so the button's
  size and the theme look are unchanged.

## [01.20] - 2026-10-23

### Changed
- **Shrunk window is narrower: 272 x 155.** While shrunk, `Pin` now sits **under** `Shrunk`
  (the two buttons stack in a small grid) and the **dino moves into the header row, left of the
  buttons**, instead of below them. The window loses the column `Pin` used to take
  (72 px + 6 px gap: 350 -> 272); height stays 155. Restoring puts `Pin` back to the right of
  `Shrink` and the dino back into the Control group. Same shape as `A00370_ToolLauncher` v01.12 and
  `A00240_PathTool` v01.25. Backups keep running as before. Verified offscreen (PySide6); not yet
  checked by eye in the running tool.

## [01.19] - 2026-10-23

### Added
- **`File > Add to Start Menu`.** Creates a Start menu shortcut for this tool (`JUN Backup Tool.lnk` in
  `%APPDATA%\Microsoft\Windows\Start Menu\Programs`) and tries to pin it to Start, the same as
  JUN Video Tool. The shortcut runs `pythonw.exe launch.py` (no console window; the exe itself when
  built with PyInstaller) with the tool icon and the tool's AppUserModelID, so a window started from
  the shortcut shares the taskbar button and icon with one started from a terminal. Click again after
  moving the tool folder to refresh the path. Windows 10 and 11: the shortcut always appears in the
  Start app list and search; where Windows hides the "Pin to Start" verb the dialog explains the
  one right-click to pin it by hand. The result line goes to the Log. Shared code:
  `Framework/core/shell_integration.py`.

## [01.18] - 2026-10-22

### Added
- **Drag & drop from File Explorer.** Drop files anywhere on the `Target Files` group (the list,
  its empty area or the button row) and they are added, the same as `Add...`. A dropped **folder**
  adds the files directly inside it (one level, no sub-folders). Paths already listed are skipped
  (case-insensitive), and the Log gets one line per drop
  (`Dropped: 3 file(s), 1 folder(s) expanded, 1 already listed.`).
  - Drops are received through an event filter on the list **viewport** (where Qt delivers them)
    and on the group box, so it also works while a backup is running and the list is disabled -
    `Add...` already worked then. Files added while running with Auto Backup on are put on the
    file watcher right away.
  - `Add...` and the drop share one `add_paths()`; non-file drags (text) are left alone.
  - Verified offscreen (PySide6, 16 checks: files, duplicates, folder one level, missing path,
    text drag ignored, drop on the group with the list disabled, watcher pick-up).

## [01.17] - 2026-09-18

### Changed
- **`Settings` starts collapsed.** Click the header to open it. The starting window height
  is reduced by the section body, so the file list keeps its size and expanding gives the
  same window as before (measured with the launch theme: 612 px collapsed / 890 px expanded).

## [01.16] - 2026-09-18

### Added
- **Menu bar with `Help`** - the shared menu bar every tool uses, so `Help > Copy Tool Name`
  (and any common item added later) works here too. The result goes to the Log.
  While shrunk the menu bar is hidden, so the shrunk window stays 155 px tall.

## [01.15] - 2026-09-18

### Added
- **Shrink toggle**, next to `Pin` in the header row. When on, everything but the dino
  is hidden (target files, settings, control, log) and the window shrinks to fit it -
  788 px tall becomes 155 px (measured). Only `Shrink` and `Pin` stay clickable.
  Press again and the window returns to the height it had, with the Settings section
  still collapsed or expanded as it was.
  - The dino lives inside the `Control` group, so hiding that group would hide it too.
    The dino is **moved** into the window layout while shrunk and put back afterwards
    (a move, not a copy - its animation and timers keep running).
  - Backups keep running while shrunk; only the display is hidden.

## [01.13] - 2026-07-06

### Added
- **Always on Top (Pin) toggle.** Added a checkable `Pin` button at the top-right of
  the window (header row). When on, the window stays above other windows
  (`Qt.WindowStaysOnTopHint`) and the label switches to `Pinned`; press again to
  release. The tool defaults to normal Z-order, so this is opt-in. Fixed-size button so
  toggling doesn't change its size. Same pattern as `A00110_animTool` (v01.24).
  `app/ui/main_window.py` only.

## [01.12] - 2026-07-03

### Added
- **App / taskbar icon.** Added a green document-stack + backup-cycle icon
  (`icon/A00220_BackupTool.svg` → `.png` + multi-size `.ico` 16–256px) matching the
  green_dark theme. `launch.py` now sets it as the application/window icon and — on
  Windows — sets an explicit **AppUserModelID** (`Dnable.JUN.A00220.BackupTool`) so
  the taskbar shows this icon instead of the generic `python.exe` icon when run from a
  terminal. Path resolves in dev and PyInstaller builds (`app/config/app_meta.py`);
  `build_exe.bat` embeds/bundles the icon. (Method: `docs/taskbar_icon_guide.md`.)

## [01.11] - 2026-07-03

### Fixed
- **The save-moment dino hop now turns red on Windows 10 too.** The accent color
  was taken from the OS palette highlight (`palette().highlight()`), which differs
  by Windows version (red-ish on the Win11 setup, the system blue on Win10), so the
  hop never looked red on Win10. The accent is now a **fixed red** (`#E53935`) drawn
  directly, independent of the OS/theme palette, so the save hop is consistently red
  on every OS. Timing/height of the hop are unchanged.

## [01.10] - 2026-07-02

### Fixed
- **Save detection now works on Windows 10** (and for atomic/temp-file-replace
  saves). Previously the save moment — the dino's accent-colored hop and the
  scheduled per-save backup — relied solely on `QFileSystemWatcher.fileChanged`,
  which does not fire reliably on Win10 or when apps save by writing a temp file
  and replacing the original, so the hop never played there. Added an **mtime
  polling fallback** (`_save_poll_timer`, 0.5s, active only while watching): it
  checks each watched file's modified-time against a baseline and detects saves
  regardless of the OS watcher. Both the watcher and the poll now funnel through a
  shared `_on_save_detected()` that **de-duplicates by mtime**, so on Windows 11
  (where the watcher fires) the hop still plays exactly once.

### Added
- **The dino now marks the moment a user saves a watched file** with a short
  accent-colored hop (`DinoWidget.notify_save()`), triggered from `_on_fs_changed`
  the instant a save is detected on disk. This is visually distinct from the two
  existing states — grey running/auto-jump (tool active) and the 360° spin (a
  backup actually happened) — so you can now tell the *save* moment apart from the
  *backup* moment, which the Save Delay (v01.08) separates by several seconds. The
  hop is shorter and lower than the periodic auto-jump and is drawn in the theme
  highlight color (falls back to `#4CAF50`). Priority ladder is spin > save-hop >
  jump > auto-jump; a save-hop yields to an in-progress backup spin. Only appears
  in Auto Backup mode (the periodic mode has no per-save detection).

### Removed
- Dead `DinoWidget.hop()` method (unused since v01.06 replaced it with `spin()`);
  its role is now filled by the distinct `notify_save()` hop.

## [01.08] - 2026-07-01

### Changed
- **Auto Backup now waits a settle delay before backing up a saved file**, instead
  of copying it almost immediately (~300ms debounce). When a save is detected, the
  file's backup is scheduled for `now + Save Delay` seconds; if the same file is
  saved again during the wait, its schedule is pushed to `last save + delay` (it
  backs up only once it has been quiet). This guards against the PC crashing at
  the moment of a save: the crash leaves the Maya file half-written/corrupted, but
  because the pending backup is an in-process timer, a crash within the delay
  window kills it too — so the corrupted file is **not** copied over the last good
  backup. The scheduler is a per-file due-time map polled once a second (only runs
  while backups are pending); the periodic interval timer is unchanged.

### Added
- **Save Delay (sec) setting** (Settings, default `10`, range `0–600`). Auto Backup
  only. `0` backs up on the next poll (~1s). Persisted in prefs (`save_delay`).

### Changed
- **Target Files list now shows file names only**, not full paths. Each entry
  displays `os.path.basename(path)` while the full path is kept on the item
  (`Qt.UserRole`) and shown as a tooltip on hover. Backup, duplicate-checking and
  prefs still use the full path, so behavior is unchanged — only the display is
  shortened so long paths no longer overflow the narrow list.

### Added
- **Right-click → Reveal in File Explorer** on a Target Files entry. Opens the OS
  file browser with the file selected (`explorer /select,` on Windows; `open -R`
  on macOS; `xdg-open` of the parent on Linux). Warns if the file no longer exists.

## [01.06] - 2026-06-22

### Changed
- **The dino now spins a full 360° in the air whenever a file is actually backed
  up**, so a successful backup is clearly visible. Previously the dino only did a
  small hop on each save cycle, which was easy to miss and fired even when nothing
  was copied. The spin (`DinoWidget.spin()`) is triggered from `_backup_targets`
  only when at least one file was backed up (`ok > 0`), not merely on entering the
  Saving state. The widget reserves a bit more height so the rotating sprite never
  clips at its corners, and the spin suppresses the periodic auto-jump while it
  plays. Running (jogging in place) and stopped (standing) states are unchanged.

## [01.05] - 2026-06-19

### Changed
- **Auto Backup is now save-driven.** A file is backed up the moment it is saved
  (changed on disk), instead of waiting for the next interval tick. Target files
  are watched with `QFileSystemWatcher`; changes are debounced (~300ms) to
  coalesce burst writes and tolerate temp-file replace saves, then re-added to
  the watch list. The periodic interval timer now acts as a fallback that catches
  any change the watcher missed. Toggling Auto Backup while running starts/stops
  watching live.

## [01.04] - 2026-06-19

### Changed
- **Control** — the status text (`Deactive` / `Active...` / `Saving`) is replaced
  by a **Chrome-Dino style T-Rex animation**. When backup is running the dino runs
  in place (alternating legs + scrolling ground) and jumps periodically; when
  stopped it stands still; it does an extra hop on each save. Drawn with QPainter
  from a code-embedded pixel bitmap (new `app/ui/dino_widget.py`) — no image assets,
  theme-independent, nothing extra to bundle in the exe.

## [01.03] - 2026-06-19

### Changed
- **Settings** is now a collapsible section (click the header to fold/unfold);
  the window height auto-fits the content on toggle (shared
  `JUN_mod_collapsible_qt` widget, same as A00110).
- Narrower window (opens ~350px vs the previous 560). The original
  label-beside-field grid layout is kept; to reduce width the Save Mode radios
  and the interval min/sec fields are stacked vertically, the spinboxes are
  narrowed, the longest label is shortened (`Backup Folder Name` -> `Folder
  Name`), the file buttons are shortened (`Add...` / `Remove` / `Clear`), and
  the status label drops its `Stat : ` prefix (`Deactive` / `Active...` /
  `Saving`). Exact half-width isn't reachable with the side-by-side grid kept.

### Fixed
- Spinbox up/down arrows are now clickable. They were unreachable (text cursor
  shown on hover) because the shared theme QSS styled `QSpinBox` without
  defining the `::up-button` / `::down-button` sub-controls — fixed across all
  `Framework/styles/*.qss` themes.

## [01.02] - 2026-06-19

### Added
- A `log.txt` file is written into the backup folder. Every backup appends one
  timestamped line (`[YYYY-MM-DD HH:MM:SS] saved: <source> -> <backup>`) so the
  full save history accumulates over time.

## [01.01] - 2026-06-18

### Added
- Countdown display (`Next save in MM:SS`) showing the time remaining until the
  next backup, updated every second. Shows `--:--` while deactivated.

## [01.00] - 2026-06-18

### Added
- Initial release. Standalone PySide periodic backup tool.
- Target file list (multiple files): each file is copied into a `backup`
  folder next to the original, named `{base}_{suffix}{ext}` (e.g. `scene_BU.mb`).
- Backup folder name and suffix are user-configurable.
- Interval configurable in minutes and seconds.
- Save modes:
  - **Overwrite** (default): always overwrites the single backup file.
  - **Version Up**: writes `{base}_{suffix}_{NN}{ext}`, keeping only the latest
    N versions (oldest pruned automatically).
- Status indicator: `Stat : Deactive` / `Stat : Active...` (animated dots) /
  `Stat : Saving`.
- Settings (file list, options, interval) persisted to
  `%USERPROFILE%/.jun_backuptool/prefs.json` and restored on next launch.
