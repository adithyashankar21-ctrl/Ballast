# BALLAST — Project Plan and Current State

Shared source of truth for both machines. Read this first, then read your own track file:

- **Unreal machine** → `Docs/TRACK_UNREAL.md`
- **Blender machine** → `Docs/TRACK_BLENDER.md`

---

## 1. What the game is

A 3D comic-styled **2.5D arena fighter**. Five acts, one boss per act, packaged under 2 GB.

The spec is the Google Doc "BALLAST — Production Workflow" (id `1oY6pDYM7x3TSJyoMrXLulvM8Z3TuDl_KE9cdUpzpN0c`). This plan follows it, with four deviations recorded in section 3.

The design rests on one decision: **movement is locked to a single plane**. That collapses collision and hit detection to 2D, reduces AI to spacing, halves animation work, and turns arena design into a side-on strip. Everything else follows from it.

The second load-bearing idea: **a weapon is a data asset, and the boss and the player read the same one.** Defeating a boss and taking their weapon hands the player that boss's entire moveset with no new logic. Five bosses and five weapons therefore yield ten movesets from five sets of animations.

---

## 2. Environment

| Fact | Consequence |
| --- | --- |
| Unreal Engine **5.8** (the spec says 5.6; only 5.8 is installed) | Stay on 5.8. The MCP automation plugins are 5.8 engine plugins. |
| **No C++ toolchain** — no Visual Studio, no MSVC, no .NET SDK | Everything is Blueprint and Data Assets. Do not add a `Source/` folder; it will not compile. |
| Blender **5.0**, driven headless: `blender.exe --background --python <script>` | No Blender MCP server. Scripts live in `Tools/blender/`. |
| Unreal MCP is HTTP on `127.0.0.1:8000` | Only one editor holds the port. Launch with `-ExecCmds=ModelContextProtocol.StartServer` or the listener never starts. |
| Repo: https://github.com/adithyashankar21-ctrl/Ballast (public) | Git LFS tracks `*.uasset *.umap *.fbx *.png *.tga *.wav *.blend *.exr`. |

---

## 3. Deviations from the spec, and why

1. **UE 5.8, not 5.6** — 5.6 is not installed, and switching costs the MCP automation.
2. **Blueprint, not C++** — no C++ toolchain on the machine. The architecture is preserved exactly: `UWeaponData` is a `PrimaryDataAsset` Blueprint, `UCombatComponent` an ActorComponent Blueprint, and the plane constraint moved from a constructor to class defaults.
3. **UE5 Mannequin skeleton, not a fresh Rigify rig** — satisfies "every character shares one skeleton" for free, and makes free Epic/Fab animation packs retargetable, which is the only realistic answer to 84 required animation clips.
4. **Weapon mesh is a StaticMesh, not a SkeletalMesh** — weapons are rigid props attached to a socket. Nothing deforms.

---

## 4. Current state — Stages 0 through 2 are complete

5 commits on `main`. 79 files, 71 LFS objects, 56 MB.

### Stage 0 — Project setup and guardrails (done)

- Blank UE 5.8 Blueprint project at `C:\Users\gokul\Documents\Unreal Projects\Ballast`.
- Every Phase 0.2 guardrail off in `Config/DefaultEngine.ini`: World Partition, Lumen GI and Reflections, Nanite, ray tracing, virtual textures, compute skin cache, static lighting, virtual shadow maps, mesh distance fields.
- **Custom Depth-Stencil enabled** (`r.CustomDepth=3`) — the outline pass in Stage 5 depends on it.
- Texture group caps: Character 1024, World 1024, UI 2048, Effects 512.
- Packaging preset to Shipping, `bCookAll=False`, compressed cooked packages on.
- Git + LFS, `.gitignore` excluding `Binaries/ Intermediate/ Saved/ DerivedDataCache/ Builds/`.
- Mannequin migrated from the older `hull` project: 52 MB of its 126 MB. Pistol, Rifle, Quinn and the 2048 character textures were dropped.

### Stage 1 — Locked to 2.5D (done)

- `BP_BallastCharacter` — CharacterMovement constrained to plane normal `(0,1,0)`, snap on start, controller rotation off. Walk speed 400, high ground friction, hard braking. `MoveAlongPlane` and `MoveLeftAlongPlane`.
- `BP_CombatCamera` — spring arm, all rotation inheritance and collision testing off, on -Y. Ticks X to the fighter midpoint and arm length to their horizontal separation plus padding, clamped 520 to 1700.
- `BP_BallastPlayerController` — registers the mapping context, finds the rig, assigns both fighter slots, sets view target.
- `BP_BallastGameMode`, `BP_Splinter` (player).
- Enhanced Input: 10 actions plus `IMC_Ballast`.
- `L_Act01_Dock` — rig placed, PlayerStart at x=-300, set as default map.

**Verified in PIE:** pawn spawns plane-constrained; controller assigns both fighter slots; boom interpolates 900 to its 520 clamp; rig tracks the pawn to x=-300.

### Stage 2 — Combat architecture (done)

- `PDA_WeaponData` — Mesh, AttachSocket, LightCombo (3 montages), HeavyAttack, Special, Reach, RecoveryScale, PoiseDamage, Damage, TraceSocketStart/End, TraceRadius, TrailFX, ImpactSound.
- `PDA_BossData` — CharacterMesh, Weapon, Brain (StateTree), MaxHealth, MaxPoise, PhaseThresholds, MusicState, plus **soft paths** for Arena, GradingLUT and IntroPanels so an act's content loads with that act.
- `BPC_Combat` — the state machine. Weapon, combo index, 0.2 s input buffer, five attack states, health / poise / pencil wear. Functions: `EquipWeapon`, `TryAttack`, `StartAttack`, `OpenHitWindow`, `CloseHitWindow`, `EndAttack`, `TickHitTrace`, `ApplyHit`, `ReceiveHit`, `ApplyHitstop`, `EndHitstop`, `UpdateWarpTarget`, `InitCombat`, `GetOwnerCharacter`.
- `ANS_HitWindow` — AnimNotifyState with Begin/Tick/End overrides. The montage owns which frames deal damage.
- `BP_BossCharacter` — one class for all five acts, reads everything from `PDA_BossData`.
- `DA_Weapon_BoatHook`, `DA_Boss_Gaff` — Act 1 content and the template for every later act.
- MotionWarping and Combat components on `BP_BallastCharacter`. Attack inputs wired on `BP_Splinter`.
- Hitstop: dilation 0.05 for 0.06 s of real time. Timers are themselves scaled by the dilation they wait on, so the wait is multiplied by the scale.

**Verified in PIE:** player equips the boat hook from its data asset and resolves the boss as opponent; boss reads 320 health and 110 poise from `DA_Boss_Gaff` and holds the same weapon asset as the player.

**Not yet exercised:** the trace to damage to hitstop path cannot run until attack montages exist to carry the hit window. That is Stage 4.

---

## 5. Remaining work

Owner column: **U** = Unreal machine, **B** = Blender machine, **U+B** = needs both.

### Act 1 slice — the line that matters

The spec calls Stage 8 "a submittable game". Everything before it is one complete game; everything after is more of the same game.

| Stage | Work | Owner |
| --- | --- | --- |
| 3 | Character and arena greybox — proportion variants, weapon mesh, trim sheet, dock strip | **U+B** |
| 4 | Gaff: StateTree, the 14-animation set, the full fight loop | **U** |
| 5 | Comic look — outline post-process, cel master material, halftone, Act 1 LUT | **U+B** |
| 6 | UI — health, poise, pencil wear, win/lose | **U** |
| 7 | Audio and VFX — MetaSounds, impact bursts, rain, weapon trails | **U** |
| 8 | **Package Act 1 in Shipping. Submittable.** | **U** |

### After the line

| Stage | Work | Owner |
| --- | --- | --- |
| 9 | Acts 2 to 4 via the per-act template | **U+B** |
| 10 | Act 5: Ballast, dual weapon, the phase-2 rain stop | **U+B** |
| 11 | Comic panels, full audio, the grading arc | **U+B** |
| 12 | Size audit, Shipping build, trailer | **U** |

### The per-act template

Once Act 1 exists, each further act is exactly this list:

1. `DA_Boss_<Name>` — boss data asset **(U)**
2. `DA_Weapon_<Name>` — weapon data asset, doubles as the player's reward **(U)**
3. Character mesh: proportion variant of the base plus silhouette props **(B)**
4. Weapon mesh, scaled about 150% past realistic **(B)**
5. Fourteen animations **(U)**
6. `ST_Boss_<Name>` — StateTree with two phases **(U)**
7. Arena level from an existing kit **(U)**, kit meshes **(B)**
8. Colour grading LUT **(U)**
9. MetaSound music state **(U)**
10. Eight comic panels **(U)**
11. Seam definition — which piece of the boss's gear breaks **(U+B)**

Spec estimate: 2 to 3 days per act once Act 1 is done. Act 1 itself is 3 to 4 times that, because it is the systems and not the content.

---

## 6. Size budget

| Bucket | Budget |
| --- | --- |
| Engine / shipping baseline | 600 MB |
| Characters (6) + weapons (5) | 80 MB |
| Environments (4 kits, 5 arenas) | 250 MB |
| VFX | 40 MB |
| Chaos geometry collections | 60 MB |
| Audio | 250 MB |
| Comic panels + UI | 100 MB |
| **Total** | **~1.4 GB** against a 2 GB ceiling |

Audio is the highest-risk bucket by a wide margin: mono for all SFX, compression quality 40 to 50, stream caching on for music. Geometry Collections are second: fracture at most four or five hero props for the entire game and swap pre-broken static meshes everywhere else.

**GitHub LFS is a second, separate ceiling.** The free tier is 1 GB of storage and 1 GB of bandwidth per month, and the repo already uses 56 MB. Every clone and every re-push of a large binary spends against it. Do not commit intermediate exports, test bakes, or `.blend` autosaves.

---

## 7. Rules that are not negotiable

1. **One skeleton for every character.** Same bone names, same hierarchy. Mesh proportions may differ; the rig may not. Breaking this breaks the weapon-swap design, which is what makes Acts 2 through 5 cheap.
2. **Movement stays plane-constrained** to normal `(0,1,0)`.
3. **No Gameplay Ability System.** Deliberate; `BPC_Combat` covers what this project needs.
4. **No `Source/` folder.** There is no C++ toolchain.
5. **Watch both ceilings** — 2 GB packaged, 1 GB LFS.

---

## 8. How the two machines divide the work

The split is drawn along a hard line: **the Blender machine never opens Unreal, and the Unreal machine never authors art.**

| | Unreal machine (this PC) | Blender machine (other PC) |
| --- | --- | --- |
| Owns | `Content/`, `Config/`, `Docs/`, `*.uproject` | `Art/`, `Tools/blender/` |
| Produces | Blueprints, data assets, materials, levels, montages, StateTrees, UI, audio, packaged builds | FBX meshes, PNG textures, `.blend` sources |
| Never touches | anything under `Art/` or `Tools/blender/` | anything under `Content/` or `Config/` |

**Why the line is hard:** `.uasset` and `.umap` are opaque binaries. Git cannot merge them. If both machines edit the same `.uasset`, one side's work is lost and the conflict cannot be resolved by hand. Disjoint file ownership makes every merge trivial.

The two sides meet at one place only: **`Art/Export/`**. Blender writes files there; Unreal imports them into `Content/_Game/`. The contract governing that handoff — naming, units, orientation, bone names, texture specs — is section 9, and it is binding on both sides.

---

## 9. The integration contract

Both machines must follow this exactly. It is what makes the two halves mate without rework.

### 9.1 Units and orientation

- Blender scene units: **metric, scale 1.0**. 1 Blender unit = 1 metre = 100 Unreal units.
- Export FBX with **Scale 1.0**, **Apply Scalings: FBX All**, **Apply Unit: on**.
- **Add Leaf Bones: OFF.** This single setting causes most "my rig is broken in Unreal" reports.
- Forward axis and up axis: verify once against the reference FBX, then lock the export preset and never touch it again. Do not trust any tutorial's axis combination over what the reference import actually shows.
- Characters face **+X** in Unreal. The fight plane is **XZ**; +Y is depth and nothing may move along it.

### 9.2 The skeleton — the one rule that cannot bend

Every character binds to the **UE5 Mannequin skeleton**, unchanged.

- The Unreal machine exports `Art/Source/SK_Mannequin_Reference.fbx` and commits it. **This is a blocking dependency: the Blender machine cannot start character work until that file exists in the repo.**
- Bone names, count, hierarchy and orientation are fixed by that file. Do not rename, add, remove or reparent a single bone.
- Proportions may change — bone *lengths* and mesh shape are free. `Tools/blender/proportion_variant.py` already does this and preserves the hierarchy.
- Export **deform bones only**.

If a character needs a bone the Mannequin lacks (a prop attachment, a coat tail), it goes in as an Unreal **socket** on the Unreal side, not as a new bone. Raise it in the handoff log rather than adding it.

### 9.3 Naming

| Kind | Pattern | Example |
| --- | --- | --- |
| Character mesh | `SKM_<Name>.fbx` | `SKM_Gaff.fbx` |
| Weapon or prop mesh | `SM_<Name>.fbx` | `SM_BoatHook.fbx` |
| Environment kit piece | `SM_<Kit>_<Piece>.fbx` | `SM_Dock_Piling.fbx` |
| Albedo texture | `T_<Name>_D.png` | `T_Gaff_D.png` |
| Ambient occlusion | `T_<Name>_AO.png` | `T_Gaff_AO.png` |
| Trim sheet | `T_Trim_<Kit>_D.png` | `T_Trim_Dock_D.png` |
| Blender source | `<Name>.blend` | `Gaff.blend` |

Names are case-sensitive and must match exactly. The Unreal machine imports by filename.

### 9.4 Folder layout for the handoff

```
Art/
  Source/                    .blend files and the reference FBX (Blender machine owns; U seeds the reference)
    SK_Mannequin_Reference.fbx
  Export/                    the handoff surface - Blender writes, Unreal reads
    Characters/
    Weapons/
    Environment/
    Textures/
  Generated/                 script-generated look textures (Unreal machine owns)
Tools/
  blender/                   headless Blender scripts (Blender machine owns)
```

Unreal imports `Art/Export/**` into `Content/_Game/` and commits the resulting `.uasset` files. **The `.fbx` and the `.uasset` both stay in the repo** — the FBX is the source of truth, the uasset is the build product.

### 9.5 Mesh budgets

| Asset | Budget |
| --- | --- |
| Character base mesh | ~8,000 triangles, 3.5 heads tall |
| Weapon | 500 to 1,500 triangles, scaled about 150% past realistic |
| Environment kit piece | 200 to 2,000 triangles |

### 9.6 Weapon mesh pivot and orientation

This is the detail that costs a day if it is wrong.

- **Origin at the grip point** — where the hand closes, not the model centre and not the world origin.
- **+X points from grip toward the business end** (hook, blade, head).
- **+Z is the weapon's up**, whatever reads as up when held.
- Apply all transforms before export. No inherited scale or rotation.

Get this right and the Unreal socket transform is identity. Get it wrong and every weapon needs a hand-tuned offset.

### 9.7 Textures

Per the spec's Phase 3.5 — flat comic shading, no PBR maps.

- **One 1024 albedo atlas per character**, flat colour regions.
- **Baked AO** multiplied in, or supplied as a separate 512 AO map.
- **No normal map, no roughness map, no metallic map.** The cel material does not read them and they would be dead weight against the 2 GB budget.
- **One 1024 trim sheet per environment kit** — planks, metal, rope, stone as horizontal strips. Every mesh in the kit UVs onto that one sheet. Four kits is four 1024 textures, roughly 8 MB of environment texture for the entire game.
- PNG, 8-bit, no alpha unless the mesh genuinely needs cutout.

### 9.8 The handoff log

`Docs/HANDOFF.md` is an append-only log. Both machines write to it, newest entry at the top. It is the only place either side reports what changed, what is blocked, and what the other side needs to do next.

Every entry:

```
## <date> — <UNREAL|BLENDER>
Delivered: <files added or changed>
Needs from the other side: <specific asks, or "nothing">
Blocked on: <specific blockers, or "nothing">
Notes: <anything the other machine would otherwise have to discover the hard way>
```

Because it is append-only and both sides only add at the top, git conflicts on it are trivial to resolve — keep both entries.

---

## 10. Git workflow across two machines

Branches:

- Unreal machine works on **`feature/unreal`**.
- Blender machine works on **`feature/blender`**.
- Both merge into **`main`** when a piece is complete and verified.

Because file ownership is disjoint, merges touch different paths and conflict only in `Docs/HANDOFF.md`, where the resolution is always "keep both".

Standing routine for both machines:

```bash
git pull --rebase origin main     # before starting work
# ... do the work ...
git add -A
git commit -m "<conventional commit>"
git push origin <your branch>
# when a piece is done and verified:
git checkout main && git pull && git merge <your branch> && git push origin main
```

Rules:

1. **Pull before you start.** Always. A stale `.uasset` cannot be merged, only overwritten.
2. **Never commit `Saved/`, `Intermediate/`, `DerivedDataCache/`, `Builds/`.** `.gitignore` already excludes them.
3. **Never force-push `main`.**
4. **Large binaries go through LFS**, which `.gitattributes` already handles for `.uasset .umap .fbx .png .tga .wav .blend .exr`. Watch the 1 GB free quota.
5. **Close Unreal before pulling** a commit that touches `Content/`. The editor holds `.uasset` files open and will overwrite what git just wrote.
