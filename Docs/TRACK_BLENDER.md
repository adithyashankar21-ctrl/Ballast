# BALLAST — Blender Track

**This machine owns all art authoring.** `Art/` and `Tools/blender/`.
Never open Unreal on this machine and never edit anything under `Content/` or `Config/` — the Unreal machine owns those, and `.uasset` files are binaries git cannot merge.

Read `Docs/PROJECT_PLAN.md` first. **Section 9 is the integration contract and every rule in it is binding** — units, orientation, bone names, pivots, naming, texture specs. Art that violates it does not import, or imports subtly wrong and costs a day.

Branch: **`feature/blender`**. Merge to `main` when a deliverable is complete.

---

## Setup

```bash
git clone https://github.com/adithyashankar21-ctrl/Ballast.git
cd Ballast
git lfs install
git lfs pull
git checkout -b feature/blender
```

Blender 5.0, driven headless:

```bash
"C:\Program Files\Blender Foundation\Blender 5.0\blender.exe" --background --python Tools/blender/<script>.py -- <args>
```

You do not need Unreal installed. You never open the `.uproject`.

---

## The blocking dependency

**You cannot start character work until `Art/Source/SK_Mannequin_Reference.fbx` exists in the repo.** The Unreal machine exports it as its first task.

That file defines the skeleton every character in the game binds to. Bone names, count, hierarchy and orientation come from it and **may not change**. Proportions and mesh shape are free; the rig is not. Breaking this breaks the weapon-swap design that makes Acts 2 through 5 cheap, and it is not recoverable without redoing every character.

Check for it with `git pull origin main`. Until it lands, work on the items in the "can start immediately" list below.

---

## Can start immediately, no dependencies

1. **Dock trim sheet** — `T_Trim_Dock_D.png`, 1024, horizontal strips: planks, weathered metal, rope, rusted bollard. Flat comic colour, no PBR detail. Every mesh in the dock kit UVs onto this one sheet.
2. **Dock kit meshes** — planks, pilings, crates, bollards, rope coils. 200 to 2,000 triangles each, all UV'd onto the trim sheet. Used by Act 1 and Act 5.
3. **`SM_BoatHook`** — Gaff's weapon, and the player's Act 1 reward. 500 to 1,500 triangles, scaled about 150% past realistic. **Pivot rules in section 9.6 of the plan matter more than the model does**: origin at the grip, +X toward the hook, +Z as the weapon's up, all transforms applied.

---

## Deliverables, in order

### Priority 1 — Act 1 (blocks the Unreal machine's Stage 3)

| File | Notes |
| --- | --- |
| `Art/Export/Weapons/SM_BoatHook.fbx` | Pivot at grip, +X toward the hook |
| `Art/Export/Environment/SM_Dock_*.fbx` | Planks, pilings, crates, bollards, rope coils |
| `Art/Export/Textures/T_Trim_Dock_D.png` | 1024, one sheet for the whole kit |
| `Art/Export/Characters/SKM_Splinter.fbx` | Player. Wiry, slightly small, reads as quick |
| `Art/Export/Textures/T_Splinter_D.png` | 1024 albedo atlas, flat colour |
| `Art/Export/Characters/SKM_Gaff.fbx` | Act 1 boss. Dock worker: heavy top, planted stance |
| `Art/Export/Textures/T_Gaff_D.png` | 1024 albedo atlas, flat colour |

### Priority 2 — remaining kits and characters

| Kit | Used by |
| --- | --- |
| Lighthouse — curved stone, stairs, broken glass, water plane | Act 2 |
| Shipbreaking — hull plates, chains, gantry, cut steel | Acts 3 and 4 |
| Ship deck — masts, rigging, rails, hatches | Acts 4 and 5 |

One 1024 trim sheet per kit. Four kits is four textures, roughly 8 MB of environment texture for the whole game.

Act 4 reuses the Act 3 shipbreaking yard — the careened hulk sits inside the yard already built. That reuse is the single biggest environment saving available; do not model Act 4 as a new location.

Characters, one per act after Gaff: **Tallow** (Act 2), **Scupper** (Act 3, widest silhouette in the game), **Rig** (Act 4, thin and tall, all vertical lines), **Ballast** (Act 5, gets a coat). Each is a proportion variant of the shared base plus distinct silhouette props. Each ships with its weapon mesh.

---

## The character pipeline

`Tools/blender/proportion_variant.py` already exists and does the mechanical part. It takes the reference FBX, rescales bone-region vertex groups to comic proportions, and re-exports with the correct settings. Presets for `base`, `splinter`, `gaff`, `scupper` and `rig` are defined in the script.

```bash
blender.exe --background --python Tools/blender/proportion_variant.py -- \
  --in Art/Source/SK_Mannequin_Reference.fbx \
  --out Art/Export/Characters/SKM_Gaff.fbx \
  --preset gaff
```

Add a preset per character rather than hand-editing bones — it keeps every variant reproducible from the one reference.

### Script it vs. do it by hand

Headless Blender is excellent at parametric and batch work and poor at sculpting. Split accordingly.

**Script it:** proportion variants, batch FBX export with locked settings, material slot assignment and naming, AO bakes.

**Do it by hand:** silhouette shaping and any sculpt pass, weight paint fixes at shoulders and hips (automatic weights always fails there), UV layout.

### Texturing

Per the spec's Phase 3.5 — deliberately minimal:

- One **1024 albedo atlas** per character, flat colour regions.
- **Baked AO** multiplied into the albedo, or supplied as a separate 512 map. Bake in Blender: Render > Bake > Ambient Occlusion.
- **No normal map, no roughness map, no metallic map.** The cel material is Unlit and computes its own lighting; PBR maps would be dead weight against the 2 GB budget.

Skip Substance Painter entirely. Six unique characters at 1024 costs roughly 12 MB total.

---

## Export checklist — run through this every single time

The settings that actually matter:

- [ ] Scale **1.0**, Apply Scalings **FBX All**, Apply Unit **on**
- [ ] **Add Leaf Bones: OFF** — this one setting causes most "my rig is broken in Unreal" reports
- [ ] **Deform bones only** for characters
- [ ] All transforms applied (no inherited scale or rotation)
- [ ] Weapon pivot at the grip, +X toward the business end
- [ ] Filename matches the naming table in section 9.3 exactly, case included
- [ ] Triangle count inside budget
- [ ] Textures are PNG, 8-bit, correct size cap
- [ ] No `.blend1` autosaves, no test bakes, no intermediate exports committed

That last one matters: GitHub's free LFS tier is 1 GB of storage and 1 GB of bandwidth per month, and the repo already uses 56 MB. Committed junk cannot be un-spent.

---

## Verification before you push

You cannot open Unreal, so verify what you can inside Blender:

1. **Reimport your own export.** Open a clean Blender scene, import the FBX you just wrote, and confirm the armature has the same bone count and names as the reference. If leaf bones appeared or a bone was renamed, the export is wrong.
2. **Check the pivot.** Snap the 3D cursor to world origin and confirm the grip sits on it, with the weapon pointing down +X.
3. **Check scale.** A character should measure about 1.8 m tall in Blender units. If it is 180 or 0.018, the unit settings are wrong.
4. **Check the triangle count** in the statistics overlay against the budget.

If something only the engine can confirm — how a socket lines up, whether a silhouette reads at gameplay distance — say so in the handoff log and let the Unreal machine check it.

---

## Git workflow

```bash
git pull --rebase origin main     # before starting work, every time
# ... author art ...
git add -A
git commit -m "feat: add Gaff proportion variant and albedo atlas"
git push origin feature/blender
# when the deliverable is complete:
git checkout main && git pull && git merge feature/blender && git push origin main
```

Rules:

1. **Pull before you start.** Always.
2. **Only ever stage files under `Art/` or `Tools/blender/`.** Run `git status` and check before committing. If anything under `Content/` or `Config/` is staged, unstage it — you are about to overwrite the other machine's work with a file you cannot merge.
3. **Never force-push `main`.**
4. Binaries go through LFS automatically; `.gitattributes` already covers `.fbx .png .blend .tga .exr`.

---

## The handoff log

`Docs/HANDOFF.md` is append-only, newest entry at the top. It is the only channel between the two machines. Write an entry every time you push something the other side needs.

```
## <date> — BLENDER
Delivered: <files added or changed>
Needs from the other side: <specific asks, or "nothing">
Blocked on: <specific blockers, or "nothing">
Notes: <anything the Unreal machine would otherwise discover the hard way>
```

Be specific about anything you were unsure of — a pivot you guessed at, a socket you expected to exist, a proportion that might read wrong at gameplay distance. The other machine can check those in seconds and cannot guess what you were worried about.
