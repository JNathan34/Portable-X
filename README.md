# Portable X
Created by Jacob Nathan.

Portable X is a portable application launcher and organizer for your PortableApps setup. It helps you scan, manage, and launch apps from your drive, and provides system-style folders and settings for your portable environment.


| App library | Launch menu |
| --- | --- |
| ![App library](https://jacobport.pages.dev/assets/work/portable-x-apps.webp) | ![Launch menu](https://jacobport.pages.dev/assets/work/portable-x-menu.webp) |

## Features
- Scans `PortableApps\` and reads `appinfo.ini` metadata when available
- Categories, favorites, renames, and hidden apps
- Search and list/grid app views
- Settings and data stored in `PortableApps\PortableX\Data` for portability
- Installer creates portable user folders (Documents, Downloads, Music, Pictures, Videos) with custom icons

## Requirements (from source)
- Windows 10/11
- Python 3.11
- PySide6

## Quick Start
1. Use the installer (`Portable X Installer.exe`) to create the portable folder layout.
2. Launch `PortableX.exe`.
3. Place PortableApps in the `PortableApps\` folder and Portable X will scan them automatically.

## In-App Notice (Settings/About Popup)
Recommended USB setup:
- Use USB 3.0/3.1/3.2 or USB-C drives for the best speed.
- Aim for at least 100 MB/s read and 50 MB/s write for smooth app launching.
- Avoid very slow USB 2.0 drives, as they can cause long load times.

Hotkey: Press Ctrl + R to open/close the menu.

New builds identify the original Portable X code as MIT-licensed. The creator credit remains in the app.

## About (In-App)
- Software: Portable X v1.3.2
- Version: 1.3.2
- Author: Jacob Nathan

## Build / Packaging
From the project root:
```powershell
python -m PyInstaller PortableX.spec
tools\innosetup\ISCC.exe installer.iss
```

## Licence

The original Portable X source and documentation owned by Jacob Nathan are available under the [MIT License](LICENSE.txt). You may copy, modify, distribute or sell the covered code if you retain the copyright and permission notices.

This grant does not cover separately licensed software or assets, including bundled dependencies, third-party apps and their logos. Keep their existing notices and check their terms before redistributing a bundle. Prebuilt executables and installers already in the repository were not rebuilt and may still display the legacy notice.
