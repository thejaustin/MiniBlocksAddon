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
