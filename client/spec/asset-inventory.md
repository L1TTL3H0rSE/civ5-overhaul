# C1 asset census

Whole install and whole MODS census; enabled_mods is the cached Enabled=Activated=1 subset. Backups and disabled mods remain in census, not closure.

All content reads are SHA256-covered in asset-manifest.json. Census-only files are counted by stat; executables are not analyzed.

| Scope | Files | Bytes |
|---|---:|---:|
| enabled_mods | 2392 | 352010290 |
| game | 13392 | 8319586637 |
| mods | 2435 | 369420663 |

Cached activation is last-session metadata, not a live game observation. EUI and UI_4K are installed as DLC skins.

| Extension | Count | Bytes | Enabled mod files | Classification / need |
|---|---:|---:|---:|---|
| .7z | 1 | 8071667 | 0 | package: UI: yes for referenced FPK; other purpose UNKNOWN (1) |
| .ani | 42 | 505386 | 0 | cursor: UI: yes (42) |
| .asi | 4 | 321024 | 0 | executable/library (not opened): outside C1 data-format analysis (4) |
| .bak | 8 | 17268485 | 7 | backup/diagnostic/local tooling: not a render asset (8) |
| .bak-23fb48dd | 1 | 16982016 | 1 | backup/diagnostic/local tooling: not a render asset (1) |
| .bak-cl0-4e861bb0 | 1 | 16983552 | 1 | backup/diagnostic/local tooling: not a render asset (1) |
| .bak-u1-f62f374a | 1 | 32443 | 1 | backup/diagnostic/local tooling: not a render asset (1) |
| .bak-v2-07c7374c | 1 | 16983552 | 1 | backup/diagnostic/local tooling: not a render asset (1) |
| .bin | 4 | 1980 | 0 | locale/launcher auxiliary data (DERIVED from location): UNKNOWN for localization; launcher data not needed (4) |
| .binka | 1 | 16251118 | 0 | audio: audio-video: later (1) |
| .bmp | 2 | 13268 | 0 | texture/atlas: UI: yes or 3D: later (DERIVED by reference) (2) |
| .cab | 137 | 108748015 | 0 | package: UI: yes for referenced FPK; other purpose UNKNOWN (137) |
| .cat | 2 | 13579 | 0 | UNKNOWN auxiliary data/documentation: UNKNOWN; not inferred required from extension alone (2) |
| .civ5map | 175 | 20249729 | 71 | map: 3D: later / gameplay data (175) |
| .civ5pkg | 24 | 75558 | 0 | package manifest: UI: yes (load paths/order) (24) |
| .csv | 305 | 240015 | 0 | UNKNOWN auxiliary data/documentation: UNKNOWN; not inferred required from extension alone (4); terrain piece table (DERIVED from location/header samples): 3D: later (301) |
| .dat | 2 | 20279072 | 0 | locale/launcher auxiliary data (DERIVED from location): UNKNOWN for localization; launcher data not needed (2) |
| .dds | 2368 | 1346170274 | 788 | texture/atlas: UI: yes or 3D: later (DERIVED by reference) (2368) |
| .dge | 21 | 270592 | 21 | material/effect/animation data (DERIVED; internals UNKNOWN): 3D: later (21) |
| .dll | 60 | 174876955 | 1 | executable/library (not opened): outside C1 data-format analysis (60) |
| .dmp | 11 | 17563938 | 0 | backup/diagnostic/local tooling: not a render asset (11) |
| .doc | 2 | 59904 | 0 | UNKNOWN auxiliary data/documentation: UNKNOWN; not inferred required from extension alone (2) |
| .exe | 9 | 53065736 | 0 | executable/library (not opened): outside C1 data-format analysis (9) |
| .flt | 5 | 149504 | 0 | executable/library (not opened): outside C1 data-format analysis (5) |
| .fpk | 147 | 2373988644 | 0 | package: UI: yes for referenced FPK; other purpose UNKNOWN (147) |
| .fsmxml | 1 | 55622 | 1 | material/effect/animation data (DERIVED; internals UNKNOWN): 3D: later (1) |
| .ftsxml | 24 | 298875 | 17 | material/effect/animation data (DERIVED; internals UNKNOWN): 3D: later (24) |
| .fxsb | 1 | 27595584 | 0 | material/effect/animation data (DERIVED; internals UNKNOWN): 3D: later (1) |
| .fxsxml | 293 | 414598 | 220 | material/effect/animation data (DERIVED; internals UNKNOWN): 3D: later (293) |
| .ggxml | 12 | 227867 | 1 | font glyph metrics: UI: yes (12) |
| .gr2 | 349 | 22559128 | 243 | model/animation: 3D: later (349) |
| .ico | 1 | 292345 | 0 | texture/atlas: UI: yes or 3D: later (DERIVED by reference) (1) |
| .inf | 6 | 4880 | 0 | UNKNOWN auxiliary data/documentation: UNKNOWN; not inferred required from extension alone (6) |
| .ini | 1 | 472 | 0 | UNKNOWN auxiliary data/documentation: UNKNOWN; not inferred required from extension alone (1) |
| .lnk | 3 | 2279 | 0 | backup/diagnostic/local tooling: not a render asset (3) |
| .log | 3 | 39954 | 0 | backup/diagnostic/local tooling: not a render asset (3) |
| .ltp | 17 | 106570 | 0 | debug XML configuration: not a render asset (17) |
| .lua | 810 | 21176740 | 299 | UI/gameplay Lua: UI: yes when reachable; gameplay scripts use gamecore bindings (810) |
| .mdmp | 7 | 2506905 | 0 | backup/diagnostic/local tooling: not a render asset (7) |
| .modinfo | 23 | 396037 | 9 | package manifest: UI: yes (load paths/order) (23) |
| .mp3 | 5773 | 1627030005 | 146 | audio: audio-video: later (5773) |
| .ogg | 394 | 1674263231 | 0 | audio: audio-video: later (394) |
| .pak | 57 | 24565690 | 0 | launcher Qt resource package (DERIVED from location): not a game render asset (57) |
| .pdf | 9 | 15314426 | 0 | UNKNOWN auxiliary data/documentation: UNKNOWN; not inferred required from extension alone (9) |
| .png | 4 | 27832 | 0 | texture/atlas: UI: yes or 3D: later (DERIVED by reference) (4) |
| .psd | 1 | 88807 | 0 | texture/atlas: UI: yes or 3D: later (DERIVED by reference) (1) |
| .py | 1 | 9811 | 0 | backup/diagnostic/local tooling: not a render asset (1) |
| .pyc | 1 | 14164 | 0 | backup/diagnostic/local tooling: not a render asset (1) |
| .pyw | 1 | 34287 | 0 | backup/diagnostic/local tooling: not a render asset (1) |
| .qm | 21 | 4121361 | 0 | locale/launcher auxiliary data (DERIVED from location): UNKNOWN for localization; launcher data not needed (21) |
| .rtf | 5 | 390953 | 0 | UNKNOWN auxiliary data/documentation: UNKNOWN; not inferred required from extension alone (5) |
| .sql | 307 | 2661965 | 283 | SQL gameplay/UI data: gameplay data: already consumed by the gamecore DLL; UI atlas tables also required (307) |
| .tga | 31 | 89347892 | 0 | texture/atlas: UI: yes or 3D: later (DERIVED by reference) (31) |
| .txt | 30 | 647735 | 3 | UNKNOWN auxiliary data/documentation: UNKNOWN; not inferred required from extension alone (30) |
| .vdf | 1 | 1396 | 0 | UNKNOWN auxiliary data/documentation: UNKNOWN; not inferred required from extension alone (1) |
| .wav | 196 | 139730272 | 0 | audio: audio-video: later (196) |
| .wma | 12 | 65002195 | 0 | audio: audio-video: later (12) |
| .wmv | 7 | 687421288 | 0 | video: audio-video: later (7) |
| .xml | 4091 | 73490128 | 278 | SQL/XML gameplay or localization data (DERIVED): gameplay data: already consumed by the gamecore DLL; UI atlas/color/localization tables also required (3596); UI XML: UI: yes (495) |

Every containing directory with its counts/bytes is in the JSON locations maps. These totals count on-disk files; FPK entry totals are separate in fpk-test-vectors.json.

No TTF/OTF was found if those extensions are absent above. An extension does not prove rendering use; reachability is measured separately.

| FPK entry extension | Entries | Payload bytes | Classification / need |
|---|---:|---:|---|
| .bat | 3 | 500 | UNKNOWN auxiliary data/documentation; UNKNOWN; not inferred required from extension alone |
| .csv | 2 | 2918 | UNKNOWN auxiliary data/documentation; UNKNOWN; not inferred required from extension alone |
| .dds | 10004 | 1049908200 | texture/atlas; UI: yes or 3D: later (DERIVED by reference) |
| .ddtxml | 9 | 25315 | material/effect/animation data (DERIVED; internals UNKNOWN); 3D: later |
| .dge | 288 | 2143396 | material/effect/animation data (DERIVED; internals UNKNOWN); 3D: later |
| .fic | 1382 | 472676675 | material/effect/animation data (DERIVED; internals UNKNOWN); 3D: later |
| .fsmxml | 69 | 955008 | material/effect/animation data (DERIVED; internals UNKNOWN); 3D: later |
| .ftbxml | 1 | 600 | material/effect/animation data (DERIVED; internals UNKNOWN); 3D: later |
| .ftsxml | 666 | 7349199 | material/effect/animation data (DERIVED; internals UNKNOWN); 3D: later |
| .fxsxml | 1388 | 2083063 | material/effect/animation data (DERIVED; internals UNKNOWN); 3D: later |
| .gr2 | 12412 | 593884391 | model/animation; 3D: later |
| .gsd | 24 | 2423136 | material/effect/animation data (DERIVED; internals UNKNOWN); 3D: later |
| .ini | 1 | 330 | UNKNOWN auxiliary data/documentation; UNKNOWN; not inferred required from extension alone |
| .lean | 6 | 7646126 | material/effect/animation data (DERIVED; internals UNKNOWN); 3D: later |
| .max | 1 | 696320 | UNKNOWN auxiliary data/documentation; UNKNOWN; not inferred required from extension alone |
| .mp3 | 241 | 38544673 | audio; audio-video: later |
| .png | 2 | 1123482 | texture/atlas; UI: yes or 3D: later (DERIVED by reference) |
| .psb | 384 | 2772208 | material/effect/animation data (DERIVED; internals UNKNOWN); 3D: later |
| .psd | 3 | 22271521 | texture/atlas; UI: yes or 3D: later (DERIVED by reference) |
| .tga | 45 | 98741154 | texture/atlas; UI: yes or 3D: later (DERIVED by reference) |
| .txt | 10 | 20921 | UNKNOWN auxiliary data/documentation; UNKNOWN; not inferred required from extension alone |
| .wav | 3516 | 68382391 | audio; audio-video: later |
| .xml | 94 | 795137 | SQL/XML gameplay or localization data (DERIVED); gameplay data: already consumed by the gamecore DLL; UI atlas/color/localization tables also required |
| .xsd | 6 | 17115 | UNKNOWN auxiliary data/documentation; UNKNOWN; not inferred required from extension alone |

Packed bytes exclude container tables/alignment; do not add them to installation totals.
