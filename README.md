# BALLAST

A 3D comic-styled 2.5D arena fighter. Five acts, one shared combat core, packaged under 2 GB.

Built in Unreal Engine 5.8 (Blueprint + Data Assets), with the character pipeline authored in Blender.

---

## How to run the game

### Option A — play the packaged build (no Unreal install needed)

1. Open the `Builds/Windows/` folder in this repository.
2. Run `Ballast.exe`.
3. That is the whole install. The build is self-contained and needs no launcher, no engine, and no account.

The packaged build is produced by the Shipping configuration described under *Packaging* below. If `Builds/` is empty, the build has not been produced yet — use Option B.

### Option B — open the project in the editor

1. Install **Unreal Engine 5.8** through the Epic Games Launcher.
2. Clone this repository. It uses Git LFS for binary assets, so run `git lfs install` once on your machine before cloning, or `git lfs pull` after cloning.
3. Double-click `Ballast.uproject`.
4. Press **Play** in the toolbar, or open `Content/_Game/Arenas/L_Act01_Dock` first and then press Play.

Only one Unreal editor at a time may hold port 8000, which the Model Context Protocol plugin uses. Close other Unreal projects before opening this one.

### Controls

| Input | Action |
| --- | --- |
| A / D | Move along the fight plane |
| Space | Jump |
| Left mouse | Light attack (chains into a three-hit combo) |
| Right mouse | Heavy attack |
| E | Special |
| Shift | Block |
| Ctrl | Dodge |
| Q | Mark — the pencil mechanic |

---

## Project layout

```
Config/                    Engine, game, and input settings (all Phase 0 guardrails live here)
Content/
  Characters/Mannequins/   Shared skeleton, control rigs, base animation set
  _Game/
    Core/                  Character base, camera rig, combat component, GameMode
    Characters/            One folder per fighter
    Weapons/               One folder per weapon: mesh, montages, data asset
    Arenas/                One level per act
    Data/                  Weapon and boss data assets
    VFX/  Audio/  UI/  Cinematics/
Docs/                      Architecture notes
Tools/blender/             Headless Blender scripts for the character pipeline
```

Asset prefixes follow the production document: `BP_`, `SK_`, `SM_`, `M_`, `MI_`, `T_`, `AM_`, `ABP_`, `DA_`, `NS_`, `MS_`, `ST_`.

---

## Architecture in one paragraph

Every character shares one skeleton. A weapon is a data asset, and a boss is a data asset that points at a weapon, a StateTree, an arena, a colour grading LUT, and a music state. Because the player and the boss read from the *same* weapon asset, defeating a boss and taking their weapon gives the player that boss's entire moveset for free. One boss Blueprint plus five data assets covers all five acts, so Acts 2 through 5 cost content, not code. See `Docs/ARCHITECTURE.md`.

---

## Packaging

```
RunUAT BuildCookRun -project="<path>/Ballast.uproject" ^
  -noP4 -platform=Win64 -clientconfig=Shipping ^
  -cook -allmaps -build -stage -pak -archive ^
  -archivedirectory="<path>/Builds"
```

Shipping rather than Development, "cook everything in the content directory" off, and compressed cooked packages on. Together these are most of the difference between a 2 GB build and a 4 GB one.

---

## Development

The default branch is `main`. Feature work happens on branches such as `feature/combat-core`.

Binary assets are tracked with Git LFS (`*.uasset`, `*.umap`, `*.fbx`, `*.png`, `*.tga`, `*.wav`, `*.blend`, `*.exr`). Never commit `Binaries/`, `Intermediate/`, `Saved/`, `DerivedDataCache/`, or `Builds/` — `.gitignore` already excludes them.

Run **Size Map** on the GameMode and each arena weekly. Audio is the highest-risk bucket for the 2 GB ceiling by a wide margin.
