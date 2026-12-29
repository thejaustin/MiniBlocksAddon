# Mini Blocks Mod & Wall Slabs — Changelog & Historical Archive
*Originally created by thejaustin for MCPE; updated for Minecraft: Bedrock Edition.*

---

```text
   __  __ _       _   ____  _            _          __  __           _ 
  |  \/  (_)_ __ (_) | __ )| | ___   ___| | _____  |  \/  | ___   __| |
  | |\/| | | '_ \| | |  _ \| |/ _ \ / __| |/ / __| | |\/| |/ _ \ / _` |
  | |  | | | | | | | | |_) | | (_) | (__|   <\__ \ | |  | | (_) | (_| |
  |_|  |_|_|_| |_|_| |____/|_|\___/ \___|_|\_\___/ |_|  |_|\___/ \__,_|
        --- The Classic MCPE Mod by thejaustin, Reborn for Bedrock ---
```

> **MinecraftForum.net Archive: MCPE Mods Section**  
> **Original Release Date:** January 16, 2015  
> **Original Thread:** `[0.10.x - 0.11.1] [MOD] Mini Blocks Mod - Wall Slabs, Correct Lighting & Auto-Updates! [by thejaustin]`  
> **Bedrock Edition Target:** Minecraft 1.26.x

---

### Historical Code Header (miniblocks_v1.9.bin)
```text
// =========================================================================
// Mini Blocks Mod v1.3.0 by thejaustin
// Don't steal this code! Do not take it as your own!
// Originally made for MCPE 0.10.x / 0.11.1; updated for Bedrock 1.26.x.
// Directional placement logic originally credited to androidKaghon.
// =========================================================================
```

### Historical Client Join Chat
```text
[Chat] Welcome back to Minecraft PE!
[Chat] You are using the Mini Blocks Mod v1.2.0!
[Chat] This Mod was created by thejaustin
[Chat] v1.2.0 Changelog: Wall Slabs can be combined (FINALLY FIXED... AGAIN!)
[Chat] Directional placement: FINALLY FIXED (again)! ...Well, for wall slabs at least.
[Chat] Follow me on Twitter, @thejaustin!
```

### Historical Update Dialog (ModPE)
```text
┌─────────────────────────────────────────────────────────────────┐
│ thejaustin's Mini Blocks Mod has an update!                     │
├─────────────────────────────────────────────────────────────────┤
│ thejaustin's Mini Blocks Mod has an update!                     │
│ Do you want to update it now?                                   │
│ Current version: v1.9 / v2.0 Beta (MCPE)                        │
│ New version: v1.2.0 (Bedrock 1.26.x)                            │
│                                                                 │
│           [ Maybe Later ]         [ Update it! ]                │
└─────────────────────────────────────────────────────────────────┘
> [Mini Blocks] thejaustin's Mini Blocks Mod has been downloaded and is enabled!
```

---

## Project History: MCPE 0.10.x to Bedrock 1.26.x

The **Mini Blocks Mod** was first released to the world on **January 16, 2015** via MinecraftForum, built as a ModPE script for BlockLauncher on MCPE 0.10.x.

### Inspirations: Carpenter's Blocks, Chisels & Bits, and Little Blocks
The project grew out of three landmark modding inspirations from that era:
1. **Carpenter's Blocks (Java Edition PC by Mineshopper)**: The direct mechanical inspiration for **Wall Slabs**. Carpenter's Blocks revolutionized Minecraft building by introducing customizable architectural geometry, slopes, and vertical panels/slabs. Because mobile MCPE in 2015 had no carpenter's hammer or frame tools, Austin translated the desire for vertical half-blocks into dedicated, craftable blocks: **Wall Slabs**, crafted using 3 blocks in a vertical column (`["aba", "aba", "aba"]`), directly mirroring vanilla's horizontal slab recipe.
2. **The Little Blocks Mod (Java Edition PC by SlimeVoid / Gullibility & Vengeeur)**: Sparked the widespread dream of micro-scale detailing by fitting 512 sub-blocks in a single coordinate, inspiring the miniature decorative block scale in MCPE.
3. **Chisels & Bits (Java Edition PC by AlgorithmX2)**: Further fueled the passion for micro-voxel detailing and sub-block sculpting, proving that Minecraft builders craved precision decoration beyond full 1x1 meter cubes.

The project progressed through early experimental forum betas into GitHub releases under `thejaustin/ModPE`, introducing automatic in-game update verification, directional orientation math, and wall slab combining mechanics. Following the v1.9 release, work began on a highly anticipated **v2.0 Beta**, announced and tested on the Minecraft Forums, aiming to overhaul collision boundaries, expand the mini block catalog, and rewrite the underlying script structure. As MCPE shifted away from ModPE scripting toward native C++ and modern add-ons, v2.0 Beta remained the unfinished frontier of the mod.

### Repository Lineage: Combining `thejaustin/ModPE` & `thejaustin/MiniBlocksAddon`
Tracing the codebases across GitHub highlights how development transitioned across two primary repositories:
1. **`thejaustin/ModPE` (2015–2018) — The Original ModPE Home**:
   * **Distribution & Script Hosting**: The original JavaScript mod lived at [`thejaustin/ModPE`](https://github.com/thejaustin/ModPE), serving as both the open-source repository and the live update backend for BlockLauncher.
   * **Auto-Update Endpoint**: The in-game `AlertDialog` auto-updater polled `raw.githubusercontent.com/thejaustin/ModPE/master/MiniBlocksVersion` (which reached `v1.9`) and displayed update notifications dynamically based on `changelog` (*"Improved placement, re-wrote EVERYTHING, added ACTUAL MINI BLOCKS, removed glass wall slabs, and bug fixes."*).
   * **Companion Work**: Also hosted related ModPE experiments such as `Shards-Mod`.
2. **Repository Transition & Modern Consolidation**:
   * While an early placeholder repository ([`thejaustin/MCBedrock`](https://github.com/thejaustin/MCBedrock)) was created in May 2023 for general Bedrock experimentation, it remained inactive with only an initial commit.
   * On **December 26, 2024**, [`thejaustin/MiniBlocksAddon`](https://github.com/thejaustin/MiniBlocksAddon) was established as the dedicated repository for the Bedrock port (*"Welcome to the FUTURE of the Mini Blocks Mod! Now in Bedrock Addon form!"*).
   * Early block schemas were prepared on branch `feat/initial-addon-structure` and merged into `main` by Google Labs Jules in March 2026 (PR #1).
   * In October 2026, development continued natively on-device in Termux using Claude Code, migrating schemas to Bedrock 1.21/1.26.20 and authoring the Python generator scripts in `tools/`.
   * In November 2026, Antigravity finalized mobile touch-control combining, visual iconography, texture namespacing, and full release packaging directly on Termux over loopback ADB.

---

## Code Archaeology: The 2014–2015 ModPE Heritage

Looking under the hood of `miniblocks_v1.9.bin` reveals an authentic snapshot of early MCPE modding culture: an enthusiastic patchwork of community-shared code snippets, reverse-engineered hacks, and creative workarounds stitched together in mobile text editors.

### The "Copy Paste Edit" Modding Tradition
In true early modding tradition, development was defined by that classic **copy paste edit** workflow: discovering snippets and techniques across the forums, pasting them into a mobile code editor, tweaking and modifying them to fit what you wanted to build, and stitching them together into something brand new.

Despite the iconic top disclaimer (`"//Don't steal this code! Do not take it as your own!"`), the script was an authentic product of that copy-paste-edit era. Tracing the source code reveals the community building blocks that came together:

#### 1. Directional Facing & `findYaw()` — androidKaghon
* **Original Attribution**: `"The 'Blocks turn in the direction you're facing' code was made by androidKaghon, so thanks!"`
* **Historical Origin**: **androidKaghon** was an active MCPE mod developer best known for creating the early *Ender Chest Mod* for MCPE 0.9.x–0.11.x. Because BlockLauncher lacked directional block states, androidKaghon developed a mathematical snippet that took player yaw (`getYaw(getPlayerEnt()) + 45`), normalized the angle within a 0°–360° range, and selected the appropriate directional block ID.
* **The Recursive Quirk**: The original `findYaw()` implementation used recursion (`yaw = yaw - 360; findYaw();`) and included a line that played the `"step.stone"` sound effect on *every* recursive iteration—meaning placement calculations literally produced subtle stone clicking sounds while normalizing the angle!

#### 2. In-Game Auto-Updater — Desno365 & 500ISE Community Patterns
* **Implementation**: The script ran an asynchronous Java thread via Rhino reflection (`java.lang.Thread`, `java.net.URL`, `ctx.runOnUiThread`), checked `raw.githubusercontent.com/.../MiniBlocksVersion`, and displayed a native Android `AlertDialog.Builder`. When accepted, it downloaded the updated script, overwrote `modscripts/Mini Blocks Mod.js`, and hot-reloaded the engine via:
  ```javascript
  net.zhuoweizhang.mcpelauncher.ScriptManager.setEnabled(modpeFile, false);
  net.zhuoweizhang.mcpelauncher.ScriptManager.setEnabled(modpeFile, true);
  ```
* **Historical Lineage**: This pattern was popularized across MinecraftForum by **Desno365** (creator of Desno's ModPE Scripts and ModPE Script Manager) and **500 Internal Server Error (500ISE)**, relying on the internal APIs exposed by **Zhuowei Zhang**'s BlockLauncher (`mcpelauncher`).

#### 3. The 52-Block ID Multiplexing Workaround
* **The Constraint**: In MCPE 0.10.x, blocks had no directional permutations or block states.
* **The Solution**: Every single wall slab required **four separate global block IDs** from Minecraft's limited 0–255 ID range to represent its four cardinal rotations:
  * Stone Wall Slab consumed IDs `249`, `248`, `242`, and `241` (plus ID `192` for combined full blocks).
  * Across 13 slab variants, the mod consumed over 52 hardcoded block IDs!
* **Combining Logic**: Full-block merging was achieved through massive chains of `if (blockId == X && itemId == Y && side == Z)` statements calling `setTile(x, y, z, fullBlockId)` and `setTile(x, y, z±1, 0)`.

---

## Tooling Archaeology: Modern Multi-Agent Git Lineage

Tracing through the repository commit history reveals how the modern Bedrock revival was constructed across multiple AI coding harnesses—built predominantly on-device in Termux:

1. **Google Labs Jules (`google-labs-jules[bot]`) — March 2026**:
   * Jules, Google Labs' autonomous repository agent, contributed commit `ebd0b68` (merged via PR #1 `358873d`), performing initial parity updates and repository alignment.
2. **Claude (Sonnet 4.6 & Opus 5.5) on Termux (Android Mobile) — October 2026**:
   * Commits `6e69987` through `72b7504` were developed directly on an Android device inside Termux using Claude Code.
   * Migrated block definitions from 1.19 to 1.21 and 1.26 schema formats, replaced deprecated placement events with modern cardinal direction traits, built initial Python generator scripts in `tools/`, and implemented early `@minecraft/server` slab-combining scripting.
   *(Any exploratory Warp terminal sessions occurred ~a year prior on older/separate project setups; the entire recent Bedrock development stack ran natively on Termux).*
3. **Antigravity on Termux (Android Mobile) — November 2026**:
   * Finalized the release directly on-device using Termux over loopback ADB. Overhauled touch-control slab merging across all faces, generated custom pixel-art iconography, fixed terrain texture namespace collisions, resolved engine UUID duplicate import issues, and completed release packaging for mobile Bedrock.

---

## v1.2.0 Release Notes (Bedrock Edition)

### Wall Slab Combining: FINALLY FIXED (again)
* **Background**: Version 1.9 of the ModPE script established the mechanic:  
  `"v1.9 Changelog: Correct Lighting, & Wall Slabs can be combined!"`  
  In the original implementation, placing or clicking matching slabs swapped tile IDs directly via ModPE hooks.
* **Modern Touch Control Resolution**: In Bedrock Edition on mobile touch controls, interacting with the rear 8px boundary of a placed wall slab is unreliable. In v1.2.0:
  * **Direct Merge**: Interacting with any face of an existing wall slab while holding a matching slab item combines it into the full block.
  * **Adjacent Merge**: Placing a matching slab into the open half of an existing wall slab automatically combines them.
  * **Build Mode**: Sneaking allows placing adjacent wall slabs without triggering combining.
  * **Survival Parity**: Verifies build permissions, deducts the slab from the active inventory slot, and includes entity collision checks to avoid player or mob suffocation.

### Directional Placement: FINALLY FIXED (again)... Mostly
* **Background**: Original block orientation logic was implemented using player coordinate calculations, preserved in the legacy comment:  
  `"The 'Blocks turn in the direction you're facing' code was made by androidKaghon, so thanks!"`
* **Current Status**:
  * **Wall Slabs**: FINALLY FIXED (again). Wall slabs utilize native Bedrock cardinal placement direction traits (`minecraft:placement_direction`) to face the player upon placement.
  * **Mini Blocks**: Mini dirt places and renders as an 8x8x8 centered cube, but directional facing traits remain in development.

### Asset & System Polish
* **Correct Lighting Parity (`minecraft:light_dampening: 0`)**: Directly honors the original headline v1.9 feature (*"v1.9 Changelog: Correct Lighting, & Wall Slabs can be combined!"*), ensuring sunlight and ambient light pass through the empty half of all wall slabs without casting harsh opaque full-block shadows.
* **Flammability Physics (`minecraft:flammable`)**: Wood wall slabs (Oak, Spruce, Birch, Jungle, Acacia, Dark Oak) now catch and burn with vanilla plank fire physics, while stone, metal, and Nether wood slabs remain fire-resistant.
* **Audio Feedback**: Added dynamic placement sound effects (`dimension.playSound`) upon slab combining, matching the block material (`use.wood`, `use.stone`, `use.deepslate`, `use.copper`, etc.) for authentic game feel.
* **Script Hardening**: Added entity validity and AABB checks to `isObstructed`, and runtime active hotbar slot re-verification inside `system.run` to safeguard survival item deduction against slot-scrolling desyncs.
* **Geometry Modernization**: Aligned `mini_block.geo.json` and `slab.geo.json` to modern Bedrock `format_version: "1.21.0"` with standardized visible bounds.
* **Packaging Tooling**: Added `tools/package.py` and `--package` flag in `tools/generate_addon.py` for automated `.mcpack` and `.mcaddon` bundle creation, shared storage deployment, and media scanner triggering.
* **Pack Icon**: Added a custom 128x128 pixel-art `pack_icon.png` illustrating oak and stone brick wall slabs alongside the mini dirt block.
* **Manifests & Localization**: Formally branded manifests as `Mini Blocks Add-on (Behaviors)` and `Mini Blocks Add-on (Resources)`.
* **Texture Namespace**: Resolved terrain texture collisions with vanilla cobblestone and deepslate definitions.
* **Import Stability**: Generated fresh UUIDs and bumped versioning to `1.2.0`, resolving Bedrock's "Duplicate pack detected" import errors.
* **Engine Requirements**: Pinned `@minecraft/server` to stable `1.14.0` / `1.26.20` with `min_engine_version` set to `[1, 21, 0]`.

---

## Historical Version Archive

```text
=== v2.9.2 (Bedrock 26.70 — Chests Open Normally, Undo on Stairs & Slabs, Wool Quiets Sculk — 2026) ===
* [Feature] Undo on Vanilla Stairs & Slabs:
  - Sneak + Break with the matching Mini Block in hand now takes one cube off a Vanilla Stair (`6/8 -> 5/8`) or Vanilla Slab (`4/8 -> 3/8`). Mining with tools or an empty hand works as before.
* [Feature] Wool Behaves Like Wool:
  - Wool Wall Slabs and Mini Blocks quiet vibrations for Sculk Sensors and Wardens.
  - Wool and wood pieces that burn can also be set alight by lava.
* [Polish] Wall Slabs now line up with the back of a 6/8 Mini Stair.
* [Fix] Tapping a chest, furnace, door, sign or anything else you can use now uses it while you hold a Wall Slab or Mini Block. Crouch to build against it.
* [Fix] Pieces can now be placed normally against Bedrock.
* [Fix] Corner Pillars, Edge Beams and Wall Steps no longer grow into a player or mob, and are no longer blocked by one standing in the empty part of the block.
* [Fix] Building at the very top or bottom of the world no longer causes script errors.

=== v2.9.1 (Bedrock 26.70 — Solid-Face Fence/Wall Connections, Note Block Instruments & Lego Placement Parity — 2026) ===
* [Feature] Solid-Face Fence, Wall, Pane & Iron Bar Connections (`minecraft:connection_rule`):
  - Partial Mini Blocks and open Wall Slab sides no longer make fences, cobblestone walls, glass panes, or iron bars stretch into empty air (matching vanilla slabs).
  - Full-height solid vertical walls (`straight`/`locked`/`inner` Wall Slabs, `6/8` Mini Stairs, `7/8` Mini Blocks) connect cleanly on their covered faces only (matching vanilla stairs).
* [Feature] Vanilla Note Block Instrument Parity (`minecraft:instrument_sound`):
  - Placing a Note Block on top of any Wall Slab or Mini Block now plays its authentic Bedrock 1.26.70 instrument: Bass (`note.bassattack`) on Wood, Bass Drum (`note.bd`) on Stone/Brick/Concrete, Snare (`note.snare`) on Sand/Gravel/Powder, Hat (`note.hat`) on Glass/Sea Lantern, Guitar (`note.guitar`) on Wool, Bell/Iron Xylophone/Bit/Chime/Pling on Gold/Iron/Emerald/Ice/Glowstone, and Copper Trumpets (`note.trumpet` through `note.trumpet_oxidized`) on Copper pieces.
* [Polish] Default Minecraft / Lego Placement & Combination Parity:
  - Holding a Wall Slab and clicking an **outer** cell-boundary face of a matching Mini Block now places the Wall Slab in the adjacent cell instead of merging inside the Mini Block's cell (matching the Mini Block outer/inner face rule).
  - Holding a Mini Block and tapping a neighboring floor or wall pointing into the open cavity of an adjacent matching Wall Slab, Vanilla Horizontal Slab, or Vanilla Stair now snaps the Mini Block directly into that open space (`4/8 -> 5/8` or `6/8 -> 7/8`).
  - Added exact 8x8x8 octant obstruction checking (`isOctantObstructed`) on Mini Block placement so pieces never clip inside a player or mob.
* [Fix] Falling Physics Completeness:
  - Explosions that clear support under Mini Sand, Mini Gravel, or Mini Concrete Powder now trigger gravity so unsupported pieces fall into the crater like vanilla sand.
  - Sneak + Break ("Pop 1 Off") on a falling Mini Block now immediately settles any piece left hanging in the top half of its cell.

=== v2.9.0 (Bedrock 26.70 — Corner-Only Mini Blocks, Smaller Item Icons, Clear Glass & Liquid/Nature Physics — 2026) ===
* [Change] Default Minecraft / Lego-Style Corner Building:
  - Removed the centered "middle" Mini Block placement. Every Mini Block now snaps into the nearest of the 8 corners (floor, ceiling, walls, and on top of Wall Slabs and edge shapes). Centered Mini Blocks already in your worlds are kept.
  - Clicking an **outer** cell-boundary face of a Mini Block extends outward into the neighboring block (just like vanilla slabs and Lego bricks), while clicking an **inner** open face snaps and combines inside the same cell.
  - Aim-aware growth works across 1/8 through 4/8 (`octant`, `corner_pillar`, `beam_edge`, `corner`, `step_edge`, `slab_half`, plus left/right Wall Slab inner faces) so tapping an adjacent block pointing into an open slot grows right where you aimed.
  - All materials complete cleanly to 8/8 full vanilla blocks (matching default Minecraft & Lego volume rules).
  - Growing a piece that's blocked by a player or mob now tells you why instead of silently placing the Mini Block elsewhere.
* [Change] Wall Slabs Go Where You Aim on Floors & Ceilings:
  - Placing a Wall Slab on top of a floor or under a ceiling now lines it up with the edge you're pointing at. Aim near the middle to use the direction you're facing, like before.
* [Change] Creative Menu Material Drawers:
  - The two long "Wall Slabs" and "Mini Blocks" drawers are replaced by 11 material drawers: Wood, Stone, Deepslate & Tuff, Brick & Sandstone, Quartz/Ocean/Nether/End, Copper & Metal, Glass & Light, Stained Glass, Concrete, Wool, and Nature.
* [Change] Creative Sneak + Break:
  - In Creative, Sneak + Break only pops off a single cube while you hold that piece's Mini Block, so crouching builders can clear whole pieces in one hit. Survival is unchanged.
* [Polish] True-Size Mini Block & Wall Slab Items:
  - Mini Blocks now look half-size in the inventory, hotbar, hand, item frames, and on the ground instead of being stretched to a full block icon. Wall Slab items are scaled to match.
* [Fix] Clear Glass:
  - Glass Wall Slabs and Mini Glass no longer show a dark "shadow" on their underside; they now render clear like vanilla glass.
* [Feature] Water & Lava Physics:
  - Waterlogged Wall Slabs and Mini Blocks cool lava beside or above them into Obsidian (source) or Cobblestone (flowing) with a fizz. Like vanilla water, they don't affect lava resting underneath them.
  - Wooden pieces catch fire from lava like vanilla wood; lava scorches Mini Grass into Mini Dirt.
  - Water now flows *through* Wall Slabs and Mini Blocks into open gaps and notches: per-shape liquid sealing blocks only fully covered faces, and `use_liquid_clipping` is enabled on convex shapes and disabled on concave multi-box shapes (`inner` Wall Slabs, `corner`, `step_edge`, `5/8`–`7/8`) so water visibly fills every open notch instead of getting clipped away.
  - Water that has flowed into a piece spills back out through its open sides, so you can build channels, gutters and spouts out of Mini Blocks and Wall Slabs.
  - Water and lava only react through open sides: water held behind a solid side no longer turns lava on the other side into stone.
  - Waterlogged pieces with a solid bottom occasionally drip into open air below.
  - Breaking a waterlogged Wall Slab with Silk Touch gives the water back without ever creating extra water sources.
  - Rain no longer falls through Wall Slabs and Mini Blocks, and snow builds up on pieces with a solid top.
* [Feature] Nature & Gravity:
  - Mini Sand, Mini Gravel, and Mini Concrete Powder fall like vanilla gravity blocks (keeping their corner and shape, sinking through liquids without destroying them, settling top-half pieces first, and breaking into exact item drops when landing on torches, flowers, carpets, rails, or other fragile supports).
  - Copper Wall Slabs, Mini Cut Copper, and Mini Copper Blocks (including new Mini Exposed, Weathered, and Oxidized Copper) oxidize over time (2x faster when waterlogged), can be waxed with Honeycomb, scraped with an Axe, and cleaned by nearby lightning bolts.
  - Mini Dirt turns into Mini Grass next to grass when it's bright and open above. Mini Grass turns back into Mini Dirt under water or under a solid block, but not under torches, flowers, carpets or other see-through blocks.
  - Mini Amethyst chimes when walked on or landed on; Mini Moss and Mini Sand make soft landing sounds.
* [Feature] Survival Smelting & Dyeing Parity:
  - Added furnace smelting recipes for Mini Blocks and Wall Slabs (Sand -> Glass, Cobblestone -> Stone -> Smooth Stone, Sandstone/Red Sandstone -> Smooth, Quartz -> Smooth Quartz).
  - Added Survival dyeing recipes for all 16 colors of Stained Glass (8 around 1 dye), Wool (1 white + 1 dye), and Mini Concrete Powder (4 Mini Sand + 4 Mini Gravel + 1 dye -> 8 Mini Concrete Powder).
* [Fix] Sounds & Messages:
  - Deepslate pieces now play their break sound.
  - The welcome message now shows once per player for each new version instead of on every join, and the "Wall Slab Locked" tip shows once per session.
* [Feature] Concrete, Wool & Stained Glass:
  - 48 new Wall Slabs and 48 new Mini Blocks: all 16 colors of Concrete, Wool and Stained Glass.
  - Concrete and Wool work with the new vanilla Concrete and Wool slabs and stairs: a Mini Block stack becomes a real vanilla stair at 6/8, Wall Slabs convert to and from vanilla slabs, and there are Stonecutter recipes for Concrete.
  - Wool pieces are mined fastest with Shears and burn like vanilla wool. Stained Glass pieces are see-through and tinted like vanilla stained glass.
  - Each has its own Creative menu drawer.
* [Feature] Calcite, Ice & Snow Bricks, Bamboo Mosaic & Tinted Glass:
  - New Wall Slabs and Mini Blocks for Calcite, Polished Calcite, Polished Calcite Bricks, Packed Ice Bricks, Snow Bricks, Bamboo Mosaic and Tinted Glass. All except Tinted Glass work with their vanilla slabs and stairs.
* [Feature] Mini Gravel & Mini Concrete Powder:
  - Mini Gravel and all 16 Mini Concrete Powders fall like Mini Sand.
  - Mini Concrete Powder hardens into Mini Concrete (keeping its shape) when it touches water or sinks into it — handy for building concrete detail underwater.
  - A falling Mini Block that lands on the same material's Mini Block in the same corner drops into the empty space above it and the two join into a 2/8 corner post.
  - Pistons now update Wall Slab corners and let Mini Sand, Gravel and Concrete Powder fall after pushing or pulling them.
* [Polish] First-Time Tips:
  - The first time you build with a Mini Block or a Wall Slab, a few short tips appear in chat (once per player).
* [Feature] Lighting:
  - Light-giving Mini Blocks now glow according to their size: a single cube of Mini Glowstone gives light 9, growing to 15 as you add cubes, instead of every piece shining like a full block.
  - New light Mini Blocks: Shroomlight, Ochre, Verdant and Pearlescent Froglight, and Magma Block (dim glow).
* [Feature] Ice & Magma:
  - Mini Packed Ice and Mini Blue Ice are slippery like the real blocks (Blue Ice is slipperiest) — build ice paths and bobsled tracks out of pieces.
  - Mini Magma Block stings anything that steps on it, unless it's sneaking, in Creative/Spectator, wearing Frost Walker boots, has Fire Resistance, or is a fire-immune mob.
* [Polish] Placement Preview & Break Effects:
  - While holding a Mini Block (or aiming a Wall Slab at a floor/ceiling), a subtle client-only sparkle marks the exact corner or edge it will snap into (including underwater raycasting and inner-face growth).
  - Breaking a Mini Block bursts into particles in proportion to its size.
* [Balance] Vanilla Blast Resistance:
  - Glass, Glowstone and Sea Lantern pieces break easily in explosions; End Stone Brick, Deepslate, Blackstone, Copper and metal-block pieces resist explosions like their vanilla blocks.

=== v2.8.0 (Bedrock 26.70 — Copper Axe Scraping, Full Underwater Waterlogging, Tap-Corner 5/8 & Stair/Trapdoor Wall Alignment — 2026) ===
* [Feature] Vanilla-Authentic Copper Oxidation Scraping (Axes):
  - Right-clicking any Exposed, Weathered, or Oxidized Cut Copper Wall Slab or Mini Cut Copper with any Axe scrapes off one oxidation stage (`oxidized -> weathered -> exposed -> clean`), preserving all block shapes, rotations, and waterlogging, with authentic `scrape` audio, turquoise sparkle particles, and Survival Axe durability (respecting Unbreaking).
* [Feature] Full Underwater Waterlogging Preservation:
  - Waterlogged Wall Slabs and Mini Blocks now retain waterlogging across all conversions: auto-connecting corner updates, Mini Block stacking (`1/8 -> 7/8`), Wall Slab <-> Mini Block <-> Vanilla Stair conversions, Copper scraping, Sneak + Break ("Pop 1 Off") undo, and Silk Touch mining (restores water instead of leaving air pockets).
* [Polish] Tap-Corner 5/8 Precision & Wall Slab Stair/Trapdoor Alignment:
  - Adding a 5th Mini Block onto a `4/8` Horizontal Half-Block (`slab_half`) or Vanilla Horizontal Slab places the 5th cube into the exact corner (`NW`/`NE`/`SW`/`SE`) your crosshair tapped.
  - Placing a Wall Slab onto the top, bottom, or side of a Vanilla Stair—or the top/bottom of an Open Vertical Trapdoor—automatically aligns the Wall Slab flush with the stair's back wall or trapdoor plane (crouch to override).

=== v2.7.2 (Bedrock 26.70 — Shovel/Hoe Tool Parity, Flush Corner Caps & Cross-Block Alignment — 2026) ===
* [Fix] Authentic Tool Parity on Nature Mini Blocks:
  - Added `minecraft:is_shovel_item_destructible` to Mini Dirt, Mini Grass Block, and Mini Sand, and `minecraft:is_hoe_item_destructible` to Mini Moss Block so shovels and hoes mine them at authentic vanilla speeds.
* [Polish] Flush Corner Caps & Multi-Material Post/Wall Alignment:
  - Placing any Mini Block onto the top or bottom of a Wall Slab Outer Corner (`outer_left`/`outer_right`), Corner Octant (`octant`), or Corner Pillar (`corner_pillar`) now snaps 100% flush onto that exact corner post with zero center-deadzone overhang—ideal for multi-material corner posts, railings, and mini lanterns.
  - Placing a Mini Block or Wall Slab onto the top or bottom of a flush `beam_edge`, `step_edge`, or wall-mounted `pillar` Mini Block automatically inherits its exact wall plane alignment.

=== v2.7.1 (Bedrock 26.70 — Zero-Jump Corner Pillars, Flush Edge Beams & Wall Steps — 2026) ===
* [Feature] Zero-Jump Corner & Wall-Flush Mini Block Stacking:
  - Added 3 new flush directional shapes (`corner_pillar` 2/8, `beam_edge` 2/8, `step_edge` 3/8) with 5 seam-culled geometries so stacking from any 8-corner `octant` or wall-mounted `single` stays flush in that exact corner/edge from `1/8 -> 2/8 -> 3/8 -> 4/8 Wall Slab -> 5/8 -> 6/8 Stairs -> 7/8 -> 8/8 Full Block` without jumping 4px toward the block center.
  - Flush `step_edge` (3/8) auto-connects seamlessly with adjacent Wall Slabs and upgrades directly into a Wall Slab facing that exact wall.
  - Wall Slab Sneak + Break ("Pop 1 Off") now carves cleanly down to a flush `step_edge` on the same wall (`step_edge -> beam_edge -> octant`), and `corner_pillar`/`beam_edge`/`step_edge` combine cleanly with Wall Slabs (`+4/8 -> 6/8 Stairs / 6/8 / 7/8`) with full Survival drop & explosion conservation.

=== v2.7.0 (Bedrock 26.70 — Native 1.26.70 Schema, Corner Geometry X-Mirror Fix, Glass Seam Culling, Directional Mini Blocks & Classic 2015 Bug Fixes — 2026) ===
* [Update] Bedrock 26.70 (1.26.70) Native Upgrade:
  - Upgraded `min_engine_version` to `[1, 26, 70]`, `@minecraft/server` to stable `2.12.0`, and all 129 custom block definitions to `format_version: "1.26.70"`.
  - Migrated all custom `minecraft:collision_box` arrays across all 129 blocks and permutations to the official 1.26.70 `{ "min", "max" }` voxel coordinate format (`[0..16, 0..24, 0..16]`) with exact X-axis alignment to visual geometry.
  - Migrated `minecraft:destructible_by_mining` across all 129 blocks from `seconds_to_destroy` to `base_time_to_destroy`.
  - Wired Bedrock 1.26.70's native `minecraft:neighbor_change` component (`addon:wall_slab_connect` / `onNeighborChanged`) into all 57 Wall Slabs so corners update automatically on pistons, commands, redstone trapdoors, and explosions.
* [Fix] Wall Slab Corner Geometry, Selection Box & Glass Seam Fixes:
  - Fixed East/West X-axis mirroring on all 4 auto-connecting Wall Slab corner models (`outer_left`, `outer_right`, `inner_left`, `inner_right`) and selection boxes so visuals, hitboxes, and open-cavity combining line up 1:1.
  - Fixed inverted face culling on `inner_left` and `inner_right` corners so exterior faces render cleanly while internal faces stay seam-free on Glass Wall Slabs.
  - Added automatic interior-face culling to all multi-cube Mini Block geometries (`pillar`, `double`, `triple`, `step`, `slab`, `five`, `six`, `seven`), eliminating internal glass seams and Z-fighting (fixing the classic 2015 glass render glitch!).
* [Fix] Classic 2015 Directional Placement & Combining Fixes (FINALLY FIXED — for real!):
  - Added native `minecraft:placement_direction` (`minecraft:cardinal_direction`) to all 71 Mini Blocks and cardinal rotation permutations for asymmetric shapes (`corner`, `five`, `six`, `seven`), preserving facing direction across Wall Slab, Vanilla Slab, and Vanilla Stair conversions instead of snapping North.
  - Fixed accidental adjacent-block Wall Slab combining: tapping a neighboring block now only merges into a matching Wall Slab when entering its open half/cavity, never from behind its solid back.
  - Added entity obstruction checks across all upgrading shapes (`slab_half`, `wall_slab`, `five`, `six`, `stair`, `seven`, `full`) and floor-slab extensions to prevent player/mob suffocation.
* [Fix] Survival Drop Safety & Legacy Compatibility:
  - Moved multi-cube Mini Block Survival extra drops (`count - 1`) to `world.afterEvents.playerBreakBlock` so cancelled breaks can never duplicate items.
  - Closed two subtle same-tick duplication glitches: re-verified live `addon:shape` before spawning Mini Block Sneak-Pop drops, and deduplicated multi-TNT same-tick explosion drops via `pendingExplodedMinis`.
  - Preserved cardinal orientation during Sneak + Break ("Pop 1 Off") undo on Wall Slabs and Mini Blocks.
  - Added a migration loot table for legacy `addon:cobblestone_slab` so breaking older-world slabs cleanly returns vanilla `minecraft:cobblestone_slab`.
* [Polish] Sound, Map Color & Vanilla Property Parity:
  - Split place/combine audio (`SLAB_SOUNDS`) from break/pop audio (`SLAB_BREAK_SOUNDS`) using verified Bedrock `1.26.70` sound events (`place.nether_wood`, `place.iron`, `dig.*`, `break.*`), and stopped Glass combining from playing the glass-shatter sound (`random.glass` now plays only on break/pop).
  - Made Mini Obsidian truly blast-proof (`explosion_resistance: 1200.0`) and piston-immovable (`minecraft:movable: immovable`), matching vanilla Obsidian.
  - Added authentic `minecraft:map_color` values across all 128 Wall Slabs and Mini Blocks (including biome-tinted Grass) and `minecraft:enchantment_power_transmitter: true` so decorating enchanting rooms with Mini Blocks or Wall Slabs never blocks bookshelf power.
* [Fix] Zero-Flicker Native Placement & Waterlogging:
  - Moved Wall Slab wall-snapping, side/vertical extending, crouch-to-lock, auto-corner calculation, and Mini Block wall-slab alignment into synchronous `beforeOnPlayerPlace` custom block components (`addon:wall_slab_connect` & `addon:mini_block_place`), eliminating the 1-tick cancel/re-place see-through flash and enabling native waterlogging on underwater placement.
* [Feature] 8-Corner Octant Mini Block Placement:
  - Aim near any corner of a floor, ceiling, wall, or Wall Slab to snap a Mini Block cleanly into that exact 1/8 corner (`NW`, `NE`, `SW`, `SE` × top/bottom = all 8 block octants) with zero flicker, standing or crouching.
  - Aim at the center of a face to keep classic centered placement; stacking (`1→2→3→4→5→6→7→8`) and Wall Slab combining work seamlessly from corner octants.
* [Feature] Furnace Fuel Parity (Overworld Woods):
  - All 10 Overworld Wooden Wall Slabs (`oak`, `spruce`, `birch`, `jungle`, `acacia`, `dark_oak`, `mangrove`, `cherry`, `bamboo`, `pale_oak`) now burn in furnaces for `7.5s` (0.75 items, matching vanilla wooden slabs!).
  - All 11 flammable Overworld Wood Mini Blocks (10 wood planks + Mini Bookshelf) burn for `1.875s` (exact 1/8 volume fuel conservation, zero fuel exploits), while Nether woods (`crimson`, `warped`) remain non-flammable like vanilla.

=== v2.6.0 (Bedrock 26.60 — Survival Volume Economy, 4-Mini Wall Slab Drops, Silk Touch, Sneak-Pop Undo & Vanilla Slab Synergy — 2026) ===
* [Survival/Loot] Vanilla-Consistent Wall Slab Drops + Silk Touch:
  - Added 57 native Bedrock block loot tables (`loot_tables/blocks/*_wall_slab.json`) so breaking a Wall Slab in Survival (or via explosion!) drops 4 Mini Blocks—matching vanilla double-slab economics and keeping Mini Blocks as the universal 1/8 building currency.
  - Mining a Wall Slab with Silk Touch in Survival preserves and drops 1 intact Wall Slab (respecting tool durability & Unbreaking!).
* [Survival/Sculpting] Sneak + Break ("Pop 1 Off") Undo:
  - Crouching while breaking any multi-cube Mini Block (`2/8`..`7/8`) or Wall Slab (`4/8`) removes just 1 Mini Block at a time (`7->6->5->4->3->2->1` and `Wall Slab -> 3/8 Step`) instead of shattering the whole cluster!
* [Survival/Explosions] Full Explosion Drop Conservation:
  - `world.beforeEvents.explosion` conserves exact Mini Block counts for `2/8`..`7/8` Mini Blocks destroyed by TNT/Creepers and refreshes adjacent auto-connecting Wall Slabs.
* [Feature] Vanilla Horizontal Slab (4/8) + Mini Block Combining (56 verified v1.26.60.5 slabs):
  - Tapping the open inner face of any matching Vanilla Slab (`4/8`) with 2 Mini Blocks upgrades it into the matching Vanilla Stair (`6/8`, matching top/bottom half & player facing), or fills non-stair slabs (`smooth_stone`, `cut_sandstone`) with 4 Mini Blocks into the Full Block (`8/8`).
* [Recipes] Complete Pocket-Grid (`2x2`) & Stonecutter Survival Economy (zero conflicts, zero dupes):
  - `1 Wall Slab` (2x2 shapeless) -> `4 Mini Blocks` (no Stonecutter needed for wood/field edits!)
  - `2 Wall Slabs` (`##`, 2x2) -> `1 Full Block`
  - `1 Vanilla Stair` (2x2 shapeless) -> `6 Mini Blocks`
  - `8 Mini Blocks` (3x3 hollow ring) -> `1 Full Block`
  - `1 Vanilla Horizontal Slab` (2x2 shapeless) -> `1 Wall Slab` (+ Stonecutter `1 Wall Slab -> 1 Vanilla Slab` & `1 Vanilla Slab -> 4 Mini Blocks`)
* [Geometry] Strict 3D Octant Physics & 1-by-1 Building:
  - Building Mini Blocks onto a matching Wall Slab (`4/8`), Vanilla Horizontal Slab (`4/8`), or Vanilla Stair (`6/8`) open cutout now adds 1 Mini Block per tap (`4->5->6 Stairs->7->8 Full Block`) — zero multi-item barriers and exact 3D cutout detection (`isStairOpenFace`).
  - Wall Slabs (`4/8`) combine cleanly with physically non-overlapping Mini Blocks (`single 1/8 -> 5/8`, `beam 2/8 -> 6/8 Stairs`, `pillar 2/8 -> 6/8`, `step 3/8 -> 7/8`), while rejecting perpendicular/overlapping merges (`corner`, `slab_half`, `5/8`..`7/8`, horizontal slabs, and stairs).
* [Cleanup] Hid legacy `addon:cobblestone_slab` from Creative menu & Survival recipes in favor of real vanilla `minecraft:cobblestone_slab` (kept registered for backward world compatibility).

=== v2.5.0 (Bedrock 26.60 — Mini Blocks Build Real Vanilla Stairs at 6/8 Volume! — 2026) ===
* [Feature] Complete 3D Volume Synthesis (`4 Mini = Wall Slab`, `6 Mini = Stairs`, `8 Mini = Full Block`):
  - Building a 6th Mini Block onto a 5/8 cluster automatically transforms into the real Vanilla Stair (53 verified v1.26.60.5 stair variants, facing player direction and matching floor/ceiling `upside_down_bit`!) and auto-connects adjacent Wall Slabs. Non-stair materials (Glass, Glowstone, Obsidian, Smooth Stone, etc.) use our custom 6/8 Mini Stair shape.
  - Tapping a Wall Slab's open inner face with 2 matching Mini Blocks upgrades it directly into a real Vanilla Stair (`4 + 2 = 6`, right-side-up when tapping bottom half, upside-down when tapping top half!).
  - Tapping a matching Vanilla Stair (`6/8`) with 2 Mini Blocks completes the Full Vanilla Block (`6 + 2 = 8`)!
  - Tapping a matching Vanilla Stair (`6/8`) with a Wall Slab (`4/8`) completes the Full Vanilla Block and refunds 2 Mini Blocks (`6 + 4 = 8 + 2`)!
* [Recipes] Bidirectional Mini Block <-> Vanilla Stair Recipes (443 total recipes, 0 conflicts):
  - 6 Mini Blocks in stair pattern -> 1 Vanilla Stair; 1 Vanilla Stair in Stonecutter -> 6 Mini Blocks!

=== v2.4.0 (Bedrock 26.60 — Exact 3D Volume Physics: 8 Mini Blocks = 1 Block, 4 Mini Blocks = 1 Wall Slab — 2026) ===
* [Fix/Feature] True 3D Octant Volume Conservation (`1 Full Block = 2 Wall Slabs = 8 Mini Blocks`, `1 Wall Slab = 4 Mini Blocks`):
  - Full 1 -> 2 -> 3 -> 4 -> 5 -> 6 -> 7 -> 8 progressive mini-block building in a single space with exact multi-box 1.26.60 collisions (`slab_half` 4/8, `five` 5/8, `six` 6/8 mini stair, `seven` 7/8, and full vanilla block at 8/8!).
  - Building a 4th Mini Block onto a vertical Mini Step (`step_x`/`step_z`) transforms it directly into the real auto-connecting Wall Slab (4/8)!
  - Tapping a Wall Slab's open inner face with 4 matching Mini Blocks fills it into the full vanilla block (`4 + 4 = 8`)!
  - Tapping a 4/8..7/8 Mini Block with its matching Wall Slab (4/8) completes the full vanilla block and refunds any surplus Mini Blocks in Survival (`5+4 -> Full + 1`, `6+4 -> Full + 2`, `7+4 -> Full + 3`)!
  - Survival break conservation drops exact 1..7 Mini Blocks for every shape.
* [Recipes] Exact 1:8 / 1:4 Crafting & Stonecutter Ratios (337 recipes):
  - 2 Full Blocks (diagonal 2x2) -> 16 Mini Blocks; 1 Full Block in Stonecutter -> 8 Mini Blocks.
  - 4 Mini Blocks (2x2 square) -> 1 Wall Slab; 1 Wall Slab in Stonecutter -> 4 Mini Blocks!

=== v2.3.0 (Bedrock 26.60 — Face-Aware Building, Vertical Corner Continuity, Mini Block <-> Wall Slab Synergy & Smarter Connections — 2026) ===
* [Feature] Face-Aware Wall Slab & Floor Slab Building (Fixes classic accidental combine friction!):
  - Tapping the OPEN INNER FACE of a Wall Slab (or inner cavity of a corner) combines 2:1 into the full vanilla block—matching vanilla horizontal slab intuition and fixing the original MCPE v1.9 adjacent-block wipe bug!
  - Tapping TOP/BOTTOM stacks a matching Wall Slab directly above/below in the same facing direction.
  - Tapping LEFT/RIGHT narrow edges extends the thin wall sideways in the same facing direction—build long or tall thin walls tap-tap-tap with zero crouching!
  - Tapping BACK places flush back-to-back behind the wall.
  - Cobblestone Floor Slab gets identical face-aware combining (top of bottom / bottom of top combines; sides extend matching half).
* [Feature] Vertical Corner Continuity:
  - Stacking a Wall Slab onto Top/Bottom of an Outer Corner (1/4 post) or Inner Corner (3/4 L-wall) automatically inherits the corner shape vertically when no horizontal neighbors override it (crouch to lock straight!).
* [Feature] Mini Blocks <-> Wall Slabs Cross-Synergy:
  - Placing ANY Mini Block onto the Top, Bottom, or Side edges of ANY Wall Slab snaps it flush onto the Wall Slab's plane with zero 4px overhang!
  - Volume-conserved cross-combining (`1 Full Block = 2 Wall Slabs = 4 Mini Blocks`): tapping a Wall Slab's open face with 2 matching Mini Blocks fills it into the full block; tapping a 2-cube or 3-cube Mini Block with its matching Wall Slab completes the full block (refunding 1 Mini Block on 3+2!).
  - Wall-Mounted Mini Block Pillars connect seamlessly with adjacent Wall Slabs.
* [Feature] Smarter Neighbor Connections Beyond Stairs:
  - Added Vanilla Stair `minecraft:corner` precision checking to prevent false corners next to narrowed outer stair corners.
  - Added auto-connections to Open Vertical Trapdoors (`open_bit == true`), updating live on place, toggle, and break.

=== v2.2.0 (Bedrock 26.60 — Cross-Material + Vanilla Stair Connections & Full Stair-Family Wall Slab Expansion — 2026) ===
* [Feature] Cross-Material & Vanilla Stair Auto-Connections:
  - Wall Slabs auto-connect seamlessly across ANY material (Wood, Stone, Deepslate, Tuff, Copper, Glass, etc.) AND directly to ANY Vanilla Stair (`weirdo_direction` exact 8px back-wall alignment!).
  - Placing or breaking a Vanilla Stair next to existing Wall Slabs dynamically updates their corners (crouching while placing either a Wall Slab or Vanilla Stair prevents connection!).
* [Feature] Expanded Wall Slabs to 57 Variants (+ 100% 1:1 Mini Block Parity -> 71 Mini Blocks / 129 Total Blocks):
  - Added full Deepslate suite (Polished Deepslate, Deepslate Bricks, Deepslate Tiles), Tuff suite (Tuff, Polished Tuff, Tuff Bricks), Mud Bricks, Resin Bricks, Polished Blackstone Bricks, Prismarine suite (Prismarine, Prismarine Bricks, Dark Prismarine), and full Cut Copper weathering suite (Exposed, Weathered, Oxidized Cut Copper).
  - Added `minecraft:chest_obstruction: {obstruction_rule: "never"}` and `minecraft:redstone_conductivity: {redstone_conductor: false}` across all slabs and mini blocks so placing them above chests never blocks chests from opening.

=== v2.1.0 (Bedrock 26.60 — Auto-Connecting Wall Slab Corners & Tap-Aware Mini Block Shapes — 2026) ===
* [Feature] Auto-Connecting Wall Slab Corners (With Crouch-to-Lock Opt-Out):
  - Placing perpendicular wall slabs automatically forms seamless Inner Corners (3/4 L-wall with zero internal glass seam) and Outer Corners (1/4 vertical corner post) using exact 1.26.60 multi-box collisions.
  - Neighbors dynamically update when placing, combining, or breaking wall slabs.
  - Crouching (Sneaking) acts as the universal opt-out: prevents combining AND locks the placed wall slab straight (`addon:shape = "locked"`) so neither it nor adjacent walls deform into corners.
* [Feature] Tap-Aware Mini Block Shapes & Directions:
  - Tapping a placed mini block now grows in the exact direction you tapped:
    - Tap Up/Down on Single -> Vertical Pillar (2-high, centered or wall-mounted!)
    - Tap East/West on Single -> East-West Horizontal Beam (2-wide)
    - Tap North/South on Single -> North-South Horizontal Beam (2-wide)
    - Tap Side on Beam -> Flat L-Corner (3) | Tap Up/Down on Beam or Side on Pillar -> Vertical Mini Step / Bracket (3)
    - Tap any 3-cube shape -> Full Vanilla Block (4)
  - Subtle Action Bar feedback shows active shape/lock state on placement.
  - Full Survival break conservation across all 7 shapes (pillar/beams drop 2, corner/steps drop 3).

=== v2.0.1 (Bedrock 26.60 — Full 1:1 Slab-to-Mini-Block Material Parity — 2026) ===
* [Feature] Complete 1:1 Wall Slab -> Mini Block Parity (57 Mini Blocks total):
  - Mini Blocks now mirror all 42 Wall Slab materials FIRST in identical building order (Woods -> Stones & Bricks -> Sandstone & Quartz -> Nether, End, Copper & Glass), before extending into extra decor, lights, metals, and nature blocks.
  - Updated Mini Blocks (+) creative drawer icon to Mini Oak Planks (matching Oak Wall Slab for Wall Slabs (+)).
  - Added 24 slab-matching Mini Blocks: Mangrove, Crimson, Warped Planks; Smooth Stone, Mossy Cobblestone, Mossy Stone Bricks, Granite, Polished Granite, Diorite, Polished Diorite, Andesite, Polished Andesite; Cut/Smooth Sandstone, Red/Cut Red/Smooth Red Sandstone, Smooth Quartz; Nether Brick, Red Nether Brick, Polished Blackstone, End Stone Brick, Purpur Block, and Cut Copper.
  - Exported `WALL_SLAB_TO_MINI_BLOCK` in `slab_map.js` (42/42 complete mapping) to power upcoming Chisel/Handsaw carving tools.

=== v2.0.0 (Bedrock 26.60 — Full 1.26.60 Modernization, Expandable Creative Groups, 33 Mini Blocks & Smart Placement — 2026) ===
* [Update] Bedrock 26.60 Native Target: Upgraded min_engine_version to [1, 26, 60], block schemas to 1.26.60 (array collision_box, liquid_detection waterlogging, item_visual, destruction_particles), crafting_item_catalog to 1.26.50, and @minecraft/server to stable 2.11.0.
* [Feature] Expandable Creative Menu (+) Groups: Properly namespaced Crafting Item Catalog (`addon:itemGroup.name.wall_slab` & `addon:itemGroup.name.mini_block`) consolidates all 42 Wall Slabs and 33 Mini Blocks into clean collapsible (+) drawers in Construction without duplicating loose items.
* [Feature] Smart Directional Wall Slab Placement & Combining:
  - Tapping any horizontal wall face (N/S/E/W) snaps the wall slab flush against that wall face!
  - Tapping floor/ceiling places facing player direction via native minecraft:placement_direction + minecraft:transformation (rotates geometry, collision, and selection together with zero axis mismatch).
  - Tapping a matching wall slab (or adjacent face pointing into one) combines 2 halves into the full vanilla block; sneak to place adjacent thin walls.
  - Added Acacia Wall Slab (42 total variants) and top/bottom placement to Cobblestone Floor Slab.
* [Feature] Extended & Improved Mini Blocks (33 Variants + Progressive Stacking):
  - Expanded from 9 to 33 iconic mini blocks: Nature (multi-face Grass Block with biome tinting, Dirt, Moss, Sand), all Overworld Woods, Stones & Masonry (Stone, Cobblestone, Stone Bricks, Brick, multi-face Sandstone & Quartz, Cobbled Deepslate, Blackstone, Tuff Bricks, Obsidian), Glass, Functional Mini Lights (Glowstone & Sea Lantern with real light_emission: 15!), multi-face Bookshelf, and Metals/Gems (Iron, Gold, Diamond, Emerald, Copper, Amethyst).
  - Multi-surface attachment: mounts cleanly to floor, ceiling, and all 4 walls (bottom & top halves).
  - Progressive 1 -> 2 -> 3 -> Full Block stacking in a single space with accurate multi-box 1.26.60 collision boxes and Survival drop conservation.
  - 2x2-grid friendly diagonal crafting recipe (2 blocks -> 8 mini blocks) + stonecutter (1 -> 4).
* [Fix] Icons & Textures Overhaul:
  - Removed placeholder "D" and "C" PNGs so Dirt and Cobblestone use authentic vanilla textures (and automatically respect user texture packs!).
  - Replaced broken box-UV mapping on mini blocks with explicit per-face 16x16 UVs and multi-face material instances.
  - Added minecraft:item_visual with centered geometry.wall_slab_icon and vibrant carried Grass Block textures so every inventory/hotbar/creative icon renders crisply and centered.
  - Fixed invalid "dirt" block sound -> vanilla "gravel", plus accurate cherry_wood, bamboo_wood, moss_block, tuff_bricks, iron, metal, and amethyst_block sounds.

=== v1.5.1 (Bedrock Port — Launch Crash Fix & Bulletproof Schema Parity — 2026) ===
* [Fix] Launch Crash Resolution: Fixed startup crash on Minecraft Bedrock by strictly adhering to valid vanilla creative item groups (minecraft:itemGroup.name.slab for wall slabs; top-level category registration without custom item groups for mini blocks).
* [Fix] Custom States & Permutations: Removed unmapped block states without permutations from block definitions to guarantee 100% schema compliance across all Bedrock engine releases.
* [Fix] Standardized Geometry Schemas: Realigned block model geometry format versions to stable 1.12.0 format.
* [Feature] Bulletproof Touch Combining: Direct tap combining for both wall slabs and mini blocks into full vanilla blocks via robust Script API event handling.
* [Session] Fresh UUIDs across manifests and updated in-game welcome message to v1.5.1.

=== v1.5.0 (Bedrock Port — Multi-Slot Sub-Block Placement & Touch Combining — 2026) ===
* [Fix] Launch Crash Resolution: Fixed unhandled startup crash on stable Bedrock by normalizing block schema format_version from experimental "1.26.20" to stable "1.21.0", restoring min_engine_version to [1, 21, 0], removing experimental crafting_item_catalog.json (unsupported in <1.21.60), and issuing fresh pack UUIDs to bust corrupted engine cache.
* [Fix] Canonical Molang State Queries: Standardized bone visibility queries to strict `query.block_state('...') == true / false`, eliminating parser faults.
* [Feature] 8-Octant Sub-Slot Geometry: Divided each mini block into an 8-sub-cube (2×2×2) octant grid filling the 16×16×16 coordinate space, with dedicated `slot_0` through `slot_7` bone definitions and fallback UI preview bone.
* [Feature] Natural Touch Tap Placement: Integrated `faceLocation` tap coordinates from Bedrock `@minecraft/server`. Tapping any block surface on mobile touch controls or mouse directly places the mini block into the exact sub-slot targeted by the player's touch.
* [Feature] Multi-Mini-Blocks in Single Space: Up to 8 mini blocks can now inhabit the same 1×1×1 block coordinate simultaneously. Tapping an open sub-slot adds to the cluster.
* [Feature] 8-to-1 Full Vanilla Block Synthesis: Filling all 8 sub-slots of the same material automatically transforms into the full vanilla block (e.g. 8 Mini Dirt -> Vanilla Dirt).
* [Feature] Survival Multi-Drop Conservation: Mining a multi-mini-block cluster in Survival mode drops all constituent mini blocks (refunding remaining N - 1 items via script).
* [Session] Updated welcome greeting to v1.5.0.

=== v1.4.0 (Bedrock Port — Creative Catalogs, Placement & Reactivity Overhaul — 2026) ===
* [Feature] Creative Inventory (+) Expandable Groups: Native integration with Bedrock Crafting Item Catalog (`crafting_item_catalog.json`). Wall Slabs, Mini Blocks, and Slabs now collapse into clean expandable (+) drawers within the Construction tab instead of cluttering the top-level menu.
* [Feature] Mini Block Combining Parity: Tapping any placed mini block with a matching mini block in hand combines them into the full vanilla block (with authentic sound and inventory deduction), matching the 2:1 craft-combining mechanic. Sneaking allows placing adjacent mini blocks without combining.
* [Feature] Improved Mini Block Placement Logic:
  - Added native `minecraft:placement_direction` (`minecraft:cardinal_direction`) traits so directional facing is tracked.
  - Added `minecraft:vertical_half` support to `minecraft:placement_position`: clicking the lower half of an adjacent block keeps the mini block grounded on the floor (Y: 0..8) instead of forcing mid-air positioning (Y: 4..12). Clicking the upper half mounts it at Y: 8..16.
  - Multi-surface attachment geometry expanded to 10 distinct bone states with accurate collision and selection boxes across floors, ceilings, and wall top/bottom halves.
* [Audio] Organic Sound Design: Added natural random pitch modulation (`pitch: 0.9..1.1`) to combining sound effects, mapped glass combining to authentic shattering audio (`random.glass`), and set Mini Dirt block sound to `dirt`.
* [Lighting] Shading & Contact Shadows: Enabled `ambient_occlusion: 1.0` and `face_dimming: true` on opaque blocks to render natural contact shadows and directional sunlight shading, while keeping glass alpha clean.
* [Feature] Creative Group Localization: Added `itemGroup.name.wall_slab` ("Wall Slabs") and `itemGroup.name.mini_block` ("Mini Blocks") to `en_US.lang`.
* [Session] Updated welcome greeting to v1.4.0.

=== v1.3.0 (Bedrock Port — The Return of Mini Blocks — 2026) ===
* [Feature] The Return of Mini Blocks: Expanded from preview to full 9-block catalog (Dirt, Cobblestone, Oak Planks, Stone, Stone Bricks, Brick, Sandstone, Obsidian, Glass).
* [Feature] Multi-Surface Mini Block Attachment: Mount mini blocks to floors, ceilings, and all 4 walls via native Bedrock `minecraft:placement_position` traits.
* [Feature] Glass Wall Slabs Restored: Originally cut in 2015 v1.5 due to MCPE 0.10 render glitches; fully restored with `render_method: "alpha_test"`, zero light dampening, and authentic breaking sounds.
* [Feature] Modern Wood Wall Slabs: Added Bamboo, Cherry, Mangrove, and Pale Oak (expanding wall slab set to 41 variants).
* [Feature] Nostalgic Session Greeting: Plays authentic one-time welcome greeting in chat on session spawn.
* [Fix] Bone Visibility Fallback: Ensured wall slabs and mini blocks render visibly in inventory UI and hand slots when direction states are unset.
* [Fix] Per-Face UV Scaling: Rewrote slab and mini block geometry UV maps from box-UV to explicit per-face coordinates, eliminating distorted textures on 16x16 tiles.
* [Fix] Survival Tool Destructibility: Added `minecraft:is_axe_item_destructible` and `minecraft:is_pickaxe_item_destructible` tags for survival tool parity.
* [Fix] Localization Loading: Added `resource_pack/texts/languages.json` ensuring custom block names load across all Bedrock game language settings.
* [Tooling] Automated Packaging: Added `tools/package.py` compiling .mcpack and .mcaddon bundles directly to Android shared storage.

=== v1.2.0 (Bedrock Port — 2026) ===
* [Development] Rebuilt via on-device AI-assisted engineering across Google Labs Jules, Claude (Termux), and Antigravity (Termux).
* [Feature] Wall Slabs can be combined on touch controls: FINALLY FIXED (again)! Tap any face or place adjacent.
* [Feature] Directional placement for wall slabs: FINALLY FIXED (again)!
* [Feature] Added custom 128x128 pixel-art pack icon featuring Oak Wall Slab, Stone Brick Wall Slab & Mini Block.
* [Feature] Crouching allows placing wall slabs adjacent without combining.
* [Fix] Fixed Bedrock import failure: "Duplicate pack detected" (fresh UUIDs & 1.2.0 versioning).
* [Fix] Renamed in-game manifests to 'Mini Blocks Add-on (Behaviors)' and '(Resources)'.
* [Fix] Fixed terrain texture collisions with vanilla cobblestone and deepslate.
* [Fix] Lowered min_engine_version to [1, 21, 0] and aligned @minecraft/server to stable runtime.
* [Known Issue] Mini block directional placement is experiencing the classic 2015 directional placement bug (places and renders fine, but faces wherever it wants).
* [Humor] Fixed raw.githubusercontent.com update check failing when airplane mode is on.
* Removed Herobrine.

=== v2.0 Beta (MCPE Forum Beta Era — 2015/2016) ===
* Experimental 2.0 beta builds announced and shared on MinecraftForum.net.
* Planned next-generation overhaul for MCPE: expanding beyond wall slabs with dedicated miniature block sets and revised boundary collision math.
* Development paused as MCPE moved toward native C++ codebases and BlockLauncher ModPE APIs were deprecated.
* Stood as the long-standing "unfinished business" of the original mod, now realized in native Bedrock form.

=== v1.9 (MCPE 0.11.1 - The Classic ModPE Peak — August 2015) ===
* "Correct Lighting, & Wall Slabs can be combined!"
* Wall slabs can become full blocks, just like regular slabs can!
* 'Blocks turn in the direction you're facing' code by androidKaghon added! (FINALLY FIXED!)
* Added in-game update checker via raw.githubusercontent.com/thejaustin/ModPE.
* Creative inventory support for Stone, Cobble, Wood variants, Brick, Sandstone, Stone Brick, Quartz, and Glass Wall Slabs.
* Follow me on Twitter, @thejaustin!

=== v1.8 (MCPE 0.11.0 Era — June 2015) ===
* Updated for MCPE 0.11.0 compatibility.
* Added custom update notifications in chat.
* Internal code cleanups and block ID adjustments.

=== v1.5 (ModPE Script Overhaul — January 2015) ===
* Re-wrote EVERYTHING!
* Added ACTUAL MINI BLOCKS!
* Improved placement logic.
* Removed glass wall slabs (too many render glitches).
* Added a period. It was missing! :P

=== v1.4 (GitHub Debut — January 19, 2015) ===
* First public push to the thejaustin/ModPE repository.
* Implemented MiniBlocksVersion remote update checker.
* Initial creative inventory hooks for all primary wood and stone types.

=== v1.0 — v1.3 (MCPE 0.10.x Release Era) ===
* Initial public release on MinecraftForum on January 16, 2015.
* Transitioned out of beta into full release.
* Added Sandstone, Quartz, and Brick Wall Slabs.
* Basic collision boxes matching 8px wall boundaries.

=== Early Betas: v0.1 — v0.9 (MCPE 0.10.0 Betas) ===
* Initial experimental vertical wall slab tests on MinecraftForum.net.
* Addressed early lighting glitches and block bounds.
* Established foundation for custom half-block positioning in ModPE.
```

---

**Original Author:** [@thejaustin](https://github.com/thejaustin)  
**Historical Social:** [@thejaustin on Twitter/X](https://twitter.com/thejaustin) (archived: `@thejaustin_old`)  
*Original ModPE Code Notice: Don't steal this code! Do not take it as your own!*

---
[![Co-developed with Antigravity](https://img.shields.io/badge/Co--developed%20with-Antigravity-4285F4?style=flat-square&logo=google&logoColor=white)](https://deepmind.google)
