# CK2 modding skeleton - build summary

- Source: C:\Games\Crusader Kings II
- Built: 2026-12-30 18:07:43
- DLC zips mode in the game copy: none; placeholder threshold: 4096 bytes

## Sizes

| | Files | Size |
|---|---:|---:|
| Original | 15 742 | 3,81 GB |
| Skeleton: game folder | 15 560 | 384,80 MB (logical size) |
| Skeleton: DLC_text_reference folder | 4 597 | 5,27 MB |

## Actions per file

| Action | Files | Size in skeleton (original size for excluded) |
|---|---|
| copy | 7 726 | 383,06 MB |
| placeholder | 7 834 | 1,74 MB |
| exclude | 182 | 1,76 GB |

## By top-level folder

| Folder | Was files | Was | Became files | Became |
|---|---:|---:|---:|---:|
| gfx | 9 077 | 1,41 GB | 9 074 | 39,39 MB |
| dlc | 151 | 979,36 MB | 78 | 5,57 MB |
| soundtrack | 103 | 668,22 MB | 0 | 0 B |
| sound | 440 | 253,20 MB | 440 | 982,35 KB |
| map | 84 | 138,47 MB | 84 | 54,96 MB |
| pdx_browser | 68 | 133,07 MB | 68 | 133,07 MB |
| music | 26 | 126,03 MB | 26 | 100,84 KB |
| (root) | 31 | 47,34 MB | 28 | 42,40 MB |
| localisation | 139 | 30,41 MB | 139 | 30,41 MB |
| tutorial | 120 | 25,02 MB | 120 | 25,02 MB |
| events | 249 | 17,04 MB | 249 | 17,04 MB |
| history | 4 711 | 12,01 MB | 4 711 | 12,01 MB |
| launcher | 83 | 10,14 MB | 83 | 10,14 MB |
| common | 185 | 8,30 MB | 185 | 8,30 MB |
| interface | 206 | 3,05 MB | 206 | 3,05 MB |
| decisions | 57 | 1,37 MB | 57 | 1,37 MB |
| connectui | 6 | 953,29 KB | 6 | 953,29 KB |
| dlc_metadata | 4 | 76,42 KB | 4 | 76,42 KB |
| mod | 2 | 190 B | 2 | 190 B |

## Rules

- Copied as-is: all scripts/texts; root exe/dll; fonts under gfx/fonts*; root map bmp data; folders pdx_browser, launcher, tutorial, connectui intact; files at or below the threshold.
- Placeholders instead of media: .dds/.tga/.bmp/.png become a valid 1x1 file; .wav/.ogg/.mp3 become valid silence. Name and path are preserved.
- Not copied: soundtrack, gfx/videos, *.pdb, dlc zips (in none mode) - see the manifest, every file has its action.
- DLC_text_reference contains only text extracted from the DLC zips, per archive; the game does not load it - it is a reference.

## Check and errors

- Manifest vs disk check: OK (missing 0, wrong size 0, extra 0)
- Build errors: 0
- Unsafe zip entries skipped: 0

## Launch

- Game: game\\CK2game.exe in this skeleton folder (same launcher; user mods are taken from the usual Documents profile folder).
- With DLC zips mode none, launcher entries for DLC exist (.dlc manifests were copied) but there are no archives behind them, so that content will not load. Rebuild with -DlcZips copy or -DlcZips hardlink if you need it.
