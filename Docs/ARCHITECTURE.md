# BALLAST — Architecture

## The one decision everything else rests on: the 2.5D plane

Movement is constrained to a single plane. On `BP_BallastCharacter`'s CharacterMovement defaults:

- Constrain to Plane: **true**
- Plane Constraint Normal: **(0, 1, 0)**
- Snap to Plane at Start: **true**

This is not a stylistic choice. It collapses collision and hit detection to two dimensions so attacks cannot whiff past an enemy in depth; it reduces AI navigation to approach, retreat, and spacing with no pathfinding; it means animation never blends across 360 degrees; and it turns arena design into a side-on strip.

The camera follows from the same decision. `BP_CombatCamera` is a spring arm with all rotation inheritance off, sitting on the negative Y axis, interpolating its X position to the midpoint between the two fighters and its arm length to their separation. That single behaviour is most of the genre's camera feel.

## Data assets are the content pipeline

Two schemas carry the whole game.

**`PDA_WeaponData`** — mesh, attach socket, three light-combo montages, heavy attack, special, reach, recovery scale, poise damage, trail VFX, impact sound.

**`PDA_BossData`** — character mesh, a weapon reference, a StateTree brain, max health, max poise, phase thresholds, arena, grading LUT, music state, intro panels. Arena, LUT, and panels are soft references so an act's content loads when that act starts rather than all at once.

The key move: **the boss and the player read from the same weapon asset.** When the player takes Gaff's boat hook, `DA_Weapon_BoatHook` is assigned to the player's combat component, and every animation authored for Gaff becomes a player moveset. Five bosses and five weapons yield ten movesets from five sets of animations.

This works only under one discipline, which is non-negotiable: **every character shares one skeleton.** Same bone names, same hierarchy. Mesh proportions may differ; the rig may not.

## Combat

`BPC_Combat` is an ActorComponent owning the current weapon data, the combo index, a roughly 0.2 second input buffer, an attack state (Idle, Windup, Active, Recovery, Stagger), and the three resources: health, poise, and pencil wear.

The flow of a single attack, in order:

1. Input arrives and enters the buffer.
2. The montage section for the current combo index plays.
3. `ANS_HitWindow`, an AnimNotifyState inside the montage, opens the damage window.
4. While open, a sphere trace runs each tick between two weapon sockets.
5. On a confirmed hit: damage, poise damage, hitstop, knockback.

**Hitstop matters more than features.** On every confirmed hit, global time dilation drops to 0.05 and returns to 1.0 after 0.06 seconds of real time. In Blueprint a Delay node is itself dilated, so the wait is `0.06 x 0.05 = 0.003` on a Delay, or a timer configured to ignore dilation. Pair it with a camera shake and a Niagara impact burst.

**Motion Warping** is on both characters, with a warp target notify in each attack montage aimed at the locked opponent. Without it attacks either whiff at range or snap unnaturally.

**The Gameplay Ability System is deliberately not used.** It is the architecturally correct answer and it would consume weeks. `BPC_Combat` does everything this project needs.

## Rendering: three stacked layers

1. **Outlines** — `PPM_Outline`, a post-process material at Before Tonemapping, running a 3x3 Sobel kernel over scene CustomDepth and WorldNormal and outputting black where the gradient is strong. Custom Depth is enabled per-actor on characters and hero props only, so outlines land on what matters.
2. **Cel shading** — `M_CelMaster` uses the Unlit shading model and computes lighting by hand: the vertex normal dotted against a directional parameter, sampled through a 1x64 ramp texture with two or three hard bands, multiplied by albedo, plus a powered and thresholded rim term. One master material, one instance per character.
3. **Halftone and grading** — a screen-space halftone at 10 to 15 percent opacity into the shadow regions, and one colour grading LUT per act driven by `PDA_BossData`.

The narrative's rain-to-clear arc lives entirely in layer 3 plus a Niagara rain rate parameter. It is a Sequencer track and a curve, not new art.

## Per-act template

Once Act 1 exists, each further act is: a boss data asset, a weapon data asset, a proportion variant of the base mesh, a weapon mesh, fourteen animations, a two-phase StateTree, an arena assembled from an existing kit, a colour grading LUT, a MetaSound music state, eight comic panels, and a seam definition naming which piece of the boss's gear comes apart.

## Size discipline

Budget: engine baseline 600 MB, characters and weapons 80 MB, environments 250 MB, VFX 40 MB, Chaos geometry collections 60 MB, audio 250 MB, comic panels and UI 100 MB. Roughly 1.4 GB against a 2 GB ceiling.

Audio is the highest-risk bucket: mono for all SFX, compression quality 40 to 50, stream caching on for music. Geometry Collections are the second: fracture at most four or five hero props for the entire game and swap pre-broken static meshes everywhere else, which is visually identical during a 0.3 second impact.

---

## Editor automation notes

Two things about driving this project through the Unreal MCP layer, both learned the hard way:

**Start the editor with the server flag.** The MCP HTTP listener does not start on its own. Launch with:

```
UnrealEditor.exe Ballast.uproject -ExecCmds=ModelContextProtocol.StartServer
```

Without it the editor runs fine but nothing on port 8000 answers.

**No enum assets.** `UserDefinedEnum` cannot be created through the automation layer, so `AttackState` and the attack `Kind` are plain integers with fixed, documented constants:

| AttackState | | Kind | |
| --- | --- | --- | --- |
| 0 | Idle | 1 | Light |
| 1 | Windup | 2 | Heavy |
| 2 | Active | 3 | Special |
| 3 | Recovery | | |
| 4 | Stagger | | |

If a real enum is ever added by hand, the integer variables can be retyped and the `switch`/comparison sites follow.

**`IsValid` ends the branch it sits in.** In the graph DSL a multi-exec node terminates the enclosing exec flow, so no statement may follow an `IsValid` at the same level - everything after it has to move inside its continuation, or before it. This is why `BP_BossCharacter`'s BeginPlay does its mesh swap last.

**Instanced sub-objects cannot be authored through `set_properties`.** Passing a class path for an instanced property creates the array slot but leaves the object null. This is why `IA_Move` and `IA_MoveLeft` exist as two separate input actions instead of one axis with a Negate modifier on the A key: the modifier silently would not instantiate, and a movement axis that only moves right is worse than one extra asset. `MoveLeftAlongPlane` on the character applies the sign instead. If the modifier is ever added by hand in the editor, the second action and wrapper can both go.
