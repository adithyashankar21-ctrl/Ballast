# BALLAST — working notes for Claude

A 2.5D comic-styled arena fighter in Unreal Engine 5.8. The spec is the Google Doc
"BALLAST — Production Workflow" (`1oY6pDYM7x3TSJyoMrXLulvM8Z3TuDl_KE9cdUpzpN0c`).
Read `Docs/ARCHITECTURE.md` before changing gameplay systems.

## This project is not the user's ML work

The global CLAUDE.md in the home directory describes a multimodal AI/ML project
using Gradio, PyTorch, FastAPI, and JWT auth. None of that applies here. This is
an Unreal game with no server, no user accounts, and no authentication surface.
Where the global checklist calls for `feature/auth` or Docker, ignore it.

## Rules that are not negotiable

1. **One skeleton for every character.** Same bone names, same hierarchy. Mesh
   proportions may differ; the rig may not. Breaking this breaks the weapon-swap
   design, which is what makes Acts 2 through 5 cheap.
2. **Movement stays plane-constrained** to normal (0, 1, 0). Anything that lets a
   fighter move in Y undoes the collision, AI, animation, and camera design at once.
3. **No Gameplay Ability System.** Deliberate. `BPC_Combat` covers what this needs.
4. **Watch the 2 GB ceiling.** Audio is the highest-risk bucket, geometry
   collections second. Run Size Map on the GameMode and each arena weekly.

## Environment facts

- UE **5.8** only. No 5.6 installed.
- **No C++ toolchain** — no Visual Studio, no MSVC, no .NET SDK. Everything is
  Blueprint and Data Assets. Do not add a `Source/` folder; it will not compile.
- Unreal MCP is HTTP on `127.0.0.1:8000`, served by whichever editor has the
  `ModelContextProtocol` plugin enabled. Only one editor holds it at a time, so
  close other Unreal projects first. Never kill a running editor without asking —
  it may hold unsaved work.
- Blender 5.0 is driven headless via `blender.exe --background --python`, not MCP.
  Scripts live in `Tools/blender/`.

## Conventions

Assets live under `Content/_Game/` and use the spec's prefixes: `BP_`, `SK_`, `SM_`,
`M_`, `MI_`, `T_`, `AM_`, `ABP_`, `DA_`, `NS_`, `MS_`, `ST_`. The shared Mannequin
skeleton is the one exception, at `Content/Characters/Mannequins/`, kept at that
path so its internal references resolve unchanged.

Commit binary assets through Git LFS. Never commit `Saved/`, `Intermediate/`,
`DerivedDataCache/`, or `Builds/`.
