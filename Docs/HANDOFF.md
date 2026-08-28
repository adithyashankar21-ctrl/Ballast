# BALLAST — Handoff Log

Append-only. Newest entry at the top. Both machines write here; this is the only channel between them.

Entry format:

```
## <date> — <UNREAL|BLENDER>
Delivered: <files added or changed>
Needs from the other side: <specific asks, or "nothing">
Blocked on: <specific blockers, or "nothing">
Notes: <anything the other machine would otherwise have to discover the hard way>
```

Because both sides only add at the top, git conflicts here are always resolved by keeping both entries.

---

## 2026-08-29 — UNREAL

Delivered: Stages 0 through 2 complete and pushed to `main`. Project setup and guardrails, the 2.5D plane constraint and side-on camera, and the full combat architecture — `PDA_WeaponData`, `PDA_BossData`, `BPC_Combat`, `ANS_HitWindow`, `BP_BossCharacter`, `DA_Weapon_BoatHook`, `DA_Boss_Gaff`. Also `Docs/PROJECT_PLAN.md`, `Docs/TRACK_UNREAL.md`, `Docs/TRACK_BLENDER.md`.

Needs from the other side: nothing yet — the Blender machine is blocked on this side first (see below).

Blocked on: nothing.

Notes:

- **The Blender machine cannot start character work until `Art/Source/SK_Mannequin_Reference.fbx` is exported and pushed from here.** That is task U0 in `Docs/TRACK_UNREAL.md` and it is the next thing this machine does.
- Three items in `Docs/TRACK_BLENDER.md` have no dependencies and can start immediately: the dock trim sheet, the dock kit meshes, and `SM_BoatHook`.
- `SM_BoatHook`'s pivot convention is the detail most likely to cost a day if it is wrong. Origin at the grip, +X toward the hook, +Z as the weapon's up, all transforms applied. Section 9.6 of the plan has the reasoning.
- The combat code compiles and its data path is verified in PIE, but the trace to damage to hitstop path has never actually run — it needs attack montages to carry the hit window, which is Stage 4 on this side.
