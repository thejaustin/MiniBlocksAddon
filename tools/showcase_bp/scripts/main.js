// Mini Blocks Showcase Builder — builds the gallery world around spawn.
// Rebuilds itself whenever SHOWCASE_LAYOUT changes (or on /scriptevent miniblocks:rebuild).
import { world, system, BlockPermutation, BlockVolume, ItemStack } from "@minecraft/server";
import { WALL_SLAB_IDS, MINI_BLOCK_IDS } from "./materials.js";

const SHOWCASE_LAYOUT = 3;
const VERSION_LABEL = "v2.9.0";

// Gallery bounds (x west->east, z south->north). Floor is at baseY - 1.
const AREA = { x1: -48, x2: 48, z1: -40, z2: 56 };
const CLEAR_HEIGHT = 9;

const MINI = (shape, dir = "north", half = "bottom") => ({
  "minecraft:block_face": half === "top" ? "down" : "up",
  "minecraft:vertical_half": half,
  "minecraft:cardinal_direction": dir,
  "addon:shape": shape,
});
const WALL = (dir, shape = "straight") => ({ "minecraft:cardinal_direction": dir, "addon:shape": shape });

function safeSet(dim, x, y, z, typeId, states = null, waterlogged = false) {
  try {
    const b = dim.getBlock({ x, y, z });
    if (!b) return null;
    if (states) b.setPermutation(BlockPermutation.resolve(typeId, states));
    else b.setType(typeId);
    if (waterlogged) {
      try {
        b.setWaterlogged(true);
      } catch {
        /* ignore */
      }
    }
    return b;
  } catch {
    return null;
  }
}

function fill(dim, x1, y1, z1, x2, y2, z2, typeId) {
  try {
    dim.fillBlocks(new BlockVolume({ x: x1, y: y1, z: z1 }, { x: x2, y: y2, z: z2 }), typeId);
  } catch {
    // Fall back to per-block (unloaded chunk edges etc.)
    for (let x = Math.min(x1, x2); x <= Math.max(x1, x2); x++)
      for (let y = Math.min(y1, y2); y <= Math.max(y1, y2); y++)
        for (let z = Math.min(z1, z2); z <= Math.max(z1, z2); z++) safeSet(dim, x, y, z, typeId);
  }
}

// ground_sign_direction: 0 = faces south, 4 = west, 8 = north, 12 = east
function placeSign(dim, x, y, z, lines, facingRot = 8) {
  const b = safeSet(dim, x, y, z, "minecraft:standing_sign", { ground_sign_direction: facingRot });
  if (!b) return;
  try {
    const sign = b.getComponent("minecraft:sign");
    if (sign) {
      sign.setText(lines.join("\n"));
      sign.setWaxed(true);
    }
  } catch {
    /* ignore */
  }
}

function placeChest(dim, x, y, z, items) {
  const b = safeSet(dim, x, y, z, "minecraft:chest");
  if (!b) return;
  try {
    const c = b.getComponent("minecraft:inventory")?.container;
    if (!c) return;
    for (const [id, count] of items) {
      try {
        c.addItem(new ItemStack(id, count));
      } catch {
        /* unknown item (e.g. experiment-gated) */
      }
    }
  } catch {
    /* ignore */
  }
}

function* buildShowcaseJob(dim, baseY, player) {
  // ── Load the whole gallery area first (ticking area + wait for chunks) ──
  try {
    dim.runCommand("tickingarea remove miniblocks_showcase");
  } catch {
    /* none yet */
  }
  try {
    dim.runCommand(
      `tickingarea add ${AREA.x1} ${baseY - 2} ${AREA.z1} ${AREA.x2} ${baseY + CLEAR_HEIGHT} ${AREA.z2} miniblocks_showcase true`
    );
  } catch {
    /* ticking area limit reached: build what's loaded */
  }
  for (let wait = 0; wait < 200; wait++) {
    let allLoaded = true;
    for (let x = AREA.x1; x <= AREA.x2 && allLoaded; x += 16)
      for (let z = AREA.z1; z <= AREA.z2 && allLoaded; z += 16)
        if (!dim.isChunkLoaded({ x, y: baseY, z })) allLoaded = false;
    if (allLoaded) break;
    yield;
  }

  // ── 0. Clear & floor (16x16 columns per call keeps every fill well under the 32768-block limit) ──
  for (let x = AREA.x1; x <= AREA.x2; x += 16) {
    for (let z = AREA.z1; z <= AREA.z2; z += 16) {
      const x2 = Math.min(x + 15, AREA.x2);
      const z2 = Math.min(z + 15, AREA.z2);
      fill(dim, x, baseY, z, x2, baseY + CLEAR_HEIGHT, z2, "minecraft:air");
      fill(dim, x, baseY - 1, z, x2, baseY - 1, z2, "minecraft:smooth_stone");
      yield;
    }
  }
  // Border + cross paths
  fill(dim, AREA.x1, baseY - 1, AREA.z1, AREA.x2, baseY - 1, AREA.z1, "minecraft:stone_bricks");
  fill(dim, AREA.x1, baseY - 1, AREA.z2, AREA.x2, baseY - 1, AREA.z2, "minecraft:stone_bricks");
  fill(dim, AREA.x1, baseY - 1, AREA.z1, AREA.x1, baseY - 1, AREA.z2, "minecraft:stone_bricks");
  fill(dim, AREA.x2, baseY - 1, AREA.z1, AREA.x2, baseY - 1, AREA.z2, "minecraft:stone_bricks");
  fill(dim, -2, baseY - 1, AREA.z1 + 1, 3, baseY - 1, AREA.z2 - 1, "minecraft:smooth_quartz");
  fill(dim, AREA.x1 + 1, baseY - 1, -2, AREA.x2 - 1, baseY - 1, 2, "minecraft:smooth_quartz");
  yield;

  const ops = [];
  const q = (fn) => ops.push(fn);

  // ── Spawn plaza ──
  q(() => {
    placeSign(dim, 0, baseY, 3, ["§l§6MINI BLOCKS", `§eShowcase ${VERSION_LABEL}`, "§7W: Wall Slabs", "§7E: Mini Blocks"], 8);
    placeSign(dim, 1, baseY, 3, ["§l§bZONES", "§7N: Shapes+Water", "§7S: Trees+Ice", "§7SE: Light Room"], 8);
    placeChest(dim, -2, baseY, 1, [
      ["addon:oak_wall_slab", 64],
      ["addon:stone_brick_wall_slab", 64],
      ["addon:glass_wall_slab", 64],
      ["addon:light_blue_stained_glass_wall_slab", 64],
      ["addon:white_concrete_wall_slab", 64],
      ["addon:mini_oak_planks", 64],
      ["addon:mini_glass", 64],
      ["addon:mini_glowstone", 64],
      ["addon:mini_sand", 64],
      ["addon:mini_red_concrete_powder", 64],
      ["minecraft:honeycomb", 16],
      ["minecraft:diamond_axe", 1],
      ["minecraft:diamond_pickaxe", 1],
      ["minecraft:diamond_shovel", 1],
      ["minecraft:shears", 1],
      ["minecraft:water_bucket", 1],
      ["minecraft:lava_bucket", 1],
    ]);
  });

  // ── ZONE 1 (West): every Wall Slab, grouped by material ──
  q(() => placeSign(dim, -4, baseY, 4, ["§l§6ZONE 1", `§fAll ${WALL_SLAB_IDS.length}`, "§fWall Slabs", "§7by material"], 12));
  WALL_SLAB_IDS.forEach((id, i) => {
    const x = -6 - (i % 16) * 2;
    const z = 5 + Math.floor(i / 16) * 3;
    q(() => {
      safeSet(dim, x, baseY, z, "minecraft:polished_andesite");
      safeSet(dim, x, baseY + 1, z, id, WALL("north"));
    });
  });

  // ── ZONE 2 (East): every Mini Block as a 4/8 half-block (easy to see), grouped by material ──
  q(() => placeSign(dim, 4, baseY, 4, ["§l§aZONE 2", `§fAll ${MINI_BLOCK_IDS.length}`, "§fMini Blocks", "§7(shown at 4/8)"], 4));
  MINI_BLOCK_IDS.forEach((id, i) => {
    const x = 6 + (i % 16) * 2;
    const z = 5 + Math.floor(i / 16) * 3;
    q(() => {
      safeSet(dim, x, baseY, z, "minecraft:polished_diorite");
      safeSet(dim, x, baseY + 1, z, id, MINI("slab_half"));
    });
  });

  // ── ZONE 1B (West, north of the grid): auto-corners, cross-material, stairs & trapdoors ──
  q(() => {
    placeSign(dim, -4, baseY, 30, ["§l§6ZONE 1B", "§fAuto-Corners", "§7Inner / Outer", "§7Stair+Trapdoor"], 12);
    const z = 31;
    safeSet(dim, -6, baseY, z, "addon:oak_wall_slab", WALL("north"));
    safeSet(dim, -7, baseY, z, "addon:stone_brick_wall_slab", WALL("north", "inner_left"));
    safeSet(dim, -7, baseY, z + 1, "addon:glass_wall_slab", WALL("west"));
    safeSet(dim, -7, baseY, z + 2, "addon:deepslate_brick_wall_slab", WALL("west", "inner_left"));
    safeSet(dim, -6, baseY, z + 2, "addon:oak_wall_slab", WALL("south"));
    for (let dy = 0; dy < 3; dy++) safeSet(dim, -10, baseY + dy, z, "addon:stone_brick_wall_slab", WALL("north", "outer_left"));
    safeSet(dim, -10, baseY + 3, z, "addon:mini_glowstone", MINI("octant"));
    safeSet(dim, -13, baseY, z, "addon:cherry_wall_slab", WALL("north", "locked"));
    safeSet(dim, -13, baseY, z + 1, "addon:cherry_wall_slab", WALL("west"));
    safeSet(dim, -16, baseY, z, "minecraft:oak_stairs", { weirdo_direction: 3, upside_down_bit: false });
    safeSet(dim, -16, baseY, z + 1, "addon:oak_wall_slab", WALL("west", "outer_right"));
    safeSet(dim, -16, baseY + 1, z, "addon:oak_wall_slab", WALL("north"));
    safeSet(dim, -19, baseY, z, "minecraft:spruce_trapdoor", { direction: 2, open_bit: true, upside_down_bit: false });
    safeSet(dim, -19, baseY, z + 1, "addon:spruce_wall_slab", WALL("west", "outer_right"));
    // Concrete + vanilla concrete stair corner (new in v2.9)
    safeSet(dim, -22, baseY, z, "minecraft:orange_concrete_stairs", { weirdo_direction: 3, upside_down_bit: false });
    safeSet(dim, -22, baseY, z + 1, "addon:orange_concrete_wall_slab", WALL("west", "outer_right"));
  });

  // ── ZONE 3 (North): every shape, in oak and in seam-free glass ──
  q(() => placeSign(dim, -1, baseY, 38, ["§l§bZONE 3", "§fEvery Shape", "§71/8 -> 8/8", "§7Oak + Glass"], 8));
  const shapes = [
    ["octant", "north"], ["octant", "east"], ["octant", "south"], ["octant", "west"],
    ["octant", "north", "top"], ["octant", "east", "top"], ["octant", "south", "top"], ["octant", "west", "top"],
    ["corner_pillar", "north"], ["beam_edge", "north"], ["beam_edge", "north", "top"], ["corner", "north"],
    ["step_edge", "north"], ["slab_half", "north"], ["slab_half", "north", "top"], ["five", "north"],
    ["six", "north"], ["seven", "north"],
  ];
  shapes.forEach(([shape, dir, half], i) => {
    const x = -9 + i;
    q(() => {
      safeSet(dim, x, baseY, 40, "minecraft:smooth_quartz");
      safeSet(dim, x, baseY + 1, 40, "addon:mini_oak_planks", MINI(shape, dir, half));
      safeSet(dim, x, baseY, 43, "minecraft:polished_blackstone");
      safeSet(dim, x, baseY + 1, 43, "addon:mini_glass", MINI(shape, dir, half));
    });
  });
  q(() => {
    safeSet(dim, 9, baseY, 40, "minecraft:smooth_quartz");
    safeSet(dim, 9, baseY + 1, 40, "minecraft:oak_stairs", { weirdo_direction: 3, upside_down_bit: false });
    safeSet(dim, 10, baseY, 40, "minecraft:smooth_quartz");
    safeSet(dim, 10, baseY + 1, 40, "minecraft:oak_planks");
  });

  // ── ZONE 4 (North-West): water flowing through pieces, lava, gravity ──
  q(() => {
    placeSign(dim, -30, baseY, 33, ["§l§9ZONE 4", "§bWater flows", "§bthrough pieces", "§cLava §e+ Gravity"], 8);

    // 4A. Aquarium: clear + stained glass Wall Slab walls (solid backs hold the water), waterlogged.
    for (let x = -46; x <= -40; x++) {
      for (let z = 36; z <= 42; z++) {
        const edge = x === -46 || x === -40 || z === 36 || z === 42;
        if (edge) {
          const dir = z === 36 ? "north" : z === 42 ? "south" : x === -46 ? "west" : "east";
          const id = (x + z) % 2 === 0 ? "addon:glass_wall_slab" : "addon:light_blue_stained_glass_wall_slab";
          for (let dy = 0; dy < 3; dy++) safeSet(dim, x, baseY + dy, z, id, WALL(dir), true);
        } else {
          for (let dy = 0; dy < 3; dy++) safeSet(dim, x, baseY + dy, z, "minecraft:water");
        }
      }
    }
    safeSet(dim, -43, baseY, 39, "addon:mini_sea_lantern", MINI("corner_pillar"), true);
    safeSet(dim, -42, baseY, 38, "addon:mini_prismarine_bricks", MINI("slab_half"), true);
    safeSet(dim, -44, baseY, 40, "addon:mini_verdant_froglight", MINI("octant"), true);
    placeSign(dim, -43, baseY, 34, ["§bAQUARIUM", "§7Water stops at", "§7a Wall Slab's", "§7solid back"], 8);

    // 4B. Water channel: water flows OVER 4/8 half-blocks and AROUND corner pieces (open faces).
    safeSet(dim, -38, baseY, 47, "minecraft:water");
    for (let x = -37; x >= -26; x--) {
      safeSet(dim, x, baseY, 46, "minecraft:stone_bricks");
      safeSet(dim, x, baseY, 48, "minecraft:stone_bricks");
      if (x % 3 === 0) safeSet(dim, x, baseY, 47, "addon:mini_mossy_cobblestone", MINI("octant", "east"));
      else if (x % 3 === 1) safeSet(dim, x, baseY, 47, "addon:mini_stone_bricks", MINI("slab_half"));
    }
    placeSign(dim, -32, baseY, 45, ["§bCHANNEL", "§7Water flows over", "§74/8 pieces and", "§7around corners"], 0);

    // 4C. Lava pit held by Wall Slabs + a waterlogged piece that cools lava beside it.
    for (let x = -38; x <= -34; x++) {
      for (let z = 36; z <= 40; z++) {
        const edge = x === -38 || x === -34 || z === 36 || z === 40;
        if (edge) {
          const dir = z === 36 ? "north" : z === 40 ? "south" : x === -38 ? "west" : "east";
          safeSet(dim, x, baseY, z, "addon:deepslate_brick_wall_slab", WALL(dir));
        } else {
          safeSet(dim, x, baseY, z, "minecraft:lava");
        }
      }
    }
    placeSign(dim, -36, baseY, 34, ["§cLAVA PIT", "§7Pour water on a", "§7piece next to", "§7lava: obsidian!"], 8);

    // 4D. Gravity towers: Mini Sand / Gravel / Concrete Powder held up by glass, water pool below.
    const towers = [["addon:mini_sand", -30], ["addon:mini_gravel", -28], ["addon:mini_red_concrete_powder", -26]];
    for (const [id, x] of towers) {
      safeSet(dim, x, baseY, 52, "minecraft:water");
      safeSet(dim, x, baseY + 3, 52, "minecraft:glass");
      safeSet(dim, x, baseY + 4, 52, id, MINI("octant"));
      safeSet(dim, x, baseY + 5, 52, id, MINI("octant"));
    }
    placeSign(dim, -28, baseY, 50, ["§eGRAVITY", "§7Break the glass:", "§7Sand, Gravel &", "§7Powder (hardens!)"], 0);

    placeChest(dim, -32, baseY, 34, [
      ["minecraft:water_bucket", 1],
      ["minecraft:lava_bucket", 1],
      ["addon:glass_wall_slab", 64],
      ["addon:mini_stone_bricks", 64],
      ["addon:mini_sand", 64],
      ["addon:mini_gravel", 64],
      ["addon:mini_blue_concrete_powder", 64],
    ]);
  });

  // ── ZONE 5 (North-East): copper aging, scraping & waxing ──
  q(() => {
    placeSign(dim, 40, baseY, 34, ["§l§3ZONE 5", "§fCopper Aging", "§7Axe: scrape", "§6Honeycomb: wax"], 8);
    const stages = ["cut_copper", "exposed_cut_copper", "weathered_cut_copper", "oxidized_cut_copper"];
    stages.forEach((s, i) => {
      const x = 40 + i * 2;
      safeSet(dim, x, baseY, 37, `addon:${s}_wall_slab`, WALL("north"));
      safeSet(dim, x, baseY + 1, 37, `addon:${s}_wall_slab`, WALL("north", "outer_left"));
      safeSet(dim, x, baseY, 40, `addon:mini_${s}`, MINI("five"));
    });
    placeChest(dim, 42, baseY, 34, [
      ["minecraft:diamond_axe", 1],
      ["minecraft:honeycomb", 64],
      ["addon:cut_copper_wall_slab", 32],
      ["addon:mini_cut_copper", 32],
    ]);
  });

  // ── ZONE 6 (South-West): furnace fuel & crafting ──
  q(() => {
    placeSign(dim, -10, baseY, -5, ["§l§cZONE 6", "§fFurnace Fuel", "§7Wood Slab 7.5s", "§7Mini Wood 1.875s"], 0);
    for (let i = 0; i < 4; i++) safeSet(dim, -12 - i, baseY, -8, "minecraft:furnace");
    safeSet(dim, -12, baseY, -6, "minecraft:crafting_table");
    safeSet(dim, -13, baseY, -6, "minecraft:stonecutter_block");
    placeChest(dim, -14, baseY, -6, [
      ["addon:oak_wall_slab", 64],
      ["addon:bamboo_mosaic_wall_slab", 64],
      ["addon:mini_oak_planks", 64],
      ["addon:mini_bookshelf", 64],
      ["minecraft:raw_iron", 64],
      ["minecraft:white_concrete", 64],
      ["minecraft:white_wool", 64],
    ]);
  });

  // ── ZONE 7 (South-East): enchanting & grass ──
  q(() => {
    placeSign(dim, 10, baseY, -5, ["§l§dZONE 7", "§fEnchanting +", "§aGrass Spread", "§7Power passes!"], 0);
    const cx = 14, cz = -9;
    safeSet(dim, cx, baseY, cz, "minecraft:enchanting_table");
    for (let dx = -2; dx <= 2; dx++) {
      for (let dz = -2; dz <= 2; dz++) {
        if ((Math.abs(dx) === 2 || Math.abs(dz) === 2) && !(dx === 0 && dz === 2)) {
          safeSet(dim, cx + dx, baseY, cz + dz, "minecraft:bookshelf");
          safeSet(dim, cx + dx, baseY + 1, cz + dz, "minecraft:bookshelf");
        }
      }
    }
    safeSet(dim, cx - 1, baseY, cz - 1, "addon:mini_bookshelf", MINI("octant"));
    safeSet(dim, cx + 1, baseY, cz - 1, "addon:glass_wall_slab", WALL("north"));
    placeChest(dim, cx, baseY, cz + 3, [["minecraft:lapis_lazuli", 64], ["minecraft:diamond_sword", 1], ["minecraft:book", 16]]);
    safeSet(dim, 20, baseY, -9, "minecraft:grass_block");
    safeSet(dim, 21, baseY, -9, "addon:mini_dirt", MINI("slab_half"));
    safeSet(dim, 22, baseY, -9, "addon:mini_dirt", MINI("octant"));
  });

  // ── ZONE 8 (South): Tree Feller grove (if that add-on is installed) ──
  q(() => {
    placeSign(dim, -2, baseY, -14, ["§l§2ZONE 8", "§aTree Feller", "§7Chop w/ Axe", "§7(don't crouch)"], 0);
    placeChest(dim, 0, baseY, -14, [["minecraft:diamond_axe", 1], ["minecraft:oak_sapling", 16], ["minecraft:bone_meal", 64]]);
    const trees = [
      [-6, -20, "minecraft:oak_log", "minecraft:oak_leaves"],
      [0, -20, "minecraft:birch_log", "minecraft:birch_leaves"],
      [6, -20, "minecraft:cherry_log", "minecraft:cherry_leaves"],
    ];
    for (const [tx, tz, logId, leafId] of trees) {
      safeSet(dim, tx, baseY - 1, tz, "minecraft:dirt");
      for (let dy = 0; dy < 5; dy++) safeSet(dim, tx, baseY + dy, tz, logId);
      for (let dx = -2; dx <= 2; dx++)
        for (let dz = -2; dz <= 2; dz++)
          for (let dy = 3; dy <= 4; dy++) {
            if (Math.abs(dx) === 2 && Math.abs(dz) === 2) continue;
            if (dx === 0 && dz === 0) continue;
            safeSet(dim, tx + dx, baseY + dy, tz + dz, leafId, { persistent_bit: false });
          }
      for (let dx = -1; dx <= 1; dx++)
        for (let dz = -1; dz <= 1; dz++)
          if (!(Math.abs(dx) === 1 && Math.abs(dz) === 1)) safeSet(dim, tx + dx, baseY + 5, tz + dz, leafId, { persistent_bit: false });
    }
  });

  // ── ZONE 9 (South-East): dark Light Room — light grows with every cube ──
  q(() => {
    const x1 = 26, x2 = 42, z1 = -34, z2 = -22;
    fill(dim, x1, baseY, z1, x2, baseY + 4, z2, "minecraft:deepslate_bricks");
    fill(dim, x1 + 1, baseY, z1 + 1, x2 - 1, baseY + 3, z2 - 1, "minecraft:air");
    fill(dim, x1 + 1, baseY - 1, z1 + 1, x2 - 1, baseY - 1, z2 - 1, "minecraft:polished_deepslate");
    fill(dim, 33, baseY, z2, 35, baseY + 2, z2, "minecraft:air"); // doorway (north side)
    placeSign(dim, 34, baseY, z2 + 2, ["§l§eZONE 9", "§fLight Room", "§7Light grows", "§7with each cube"], 8);
    const sizes = [["octant", 1], ["corner_pillar", 2], ["step_edge", 3], ["slab_half", 4], ["five", 5], ["six", 6], ["seven", 7]];
    sizes.forEach(([shape], i) => {
      safeSet(dim, x1 + 2 + i * 2, baseY, -31, "addon:mini_glowstone", MINI(shape));
    });
    const lights = ["shroomlight", "ochre_froglight", "verdant_froglight", "pearlescent_froglight", "sea_lantern", "magma_block"];
    lights.forEach((l, i) => safeSet(dim, x1 + 2 + i * 2, baseY, -27, `addon:mini_${l}`, MINI("slab_half")));
    placeSign(dim, x1 + 2, baseY, -29, ["§eGlowstone", "§71 cube -> 7", "§7(left to right)"], 8);
  });

  // ── ZONE 10 (South-West): slippery ice track & magma ──
  q(() => {
    placeSign(dim, -22, baseY, -26, ["§l§bZONE 10", "§fIce Track", "§7Blue Ice is", "§7slipperiest"], 0);
    for (let x = -24; x >= -44; x--) {
      safeSet(dim, x, baseY - 1, -30, "minecraft:stone_bricks");
      safeSet(dim, x, baseY, -30, "addon:mini_blue_ice", MINI("slab_half"));
      safeSet(dim, x, baseY, -28, "addon:mini_packed_ice", MINI("slab_half"));
    }
    for (let x = -30; x >= -36; x--) safeSet(dim, x, baseY, -35, "addon:mini_magma_block", MINI("slab_half"));
    placeSign(dim, -33, baseY, -37, ["§cMAGMA", "§7Stings when you", "§7step on it", "§7(sneak = safe)"], 0);
  });

  let n = 0;
  for (const op of ops) {
    op();
    if (++n % 30 === 0) yield;
  }

  world.setDynamicProperty("showcase_layout", SHOWCASE_LAYOUT);
  world.setDynamicProperty("showcase_built", true);
  if (player?.isValid) {
    try {
      player.teleport({ x: 0.5, y: baseY, z: -0.5 }, { facingLocation: { x: 0.5, y: baseY + 1, z: 12 } });
    } catch {
      /* ignore */
    }
    player.sendMessage(`§a§l[MiniBlocks Showcase ${VERSION_LABEL}] §r§eGallery ready!`);
    player.sendMessage(`§7 • §6West: §fall ${WALL_SLAB_IDS.length} Wall Slabs + auto-corners  §7• §aEast: §fall ${MINI_BLOCK_IDS.length} Mini Blocks`);
    player.sendMessage("§7 • §bNorth: §fevery shape  §7• §9North-West: §fwater channel, aquarium, lava, gravity");
    player.sendMessage("§7 • §3North-East: §fcopper & wax  §7• §eSouth-East: §flight room  §7• §bSouth-West: §fice track & magma");
    player.sendMessage("§8(/scriptevent miniblocks:rebuild resets the gallery)");
  }
}

function startBuild(player) {
  const dim = player?.dimension ?? world.getDimension("overworld");
  const baseY = player ? Math.floor(player.location.y) : -60;
  player?.sendMessage(`§e[MiniBlocks Showcase] Building the ${VERSION_LABEL} gallery around you...`);
  system.runJob(buildShowcaseJob(dim, baseY, player));
}

world.afterEvents.playerSpawn.subscribe((event) => {
  const { player, initialSpawn } = event;
  if (!initialSpawn || !player?.isValid) return;
  if (world.getDynamicProperty("showcase_layout") === SHOWCASE_LAYOUT) return;
  system.runTimeout(() => {
    if (!player?.isValid || world.getDynamicProperty("showcase_layout") === SHOWCASE_LAYOUT) return;
    if (world.getDynamicProperty("showcase_built") === true) {
      // Old layout: rebuild around the original spawn so the gallery stays centred.
      try {
        player.teleport({ x: 0.5, y: player.location.y, z: 0.5 });
      } catch {
        /* ignore */
      }
    }
    startBuild(player);
  }, 60);
});

system.afterEvents.scriptEventReceive.subscribe((event) => {
  if (event.id !== "miniblocks:rebuild") return;
  world.setDynamicProperty("showcase_layout", 0);
  startBuild(event.sourceEntity);
});
