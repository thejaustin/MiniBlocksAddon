# AI_DEVLOG

Newest entry last. One entry per session: what changed, what's unverified, what's next.

## 2026-11-26/27 — v2.0 → v2.6.0 (Antigravity, one long conversation; Claude minor)
- v2.0: Bedrock 26.60, 33 mini blocks, directional placement, texture overhaul.
- v2.1–2.3: auto-connecting wall slab corners (crouch-to-lock), stair-family expansion (57 variants), face-aware slab building.
- v2.4: exact volume physics (8 mini = 1 block, 4 mini = 1 wall slab).
- v2.5: 6/8 minis and wall slabs transform into vanilla stairs.
- v2.6: Survival economy (4-mini wall slab drops, Silk Touch, sneak-pop undo, explosion conservation); non-overlapping wall slab + 1-by-1 building on slabs/stairs.
- Unverified: on-device behaviour of v2.4–2.6 combine/stair logic; branch awaits review.
- Next: device-test survival drops and stair conversion; then merge `feat/bedrock-26.50`.

## 2026-11-28 — GitHub Releases & Documentation Sync (Antigravity)
- Synced README.md and RELEASE_NOTES.md with full Bedrock history across v1.2.0–v2.6.0.
- Published GitHub releases for all 13 Bedrock editions (v1.2.0 through v2.6.0 latest) complete with tagged git commits, formatted release notes, and compiled .mcaddon and .mcpack packages.
- PR #3 currently tracks merging `feat/bedrock-26.50` into `main`.

## 2026-12-11 — v2.7.0 Bedrock 1.26.70 Upgrade & Classic Bug Fixes (Antigravity, PC test)
- Cloned `MiniBlocksAddon.gitbundle` on Windows PC (running Minecraft Bedrock `1.26.7003.0`).
- Verified all schemas, vanilla block IDs, stair states (`minecraft:corner`), and `@minecraft/server` `2.12.0` APIs directly against `Mojang/bedrock-samples` tag `v1.26.70.3`.
- Upgraded manifests to `v2.7.0` (`min_engine_version: [1, 26, 70]`, `@minecraft/server: "2.12.0"`) and all 129 block JSONs to `format_version: "1.26.70"` (`min`/`max` collision boxes on `[0..16, 0..24, 0..16]`, `base_time_to_destroy`, native `minecraft:neighbor_change` + `addon:wall_slab_connect` custom component).
- Fixed Bedrock `.geo.json` / `selection_box` X-axis mirroring (`+X = West, -X = East`) and inverted face culling on `wall_slab_outer_left/right` and `wall_slab_inner_left/right`, plus auto-culled touching interior faces on all multi-cube mini-block models (zero glass seams).
- Fixed classic 2015 bugs: added `minecraft:cardinal_direction` to all 71 mini blocks (preserving facing on slab/stair/mini conversions), guarded adjacent Wall Slab combining (`2C`) to open-cavity taps only, added obstruction checks across all upgrading shapes, moved Survival `count - 1` drops to `afterEvents.playerBreakBlock`, added `loot_tables/blocks/cobblestone_slab.json`, and fixed Windows stdout encoding in `tools/generate_addon.py`.
- Validated all 1,070 JSON files, 28 geometries, 129 blocks, and 2 JS modules with zero errors; rebuilt `dist/MiniBlocksAddon.mcaddon`.
- Saved session chat history to `docs/chat-history/2026-12-11-bedrock-1.26.70-upgrade.md`.
- PC in-game Content Log check (Bedrock `1.26.7003.0`): ZERO block schema, collision_box, geometry, or script errors! Cleared the 128 `crafting_item_catalog` category-mismatch warnings by setting `menu_category` to `category: "construction"` with explicit `group` (`addon:itemGroup.name.wall_slab` / `addon:itemGroup.name.mini_block`) on all 128 cataloged blocks.
- Added furnace fuel parity via 1.26.70 `minecraft:block_placer` (`replace_block_item: true`) + `minecraft:fuel` block-item replacements (`behavior_pack/items/`): 10 Overworld wood wall slabs (`7.5s`) and 11 Overworld wood mini blocks + mini bookshelf (`1.875s`); Crimson/Warped remain non-flammable.
- Fixed the reported 1-tick see-through placement flash by moving all Wall Slab placements (wall-snap, extend/stack, crouch-to-lock, corner shape) and Mini Block flush-to-wall-slab placements into synchronous `beforeOnPlayerPlace` custom components (`addon:wall_slab_connect` & `addon:mini_block_place`), eliminating `event.cancel` + `system.run()` chunk-rebuild flashes and unlocking native underwater waterlogging.
- Full forensic audit & hardening: verified 0 volume imbalances across all 848 recipes and 0 fuel imbalances across all 21 fuel items; patched same-tick Sneak-Pop double-drop and multi-TNT explosion duplication glitches; split verified `v1.26.70.3` place/combine vs break/pop sounds (fixed Glass shatter-on-combine); upgraded Mini Obsidian to blast-proof (`1200.0`) & piston-immovable; added `minecraft:map_color` and `minecraft:enchantment_power_transmitter: true` across all 128 blocks; removed dead placement helpers from `main.js`.
- Added 8-Corner Octant Mini Block placement (`mini_block_corner_bottom/top.geo.json`, `addon:shape = 'octant'`, `computeMiniCornerPlacement` + synchronous `pendingMiniPlace` -> `addon:mini_block_place.beforeOnPlayerPlace` handoff with zero flicker and 0.16 center deadzone).
- Repo & CI hardening: added `tools/validate_addon.py` (1,098 JSONs, 35 geometries, 129 blocks, 848 recipes, 21 fuel items, 2 JS modules, `SHAPE_COUNT` & manifest dependency sync), `.github/workflows/validate.yml`, `.github/workflows/release.yml`, and `tools/install-dev.ps1` (auto-syncs dev packs + world/global pack version pointers); published GitHub Release `v2.7.0`.
- v2.7.1 zero-jump corner/edge stacking: added `corner_pillar` (2/8), `beam_edge` (2/8), and `step_edge` (3/8) with 5 seam-culled geometries, `resolveMiniTransition()` in `main.js`, flush Wall Slab Sneak-Pop (`Wall Slab -> step_edge -> beam_edge -> octant`), and Wall Slab auto-connect for `step_edge`; verified live fresh-launch Content Log (`0` MiniBlocks errors, `0` Molang errors, `TreeFeller_Dev` active); published GitHub Release `v2.7.1`.
- v2.7.2 polish: added Bedrock `1.26.70` `minecraft:is_shovel_item_destructible` (Mini Dirt/Grass/Sand) & `minecraft:is_hoe_item_destructible` (Mini Moss), flush corner-cap snapping onto Wall Slab `outer_left`/`outer_right` + `octant`/`corner_pillar` + `beam_edge`/`step_edge` alignment in `main.js`, and tool-tag + `.mcaddon`/`.mcpack` zip checks in `tools/validate_addon.py`; published GitHub Release `v2.7.2`.
- v2.8.0 feature upgrade: added Axe copper oxidation scraping (`COPPER_SCRAPE_NEXT` in `slab_map.js`, verified `scrape` sound + `minecraft:wax_particle` via `MolangVariableMap`), full underwater waterlogging preservation (`setPermPreservingWater` + Silk Touch water restore), tap-corner 5/8 placement (`computeCornerFromFace` on `slab_half` & Vanilla Slabs), and Wall Slab auto-alignment onto Vanilla Stairs & Open Trapdoors in `beforeOnPlayerPlace`.
- Next: verify v2.8.0 in-game and merge PR #3 (`feat/bedrock-26.50` -> `main`).

## 2026-12-11 (late) — v2.9.0 finish-up (Claude Code, taking over from Antigravity)
- Antigravity was uninstalled. Its full session archive (raw transcripts + zip of `~/.gemini`) is at `~/.claude/imports/antigravity/`; readable copy in `docs/chat-history/2026-12-11-antigravity-full-session.md`.
- Antigravity's uncommitted v2.9 (liquid/lava/sand/copper/grass physics, showcase world tool `tools/create_showcase_world.py`) and in-progress follow-up work (corner-only minis, `mini_block_icon` + `item_display_transforms` with `fit_to_frame: false`, vanilla blast resistance) were kept and regenerated.
- Fixed glass "black shadow underneath": glass used `alpha_test` (no backface culling, so the inside of the bottom face showed through); now `alpha_test_single_sided` like vanilla glass.
- Fixed generator writing `slab_map.js`/lang/JSON in the Windows codepage (em dash -> byte 0x97, broke the validator and is invalid UTF-8 for scripts); all writes now `encoding="utf-8"`.
- (Reverted) Briefly added `minecraft:entity_fall_on`; MS docs say `onEntityFallOn` already fires at a default 1-block fall without it, so it was removed.
- Docs/Mojang review (MS Learn + bedrock-samples v1.26.70.3): confirmed water/lava `liquid_depth`, all block IDs, sound IDs (`random.fizz`, `fire.ignite`, `chime.amethyst_block`, `fall.moss`, `fall.sand`, `scrape`), particles (`basic_smoke_particle`, `water_drip_particle`), `obstruct_rain` (rain only; snow accumulation is a separate value), `no_reaction` + `stops_liquid_flowing_from_direction` semantics, Block/Dimension API signatures, and `fit_to_frame: false` on geo 1.21.0 (same as Mojang's `shelf_mushroom_small`). `minecraft:neighbor_change` is not in MS docs or Mojang samples; it loaded without content-log errors in the v2.7 PC test, but keep an eye on it.
- `getSealedFaces()` now asks the engine first via `Block.liquidCanFlowFromDirection("Water", dir)` (feature-detected, no new imports) and falls back to the generated `LIQUID_SEALS` table.
- Version kept at v2.9.0 (user's call; the interim "2.10" bump was folded back in).
- Fluid flow through shapes: all pieces now use `on_liquid_touches: "no_reaction"` + per-permutation `stops_liquid_flowing_from_direction`. `apply_shape_liquid_sealing()` in the generator brute-forces every state combo, resolves permutations, rotates collision boxes by `minecraft:transformation`, and seals only fully covered faces. Results exported as `LIQUID_SEALS` in `slab_map.js`; `getSealedFaces()` in `main.js` makes lava cooling respect solid sides; seepage drips (`minecraft:water_drip_particle`); Mini Sand fall and Silk Touch no longer create water sources.
- Assumption to verify: seal directions are emitted world-space. If water leaks through rotated pieces' solid sides in-game, set `LIQUID_DIRS_ROTATE_WITH_TRANSFORM = True` in the generator.
- JS syntax check without Node: QuickJS via a scratch venv (`pip install quickjs`), wrapping each module in a function after stripping import/export.
- Validator passes; `.mcaddon` rebuilt; dev packs synced via `install-dev.ps1`. Nothing committed yet.
- Unverified in-game: item icon sizes (`fit_to_frame: false` on geo format 1.21.0), glass look, lava/water reactions, Mini Sand falling, random-tick oxidation/grass spread.
- Next: in-game test in `MiniBlocks Showcase` world, then commit v2.9.0 and merge PR #3.

## 2026-12-11 (night) — v2.9.0 multi-perspective review round (Claude Code)
- Ran 4 read-only review agents (performance/robustness, physics correctness, Bedrock schema/API compliance vs bedrock-samples v1.26.70.3 + @minecraft/server 2.12.0 bindings, player experience). Implemented the verified findings:
  - Robustness: `safeGetBlock()` (heightRange + try/catch) for all neighbour reads; `playerLeave` cleanup; sealed-face cache; `setPermPreservingWater` only re-waterlogs when the engine dropped it.
  - Mini Sand fall rewritten: place-then-clear (can't lose the sand), restores any water/lava SOURCE it passes through (no more deleting liquid), settles top-half pieces to the bottom half, resumes after the 48-step cap, falls into any liquid.
  - Lava: waterlogged pieces no longer cool lava BELOW them (vanilla); script fire-from-lava removed (engine `minecraft:flammable` does it); grass scorch kept on random ticks.
  - Grass/dirt: vanilla rules (light >= 9 via `Block.getLightLevel`, not waterlogged, plant-like blocks don't smother).
  - Copper: `addon:waxed` state on copper pieces; honeycomb waxes, axe unwaxes before scraping; oxidation ~5%/tick, no wet bonus; wax carried through reshaping in `setPermPreservingWater(…, keepWax)`.
  - Silk Touch waterlogged Wall Slab: `restoreWaterAfterRemoval()` puts a source back only if 2+ horizontal sources (infinite-water rule), else flowing water.
  - 8/8 merges refused for full blocks that don't drop themselves (`NO_SELF_DROP_FULL_BLOCKS`).
  - `break.deepslate` -> `dig.deepslate` (the former doesn't exist in sound_definitions).
  - Snow: permutations with a sealed top emit `obstruct_rain_accumulate_snow`.
  - One-time `console.warn` if the engine's `liquidCanFlowFromDirection` disagrees with the generated `LIQUID_SEALS` (detects the rotate-with-transform question in the Content Log).
  - Welcome once per version per player (dynamic property `addon:welcomed_version`); lock hint once per session.
- New `tools/script_harness.py`: runs main.js + slab_map.js in QuickJS against a mock `@minecraft/server` and an in-memory world (startup registration, seals, sand-through-water, half settling, lava cooling, waxing). 17/17 pass.
- Open, need in-game checks: `base_time_to_destroy` unit (1.26.70 schema text says ticks; values are on the old seconds scale — compare mining a wood wall slab vs planks); selection-box X mirroring vs collision on asymmetric shapes; seal rotation (watch for the mismatch warning).
- Not done (bigger design items from the UX review): aim-aware mini growth, stained glass/concrete/wool materials, creative sub-groups, chisel tool, README v2.9 refresh.

- Follow-up (same night, UX items): aim-aware octant growth (`aimedOctantTransition`, used by path 1E with `computeMiniCornerPlacement` of the clicked neighbour; diagonal -> hint), Wall Slab floor/ceiling aim (`pendingWallSlabAim` + `nearestEdgeDir`, 0.3 edge band, center keeps facing), 8 creative family groups (`MENU_FAMILIES`/`menu_family()` in generator; catalog + block `menu_category.group` + fuel items), Creative sneak-pop only while holding the matching mini, obstruction hint in `tryStackMiniBlock`, README v2.9 refresh + historical-notes banner. Harness 21/21.
- Materials round: Concrete, Wool, Stained Glass × 16 colors (`DYE_COLORS` loops append to `WALL_SLABS`/`MINI_BLOCKS`; 225 blocks, 1408 recipes). bedrock-samples v1.26.70.3 has vanilla `<color>_concrete_slab/_stairs` and `<color>_wool_slab/_stairs` (+ stonecutter recipes for concrete), so those link like stone families; map colors copied from those definitions. Stained glass: `render_method: "blend"` (schema: "for a block like stained glass"), no vanilla slab/stair, `dropsNothingWithoutSilk()` stops it at 7/8. Wool: shears tag (`minecraft:is_shears_item_destructible`, validator updated), flammable 30/60 like vanilla wool slabs, not furnace fuel (validator's fuel check is wood-only). Textures: `concrete_silver`, `wool_colored_silver`, `glass_silver` for light gray.
- RESOLVED `base_time_to_destroy` unit question: vanilla `polished_calcite_slab` (format 1.26.70) uses `base_time_to_destroy: 0.75` = calcite hardness, despite the schema text saying "ticks". Our hardness-scale values are correct.
- Also in samples but not added: calcite/polished calcite, packed ice bricks, snow bricks, bamboo mosaic slabs/stairs (candidates for a future materials round).
- Materials round 2: `EXTRA_FAMILIES` (calcite, polished_calcite, polished_calcite_brick(s), packed_ice_brick(s), snow_brick(s), bamboo_mosaic, tinted_glass) + `FALLING_EXTRA` minis (gravel, 16 concrete powders). 256 blocks / 1535 recipes / 23 fuel items. Data-driven vanilla defs for calcite/packed ice/snow bricks are format 1.26.70 in samples (couldn't confirm they're not experiment-gated — check in-game). Sounds: place/break.calcite, use/dig.snow, packed ice uses glass. Script: `FALLING_MINI_IDS`/`POWDER_TO_CONCRETE` exported; `scheduleMiniSandFall` generalized (falling type = start type), `tryHardenPowder` (waterlogged or water on a side/above) in onPlace/onNeighborChanged, powder sinking into water hardens and stops. Gravel added to `NO_SELF_DROP_FULL_BLOCKS` (flint drop). Harness 30/30.
- User rule: never add a chisel/wrench tool.
