# BALLAST — Unreal Track

**This machine owns everything in the engine.** `Content/`, `Config/`, `Docs/`, `*.uproject`.
Never author art here and never edit anything under `Art/` or `Tools/blender/` — the Blender machine owns those.

Read `Docs/PROJECT_PLAN.md` first. Section 9 of it is the integration contract and is binding. `Docs/ARCHITECTURE.md` explains the combat design and the editor-automation gotchas.

Branch: **`feature/unreal`**. Merge to `main` when a stage is complete and verified.

---

## Starting a session

```powershell
cd "C:\Users\gokul\Documents\Unreal Projects\Ballast"
git pull --rebase origin main
```

Then launch the editor **with the MCP flag**, or nothing on port 8000 will answer:

```powershell
& "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
  "C:\Users\gokul\Documents\Unreal Projects\Ballast\Ballast.uproject" `
  -ExecCmds=ModelContextProtocol.StartServer
```

The listener comes up about 15 seconds after launch. Confirm with `netstat -ano | findstr 127.0.0.1:8000`.

Only one Unreal editor may hold the port. Close other projects first.

---

## Task U0 — unblock the Blender machine (do this before anything else)

The Blender machine cannot start character work until it has the skeleton. Nothing on that side moves until this lands.

1. In the editor, select `/Game/Characters/Mannequins/Meshes/SK_Mannequin`.
2. Export to FBX at `Art/Source/SK_Mannequin_Reference.fbx`.
   Export settings: Level of Detail off, **Export Morph Targets off**, **Export Preview Mesh on** so the mesh comes with the skeleton, ASCII off.
3. Also export `SKM_Manny_Simple` alongside it as `Art/Source/SKM_Manny_Reference.fbx` so the other side has a proportion baseline to scale against.
4. Commit, push to `main`, and log it in `Docs/HANDOFF.md`.

Verify before pushing: reimport the FBX into a throwaway folder and confirm the bone count matches the original skeleton. If leaf bones appear, the export preset is wrong.

---

## Stage 3 — Character and arena greybox (shared)

**Yours:** everything in-engine. **Theirs:** the meshes and textures.

While waiting on art, all of this can proceed against the Mannequin placeholder:

1. **Weapon attachment.** `BPC_Combat` currently stores the weapon data but does not spawn a mesh — `EquipWeapon` sets data only. Add a `StaticMeshComponent` to `BP_BallastCharacter`, attach it to the mesh socket named by `PDA_WeaponData.AttachSocket`, and set its static mesh from `PDA_WeaponData.Mesh` in `EquipWeapon`.
2. **Sockets on the skeleton.** Add `hand_r_weapon` to `SK_Mannequin` at the right hand grip. Add `trace_start` and `trace_end` sockets — these are what `TickHitTrace` measures between. Until the weapon mesh exists they can sit on the forearm; once `SM_BoatHook` lands, move them onto the weapon's own sockets and update `DA_Weapon_BoatHook`.
3. **Arena greybox.** `L_Act01_Dock` is currently a duplicate of `Template_Default` with a rig and a PlayerStart. Strip the template sky, clouds and floor as the dock kit replaces them, and block out the side-on strip with BSP or simple cubes so combat can be tested at real distances. Swap in the Blender kit pieces when they arrive.
4. **Collision.** The strip needs invisible walls at both ends so a fighter cannot walk out of frame. The camera clamps at 1700 arm length; the walls should sit just inside what that framing can hold.

**Import routine, once `Art/Export/` has content:**

- Characters: import to `Content/_Game/Characters/<Name>/`, skeleton = the existing `SK_Mannequin`, **not** "create new". If Unreal offers to create a new skeleton, the export was wrong — reject it and tell the Blender machine.
- Weapons: import to `Content/_Game/Weapons/<Name>/`.
- Environment: import to `Content/_Game/Arenas/Kits/<Kit>/`.
- Textures: import to the matching folder, set the texture group (Character / World / UI / Effects), confirm the caps from `DefaultEngine.ini` are being applied.

---

## Stage 4 — Gaff and the full fight loop

This is the stage that first exercises the combat code end to end.

**The animation set.** The spec asks for 14 per act. Eight already exist on the right skeleton, migrated from the `hull` SideScroller variant:

| Needed | Have |
| --- | --- |
| Idle | `MM_Idle` |
| Walk forward | `MF_Unarmed_Walk_Fwd` |
| Walk back | `MF_Unarmed_Walk_Bwd` |
| Light combo x3 | `MM_Attack_01`, `MM_Attack_02`, `MM_Attack_03` |
| Heavy | `MM_ChargedAttack` |
| Death | `MM_Death_*` (six variants) |
| Special | **missing** |
| Block | **missing** |
| Block break | **missing** |
| Hit reaction light | **missing** |
| Hit reaction heavy | **missing** |
| Stagger | **missing** |

Six short reactions are missing. Two ways to close the gap, in preference order:

1. A free melee animation pack from Fab. Epic's own free packs retarget straight onto the Mannequin skeleton. Cheapest by a wide margin.
2. Pose in Sequencer with the migrated `CR_Mannequin_Body` control rig and bake to AnimSequence assets in-engine. No download, but slow. The MCP animation toolset supports this: `SequencerControlRigTools` for posing, `SequencerImportExportTools.export to AnimSequence` for the bake.

**Montages.** Each attack becomes an `AM_` montage carrying two notifies:

- `ANS_HitWindow` over exactly the frames that should deal damage. This is the only thing that opens the hit window; get the timing wrong and the attack either whiffs or hits during the windup.
- A Motion Warping window targeting the warp target named **`Opponent`**. `BPC_Combat.UpdateWarpTarget` already sets that target one weapon-reach short of the enemy at the start of every attack. Without the window in the montage, the warp does nothing.

**Fill `DA_Weapon_BoatHook`:** `LightCombo` = the three light montages in order, `HeavyAttack`, `Special`.

**`ST_Boss_Gaff`:** a StateTree with two phases driven by `PDA_BossData.PhaseThresholds` (currently `[0.5]`, so phase two at half health). Phase behaviour is approach, space, attack, retreat — the plane constraint means there is no pathfinding, only distance management.

**Wire the camera to both fighters.** `BP_BallastPlayerController` currently assigns the player to both `FighterA` and `FighterB` because no boss existed. Reassign `FighterB` to the boss on spawn.

**Verification for this stage — the first real test of Stage 2's code:**

1. Light combo chains through all three montages when pressed within the 0.2 s buffer.
2. The hit window damages only during the notify state, never during windup or recovery.
3. Hitstop reads as a deliberate 0.06 s freeze, not a stutter.
4. Poise reaching zero triggers stagger and interrupts whatever the victim was doing.
5. Health reaching zero triggers death.
6. Attacking from just outside reach travels to connect rather than whiffing or snapping — that is Motion Warping working.
7. Register these as automation tests and run them through `AutomationTestToolset` so the loop stays re-verifiable.

---

## Stage 5 — The comic look (shared)

Three stacked layers. None need a plugin.

1. **`PPM_Outline`** — post-process material, blendable location **Before Tonemapping**, 3x3 Sobel over SceneTexture CustomDepth and WorldNormal, thresholded to black. `r.CustomDepth=3` is already set in config. Switch on Render CustomDepth per-actor for characters and hero props only, so outlines land on what matters and not on every rock. `BP_BallastCharacter`'s mesh already has `bRenderCustomDepth` on with stencil value 1.
2. **`M_CelMaster`** — Unlit shading model, lighting computed by hand: the normal dotted against a directional vector parameter, fed through `T_Ramp_3Band` (a 1x64 ramp with 2 to 3 hard bands), multiplied by albedo, plus a powered and thresholded rim term for the edge light. One master, one `MI_` per character.
3. **Post process volume** — screen-space halftone from `T_Halftone` at 10 to 15 percent opacity into the shadow regions, plus `T_LUT_Act01` colour grading: cold, desaturated, heavy fog.

The three source textures already exist as PNGs at `Art/Generated/` — `T_Ramp_3Band.png`, `T_Halftone.png`, `T_LUT_Act01.png`, produced by `Tools/make_look_textures.py`. Import them with **sRGB off** and **no mipmaps** for the ramp and the LUT; the LUT's texture group must be **ColorLookupTable**.

The whole rain-to-clear narrative arc lives in this layer plus a Niagara rain rate parameter, both driven from `PDA_BossData`. It is a Sequencer track and a curve, not new art.

---

## Stage 6 — UI

- `WBP_HUD` — health, poise and pencil wear meters for both fighters, bound to `BPC_Combat`. All three values are already on the component.
- `WBP_WinLose`.
- `WBP_ActIntro` — hosts the comic panels from `PDA_BossData.IntroPanels`.
- UI textures in the UI group at 2048.

---

## Stage 7 — Audio and VFX

**MetaSounds:**

- `MS_Impact_BoatHook` with pitch and timbre randomisation so repeated hits do not fatigue.
- `MS_Music_Act01` with act state as an input parameter, crossfading stems.
- `MS_Rain_Bed`, its intensity parameter shared with the Niagara rain rate.

**Size discipline — the highest-risk bucket in the project:** mono for all SFX, compression quality 40 to 50, music at 44.1 kHz stereo, stream caching on for music. Uncompressed or stereo-everywhere audio is the most common way a project like this blows past 2 GB.

**Niagara, in priority order:**

1. **Impact bursts** — stylized flipbook flash, not sparks. This is what sells hits.
2. **Rain** — one GPU sprite system, intensity as a user parameter driven per act. The central visual motif; make it good.
3. **Weapon trails** — ribbon renderer, socket-driven.
4. Dust and debris on landings and dodges.

All VFX textures at 512. Flipbooks are the biggest VFX texture cost — one 4x4 atlas at 512 covers most impacts.

---

## Stage 8 — Package Act 1

```
RunUAT BuildCookRun -project="C:/Users/gokul/Documents/Unreal Projects/Ballast/Ballast.uproject" ^
  -noP4 -platform=Win64 -clientconfig=Shipping ^
  -cook -allmaps -build -stage -pak -archive ^
  -archivedirectory="C:/Users/gokul/Documents/Unreal Projects/Ballast/Builds"
```

`DefaultGame.ini` already sets Shipping, `bCookAll=False` and compressed packages. Add `L_Act01_Dock` to `+MapsToCook` before the first cook.

Then audit in this order:

1. **Size Map** on the GameMode and the arena — shows what each pulls in.
2. **Asset Audit** sorted by disk size descending — fix the top 20.
3. **Reference Viewer** — find why anything large is still being cooked. Usually one stray hard reference in a Blueprint.

`Builds/` is gitignored. Do not commit the packaged output; it would blow the LFS quota on its own.

**Done means:** the packaged `.exe` launches outside the editor, Act 1 plays start to finish, and the archive is comfortably under 2 GB.

---

## Editor automation notes

Both learned the hard way; both will waste your time again if forgotten.

- **The MCP listener does not autostart.** Launch with `-ExecCmds=ModelContextProtocol.StartServer`.
- **`UserDefinedEnum` cannot be created through automation.** `AttackState` (0 Idle, 1 Windup, 2 Active, 3 Recovery, 4 Stagger) and attack `Kind` (1 light, 2 heavy, 3 special) are plain integers with documented constants.
- **`IsValid` terminates the exec branch it sits in** in the graph DSL. No statement may follow it at the same level; move the rest inside its continuation, or before it.
- **Instanced sub-objects cannot be set through `set_properties`.** The array slot is created but the object stays null. This is why `IA_Move` and `IA_MoveLeft` are two actions instead of one axis with a Negate modifier.
- **No tool can save an untitled level.** Duplicate an existing map instead — `L_Act01_Dock` was made by duplicating `/Engine/Maps/Templates/Template_Default`.

---

## Before every push

1. Save all assets in the editor. Unsaved `.uasset` changes are invisible to git.
2. `git status` — confirm nothing under `Art/` or `Tools/blender/` is staged. If it is, you edited the other machine's files.
3. Append an entry to `Docs/HANDOFF.md` saying what you delivered and what you need from the Blender side.
4. Push to `feature/unreal`; merge to `main` when the stage is verified.
