import {
  world,
  system,
  Direction,
  GameMode,
  EquipmentSlot,
  PlayerPermissionLevel,
  BlockPermutation,
  ItemStack,
  MolangVariableMap,
} from "@minecraft/server";
import {
  WALL_SLAB_IDS,
  MINI_BLOCK_IDS,
  SLAB_TO_FULL_BLOCK,
  WALL_SLAB_TO_MINI_BLOCK,
  MINI_BLOCK_TO_WALL_SLAB,
  MINI_BLOCK_TO_STAIR,
  STAIR_TO_MINI_BLOCK,
  STAIR_TO_FULL_BLOCK,
  VANILLA_SLAB_TO_MINI_BLOCK,
  VANILLA_SLAB_TO_FULL_BLOCK,
  SLAB_SOUNDS,
  SLAB_BREAK_SOUNDS,
  COPPER_SCRAPE_NEXT,
  COPPER_OXIDIZE_NEXT,
  LIQUID_SEALS,
  FALLING_MINI_IDS,
  POWDER_TO_CONCRETE,
} from "./slab_map.js";

// Mini Blocks Add-on v2.9.2 — Bedrock 26.70 (@minecraft/server 2.12.0)
// Successor to the classic 2015 MCPE Mini Blocks Mod by thejaustin.
//
// Mechanics:
// 1. Survival Volume Economy (1 Full Block = 2 Wall Slabs = 8 Mini Blocks; 1 Stair = 6 Mini Blocks):
//    - Breaking a Wall Slab drops 4 Mini Blocks (mirroring vanilla double slabs); Silk Touch keeps 1 Wall Slab!
//    - Sneak + Break on multi-cube Mini Blocks (2/8..7/8) or Wall Slabs (4/8) pops off 1 Mini Block at a time!
//    - Multi-cube Mini Blocks & Wall Slabs conserve exact Mini Block drops on break and in explosions.
//    - Full 2x2 pocket-grid & Stonecutter conversions across Full Blocks, Vanilla Slabs, Wall Slabs, Stairs & Mini Blocks.
// 2. Face-Aware Wall Slab Building & Combining (57 variants):
//    - Auto-Connects cross-material to Wall Slabs, Vanilla Stairs, Open Trapdoors, and Wall-Mounted Mini Pillars
//      (powered by Bedrock 1.26.70 native `minecraft:neighbor_change` + script hooks!).
//    - Crouch (Sneak): universal opt-out — prevents combining AND locks straight (`addon:shape = 'locked'`).
// 3. Mini Blocks <-> Wall Slabs <-> Vanilla Slabs <-> Vanilla Stairs Synergy (71 Mini Blocks, 57/57 parity):
//    - Stacking 1 -> 2 -> 3 -> 4 (Wall Slab / Half Block) -> 5 -> 6 (Vanilla Stair!) -> 7 -> 8 (Full Block).
//    - Preserves cardinal orientation across all Mini Block / Wall Slab / Stair conversions.

const ADDON_VERSION = "2.9.2";
const welcomedPlayers = new Set();
const lockHintShown = new Set();

// getBlock that never throws: returns undefined outside the world's height range or in unloaded chunks.
function safeGetBlock(dimension, loc) {
  try {
    const hr = dimension.heightRange;
    if (hr && (loc.y < hr.min || loc.y >= hr.max)) return undefined;
    return dimension.getBlock(loc);
  } catch {
    return undefined;
  }
}

// Forget per-player state when a player leaves (these maps otherwise grow by one entry per session).
world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  welcomedPlayers.delete(playerId);
  lockHintShown.delete(playerId);
  pendingMiniPlace.delete(playerId);
  pendingWallSlabAim.delete(playerId);
  lastMagmaSmokeTick.delete(playerId);
});
world.afterEvents.playerSpawn.subscribe((event) => {
  const { player, initialSpawn } = event;
  if (!initialSpawn || !player?.isValid) return;
  if (welcomedPlayers.has(player.id)) return;
  welcomedPlayers.add(player.id);
  // Greet once per add-on version per player (persists across sessions).
  try {
    if (player.getDynamicProperty("addon:welcomed_version") === ADDON_VERSION) return;
    player.setDynamicProperty("addon:welcomed_version", ADDON_VERSION);
  } catch {
    // Dynamic properties unavailable: fall back to once per session
  }

  system.runTimeout(() => {
    if (!player?.isValid) return;
    player.sendMessage(
      `§eWelcome back to Minecraft! You are using the §aMini Blocks Add-on v${ADDON_VERSION}§e (Bedrock 26.70)! Originally created by §bthejaustin§e.`
    );
  }, 20);
});

// Synchronous handoff from playerInteractWithBlock (has faceLocation) -> mini_block beforeOnPlayerPlace
// so 8-corner octant placement runs on Frame 0 with ZERO cancel/re-place flash!
const pendingMiniPlace = new Map();
// Floor/ceiling taps with a Wall Slab: the edge the crosshair is nearest, handed to beforeOnPlayerPlace.
const pendingWallSlabAim = new Map();

// Maps Wall Slab outer corner (direction + outer_left/outer_right) -> exact Mini Block octant cardinal_direction
const WALL_SLAB_OUTER_TO_OCTANT = {
  north: { outer_left: "north", outer_right: "east" },
  west:  { outer_left: "west",  outer_right: "north" },
  south: { outer_left: "south", outer_right: "west" },
  east:  { outer_left: "east",  outer_right: "south" },
};

// Nearest horizontal edge of a floor/ceiling tap (faceLocation is 0..1 within the block), or null in the center.
function nearestEdgeDir(faceLocation) {
  const edges = [
    ["north", faceLocation.z],
    ["south", 1 - faceLocation.z],
    ["west", faceLocation.x],
    ["east", 1 - faceLocation.x],
  ];
  edges.sort((a, b) => a[1] - b[1]);
  return edges[0][1] < 0.3 ? edges[0][0] : null;
}

function computeMiniCornerPlacement(blockFace, faceLocation, clickedBlock) {
  if (!faceLocation) return { useOctant: false };
  const fx = faceLocation.x;
  const fy = faceLocation.y;
  const fz = faceLocation.z;

  // Floor (Up) or Ceiling (Down): ALWAYS snaps cleanly into the nearest of the 4 horizontal corners (NW/SW/SE/NE)!
  if (blockFace === Direction.Up || blockFace === Direction.Down) {
    const verticalHalf = blockFace === Direction.Up ? "bottom" : "top";

    // Placing onto top/bottom of a Wall Slab:
    // - Outer corners (1/4 post) ALWAYS snap cleanly into that exact corner (zero overhang!)
    // - Straight/inner slabs snap cleanly into the left/right corner on that Wall Slab's half!
    if (clickedBlock && WALL_SLAB_IDS.has(clickedBlock.typeId)) {
      const slabDir = clickedBlock.permutation.getState("minecraft:cardinal_direction");
      const slabShape = clickedBlock.permutation.getState("addon:shape") || "straight";
      const outerOctant = WALL_SLAB_OUTER_TO_OCTANT[slabDir]?.[slabShape];
      if (outerOctant) {
        return { useOctant: true, octantDir: outerOctant, verticalHalf };
      }
      if (slabDir === "north") return { useOctant: true, octantDir: fx < 0.5 ? "north" : "east", verticalHalf };
      if (slabDir === "south") return { useOctant: true, octantDir: fx < 0.5 ? "west" : "south", verticalHalf };
      if (slabDir === "west")  return { useOctant: true, octantDir: fz < 0.5 ? "north" : "west", verticalHalf };
      if (slabDir === "east")  return { useOctant: true, octantDir: fz < 0.5 ? "east" : "south", verticalHalf };
    }

    // Placing onto top/bottom of a corner or flush-edge Mini Block (multi-material posts, lanterns, moldings!):
    // - `octant` / `corner_pillar`: inherit exact corner (zero overhang!)
    // - `beam_edge` / `step_edge`: stay flush on that edge's left/right corner!
    if (clickedBlock && MINI_BLOCK_IDS.has(clickedBlock.typeId)) {
      const cShape = clickedBlock.permutation.getState("addon:shape") || "octant";
      const cDir = clickedBlock.permutation.getState("minecraft:cardinal_direction");
      if (cDir && (cShape === "octant" || cShape === "corner_pillar")) {
        return { useOctant: true, octantDir: cDir, verticalHalf };
      }
      if (cDir && (cShape === "beam_edge" || cShape === "step_edge")) {
        if (cDir === "north") return { useOctant: true, octantDir: fx < 0.5 ? "north" : "east", verticalHalf };
        if (cDir === "south") return { useOctant: true, octantDir: fx < 0.5 ? "west" : "south", verticalHalf };
        if (cDir === "west")  return { useOctant: true, octantDir: fz < 0.5 ? "north" : "west", verticalHalf };
        if (cDir === "east")  return { useOctant: true, octantDir: fz < 0.5 ? "east" : "south", verticalHalf };
      }
    }

    const octantDir = fx < 0.5
      ? (fz < 0.5 ? "north" : "west")   // NW or SW
      : (fz < 0.5 ? "east" : "south");  // NE or SE
    return { useOctant: true, octantDir, verticalHalf };
  }

  // Vertical Wall Faces (N/S/E/W): ALWAYS snap flush to that wall + nearest left/right corner + top/bottom half!
  const verticalHalf = fy >= 0.5 ? "top" : "bottom";
  if (blockFace === Direction.South) {
    // Placed at z+1 -> attaches to North side (z = 0..8)
    return { useOctant: true, octantDir: fx < 0.5 ? "north" : "east", verticalHalf };
  }
  if (blockFace === Direction.North) {
    // Placed at z-1 -> attaches to South side (z = 8..16)
    return { useOctant: true, octantDir: fx < 0.5 ? "west" : "south", verticalHalf };
  }
  if (blockFace === Direction.East) {
    // Placed at x+1 -> attaches to West side (x = 0..8)
    return { useOctant: true, octantDir: fz < 0.5 ? "north" : "west", verticalHalf };
  }
  if (blockFace === Direction.West) {
    // Placed at x-1 -> attaches to East side (x = 8..16)
    return { useOctant: true, octantDir: fz < 0.5 ? "east" : "south", verticalHalf };
  }
  return { useOctant: false };
}

// Bedrock 1.26.70 native custom components:
// 1. `addon:wall_slab_connect`:
//    - `beforeOnPlayerPlace`: computes exact wall-snap direction, extension/stacking, crouch-to-lock,
//      and auto-corner shape SYNCHRONOUSLY before placement (zero cancel/re-place see-through flash,
//      plus native waterlogging & sound!).
//    - `onNeighborChanged`: keeps auto-connecting corners updated on pistons, commands, redstone trapdoors, and explosions!
// 2. `addon:mini_block_place`:
//    - `beforeOnPlayerPlace`: aligns Mini Blocks flush onto Wall Slab planes synchronously with zero flicker!
system.beforeEvents.startup.subscribe(({ blockComponentRegistry }) => {
  blockComponentRegistry.registerCustomComponent("addon:wall_slab_connect", {
    beforeOnPlayerPlace(event) {
      const { block, dimension, face, player } = event;
      let perm = event.permutationToPlace;
      if (!block || !perm) return;

      const offset = FACE_OFFSET[face];
      const clickedBlock = offset
        ? safeGetBlock(dimension, {
            x: block.location.x - offset.x,
            y: block.location.y - offset.y,
            z: block.location.z - offset.z,
          })
        : null;

      let dir = perm.getState("minecraft:cardinal_direction") || "north";
      let inheritCorner = null;

      if (clickedBlock && WALL_SLAB_IDS.has(clickedBlock.typeId)) {
        const cDir = clickedBlock.permutation.getState("minecraft:cardinal_direction");
        const cShape = clickedBlock.permutation.getState("addon:shape") || "straight";
        const basis = SLAB_BASIS[cDir];
        if (basis) {
          if (face === Direction.Up || face === Direction.Down) {
            dir = cDir;
            inheritCorner = CORNER_SHAPES.has(cShape) ? cShape : null;
          } else if (face === basis.left.face || face === basis.right.face) {
            dir = cDir;
          } else {
            dir = FACE_TO_WALL_SLAB_DIR[face] || cDir;
          }
        }
      } else if (clickedBlock && MINI_BLOCK_IDS.has(clickedBlock.typeId) && (face === Direction.Up || face === Direction.Down)) {
        // Align Wall Slab cleanly onto top/bottom of flush wall/edge Mini Blocks!
        const mShape = clickedBlock.permutation.getState("addon:shape") || "single";
        const mDir = clickedBlock.permutation.getState("minecraft:cardinal_direction");
        const mFace = clickedBlock.permutation.getState("minecraft:block_face");
        if (mDir && (mShape === "step_edge" || mShape === "beam_edge")) {
          dir = mDir;
        } else if (mShape === "pillar" && mFace && MINI_FACE_TO_SLAB_DIR[mFace]) {
          dir = MINI_FACE_TO_SLAB_DIR[mFace];
        }
      } else if (clickedBlock && isStairBlock(clickedBlock) && !player?.isSneaking) {
        // Align Wall Slab flush with Vanilla Stair back-wall on top/bottom/side edges!
        const weirdo = clickedBlock.permutation.getState("weirdo_direction");
        const stairDir = STAIR_WEIRDO_TO_DIR[weirdo];
        const basis = stairDir && SLAB_BASIS[stairDir];
        if (basis && (face === Direction.Up || face === Direction.Down || face === basis.left.face || face === basis.right.face)) {
          dir = stairDir;
        } else if (FACE_TO_WALL_SLAB_DIR[face]) {
          dir = FACE_TO_WALL_SLAB_DIR[face];
        }
      } else if (
        clickedBlock &&
        isTrapdoorBlock(clickedBlock) &&
        !player?.isSneaking &&
        (face === Direction.Up || face === Direction.Down) &&
        clickedBlock.permutation.getState("open_bit") === true
      ) {
        // Align Wall Slab flush onto top/bottom of an open vertical Trapdoor!
        const td = clickedBlock.permutation.getState("direction");
        if (td !== undefined && TRAPDOOR_DIR_TO_SLAB_DIR[td]) {
          dir = TRAPDOOR_DIR_TO_SLAB_DIR[td];
        }
      } else if (FACE_TO_WALL_SLAB_DIR[face]) {
        dir = FACE_TO_WALL_SLAB_DIR[face];
      } else if (face === Direction.Up || face === Direction.Down) {
        // Plain floor/ceiling: put the slab along the edge the player aimed at (center keeps facing direction).
        const aim = pendingWallSlabAim.get(player?.id);
        if (
          aim &&
          aim.x === block.location.x && aim.y === block.location.y && aim.z === block.location.z &&
          system.currentTick - aim.tick <= 1
        ) {
          dir = aim.dir;
        }
      }
      if (player) pendingWallSlabAim.delete(player.id);

      if (isWallSlabHalfObstructed(dimension, block.location, dir)) {
        event.cancel = true;
        return;
      }

      const isLocked = Boolean(player?.isValid && player.isSneaking);
      const shape = isLocked
        ? "locked"
        : computeWallSlabShape(dimension, block.location, dir, inheritCorner);

      event.permutationToPlace = perm
        .withState("minecraft:cardinal_direction", dir)
        .withState("addon:shape", shape);
    },

    onPlace(event) {
      const block = event.block;
      if (!block?.isValid) return;
      handleFluidAndLavaPhysics(event.dimension, block);
    },

    onNeighborChanged(event) {
      const block = event.block;
      if (!block?.isValid) return;
      refreshWallSlabShape(event.dimension, block.location);
      handleFluidAndLavaPhysics(event.dimension, block);
    },

    onRandomTick(event) {
      const block = event.block;
      if (!block?.isValid) return;
      handleRandomTickPhysics(event.dimension, block);
    },
  });

  blockComponentRegistry.registerCustomComponent("addon:mini_block_place", {
    beforeOnPlayerPlace(event) {
      const { block, dimension, face, player } = event;
      const perm = event.permutationToPlace;
      if (!block || !perm) return;

      // 1. Apply exact 8-corner octant placement captured from crosshair `faceLocation` (works standing & sneaking!)
      if (player?.isValid) {
        const pending = pendingMiniPlace.get(player.id);
        pendingMiniPlace.delete(player.id);
        if (
          pending &&
          pending.tick === system.currentTick &&
          pending.useOctant &&
          pending.x === block.location.x &&
          pending.y === block.location.y &&
          pending.z === block.location.z
        ) {
          if (isOctantObstructed(dimension, block.location, pending.octantDir, pending.verticalHalf)) {
            event.cancel = true;
            return;
          }
          event.permutationToPlace = perm
            .withState("addon:shape", "octant")
            .withState("minecraft:block_face", pending.verticalHalf === "top" ? "down" : "up")
            .withState("minecraft:vertical_half", pending.verticalHalf)
            .withState("minecraft:cardinal_direction", pending.octantDir);
          return;
        }
      }

      // 2. Fallback (if faceLocation was unavailable): still place as a clean corner octant — NEVER centered middle!
      const fallbackHalf =
        face === Direction.Up
          ? "bottom"
          : face === Direction.Down
            ? "top"
            : perm.getState("minecraft:vertical_half") || "bottom";
      const fallbackDir = FACE_TO_WALL_SLAB_DIR[face] || perm.getState("minecraft:cardinal_direction") || "north";
      if (isOctantObstructed(dimension, block.location, fallbackDir, fallbackHalf)) {
        event.cancel = true;
        return;
      }
      event.permutationToPlace = perm
        .withState("addon:shape", "octant")
        .withState("minecraft:block_face", fallbackHalf === "top" ? "down" : "up")
        .withState("minecraft:vertical_half", fallbackHalf)
        .withState("minecraft:cardinal_direction", fallbackDir);
    },

    onPlace(event) {
      const block = event.block;
      if (!block?.isValid) return;
      handleFluidAndLavaPhysics(event.dimension, block);
      if (tryHardenPowder(event.dimension, block)) return;
      if (FALLING_MINI_IDS.has(block.typeId)) {
        scheduleMiniSandFall(event.dimension, block.location);
      }
    },

    onNeighborChanged(event) {
      const block = event.block;
      if (!block?.isValid) return;
      handleFluidAndLavaPhysics(event.dimension, block);
      if (tryHardenPowder(event.dimension, block)) return;
      if (FALLING_MINI_IDS.has(block.typeId)) {
        scheduleMiniSandFall(event.dimension, block.location);
      }
    },

    onRandomTick(event) {
      const block = event.block;
      if (!block?.isValid) return;
      handleRandomTickPhysics(event.dimension, block);
    },
  });

  // Step / landing sounds: only Mini Amethyst, Mini Moss and Mini Sand carry this component, so mob steps on
  // other Mini Blocks never call into script.
  blockComponentRegistry.registerCustomComponent("addon:mini_landing_sounds", {
    onStepOn(event) {
      const block = event.block;
      if (!block?.isValid) return;
      if (block.typeId === "addon:mini_magma_block") {
        stingFromMagma(event.entity, event.dimension, block);
        return;
      }
      if (block.typeId === "addon:mini_amethyst_block") {
        try {
          event.dimension.playSound("chime.amethyst_block", {
            x: block.location.x + 0.5,
            y: block.location.y + 0.5,
            z: block.location.z + 0.5,
          }, { volume: 0.75, pitch: 0.9 + Math.random() * 0.35 });
        } catch { /* ignore */ }
      }
    },

    onEntityFallOn(event) {
      const block = event.block;
      if (!block?.isValid) return;
      const loc = { x: block.location.x + 0.5, y: block.location.y + 0.5, z: block.location.z + 0.5 };
      if (block.typeId === "addon:mini_amethyst_block") {
        try {
          event.dimension.playSound("chime.amethyst_block", loc, { volume: 0.95, pitch: 0.95 + Math.random() * 0.3 });
        } catch { /* ignore */ }
      } else if (block.typeId === "addon:mini_moss_block") {
        try {
          event.dimension.playSound("fall.moss", loc, { volume: 0.85, pitch: 0.95 + Math.random() * 0.15 });
        } catch { /* ignore */ }
      } else if (FALLING_MINI_IDS.has(block.typeId)) {
        try {
          event.dimension.playSound(fallSoundFor(block.typeId), loc, { volume: 0.85, pitch: 0.95 + Math.random() * 0.15 });
          spawnSteamBurst(event.dimension, block.location);
        } catch { /* ignore */ }
      }
    }
  });
});

// Pistons move blocks without always firing neighbour updates on the moved pieces: once the move finishes,
// re-check Wall Slab corners and let falling Mini Blocks fall around everything the piston touched.
world.afterEvents.pistonActivate.subscribe((event) => {
  const piston = event.piston;
  const dimension = event.dimension ?? piston?.block?.dimension;
  if (!piston || !dimension) return;
  let locs = [];
  try {
    locs = piston.getAttachedBlocksLocations();
  } catch {
    return;
  }
  if (piston.block?.location) locs.push(piston.block.location);
  if (!locs.length || locs.length > 16) return;
  system.runTimeout(() => {
    const seen = new Set();
    for (const base of locs) {
      for (const off of [{ x: 0, y: 0, z: 0 }, ...ALL_SIX_OFFSETS]) {
        const loc = { x: base.x + off.x, y: base.y + off.y, z: base.z + off.z };
        const k = `${loc.x},${loc.y},${loc.z}`;
        if (seen.has(k)) continue;
        seen.add(k);
        const b = safeGetBlock(dimension, loc);
        if (!b) continue;
        try {
          if (WALL_SLAB_IDS.has(b.typeId)) refreshAdjacentWallSlabs(dimension, loc);
          else if (FALLING_MINI_IDS.has(b.typeId)) scheduleMiniSandFall(dimension, loc);
        } catch {
          // Ignore
        }
      }
    }
  }, 4);
});

// Lightning bolts clean oxidation off nearby unwaxed Copper Wall Slabs and Mini Copper pieces (vanilla parity).
world.afterEvents.entitySpawn.subscribe((event) => {
  const entity = event.entity;
  if (!entity?.isValid || entity.typeId !== "minecraft:lightning_bolt") return;
  const dim = entity.dimension;
  const base = entity.location;
  if (!dim || !base) return;
  const bx = Math.floor(base.x);
  const by = Math.floor(base.y);
  const bz = Math.floor(base.z);
  system.run(() => {
    for (let dx = -3; dx <= 3; dx++) {
      for (let dy = -2; dy <= 2; dy++) {
        for (let dz = -3; dz <= 3; dz++) {
          if (dx * dx + dy * dy + dz * dz > 10) continue;
          const loc = { x: bx + dx, y: by + dy, z: bz + dz };
          const b = safeGetBlock(dim, loc);
          if (!b || !COPPER_SCRAPE_NEXT[b.typeId] || isWaxed(b.permutation)) continue;
          let targetId = b.typeId;
          const steps = dx === 0 && dz === 0 ? 3 : 1;
          for (let s = 0; s < steps && COPPER_SCRAPE_NEXT[targetId]; s++) {
            targetId = COPPER_SCRAPE_NEXT[targetId];
          }
          if (targetId === b.typeId) continue;
          try {
            const states = b.permutation.getAllStates();
            setPermPreservingWater(b, BlockPermutation.resolve(targetId, states));
            spawnCopperScrapeParticles(dim, loc);
          } catch {
            // Ignore
          }
        }
      }
    }
  });
});

// Placement preview: subtle sparkle showing the exact corner (Mini Blocks) or floor/ceiling edge (Wall Slabs).
const OCTANT_CENTER = {
  north: { x: 0.25, z: 0.25 }, // NW
  east:  { x: 0.75, z: 0.25 }, // NE
  south: { x: 0.75, z: 0.75 }, // SE
  west:  { x: 0.25, z: 0.75 }, // SW
};
const WALL_EDGE_CENTER = {
  north: { x: 0.5, z: 0.25 },
  south: { x: 0.5, z: 0.75 },
  west:  { x: 0.25, z: 0.5 },
  east:  { x: 0.75, z: 0.5 },
};

system.runInterval(() => {
  for (const player of world.getAllPlayers()) {
    try {
      previewMiniPlacement(player);
    } catch {
      // Never let the preview break anything
    }
  }
}, 6);

function previewMiniPlacement(player) {
  if (!player?.isValid) return;
  const container = player.getComponent("minecraft:inventory")?.container;
  const held = container?.getItem(player.selectedSlotIndex);
  if (!held) return;
  const isMini = MINI_BLOCK_IDS.has(held.typeId);
  const isWall = !isMini && WALL_SLAB_IDS.has(held.typeId);
  if (!isMini && !isWall) return;
  const hit = player.getBlockFromViewDirection({ maxDistance: 6, includeLiquidBlocks: false });
  if (!hit?.block || !hit.faceLocation) return;
  const block = hit.block;
  const off = FACE_OFFSET[hit.face];
  if (!off) return;

  // Wall Slab floor/ceiling edge-aim preview
  if (isWall) {
    if (hit.face !== Direction.Up && hit.face !== Direction.Down) return;
    const edgeDir = nearestEdgeDir(hit.faceLocation);
    if (!edgeDir) return;
    const target = isReplaceable(block)
      ? block.location
      : { x: block.location.x + off.x, y: block.location.y + off.y, z: block.location.z + off.z };
    const cell = safeGetBlock(player.dimension, target);
    if (!cell || !(cell.isAir || cell.isLiquid || isReplaceable(cell))) return;
    const ec = WALL_EDGE_CENTER[edgeDir];
    if (!ec) return;
    player.spawnParticle("minecraft:villager_happy", {
      x: target.x + ec.x,
      y: target.y + 0.5,
      z: target.z + ec.z,
    });
    return;
  }

  // Mini Block: if aiming at an INNER face of a matching Mini Block (not sneaking), preview inside that cell.
  if (!player.isSneaking && block.typeId === held.typeId && !isMiniBlockOuterFace(block.permutation, hit.face)) {
    const c = computeCornerFromFace(hit.faceLocation);
    const pt = (c && OCTANT_CENTER[c]) || { x: 0.5, z: 0.5 };
    player.spawnParticle("minecraft:villager_happy", {
      x: block.location.x + pt.x,
      y: block.location.y + (hit.faceLocation.y >= 0.5 ? 0.75 : 0.25),
      z: block.location.z + pt.z,
    });
    return;
  }

  const target = isReplaceable(block)
    ? block.location
    : { x: block.location.x + off.x, y: block.location.y + off.y, z: block.location.z + off.z };
  const cell = safeGetBlock(player.dimension, target);
  if (!cell) return;
  const info = computeMiniCornerPlacement(hit.face, hit.faceLocation, block);
  const c = info?.useOctant && OCTANT_CENTER[info.octantDir];
  if (!c) return;

  // Allow preview both on empty cells AND when aiming into an open slot of a matching adjacent Mini Block.
  const canGrowTarget = !player.isSneaking && cell.typeId === held.typeId && aimedMiniTransition(cell.permutation, info, held.typeId);
  if (!canGrowTarget && !(cell.isAir || cell.isLiquid || isReplaceable(cell))) return;

  // Player.spawnParticle: only the holder sees their own preview.
  player.spawnParticle("minecraft:villager_happy", {
    x: target.x + c.x,
    y: target.y + (info.verticalHalf === "top" ? 0.75 : 0.25),
    z: target.z + c.z,
  });
}

// Mini Magma Block hurts whatever steps onto it, like vanilla magma: not while sneaking, not in Creative/Spectator,
// not with Frost Walker boots or Fire Resistance, and not fire-immune mobs.
const MAGMA_IMMUNE = new Set([
  "minecraft:magma_cube", "minecraft:strider", "minecraft:blaze", "minecraft:wither_skeleton",
  "minecraft:ghast", "minecraft:zombie_pigman", "minecraft:zoglin", "minecraft:warden",
  "minecraft:wither", "minecraft:ender_dragon", "minecraft:item", "minecraft:xp_orb",
]);
const lastMagmaSmokeTick = new Map();

function hasFrostWalkerBoots(entity) {
  try {
    const eq = entity.getComponent("minecraft:equippable");
    const boots = eq?.getEquipment(EquipmentSlot.Feet);
    const ench = boots?.getComponent("minecraft:enchantable");
    return Boolean(ench?.hasEnchantment("frost_walker") || ench?.hasEnchantment("minecraft:frost_walker"));
  } catch {
    return false;
  }
}

function stingFromMagma(entity, dimension, block) {
  if (!entity?.isValid || entity.isSneaking || MAGMA_IMMUNE.has(entity.typeId)) return;
  if (entity.typeId === "minecraft:player") {
    try {
      const gm = entity.getGameMode();
      if (gm === GameMode.Creative || gm === GameMode.Spectator) return;
    } catch {
      // Ignore
    }
  }
  if (hasFrostWalkerBoots(entity)) return;
  try {
    if (entity.getEffect("fire_resistance")) return;
  } catch {
    // Not an effect holder
  }
  let damaged = false;
  try {
    damaged = entity.applyDamage(1, { cause: "magma" }) !== false;
  } catch {
    // Not damageable
  }
  if (!damaged) return;
  const prevTick = lastMagmaSmokeTick.get(entity.id) ?? -100;
  if (system.currentTick - prevTick < 10) return;
  lastMagmaSmokeTick.set(entity.id, system.currentTick);
  try {
    const l = block.location;
    dimension.spawnParticle("minecraft:basic_smoke_particle", { x: l.x + 0.5, y: l.y + 0.6, z: l.z + 0.5 });
  } catch {
    // Ignore
  }
}

const NON_BLOCKING_ENTITIES = new Set(["minecraft:item", "minecraft:xp_orb"]);

const REPLACEABLE_BLOCKS = new Set([
  "minecraft:air",
  "minecraft:water",
  "minecraft:flowing_water",
  "minecraft:lava",
  "minecraft:flowing_lava",
  "minecraft:short_grass",
  "minecraft:tall_grass",
  "minecraft:fern",
  "minecraft:large_fern",
  "minecraft:seagrass",
  "minecraft:tall_seagrass",
  "minecraft:snow_layer",
  "minecraft:vine",
  "minecraft:deadbush",
  "minecraft:fire",
  "minecraft:soul_fire",
  "minecraft:leaf_litter",
]);

const INTERACTIVE_BLOCK_PATTERNS = [
  "chest", "barrel", "shulker_box", "furnace", "smoker", "hopper", "dropper",
  "dispenser", "crafting_table", "stonecutter", "anvil", "grindstone", "loom",
  "cartography_table", "smithing_table", "enchanting_table", "brewing_stand",
  "beacon", "bed", "door", "trapdoor", "fence_gate", "button", "lever",
  "repeater", "comparator", "noteblock", "jukebox", "lectern", "bell", "crafter",
  "sign", "decorated_pot", "chiseled_bookshelf", "campfire", "composter",
  "cauldron", "candle", "cake", "flower_pot", "respawn_anchor",
  "daylight_detector", "copper_bulb",
];

const FACE_OFFSET = {
  [Direction.Down]:  { x: 0, y: -1, z: 0 },
  [Direction.Up]:    { x: 0, y: 1,  z: 0 },
  [Direction.North]: { x: 0, y: 0,  z: -1 },
  [Direction.South]: { x: 0, y: 0,  z: 1 },
  [Direction.West]:  { x: -1, y: 0, z: 0 },
  [Direction.East]:  { x: 1,  y: 0, z: 0 },
};

const OPPOSITE_FACE = {
  [Direction.Down]:  Direction.Up,
  [Direction.Up]:    Direction.Down,
  [Direction.North]: Direction.South,
  [Direction.South]: Direction.North,
  [Direction.West]:  Direction.East,
  [Direction.East]:  Direction.West,
};

const HORIZONTAL_OFFSETS = [
  { x:  0, z: -1 }, // North
  { x:  0, z:  1 }, // South
  { x: -1, z:  0 }, // West
  { x:  1, z:  0 }, // East
];

const FACE_TO_WALL_SLAB_DIR = {
  [Direction.North]: "south",
  [Direction.South]: "north",
  [Direction.East]:  "west",
  [Direction.West]:  "east",
};

const DIR_TO_DIRECTION = {
  north: Direction.North,
  south: Direction.South,
  east:  Direction.East,
  west:  Direction.West,
};

// Mapping between Wall Slab facing half and Mini Block `minecraft:block_face` wall half:
//   Mini block_face='south' renders on North half (z=-8..0), matching Wall Slab dir='north'!
const SLAB_DIR_TO_MINI_FACE = {
  north: "south",
  south: "north",
  west:  "east",
  east:  "west",
};

const MINI_FACE_TO_SLAB_DIR = {
  south: "north",
  north: "south",
  east:  "west",
  west:  "east",
};

// Local basis vectors for each wall slab facing (matching CCW Y-rotation in Bedrock):
const SLAB_BASIS = {
  north: {
    back:  { dir: "north", face: Direction.North, x:  0, z: -1 },
    front: { dir: "south", face: Direction.South, x:  0, z:  1 },
    left:  { dir: "west",  face: Direction.West,  x: -1, z:  0 },
    right: { dir: "east",  face: Direction.East,  x:  1, z:  0 },
  },
  west: {
    back:  { dir: "west",  face: Direction.West,  x: -1, z:  0 },
    front: { dir: "east",  face: Direction.East,  x:  1, z:  0 },
    left:  { dir: "south", face: Direction.South, x:  0, z:  1 },
    right: { dir: "north", face: Direction.North, x:  0, z: -1 },
  },
  south: {
    back:  { dir: "south", face: Direction.South, x:  0, z:  1 },
    front: { dir: "north", face: Direction.North, x:  0, z: -1 },
    left:  { dir: "east",  face: Direction.East,  x:  1, z:  0 },
    right: { dir: "west",  face: Direction.West,  x: -1, z:  0 },
  },
  east: {
    back:  { dir: "east",  face: Direction.East,  x:  1, z:  0 },
    front: { dir: "west",  face: Direction.West,  x: -1, z:  0 },
    left:  { dir: "north", face: Direction.North, x:  0, z: -1 },
    right: { dir: "south", face: Direction.South, x:  0, z:  1 },
  },
};

// Vanilla Bedrock stair `weirdo_direction` -> side where the stair's full-height 8px back sits:
const STAIR_WEIRDO_TO_DIR = {
  0: "east",
  1: "west",
  2: "south",
  3: "north",
};

const DIR_TO_STAIR_WEIRDO = {
  east:  0,
  west:  1,
  south: 2,
  north: 3,
};

// Vanilla Bedrock trapdoor `direction` -> wall side when `open_bit == true`:
const TRAPDOOR_DIR_TO_SLAB_DIR = {
  0: "west",
  1: "east",
  2: "north",
  3: "south",
};

const CORNER_SHAPES = new Set(["inner_left", "inner_right", "outer_left", "outer_right"]);

const SHAPE_COUNT = {
  single:        1,
  octant:        1,
  pillar:        2,
  corner_pillar: 2,
  beam_x:        2,
  beam_z:        2,
  beam_edge:     2,
  corner:        3,
  step_x:        3,
  step_z:        3,
  step_edge:     3,
  slab_half:     4,
  five:          5,
  six:           6,
  seven:         7,
};

// Sneak + Break ("Pop 1 Off") undo progression for multi-cube Mini Blocks:
const PREV_MINI_SHAPE = {
  pillar:        "octant",
  corner_pillar: "octant",
  beam_x:        "octant",
  beam_z:        "octant",
  beam_edge:     "octant",
  corner:        "beam_edge",
  step_x:        "beam_edge",
  step_z:        "beam_edge",
  step_edge:     "beam_edge",
  slab_half:     "corner",
  five:          "slab_half",
  six:           "five",
  seven:         "six",
};

const SHAPE_LABELS = {
  pillar:        "Vertical Pillar (2/8)",
  corner_pillar: "Corner Pillar (2/8)",
  beam_x:        "Horizontal Beam E-W (2/8)",
  beam_z:        "Horizontal Beam N-S (2/8)",
  beam_edge:     "Edge Beam (2/8)",
  corner:        "Flat L-Corner (3/8)",
  step_x:        "Mini Step E-W (3/8)",
  step_z:        "Mini Step N-S (3/8)",
  step_edge:     "Flush Wall Step (3/8)",
  wall_slab:     "Wall Slab (4/8)",
  slab_half:     "Half Block (4/8)",
  five:          "5/8 Block",
  stair:         "Stairs (6/8)",
  six:           "Mini Stair (6/8)",
  seven:         "7/8 Block",
  full:          "Combined -> Full Block (8/8)",
};

const SHAPE_PITCH = {
  pillar:        0.92,
  corner_pillar: 0.92,
  beam_x:        0.92,
  beam_z:        0.92,
  beam_edge:     0.92,
  corner:        0.96,
  step_x:        0.96,
  step_z:        0.96,
  step_edge:     0.96,
  wall_slab:     1.00,
  slab_half:     1.00,
  five:          1.04,
  stair:         1.08,
  six:           1.08,
  seven:         1.12,
  full:          1.18,
};

function isAxeItem(itemStack) {
  if (!itemStack) return false;
  try {
    return itemStack.hasTag("minecraft:is_axe") || itemStack.typeId.endsWith("_axe");
  } catch {
    return itemStack.typeId.endsWith("_axe");
  }
}

function setPermPreservingWater(block, perm, keepWax = true) {
  let wasWaterlogged = false;
  try {
    wasWaterlogged = Boolean(block.isWaterlogged);
  } catch {
    // Ignore if unavailable
  }
  // Keep copper wax through reshaping (stacking, popping): the new permutation lists its states explicitly.
  try {
    if (keepWax && block.permutation.getState("addon:waxed") === true && perm.getState("addon:waxed") === false) {
      perm = perm.withState("addon:waxed", true);
    }
  } catch {
    // Not a copper piece
  }
  block.setPermutation(perm);
  // Only put water back if setPermutation removed it. If the engine kept the cell's (possibly flowing) water,
  // forcing setWaterlogged(true) could turn seeped-in flowing water into a new source.
  let stillWaterlogged = false;
  try {
    stillWaterlogged = Boolean(block.isWaterlogged);
  } catch {
    // Ignore
  }
  if (wasWaterlogged && !stillWaterlogged) {
    try {
      block.setWaterlogged(true);
    } catch {
      // Target block may not support waterlogging
    }
  }
}

function computeCornerFromFace(faceLocation) {
  if (!faceLocation) return null;
  if (faceLocation.x < 0.5) {
    return faceLocation.z < 0.5 ? "north" : "west"; // NW or SW
  }
  return faceLocation.z < 0.5 ? "east" : "south"; // NE or SE
}

function spawnCopperScrapeParticles(dimension, loc) {
  const offsets = [
    { x: 0.5, y: 0.95, z: 0.5, dx: 0, dy: 0.3, dz: 0 },
    { x: 0.5, y: 0.5, z: 0.05, dx: 0, dy: 0.1, dz: -0.3 },
    { x: 0.5, y: 0.5, z: 0.95, dx: 0, dy: 0.1, dz: 0.3 },
    { x: 0.05, y: 0.5, z: 0.5, dx: -0.3, dy: 0.1, dz: 0 },
    { x: 0.95, y: 0.5, z: 0.5, dx: 0.3, dy: 0.1, dz: 0 },
    { x: 0.5, y: 0.05, z: 0.5, dx: 0, dy: -0.2, dz: 0 },
  ];
  for (const o of offsets) {
    try {
      const vars = new MolangVariableMap();
      vars.setColorRGB("variable.color", { red: 0.35, green: 0.88, blue: 0.72 });
      vars.setVector3("variable.direction", { x: o.dx, y: o.dy, z: o.dz });
      dimension.spawnParticle(
        "minecraft:wax_particle",
        { x: loc.x + o.x, y: loc.y + o.y, z: loc.z + o.z },
        vars
      );
    } catch {
      // Ignore if particle unavailable
    }
  }
}

const COPPER_PIECE_IDS = new Set([
  ...Object.keys(COPPER_SCRAPE_NEXT), ...Object.values(COPPER_SCRAPE_NEXT),
  ...Object.keys(COPPER_OXIDIZE_NEXT), ...Object.values(COPPER_OXIDIZE_NEXT),
]);

function isWaxed(perm) {
  try {
    return perm.getState("addon:waxed") === true;
  } catch {
    return false;
  }
}

// Honeycomb (wax = true) or Axe (wax = false) on a copper Wall Slab / Mini Block, like vanilla waxed copper.
function trySetCopperWax(player, targetBlock, wax, selectedSlot) {
  if (!canBuild(player)) return false;
  const location = targetBlock.location;
  const dimension = targetBlock.dimension;
  const sourceId = targetBlock.typeId;
  system.run(() => {
    if (!player?.isValid || !canBuild(player)) return;
    const current = dimension.getBlock(location);
    if (current?.typeId !== sourceId || isWaxed(current.permutation) === wax) return;
    try {
      setPermPreservingWater(current, current.permutation.withState("addon:waxed", wax), false);
    } catch {
      return;
    }
    if (wax) {
      if (player.getGameMode() === GameMode.Survival) consumeItem(player, "minecraft:honeycomb", selectedSlot);
    } else {
      damageHeldTool(player, selectedSlot);
    }
    try {
      dimension.playSound(wax ? "copper.wax.on" : "copper.wax.off", {
        x: location.x + 0.5,
        y: location.y + 0.5,
        z: location.z + 0.5,
      }, { volume: 1.0, pitch: 0.95 + Math.random() * 0.1 });
    } catch {
      // Ignore
    }
    spawnCopperScrapeParticles(dimension, location);
    showHint(player, wax ? "§6Waxed §7(stops oxidation)" : "§3Wax removed");
  });
  return true;
}

function tryScrapeCopperBlock(player, targetBlock, selectedSlot) {
  const nextId = COPPER_SCRAPE_NEXT[targetBlock.typeId];
  if (!nextId || !canBuild(player)) return false;

  const location = targetBlock.location;
  const dimension = targetBlock.dimension;
  const sourceId = targetBlock.typeId;

  system.run(() => {
    if (!player?.isValid || !canBuild(player)) return;
    const current = dimension.getBlock(location);
    if (current?.typeId !== sourceId) return;

    const states = current.permutation.getAllStates();
    try {
      const nextPerm = BlockPermutation.resolve(nextId, states);
      setPermPreservingWater(current, nextPerm);
    } catch {
      return;
    }

    damageHeldTool(player, selectedSlot);
    if (WALL_SLAB_IDS.has(nextId)) {
      refreshAdjacentWallSlabs(dimension, location);
    }
    try {
      dimension.playSound("scrape", {
        x: location.x + 0.5,
        y: location.y + 0.5,
        z: location.z + 0.5,
      }, { volume: 1.0, pitch: 0.95 + Math.random() * 0.12 });
    } catch {
      // Ignore
    }
    spawnCopperScrapeParticles(dimension, location);
    showHint(player, "§3Scraped Copper Oxidation");
  });

  return true;
}

// ── Water, Lava, Gravity & Natural Environment Physics (v2.9.0) ─────────────

const ALL_SIX_OFFSETS = [
  { x:  1, y:  0, z:  0, face: "east" },
  { x: -1, y:  0, z:  0, face: "west" },
  { x:  0, y:  1, z:  0, face: "up" },
  { x:  0, y: -1, z:  0, face: "down" },
  { x:  0, y:  0, z:  1, face: "south" },
  { x:  0, y:  0, z: -1, face: "north" },
];

const NO_SEALS = new Set();

// Faces of this cell that the piece fully covers (generated from the real collision shapes in slab_map.js).
// Water and lava only interact with a Wall Slab / Mini Block through its OPEN faces.
const FACE_TO_DIRECTION = {
  up: Direction.Up,
  down: Direction.Down,
  north: Direction.North,
  south: Direction.South,
  east: Direction.East,
  west: Direction.West,
};

const sealedFaceCache = new Map(); // permutation key -> Set of sealed faces (fixed per block definition)

function getSealedFaces(block) {
  let key;
  try {
    const perm = block.permutation;
    key = `${WALL_SLAB_IDS.has(block.typeId) ? "wall" : "mini"}|${perm.getState("addon:shape")}|${perm.getState("minecraft:cardinal_direction")}|${perm.getState("minecraft:block_face")}|${perm.getState("minecraft:vertical_half")}`;
    const hit = sealedFaceCache.get(key);
    if (hit) return hit;
  } catch {
    key = undefined;
  }
  const faces = computeSealedFaces(block);
  if (key) sealedFaceCache.set(key, faces);
  return faces;
}

let sealMismatchWarned = false;

function tableSealedFaces(block) {
  const perm = block.permutation;
  const shape = perm.getState("addon:shape");
  const dir = perm.getState("minecraft:cardinal_direction");
  if (WALL_SLAB_IDS.has(block.typeId)) {
    const faces = LIQUID_SEALS.wall[`${shape}|${dir}`];
    return faces ? new Set(faces) : NO_SEALS;
  }
  const bf = perm.getState("minecraft:block_face");
  const vh = perm.getState("minecraft:vertical_half");
  const half = bf === "up" || (bf !== "down" && vh === "bottom") ? "bottom" : "top";
  const faces = LIQUID_SEALS.mini[`${shape}|${dir}|${half}`];
  return faces ? new Set(faces) : NO_SEALS;
}

function computeSealedFaces(block) {
  // Preferred: ask the engine (Block.liquidCanFlowFromDirection, LiquidType "Water"), which reads the block's real
  // minecraft:liquid_detection rules. Fall back to the generated table if this API isn't available in this version.
  if (typeof block?.liquidCanFlowFromDirection === "function") {
    try {
      const sealed = new Set();
      for (const [face, dir] of Object.entries(FACE_TO_DIRECTION)) {
        if (!block.liquidCanFlowFromDirection("Water", dir)) sealed.add(face);
      }
      // One-time diagnostic: if the engine disagrees with the generator's table, the seal directions are rotated
      // by minecraft:transformation (flip LIQUID_DIRS_ROTATE_WITH_TRANSFORM in tools/generate_addon.py).
      if (!sealMismatchWarned) {
        try {
          const table = tableSealedFaces(block);
          const same = table.size === sealed.size && [...table].every((f) => sealed.has(f));
          if (!same) {
            sealMismatchWarned = true;
            console.warn(
              `[MiniBlocks] Liquid seal mismatch on ${block.typeId} (${JSON.stringify(block.permutation.getAllStates())}): ` +
                `engine=[${[...sealed]}] generator=[${[...table]}]. See LIQUID_DIRS_ROTATE_WITH_TRANSFORM.`
            );
          }
        } catch {
          // Ignore
        }
      }
      return sealed;
    } catch {
      // Fall through to table
    }
  }
  try {
    const perm = block.permutation;
    const shape = perm.getState("addon:shape");
    const dir = perm.getState("minecraft:cardinal_direction");
    if (WALL_SLAB_IDS.has(block.typeId)) {
      const faces = LIQUID_SEALS.wall[`${shape}|${dir}`];
      return faces ? new Set(faces) : NO_SEALS;
    }
    if (MINI_BLOCK_IDS.has(block.typeId)) {
      const bf = perm.getState("minecraft:block_face");
      const vh = perm.getState("minecraft:vertical_half");
      const half = bf === "up" || (bf !== "down" && vh === "bottom") ? "bottom" : "top";
      const faces = LIQUID_SEALS.mini[`${shape}|${dir}|${half}`];
      return faces ? new Set(faces) : NO_SEALS;
    }
  } catch {
    // Fall through
  }
  return NO_SEALS;
}

// After a script removes a waterlogged piece, give its space water back without ever duplicating it:
// a source only where vanilla's infinite-water rule would make one anyway (2+ horizontal water sources beside it),
// otherwise flowing water, which stays if fed and drains if not.
function restoreWaterAfterRemoval(dimension, loc) {
  try {
    let sources = 0;
    for (const off of HORIZONTAL_OFFSETS) {
      if (isWaterSource(safeGetBlock(dimension, { x: loc.x + off.x, y: loc.y, z: loc.z + off.z }))) sources++;
    }
    const cell = safeGetBlock(dimension, loc);
    if (!cell?.isAir) return;
    if (sources >= 2) {
      cell.setType("minecraft:water");
    } else {
      cell.setPermutation(BlockPermutation.resolve("minecraft:flowing_water", { liquid_depth: 1 }));
    }
  } catch {
    // Ignore
  }
}

function isWaterSource(block) {
  if (!block || !WATER_IDS.has(block.typeId)) return false;
  try {
    return block.permutation.getState("liquid_depth") === 0;
  } catch {
    return false;
  }
}

const LAVA_IDS = new Set(["minecraft:lava", "minecraft:flowing_lava"]);
const WATER_IDS = new Set(["minecraft:water", "minecraft:flowing_water"]);
const SAND_FALL_THROUGH = new Set([
  "minecraft:air",
  "minecraft:water",
  "minecraft:flowing_water",
  "minecraft:lava",
  "minecraft:flowing_lava",
  "minecraft:fire",
  "minecraft:short_grass",
  "minecraft:tall_grass",
  "minecraft:fern",
  "minecraft:large_fern",
  "minecraft:snow_layer",
  "minecraft:deadbush",
]);
const fallingSandKeys = new Set();

function spawnSteamBurst(dimension, loc) {
  for (let i = 0; i < 4; i++) {
    try {
      dimension.spawnParticle("minecraft:basic_smoke_particle", {
        x: loc.x + 0.25 + Math.random() * 0.5,
        y: loc.y + 0.5 + Math.random() * 0.4,
        z: loc.z + 0.25 + Math.random() * 0.5,
      });
    } catch {
      // Ignore
    }
  }
}

// Water <-> lava through open faces, plus lava heat scorching Mini Grass.
// - Neighbor changes: a waterlogged piece cools lava beside or above it (never below: in vanilla, lava resting on
//   water stays lava). Only through faces the piece leaves open.
// - Random ticks (with a chance): lava next to dry Mini Grass scorches it into Mini Dirt.
// Fire from lava is left to the engine: flammable pieces carry minecraft:flammable, which vanilla lava ignites.
const LAVA_SCORCH_CHANCE = 0.3;

function handleFluidAndLavaPhysics(dimension, block, fromRandomTick = false) {
  if (!block?.isValid) return;
  const typeId = block.typeId;
  let isWaterlogged = false;
  try {
    isWaterlogged = Boolean(block.isWaterlogged);
  } catch {
    // Ignore
  }
  const loc = block.location;

  if (isWaterlogged) {
    const sealed = getSealedFaces(block);
    for (const off of ALL_SIX_OFFSETS) {
      if (off.face === "down" || sealed.has(off.face)) continue;
      const nb = safeGetBlock(dimension, { x: loc.x + off.x, y: loc.y + off.y, z: loc.z + off.z });
      if (!nb || !LAVA_IDS.has(nb.typeId)) continue;
      let depth = 1;
      try {
        const d = nb.permutation.getState("liquid_depth");
        if (typeof d === "number") depth = d;
      } catch {
        // Default flowing
      }
      try {
        nb.setType(depth === 0 ? "minecraft:obsidian" : "minecraft:cobblestone");
        dimension.playSound("random.fizz", {
          x: nb.location.x + 0.5,
          y: nb.location.y + 0.5,
          z: nb.location.z + 0.5,
        }, { volume: 0.7, pitch: 1.8 + Math.random() * 0.5 });
        spawnSteamBurst(dimension, nb.location);
      } catch {
        // Ignore
      }
    }
    return;
  }

  if (!fromRandomTick || typeId !== "addon:mini_grass_block") return;
  if (Math.random() > LAVA_SCORCH_CHANCE) return;
  for (const off of ALL_SIX_OFFSETS) {
    const nb = safeGetBlock(dimension, { x: loc.x + off.x, y: loc.y + off.y, z: loc.z + off.z });
    if (!nb || !LAVA_IDS.has(nb.typeId)) continue;
    try {
      const states = block.permutation.getAllStates();
      block.setPermutation(BlockPermutation.resolve("addon:mini_dirt", states));
      dimension.playSound("random.fizz", {
        x: loc.x + 0.5,
        y: loc.y + 0.5,
        z: loc.z + 0.5,
      }, { volume: 0.5, pitch: 1.6 });
      spawnSteamBurst(dimension, loc);
    } catch {
      // Ignore
    }
    return;
  }
}

// Shapes whose bottom-half variant exists (block_face 'up' / vertical_half 'bottom').
const HALF_SETTLE_SHAPES = new Set(["octant", "corner_pillar", "beam_edge", "step_edge", "corner", "single", "slab_half", "beam_x", "beam_z"]);

function isMiniSandTopHalf(perm) {
  const bf = perm.getState("minecraft:block_face");
  const vh = perm.getState("minecraft:vertical_half");
  return bf === "down" || (bf !== "up" && vh === "top");
}

function settleToBottomHalf(perm) {
  const shape = perm.getState("addon:shape") || "octant";
  if (!HALF_SETTLE_SHAPES.has(shape) || !isMiniSandTopHalf(perm)) return perm;
  try {
    return perm.withState("minecraft:vertical_half", "bottom").withState("minecraft:block_face", "up");
  } catch {
    return perm;
  }
}

// Non-solid fragile blocks that break falling sand/gravel/concrete powder into item drops (vanilla parity).
const FALLING_CRUSH_PATTERN =
  /(torch|flower|tulip|orchid|allium|bluets|daisy|poppy|dandelion|cornflower|lily|sunflower|rose_bush|peony|lilac|carpet|pressure_plate|button|rail|redstone_wire|lever|repeater|comparator|flower_pot|candle|sapling|mushroom|_sign|banner|skull|head|lantern|amethyst_bud|amethyst_cluster|tripwire|web|scaffolding)$/;

function isFallingCrushSupport(block) {
  if (!block || block.isAir || block.isLiquid) return false;
  if (MINI_BLOCK_IDS.has(block.typeId) || WALL_SLAB_IDS.has(block.typeId)) return false;
  return FALLING_CRUSH_PATTERN.test(block.typeId);
}

function canSandFallInto(block) {
  if (!block) return false;
  return block.isAir || block.isLiquid || SAND_FALL_THROUGH.has(block.typeId);
}

// Liquid source a falling Mini Sand passed through, so it can be put back when the sand moves on.
function liquidSourceOf(block) {
  if (!block) return null;
  if (isWaterSource(block)) return "minecraft:water";
  if (LAVA_IDS.has(block.typeId)) {
    try {
      if (block.permutation.getState("liquid_depth") === 0) return "minecraft:lava";
    } catch {
      // Not a source
    }
  }
  return null;
}

function fallSoundFor(typeId) {
  return typeId === "addon:mini_gravel" ? "fall.gravel" : "fall.sand";
}

// Mini Concrete Powder -> Mini Concrete (same shape/rotation) when waterlogged or touching water on a side or above.
function tryHardenPowder(dimension, block) {
  if (!POWDER_TO_CONCRETE[block.typeId]) return false;
  let wet = false;
  try {
    wet = Boolean(block.isWaterlogged);
  } catch {
    // Ignore
  }
  if (!wet) {
    const loc = block.location;
    for (const off of ALL_SIX_OFFSETS) {
      if (off.face === "down") continue;
      const nb = safeGetBlock(dimension, { x: loc.x + off.x, y: loc.y + off.y, z: loc.z + off.z });
      if (nb && WATER_IDS.has(nb.typeId)) {
        wet = true;
        break;
      }
    }
  }
  if (!wet) return false;
  hardenPowderNow(dimension, block);
  return true;
}

function hardenPowderNow(dimension, block) {
  const concreteId = POWDER_TO_CONCRETE[block.typeId];
  if (!concreteId) return;
  try {
    setPermPreservingWater(block, BlockPermutation.resolve(concreteId, block.permutation.getAllStates()));
    const loc = block.location;
    dimension.playSound("random.fizz", { x: loc.x + 0.5, y: loc.y + 0.5, z: loc.z + 0.5 }, { volume: 0.3, pitch: 1.4 });
  } catch {
    // Ignore
  }
}

// A falling octant that lands on the same material's bottom octant in the same corner drops into the empty top
// half of that cell, forming a 2/8 corner pillar (1 + 1 cubes, volume kept). Returns true if it merged.
function trySettleIntoBelow(dimension, cur, below, curLeaves) {
  if (!cur || !below || below.typeId !== cur.typeId) return false;
  const perm = cur.permutation;
  if ((perm.getState("addon:shape") || "single") !== "octant") return false;
  const trans = aimedOctantTransition(below.permutation, {
    octantDir: perm.getState("minecraft:cardinal_direction") || "north",
    verticalHalf: "top",
  });
  if (trans?.nextShape !== "corner_pillar") return false;
  try {
    setPermPreservingWater(
      below,
      below.permutation.withState("addon:shape", "corner_pillar").withState("minecraft:cardinal_direction", trans.nextDir)
    );
    cur.setType(curLeaves || "minecraft:air");
    const l = below.location;
    dimension.playSound(fallSoundFor(below.typeId), { x: l.x + 0.5, y: l.y + 0.5, z: l.z + 0.5 }, { volume: 0.8, pitch: 1.05 });
    return true;
  } catch {
    return false;
  }
}

function scheduleMiniSandFall(dimension, startLoc) {
  // fallingSandKeys holds the CURRENT position of every falling Mini Sand, so the onPlace / onNeighborChanged
  // events fired by each fall step can't start a second loop for the same sand.
  const keyOf = (l) => `${dimension.id}:${l.x},${l.y},${l.z}`;
  let curKey = keyOf(startLoc);
  if (fallingSandKeys.has(curKey)) return;

  const start = safeGetBlock(dimension, startLoc);
  if (!start || !FALLING_MINI_IDS.has(start.typeId)) return;
  const fallingType = start.typeId;

  // 1. Settle inside its own cell first: a top-half piece with nothing under it drops to the bottom half.
  try {
    const settled = settleToBottomHalf(start.permutation);
    if (settled !== start.permutation) {
      fallingSandKeys.add(curKey);
      setPermPreservingWater(start, settled);
      fallingSandKeys.delete(curKey);
    }
  } catch {
    fallingSandKeys.delete(curKey);
  }

  const below = safeGetBlock(dimension, { x: startLoc.x, y: startLoc.y - 1, z: startLoc.z });
  if (!canSandFallInto(below)) {
    const settledStart = safeGetBlock(dimension, startLoc);
    if (settledStart && !fallingSandKeys.has(curKey)) {
      fallingSandKeys.add(curKey);
      try {
        trySettleIntoBelow(dimension, settledStart, below, null);
      } finally {
        fallingSandKeys.delete(curKey);
      }
    }
    return;
  }

  fallingSandKeys.add(curKey);
  let curLoc = { x: startLoc.x, y: startLoc.y, z: startLoc.z };
  let curLeaves = null; // what to restore at curLoc when the sand leaves (a liquid source it displaced, else air)
  let steps = 0;
  const MAX_FALL_STEPS = 48;

  const stop = (runId) => {
    system.clearRun(runId);
    fallingSandKeys.delete(curKey);
  };

  const runId = system.runInterval(() => {
    steps++;
    if (steps > MAX_FALL_STEPS) {
      // Hand off to a fresh fall instead of leaving the sand hanging in mid-air.
      stop(runId);
      const resumeLoc = { ...curLoc };
      system.run(() => scheduleMiniSandFall(dimension, resumeLoc));
      return;
    }
    try {
      const cur = safeGetBlock(dimension, curLoc);
      if (!cur || cur.typeId !== fallingType) {
        stop(runId);
        return;
      }

      const nextLoc = { x: curLoc.x, y: curLoc.y - 1, z: curLoc.z };
      const next = safeGetBlock(dimension, nextLoc);
      if (!canSandFallInto(next)) {
        if (trySettleIntoBelow(dimension, cur, next, curLeaves)) {
          stop(runId);
          return;
        }
        // Vanilla falling block physics: landing on a torch, flower, carpet, rail, etc. pops into item drops!
        if (steps >= 1 && isFallingCrushSupport(next)) {
          try {
            const shape = cur.permutation.getState("addon:shape") || "octant";
            const dropCount = SHAPE_COUNT[shape] || 1;
            cur.setType(curLeaves || "minecraft:air");
            dimension.spawnItem(new ItemStack(fallingType, dropCount), {
              x: curLoc.x + 0.5,
              y: curLoc.y + 0.35,
              z: curLoc.z + 0.5,
            });
            playSound(dimension, curLoc, fallingType, 1.0, true);
          } catch {
            // Ignore
          }
          stop(runId);
          return;
        }
        // Landed: sound + dust puff on tall falls.
        dimension.playSound(fallSoundFor(fallingType), {
          x: curLoc.x + 0.5,
          y: curLoc.y + 0.5,
          z: curLoc.z + 0.5,
        }, { volume: 0.85, pitch: 0.95 + Math.random() * 0.15 });
        if (steps >= 3) {
          spawnSteamBurst(dimension, curLoc);
        }
        stop(runId);
        return;
      }

      const perm = cur.permutation;
      const nextLeaves = liquidSourceOf(next);
      const nextWasWater = nextLeaves === "minecraft:water";
      const nextWasLava = nextLeaves === "minecraft:lava";

      // Place at the new position FIRST, then clear the old one, so an error can never delete the sand.
      // Register the new position before setPermutation: it fires onPlace there synchronously.
      fallingSandKeys.add(keyOf(nextLoc));
      next.setPermutation(perm);
      if (nextWasWater) {
        try {
          next.setWaterlogged(true);
        } catch {
          // Ignore
        }
        // Concrete Powder sinking into water hardens on the spot (vanilla), ending the fall there.
        if (POWDER_TO_CONCRETE[fallingType]) {
          cur.setType(curLeaves || "minecraft:air");
          fallingSandKeys.delete(curKey);
          fallingSandKeys.delete(keyOf(nextLoc));
          system.clearRun(runId);
          hardenPowderNow(dimension, next);
          return;
        }
      } else if (nextWasLava) {
        try {
          dimension.playSound("random.fizz", {
            x: nextLoc.x + 0.5,
            y: nextLoc.y + 0.5,
            z: nextLoc.z + 0.5,
          }, { volume: 0.5, pitch: 1.9 });
          spawnSteamBurst(dimension, nextLoc);
        } catch {
          // Ignore
        }
      }

      // Restore exactly what the sand displaced from the cell it's leaving: a water/lava SOURCE it fell through,
      // otherwise air (seeped-in flowing water refills on its own; never invent a new source).
      cur.setType(curLeaves || "minecraft:air");

      // Cascade any Mini Sand stacked directly above on the first drop step.
      if (steps === 1) {
        const above = safeGetBlock(dimension, { x: curLoc.x, y: curLoc.y + 1, z: curLoc.z });
        if (above && FALLING_MINI_IDS.has(above.typeId)) {
          system.run(() => scheduleMiniSandFall(dimension, above.location));
        }
      }

      fallingSandKeys.delete(curKey);
      curLoc = nextLoc;
      curKey = keyOf(curLoc);
      curLeaves = nextLeaves;
    } catch {
      system.clearRun(runId);
      fallingSandKeys.delete(curKey);
      fallingSandKeys.delete(keyOf({ x: curLoc.x, y: curLoc.y - 1, z: curLoc.z }));
    }
  }, 2);
}

function handleRandomTickPhysics(dimension, block) {
  if (!block?.isValid) return;
  const typeId = block.typeId;
  const loc = block.location;

  // Lava ignition / scorching (random-tick driven, with its own chance)
  handleFluidAndLavaPhysics(dimension, block, true);
  if (!block.isValid || block.typeId !== typeId) return;

  // 0. Seepage drips: a waterlogged piece whose bottom is sealed occasionally drips into open air below.
  try {
    if (block.isWaterlogged && getSealedFaces(block).has("down")) {
      const below = safeGetBlock(dimension, { x: loc.x, y: loc.y - 1, z: loc.z });
      if (below?.isAir) {
        dimension.spawnParticle("minecraft:water_drip_particle", {
          x: loc.x + 0.2 + Math.random() * 0.6,
          y: loc.y - 0.02,
          z: loc.z + 0.2 + Math.random() * 0.6,
        });
      }
    }
  } catch {
    // Ignore
  }

  // 1. Natural Copper Oxidation on Copper Wall Slabs & Mini Copper (2x faster when wet/waterlogged!)
  const nextCopper = COPPER_OXIDIZE_NEXT[typeId];
  if (nextCopper) {
    // Waxed copper never oxidizes. Otherwise ~5% per random tick (~10% when waterlogged).
    if (isWaxed(block.permutation)) return;
    let wet = false;
    try {
      wet = Boolean(block.isWaterlogged);
    } catch {
      // Ignore
    }
    if (Math.random() > (wet ? 0.10 : 0.05)) return;
    try {
      const states = block.permutation.getAllStates();
      const nextPerm = BlockPermutation.resolve(nextCopper, states);
      setPermPreservingWater(block, nextPerm);
    } catch {
      // Ignore
    }
    return;
  }

  // 2. Mini Dirt -> Mini Grass (vanilla rules): needs a grass block on one of the 4 sides (one level up, level,
  //    or down), open space above (air or a plant-like block, not water), not waterlogged, and light >= 9 above.
  if (typeId === "addon:mini_dirt") {
    if (Math.random() > 0.25) return;
    try {
      if (block.isWaterlogged) return;
      const above = safeGetBlock(dimension, { x: loc.x, y: loc.y + 1, z: loc.z });
      if (!above || !(above.isAir || REPLACEABLE_BLOCKS.has(above.typeId)) || above.isLiquid) return;
      if (lightLevelAt(above) < 9) return;
      let nearGrass = false;
      for (const off of HORIZONTAL_OFFSETS) {
        for (let dy = -1; dy <= 1 && !nearGrass; dy++) {
          const nb = safeGetBlock(dimension, { x: loc.x + off.x, y: loc.y + dy, z: loc.z + off.z });
          if (nb && (nb.typeId === "minecraft:grass_block" || nb.typeId === "addon:mini_grass_block")) {
            nearGrass = true;
          }
        }
        if (nearGrass) break;
      }
      if (nearGrass) {
        const states = block.permutation.getAllStates();
        setPermPreservingWater(block, BlockPermutation.resolve("addon:mini_grass_block", states));
      }
    } catch {
      // Ignore
    }
    return;
  }

  // 3. Mini Grass -> Mini Dirt (vanilla rules): when underwater / waterlogged, or covered by a solid block.
  //    Plants, torches, carpets, glass, leaves, slabs, stairs and other Mini Blocks / Wall Slabs don't smother it.
  if (typeId === "addon:mini_grass_block") {
    try {
      const above = safeGetBlock(dimension, { x: loc.x, y: loc.y + 1, z: loc.z });
      let smothered = Boolean(block.isWaterlogged) || Boolean(above?.isLiquid);
      if (!smothered && above && !above.isAir) {
        const id = above.typeId;
        smothered =
          !REPLACEABLE_BLOCKS.has(id) &&
          !MINI_BLOCK_IDS.has(id) &&
          !WALL_SLAB_IDS.has(id) &&
          !NON_SMOTHERING_PATTERN.test(id);
      }
      if (smothered) {
        const states = block.permutation.getAllStates();
        setPermPreservingWater(block, BlockPermutation.resolve("addon:mini_dirt", states));
      }
    } catch {
      // Ignore
    }
  }
}

const NON_SMOTHERING_PATTERN =
  /(glass|leaves|slab|stairs|torch|lantern|flower|sapling|carpet|rail|button|pressure_plate|_sign|banner|fence|wall|pane|bars|chain|ladder|vine|snow_layer|door|trapdoor|campfire|candle|mushroom|grass|fern|bush|kelp|seagrass|coral)/;

// Total light level at a block (falls back to "bright" if the API is unavailable in this context).
function lightLevelAt(block) {
  try {
    return block.getLightLevel();
  } catch {
    return 15;
  }
}

function canBuild(player) {
  const mode = player.getGameMode();
  if (mode !== GameMode.Survival && mode !== GameMode.Creative) return false;
  return player.playerPermissionLevel !== PlayerPermissionLevel.Visitor;
}

function isInteractiveBlock(block) {
  const id = block?.typeId || "";
  if (!id.startsWith("minecraft:")) return false;
  const shortId = id.slice(10);
  if (shortId === "bedrock") return false;
  return INTERACTIVE_BLOCK_PATTERNS.some((p) => shortId.includes(p));
}

function isTrapdoorBlock(block) {
  const id = block?.typeId || "";
  return id.endsWith("_trapdoor") || id === "minecraft:trapdoor";
}

function isStairBlock(block) {
  if (!block) return false;
  return block.typeId.endsWith("_stairs");
}

function isReplaceable(block) {
  if (!block) return false;
  return block.isAir || REPLACEABLE_BLOCKS.has(block.typeId);
}

// One-time chat tips the first time a player builds with a Mini Block / Wall Slab (remembered per player).
const FIRST_USE_TIPS = {
  mini: [
    "§6Mini Blocks:§r tap a Mini Block (or the floor/wall beside it) with the same Mini Block to grow it toward where you aim.",
    "§6Mini Blocks:§r sneak while placing to put a new Mini Block in the corner you aim at instead of growing.",
    "§6Mini Blocks:§r Sneak + Break removes one cube at a time (in Creative, hold that Mini Block).",
  ],
  wall: [
    "§6Wall Slabs:§r they join into corners with neighbouring Wall Slabs and stairs; sneak while placing to keep one straight.",
    "§6Wall Slabs:§r on a floor or ceiling, aim near an edge to place the Wall Slab along it.",
  ],
};

function maybeShowFirstUseTips(player, kind) {
  if (!kind || !player?.isValid) return;
  const prop = `addon:tips_${kind}`;
  try {
    if (player.getDynamicProperty(prop) === true) return;
    player.setDynamicProperty(prop, true);
  } catch {
    return;
  }
  system.run(() => {
    if (!player?.isValid) return;
    for (const line of FIRST_USE_TIPS[kind]) {
      try {
        player.sendMessage(line);
      } catch {
        // Ignore
      }
    }
  });
}

function showHint(player, text) {
  try {
    player.onScreenDisplay.setActionBar(text);
  } catch {
    // Ignore if HUD unavailable
  }
}

function getItemCount(player, typeId, selectedSlot) {
  if (player.getGameMode() === GameMode.Creative) return 64;
  const container = player.getComponent("minecraft:inventory")?.container;
  if (!container) return 0;

  const activeSlot = player.selectedSlotIndex;
  const slot =
    activeSlot !== undefined && container.getItem(activeSlot)?.typeId === typeId
      ? activeSlot
      : selectedSlot;
  const item = container.getItem(slot);
  return item?.typeId === typeId ? item.amount : 0;
}

function hasEnoughItems(player, typeId, selectedSlot, amount = 1) {
  return getItemCount(player, typeId, selectedSlot) >= amount;
}

function consumeItem(player, typeId, selectedSlot, amount = 1) {
  if (player.getGameMode() === GameMode.Creative) return true;
  const container = player.getComponent("minecraft:inventory")?.container;
  if (!container) return false;

  const activeSlot = player.selectedSlotIndex;
  const slot =
    activeSlot !== undefined && container.getItem(activeSlot)?.typeId === typeId
      ? activeSlot
      : selectedSlot;
  const item = container.getItem(slot);
  if (item?.typeId !== typeId || item.amount < amount) return false;

  if (item.amount > amount) {
    item.amount -= amount;
    container.setItem(slot, item);
  } else {
    container.setItem(slot, undefined);
  }
  return true;
}

function hasSilkTouch(itemStack) {
  if (!itemStack) return false;
  try {
    const ench = itemStack.getComponent("minecraft:enchantable");
    return ench?.hasEnchantment("silk_touch") === true;
  } catch {
    return false;
  }
}

function damageHeldTool(player, selectedSlot) {
  if (!player?.isValid || player.getGameMode() !== GameMode.Survival) return;
  try {
    const container = player.getComponent("minecraft:inventory")?.container;
    if (!container) return;
    const slot = player.selectedSlotIndex ?? selectedSlot;
    if (slot === undefined) return;
    const item = container.getItem(slot);
    if (!item) return;
    const dur = item.getComponent("minecraft:durability");
    if (!dur || dur.unbreakable) return;
    const unbreaking = item.getComponent("minecraft:enchantable")?.getEnchantment("unbreaking")?.level ?? 0;
    const chance =
      typeof dur.getDamageChance === "function"
        ? dur.getDamageChance(unbreaking)
        : 100 / (unbreaking + 1);
    if (Math.random() * 100 >= chance) return;
    if (dur.damage + 1 >= dur.maxDurability) {
      container.setItem(slot, undefined);
      try {
        player.playSound("random.break");
      } catch {
        // Ignore
      }
    } else {
      dur.damage += 1;
      container.setItem(slot, item);
    }
  } catch {
    // Ignore if tool has no durability component
  }
}

function playSound(dimension, location, typeId, basePitch = 1.0, isBreak = false) {
  const table = isBreak ? SLAB_BREAK_SOUNDS : SLAB_SOUNDS;
  const fallback = isBreak ? "dig.stone" : "use.stone";
  const sound = table?.[typeId] || fallback;
  const soundLoc = {
    x: location.x + 0.5,
    y: location.y + 0.5,
    z: location.z + 0.5,
  };
  try {
    dimension.playSound(sound, soundLoc, {
      volume: 1.0,
      pitch: basePitch + (Math.random() - 0.5) * 0.14,
    });
  } catch {
    try {
      dimension.playSound(fallback, soundLoc, { volume: 0.9, pitch: basePitch });
    } catch {
      // Ignore
    }
  }
}

function isBoxObstructed(dimension, minX, minY, minZ, maxX, maxY, maxZ) {
  const center = {
    x: (minX + maxX) * 0.5,
    y: (minY + maxY) * 0.5,
    z: (minZ + maxZ) * 0.5,
  };
  const EPS = 0.04;
  try {
    for (const entity of dimension.getEntities({ location: center, maxDistance: 3 })) {
      if (!entity?.isValid) continue;
      if (NON_BLOCKING_ENTITIES.has(entity.typeId)) continue;
      if (typeof entity.getAABB !== "function") continue;
      const aabb = entity.getAABB();
      if (!aabb?.center || !aabb?.extent) continue;
      const { center: c, extent: e } = aabb;
      if (
        c.x - e.x < maxX - EPS && c.x + e.x > minX + EPS &&
        c.y - e.y < maxY - EPS && c.y + e.y > minY + EPS &&
        c.z - e.z < maxZ - EPS && c.z + e.z > minZ + EPS
      ) {
        return true;
      }
    }
  } catch {
    // Fail-safe
  }
  return false;
}

function isFullBlockObstructed(dimension, loc) {
  return isBoxObstructed(dimension, loc.x, loc.y, loc.z, loc.x + 1, loc.y + 1, loc.z + 1);
}

function isWallSlabHalfObstructed(dimension, loc, dir) {
  switch (dir) {
    case "north": return isBoxObstructed(dimension, loc.x,       loc.y, loc.z,       loc.x + 1,   loc.y + 1, loc.z + 0.5);
    case "south": return isBoxObstructed(dimension, loc.x,       loc.y, loc.z + 0.5, loc.x + 1,   loc.y + 1, loc.z + 1);
    case "west":  return isBoxObstructed(dimension, loc.x,       loc.y, loc.z,       loc.x + 0.5, loc.y + 1, loc.z + 1);
    case "east":  return isBoxObstructed(dimension, loc.x + 0.5, loc.y, loc.z,       loc.x + 1,   loc.y + 1, loc.z + 1);
    default:      return isFullBlockObstructed(dimension, loc);
  }
}

function isHorizontalHalfObstructed(dimension, loc, isTop) {
  if (isTop) {
    return isBoxObstructed(dimension, loc.x, loc.y + 0.5, loc.z, loc.x + 1, loc.y + 1, loc.z + 1);
  }
  return isBoxObstructed(dimension, loc.x, loc.y, loc.z, loc.x + 1, loc.y + 0.5, loc.z + 1);
}

function isOctantObstructed(dimension, loc, octantDir, verticalHalf) {
  const y0 = verticalHalf === "top" ? loc.y + 0.5 : loc.y;
  const y1 = y0 + 0.5;
  const x0 = octantDir === "east" || octantDir === "south" ? loc.x + 0.5 : loc.x;
  const z0 = octantDir === "south" || octantDir === "west" ? loc.z + 0.5 : loc.z;
  return isBoxObstructed(dimension, x0, y0, z0, x0 + 0.5, y1, z0 + 0.5);
}

function isUpgradingShapeObstructed(dimension, loc, nextShape, slabDir = null, isTop = false) {
  if (nextShape === "wall_slab" || nextShape === "step_edge") {
    return isWallSlabHalfObstructed(dimension, loc, slabDir);
  }
  if (nextShape === "corner_pillar" && slabDir) {
    const x0 = slabDir === "east" || slabDir === "south" ? loc.x + 0.5 : loc.x;
    const z0 = slabDir === "south" || slabDir === "west" ? loc.z + 0.5 : loc.z;
    return isBoxObstructed(dimension, x0, loc.y, z0, x0 + 0.5, loc.y + 1, z0 + 0.5);
  }
  if (nextShape === "beam_edge" && slabDir) {
    const y0 = isTop ? loc.y + 0.5 : loc.y;
    const y1 = y0 + 0.5;
    switch (slabDir) {
      case "north": return isBoxObstructed(dimension, loc.x,       y0, loc.z,       loc.x + 1,   y1, loc.z + 0.5);
      case "south": return isBoxObstructed(dimension, loc.x,       y0, loc.z + 0.5, loc.x + 1,   y1, loc.z + 1);
      case "west":  return isBoxObstructed(dimension, loc.x,       y0, loc.z,       loc.x + 0.5, y1, loc.z + 1);
      case "east":  return isBoxObstructed(dimension, loc.x + 0.5, y0, loc.z,       loc.x + 1,   y1, loc.z + 1);
      default: break;
    }
  }
  if (nextShape === "slab_half" || nextShape === "corner") {
    return isHorizontalHalfObstructed(dimension, loc, isTop);
  }
  if (
    nextShape === "five" ||
    nextShape === "six" ||
    nextShape === "stair" ||
    nextShape === "seven" ||
    nextShape === "full"
  ) {
    return isFullBlockObstructed(dimension, loc);
  }
  return false;
}

// ── Auto-Connecting Wall Slab Engine ────────────────────────────────────────
// Connects cross-material across:
//   1. Non-locked Wall Slabs (all 57 variants)
//   2. Vanilla Stairs (with `minecraft:corner` precision to avoid floating corners!)
//   3. Open Vertical Trapdoors (`open_bit == true`)
//   4. Wall-Mounted Mini Block Pillars (`addon:shape == 'pillar'`)

function getConnectableSlabDir(dimension, x, y, z, approachingFromDir = null) {
  const b = safeGetBlock(dimension, { x, y, z });
  if (!b) return null;

  // 1. Any non-locked Wall Slab (works cross-material!)
  if (WALL_SLAB_IDS.has(b.typeId)) {
    if (b.permutation.getState("addon:shape") === "locked") return null;
    return b.permutation.getState("minecraft:cardinal_direction") || null;
  }

  // 2. Any Vanilla Stair (with `minecraft:corner` precision check)
  if (isStairBlock(b)) {
    const weirdo = b.permutation.getState("weirdo_direction");
    const stairDir =
      weirdo !== undefined && STAIR_WEIRDO_TO_DIR[weirdo]
        ? STAIR_WEIRDO_TO_DIR[weirdo]
        : b.permutation.getState("minecraft:cardinal_direction");
    if (!stairDir) return null;

    // If the stair has narrowed into an outer corner AWAY from our slab, skip false connection!
    const corner = b.permutation.getState("minecraft:corner");
    if (approachingFromDir && (corner === "outer_left" || corner === "outer_right")) {
      const sb = SLAB_BASIS[stairDir];
      if (sb) {
        // outer_left keeps back + left; outer_right keeps back + right.
        const keptSide = corner === "outer_left" ? sb.left.dir : sb.right.dir;
        if (approachingFromDir !== sb.back.dir && approachingFromDir !== keptSide) {
          return null;
        }
      }
    }
    return stairDir;
  }

  // 3. Any Open Vertical Trapdoor
  if (isTrapdoorBlock(b)) {
    if (b.permutation.getState("open_bit") === true) {
      const td = b.permutation.getState("direction");
      if (td !== undefined && TRAPDOOR_DIR_TO_SLAB_DIR[td]) {
        return TRAPDOOR_DIR_TO_SLAB_DIR[td];
      }
    }
    return null;
  }

  // 4. Any Wall-Mounted Mini Block Pillar, Flush Wall Step, or 6/8 Mini Stair (exact 8px flush depth match!)
  if (MINI_BLOCK_IDS.has(b.typeId)) {
    const mShape = b.permutation.getState("addon:shape");
    if (mShape === "pillar") {
      const mf = b.permutation.getState("minecraft:block_face");
      if (mf && MINI_FACE_TO_SLAB_DIR[mf]) {
        return MINI_FACE_TO_SLAB_DIR[mf];
      }
    }
    if (mShape === "step_edge" || mShape === "six") {
      return b.permutation.getState("minecraft:cardinal_direction") || null;
    }
  }

  return null;
}

function computeWallSlabShape(dimension, loc, dir, inheritVerticalFrom = null) {
  const basis = SLAB_BASIS[dir];
  if (!basis) return "straight";

  // 1. Check Back neighbor -> Outer Corner (1/4 post)
  // From the back neighbor's perspective, our slab sits in the `basis.front.dir` direction.
  const backDir = getConnectableSlabDir(
    dimension,
    loc.x + basis.back.x,
    loc.y,
    loc.z + basis.back.z,
    basis.front.dir
  );
  if (backDir === basis.left.dir) {
    const rightDir = getConnectableSlabDir(dimension, loc.x + basis.right.x, loc.y, loc.z + basis.right.z);
    if (rightDir !== dir) return "outer_left";
  } else if (backDir === basis.right.dir) {
    const leftDir = getConnectableSlabDir(dimension, loc.x + basis.left.x, loc.y, loc.z + basis.left.z);
    if (leftDir !== dir) return "outer_right";
  }

  // 2. Check Front neighbor -> Inner Corner (3/4 L-wall)
  const frontDir = getConnectableSlabDir(
    dimension,
    loc.x + basis.front.x,
    loc.y,
    loc.z + basis.front.z,
    basis.back.dir
  );
  if (frontDir === basis.left.dir) {
    const leftDir = getConnectableSlabDir(dimension, loc.x + basis.left.x, loc.y, loc.z + basis.left.z);
    if (leftDir !== dir) return "inner_left";
  } else if (frontDir === basis.right.dir) {
    const rightDir = getConnectableSlabDir(dimension, loc.x + basis.right.x, loc.y, loc.z + basis.right.z);
    if (rightDir !== dir) return "inner_right";
  }

  // 3. Vertical Corner Continuity: if stacking onto a corner (or directly above/below one
  //    with matching direction and no horizontal corner override), continue the pillar/corner!
  if (inheritVerticalFrom && CORNER_SHAPES.has(inheritVerticalFrom)) {
    return inheritVerticalFrom;
  }

  for (const dy of [-1, 1]) {
    const vert = safeGetBlock(dimension, { x: loc.x, y: loc.y + dy, z: loc.z });
    if (vert && WALL_SLAB_IDS.has(vert.typeId)) {
      const vDir = vert.permutation.getState("minecraft:cardinal_direction");
      const vShape = vert.permutation.getState("addon:shape");
      if (vDir === dir && CORNER_SHAPES.has(vShape)) {
        // Only inherit vertically if there isn't a parallel horizontal wall alongside us
        const leftDir = getConnectableSlabDir(dimension, loc.x + basis.left.x, loc.y, loc.z + basis.left.z);
        const rightDir = getConnectableSlabDir(dimension, loc.x + basis.right.x, loc.y, loc.z + basis.right.z);
        if (leftDir !== dir && rightDir !== dir) {
          return vShape;
        }
      }
    }
  }

  return "straight";
}

function refreshWallSlabShape(dimension, loc) {
  const block = safeGetBlock(dimension, loc);
  if (!block || !WALL_SLAB_IDS.has(block.typeId)) return;
  const curShape = block.permutation.getState("addon:shape") || "straight";
  if (curShape === "locked") return; // Never disturb crouched/locked wall slabs!

  const dir = block.permutation.getState("minecraft:cardinal_direction");
  if (!dir) return;

  const newShape = computeWallSlabShape(dimension, loc, dir);
  if (newShape !== curShape) {
    setPermPreservingWater(block, block.permutation.withState("addon:shape", newShape));
  }
}

function refreshAdjacentWallSlabs(dimension, loc) {
  for (const off of HORIZONTAL_OFFSETS) {
    refreshWallSlabShape(dimension, { x: loc.x + off.x, y: loc.y, z: loc.z + off.z });
  }
  // Also refresh directly above & below for vertical corner continuity!
  refreshWallSlabShape(dimension, { x: loc.x, y: loc.y + 1, z: loc.z });
  refreshWallSlabShape(dimension, { x: loc.x, y: loc.y - 1, z: loc.z });
}

// ── Face-Aware Wall Slab Detection ──────────────────────────────────────────

function isWallSlabCombineFace(dir, shape, blockFace) {
  const basis = SLAB_BASIS[dir];
  if (!basis) return false;

  // Tapping the open front face ALWAYS means combine!
  if (blockFace === basis.front.face) return true;

  // On Inner/Outer corners, tapping the inner open cavity side also means combine!
  if ((shape === "inner_left" || shape === "outer_left") && blockFace === basis.right.face) {
    return true;
  }
  if ((shape === "inner_right" || shape === "outer_right") && blockFace === basis.left.face) {
    return true;
  }

  return false;
}

// Verify that tapping an adjacent block face (e.g. floor/ceiling/neighbor wall) actually enters the
// open half/cavity of a placed Wall Slab (prevents accidental combines from behind the solid back!).
function isAdjacentTapEnteringOpenWallSlab(adjWallSlab, tappedFace, faceLocation) {
  const dir = adjWallSlab.permutation.getState("minecraft:cardinal_direction");
  const shape = adjWallSlab.permutation.getState("addon:shape") || "straight";
  if (!dir) return false;

  // Horizontal neighbor tap: the face of adjWallSlab we are entering is OPPOSITE to tappedFace.
  if (tappedFace !== Direction.Up && tappedFace !== Direction.Down) {
    const enteringFace = OPPOSITE_FACE[tappedFace];
    return Boolean(enteringFace && isWallSlabCombineFace(dir, shape, enteringFace));
  }

  // Floor below (Up) or Ceiling above (Down): check whether the click fell inside the open half!
  if (!faceLocation) return true;
  switch (dir) {
    case "north": return faceLocation.z >= 0.5;
    case "south": return faceLocation.z < 0.5;
    case "west":  return faceLocation.x >= 0.5;
    case "east":  return faceLocation.x < 0.5;
    default:      return true;
  }
}

// Geometrically exact open 2/8 cutout faces of a Vanilla Stair (riser front face or inner tread face).
// Tapping the solid back, sides, or flat base places a Mini Block adjacent instead of merging!
function isStairOpenFace(stairBlock, blockFace) {
  const weirdo = stairBlock.permutation.getState("weirdo_direction");
  const stairDir = STAIR_WEIRDO_TO_DIR[weirdo];
  const basis = SLAB_BASIS[stairDir];
  if (!basis) return false;
  const upsideDown = Boolean(stairBlock.permutation.getState("upside_down_bit"));
  if (blockFace === basis.front.face) return true;
  return upsideDown ? blockFace === Direction.Down : blockFace === Direction.Up;
}

// ── Placement & Combining Actions ───────────────────────────────────────────

// Vanilla blocks that drop something else (or nothing) without Silk Touch. Merging Mini Blocks / Wall Slabs
// into these would destroy materials, so those merges are refused.
const NO_SELF_DROP_FULL_BLOCKS = new Set([
  "minecraft:glass",
  "minecraft:glowstone",
  "minecraft:sea_lantern",
  "minecraft:bookshelf",
  "minecraft:grass_block",
  "minecraft:stone",
  "minecraft:gravel", // sometimes drops flint instead
  "minecraft:packed_ice",
  "minecraft:blue_ice",
]);

function dropsNothingWithoutSilk(fullBlockId) {
  return NO_SELF_DROP_FULL_BLOCKS.has(fullBlockId) || Boolean(fullBlockId?.endsWith("_stained_glass"));
}

function tryMergeToFullBlock(player, targetBlock, blockTypeId, itemTypeId = blockTypeId, consumeCount = 1, refundTypeId = null, refundCount = 0) {
  const fullBlockId =
    SLAB_TO_FULL_BLOCK[blockTypeId] ||
    STAIR_TO_FULL_BLOCK[blockTypeId] ||
    VANILLA_SLAB_TO_FULL_BLOCK[blockTypeId];
  if (!fullBlockId || !canBuild(player)) return false;

  const location = targetBlock.location;
  const dimension = targetBlock.dimension;
  if (isFullBlockObstructed(dimension, location)) return false;

  const selectedSlot = player.selectedSlotIndex;
  if (!hasEnoughItems(player, itemTypeId, selectedSlot, consumeCount)) {
    if (consumeCount > 1) {
      const have = getItemCount(player, itemTypeId, selectedSlot);
      const targetName = STAIR_TO_FULL_BLOCK[blockTypeId]
        ? "Stairs"
        : VANILLA_SLAB_TO_FULL_BLOCK[blockTypeId]
          ? "Slab"
          : "Wall Slab";
      showHint(player, `§eNeed ${consumeCount} Mini Blocks to fill ${targetName} §7(have ${have}/${consumeCount})`);
    }
    return false;
  }

  const shouldRefreshNeighbors = WALL_SLAB_IDS.has(blockTypeId) || MINI_BLOCK_IDS.has(blockTypeId) || isStairBlock(targetBlock);

  system.run(() => {
    const current = dimension.getBlock(location);
    if (current?.typeId !== blockTypeId) return;
    if (!player?.isValid || !canBuild(player)) return;
    if (!consumeItem(player, itemTypeId, selectedSlot, consumeCount)) return;

    current.setType(fullBlockId);
    if (shouldRefreshNeighbors) {
      refreshAdjacentWallSlabs(dimension, location);
    }
    if (refundTypeId && refundCount > 0 && player.getGameMode() === GameMode.Survival) {
      try {
        dimension.spawnItem(new ItemStack(refundTypeId, refundCount), {
          x: location.x + 0.5,
          y: location.y + 0.5,
          z: location.z + 0.5,
        });
      } catch {
        // Ignore
      }
    }
    playSound(dimension, location, itemTypeId, 1.15);
  });

  return true;
}

function tryAddMiniToSlab(player, slabBlock, miniTypeId, upsideDown, sourceLabel, facingDir = null) {
  if (!canBuild(player)) return false;
  const location = slabBlock.location;
  const dimension = slabBlock.dimension;
  if (isFullBlockObstructed(dimension, location)) return false;

  const selectedSlot = player.selectedSlotIndex;
  const slabTypeId = slabBlock.typeId;
  const cardinalDir = facingDir || getPlayerCardinalDir(player);

  system.run(() => {
    const current = dimension.getBlock(location);
    if (current?.typeId !== slabTypeId) return;
    if (!player?.isValid || !canBuild(player)) return;
    if (!consumeItem(player, miniTypeId, selectedSlot, 1)) return;

    try {
      const perm = BlockPermutation.resolve(miniTypeId, {
        "minecraft:block_face": upsideDown ? "down" : "up",
        "minecraft:vertical_half": upsideDown ? "top" : "bottom",
        "minecraft:cardinal_direction": cardinalDir,
        "addon:shape": "five",
      });
      setPermPreservingWater(current, perm);
    } catch {
      return;
    }
    refreshAdjacentWallSlabs(dimension, location);
    showHint(player, `§b${sourceLabel} + Mini: §f5/8 Block §8(Tap 1 more -> Stairs)`);
    playSound(dimension, location, miniTypeId, SHAPE_PITCH.five);
  });

  return true;
}

function tryAddMiniToStair(player, stairBlock, miniTypeId) {
  if (!canBuild(player)) return false;
  const location = stairBlock.location;
  const dimension = stairBlock.dimension;
  if (isFullBlockObstructed(dimension, location)) return false;

  const selectedSlot = player.selectedSlotIndex;
  const stairTypeId = stairBlock.typeId;
  const upsideDown = Boolean(stairBlock.permutation.getState("upside_down_bit"));
  const weirdo = stairBlock.permutation.getState("weirdo_direction");
  const stairDir = STAIR_WEIRDO_TO_DIR[weirdo] || getPlayerCardinalDir(player);

  system.run(() => {
    const current = dimension.getBlock(location);
    if (current?.typeId !== stairTypeId) return;
    if (!player?.isValid || !canBuild(player)) return;
    if (!consumeItem(player, miniTypeId, selectedSlot, 1)) return;

    try {
      const perm = BlockPermutation.resolve(miniTypeId, {
        "minecraft:block_face": upsideDown ? "down" : "up",
        "minecraft:vertical_half": upsideDown ? "top" : "bottom",
        "minecraft:cardinal_direction": stairDir,
        "addon:shape": "seven",
      });
      setPermPreservingWater(current, perm);
    } catch {
      return;
    }
    refreshAdjacentWallSlabs(dimension, location);
    showHint(player, "§bStairs + Mini: §f7/8 Block §8(Tap 1 more -> Full Block)");
    playSound(dimension, location, miniTypeId, SHAPE_PITCH.seven);
  });

  return true;
}

// Non-overlapping 3D octant combinations when tapping a compatible 1/8..3/8 Mini Block with a 4/8 Wall Slab:
//   - single (1/8)  + Wall Slab (4/8) = 5/8 Block (five)
//   - beam_x/z (2/8)+ Wall Slab (4/8) = 6/8 Real Vanilla Stair (or 6/8 Mini Stair if no stair exists)
//   - pillar (2/8)  + Wall Slab (4/8) = 6/8 Block (six)
//   - step_x/z (3/8)+ Wall Slab (4/8) = 7/8 Block (seven)
// (Horizontal corner/slab_half/5-7/8 span both vertical halves so a vertical Wall Slab cannot fit without overlapping.)
const WALL_SLAB_COMPATIBLE_MINI_SHAPES = new Set([
  "single", "octant", "beam_x", "beam_z", "beam_edge", "pillar", "corner_pillar", "step_x", "step_z", "step_edge",
]);

function tryCombineWallSlabWithMini(player, miniBlock, wallSlabTypeId) {
  if (!canBuild(player)) return false;
  const miniTypeId = miniBlock.typeId;
  const mShape = miniBlock.permutation.getState("addon:shape") || "single";
  if (!WALL_SLAB_COMPATIBLE_MINI_SHAPES.has(mShape)) return false;

  const location = miniBlock.location;
  const dimension = miniBlock.dimension;
  if (isFullBlockObstructed(dimension, location)) return false;

  const selectedSlot = player.selectedSlotIndex;
  const mf = miniBlock.permutation.getState("minecraft:block_face");
  const vh = miniBlock.permutation.getState("minecraft:vertical_half");
  const upsideDown = mf === "down" || (mf !== "up" && vh === "top");
  const storedDir = miniBlock.permutation.getState("minecraft:cardinal_direction");
  const pDir = getPlayerCardinalDir(player);
  const facingDir = (mf && MINI_FACE_TO_SLAB_DIR[mf]) || storedDir || pDir;

  system.run(() => {
    const current = dimension.getBlock(location);
    if (current?.typeId !== miniTypeId) return;
    const liveShape = current.permutation.getState("addon:shape") || "single";
    if (!WALL_SLAB_COMPATIBLE_MINI_SHAPES.has(liveShape)) return;
    if (!player?.isValid || !canBuild(player)) return;
    if (!consumeItem(player, wallSlabTypeId, selectedSlot, 1)) return;

    if (liveShape === "single" || liveShape === "octant") {
      setPermPreservingWater(
        current,
        BlockPermutation.resolve(miniTypeId, {
          "minecraft:block_face": upsideDown ? "down" : "up",
          "minecraft:vertical_half": upsideDown ? "top" : "bottom",
          "minecraft:cardinal_direction": facingDir,
          "addon:shape": "five",
        })
      );
      showHint(player, "§bMini (1/8) + Wall Slab (4/8): §f5/8 Block");
      playSound(dimension, location, wallSlabTypeId, SHAPE_PITCH.five);
    } else if (liveShape === "beam_x" || liveShape === "beam_z" || liveShape === "beam_edge") {
      const stairId = MINI_BLOCK_TO_STAIR[miniTypeId];
      const stairDir =
        liveShape === "beam_edge"
          ? (storedDir || pDir)
          : liveShape === "beam_x"
            ? (pDir === "north" || pDir === "south" ? pDir : "north")
            : (pDir === "east" || pDir === "west" ? pDir : "west");
      if (stairId) {
        try {
          setPermPreservingWater(
            current,
            BlockPermutation.resolve(stairId, {
              weirdo_direction: DIR_TO_STAIR_WEIRDO[stairDir] ?? 3,
              upside_down_bit: upsideDown,
            })
          );
        } catch {
          current.setType(stairId);
        }
        showHint(player, "§bMini Beam (2/8) + Wall Slab (4/8): §fStairs (6/8)");
        playSound(dimension, location, wallSlabTypeId, SHAPE_PITCH.stair);
      } else {
        setPermPreservingWater(
          current,
          BlockPermutation.resolve(miniTypeId, {
            "minecraft:block_face": upsideDown ? "down" : "up",
            "minecraft:vertical_half": upsideDown ? "top" : "bottom",
            "minecraft:cardinal_direction": stairDir,
            "addon:shape": "six",
          })
        );
        showHint(player, "§bMini Beam (2/8) + Wall Slab (4/8): §fMini Stair (6/8)");
        playSound(dimension, location, wallSlabTypeId, SHAPE_PITCH.six);
      }
    } else if (liveShape === "pillar" || liveShape === "corner_pillar") {
      setPermPreservingWater(
        current,
        BlockPermutation.resolve(miniTypeId, {
          "minecraft:block_face": upsideDown ? "down" : "up",
          "minecraft:vertical_half": upsideDown ? "top" : "bottom",
          "minecraft:cardinal_direction": facingDir,
          "addon:shape": "six",
        })
      );
      showHint(player, "§bMini Pillar (2/8) + Wall Slab (4/8): §f6/8 Block");
      playSound(dimension, location, wallSlabTypeId, SHAPE_PITCH.six);
    } else {
      // step_x / step_z / step_edge (3/8) + Wall Slab (4/8) = 7/8 Block!
      setPermPreservingWater(
        current,
        BlockPermutation.resolve(miniTypeId, {
          "minecraft:block_face": upsideDown ? "down" : "up",
          "minecraft:vertical_half": upsideDown ? "top" : "bottom",
          "minecraft:cardinal_direction": facingDir,
          "addon:shape": "seven",
        })
      );
      showHint(player, "§bMini Step (3/8) + Wall Slab (4/8): §f7/8 Block");
      playSound(dimension, location, wallSlabTypeId, SHAPE_PITCH.seven);
    }

    refreshAdjacentWallSlabs(dimension, location);
  });

  return true;
}

function tryExtendFloorSlab(player, clickedSlab, blockFace, slabTypeId) {
  if (!canBuild(player)) return false;
  const offset = FACE_OFFSET[blockFace];
  if (!offset) return false;

  const targetLoc = {
    x: clickedSlab.location.x + offset.x,
    y: clickedSlab.location.y + offset.y,
    z: clickedSlab.location.z + offset.z,
  };
  const dim = clickedSlab.dimension;
  const targetBlock = dim.getBlock(targetLoc);
  if (!isReplaceable(targetBlock)) return false;

  const half = clickedSlab.permutation.getState("minecraft:vertical_half") || "bottom";
  if (isHorizontalHalfObstructed(dim, targetLoc, half === "top")) return false;
  const selectedSlot = player.selectedSlotIndex;

  system.run(() => {
    if (!player?.isValid || !canBuild(player)) return;
    const current = dim.getBlock(targetLoc);
    if (!isReplaceable(current)) return;
    if (!consumeItem(player, slabTypeId, selectedSlot)) return;

    const perm = BlockPermutation.resolve(slabTypeId, {
      "minecraft:vertical_half": half,
    });
    current.setPermutation(perm);
    playSound(dim, targetLoc, slabTypeId, 1.0);
  });

  return true;
}

// ── Tap-Aware Directional Mini Block Stacking ───────────────────────────────

function getPlayerHorizontalAxis(player) {
  try {
    const view = player.getViewDirection();
    return Math.abs(view.x) >= Math.abs(view.z) ? "x" : "z";
  } catch {
    return "x";
  }
}

function getPlayerCardinalDir(player) {
  try {
    const view = player.getViewDirection();
    if (Math.abs(view.x) >= Math.abs(view.z)) {
      return view.x >= 0 ? "east" : "west";
    }
    return view.z >= 0 ? "south" : "north";
  } catch {
    return "north";
  }
}

function resolveMiniTransition(currentShape, blockFace, faceLocation, player, miniTypeId, currentPerm) {
  const isVerticalFace = blockFace === Direction.Up || blockFace === Direction.Down;
  const isXFace = blockFace === Direction.East || blockFace === Direction.West;
  const isZFace = blockFace === Direction.North || blockFace === Direction.South;
  const storedDir = currentPerm?.getState("minecraft:cardinal_direction") || "north";
  const mf = currentPerm?.getState("minecraft:block_face");

  // Corner octant (1/8) stays flush in its exact corner or edge — zero 4px jump to center!
  if (currentShape === "octant") {
    if (isXFace) {
      const edgeDir = storedDir === "north" || storedDir === "east" ? "north" : "south";
      return { nextShape: "beam_edge", nextDir: edgeDir };
    }
    if (isZFace) {
      const edgeDir = storedDir === "north" || storedDir === "west" ? "west" : "east";
      return { nextShape: "beam_edge", nextDir: edgeDir };
    }
    return { nextShape: "corner_pillar", nextDir: storedDir };
  }

  if (currentShape === "single") {
    // Wall-mounted single stays flush on that exact wall when extended sideways!
    const wallDir = mf && MINI_FACE_TO_SLAB_DIR[mf];
    if (wallDir) {
      if ((wallDir === "north" || wallDir === "south") && isXFace) {
        return { nextShape: "beam_edge", nextDir: wallDir };
      }
      if ((wallDir === "west" || wallDir === "east") && isZFace) {
        return { nextShape: "beam_edge", nextDir: wallDir };
      }
    }
    if (isXFace) return { nextShape: "beam_x" };
    if (isZFace) return { nextShape: "beam_z" };
    if (faceLocation) {
      const dx = Math.abs(faceLocation.x - 0.5);
      const dz = Math.abs(faceLocation.z - 0.5);
      if (dx > 0.32 && dx >= dz) return { nextShape: "beam_x" };
      if (dz > 0.32 && dz > dx) return { nextShape: "beam_z" };
    }
    return { nextShape: "pillar" };
  }

  if (currentShape === "corner_pillar") {
    if (isXFace) {
      const edgeDir = storedDir === "north" || storedDir === "east" ? "north" : "south";
      return { nextShape: "step_edge", nextDir: edgeDir };
    }
    if (isZFace) {
      const edgeDir = storedDir === "north" || storedDir === "west" ? "west" : "east";
      return { nextShape: "step_edge", nextDir: edgeDir };
    }
    const useX = getPlayerHorizontalAxis(player) === "x";
    const edgeDir = useX
      ? (storedDir === "north" || storedDir === "east" ? "north" : "south")
      : (storedDir === "north" || storedDir === "west" ? "west" : "east");
    return { nextShape: "step_edge", nextDir: edgeDir };
  }

  if (currentShape === "beam_edge") {
    if (isVerticalFace) return { nextShape: "step_edge", nextDir: storedDir };
    const isPerp =
      ((storedDir === "north" || storedDir === "south") && isZFace) ||
      ((storedDir === "west" || storedDir === "east") && isXFace);
    if (isPerp) return { nextShape: "corner", nextDir: storedDir };
    return { nextShape: "step_edge", nextDir: storedDir };
  }

  if (currentShape === "pillar") {
    const wallDir = mf && MINI_FACE_TO_SLAB_DIR[mf];
    if (wallDir) {
      if ((wallDir === "north" || wallDir === "south") && isXFace) {
        return { nextShape: "step_edge", nextDir: wallDir };
      }
      if ((wallDir === "west" || wallDir === "east") && isZFace) {
        return { nextShape: "step_edge", nextDir: wallDir };
      }
    }
    if (isXFace) return { nextShape: "step_x" };
    if (isZFace) return { nextShape: "step_z" };
    return { nextShape: getPlayerHorizontalAxis(player) === "x" ? "step_x" : "step_z" };
  }

  if (currentShape === "beam_x") {
    if (isVerticalFace) return { nextShape: "step_x" };
    if (isZFace) return { nextShape: "corner" };
    return { nextShape: "step_x" };
  }

  if (currentShape === "beam_z") {
    if (isVerticalFace) return { nextShape: "step_z" };
    if (isXFace) return { nextShape: "corner" };
    return { nextShape: "step_z" };
  }

  // 3/8 -> 4/8: Vertical Mini Step transforms into a real Wall Slab (4 Mini = 1 Wall Slab!)
  // when a matching Wall Slab exists; Flat L-Corner completes into a 4/8 Horizontal Half-Block!
  if (currentShape === "step_edge") {
    if (MINI_BLOCK_TO_WALL_SLAB[miniTypeId]) return { nextShape: "wall_slab", nextDir: storedDir };
    return { nextShape: "slab_half", nextDir: storedDir };
  }
  if (currentShape === "step_x" || currentShape === "step_z") {
    if (MINI_BLOCK_TO_WALL_SLAB[miniTypeId]) return { nextShape: "wall_slab" };
    return { nextShape: "slab_half" };
  }
  if (currentShape === "corner") return { nextShape: "slab_half" };

  // 4/8 -> 5/8 -> 6/8 (Real Vanilla Stair if available, else Mini Stair!) -> 7/8 -> 8/8 Full Block!
  if (currentShape === "slab_half") return { nextShape: "five" };
  if (currentShape === "five") {
    if (MINI_BLOCK_TO_STAIR[miniTypeId]) return { nextShape: "stair" };
    return { nextShape: "six" };
  }
  if (currentShape === "six") return { nextShape: "seven" };
  if (currentShape === "seven") {
    return { nextShape: "full" };
  }

  return null;
}

// Default Minecraft / Lego face rule:
// - Clicking an OUTER boundary face (flush with the 1x1 cell edge) extends into the neighboring block cell.
// - Clicking an INNER open face (facing into empty space inside the same cell) combines/snaps inside this cell.
const OCTANT_OUTER_HORIZ = {
  north: new Set([Direction.North, Direction.West]),
  east:  new Set([Direction.North, Direction.East]),
  south: new Set([Direction.South, Direction.East]),
  west:  new Set([Direction.South, Direction.West]),
};
const BEAM_EDGE_OUTER_HORIZ = {
  north: new Set([Direction.North, Direction.West, Direction.East]),
  south: new Set([Direction.South, Direction.West, Direction.East]),
  west:  new Set([Direction.West, Direction.North, Direction.South]),
  east:  new Set([Direction.East, Direction.North, Direction.South]),
};
const DIRECTION_TO_SEAL_NAME = {
  [Direction.Down]: "down",
  [Direction.Up]: "up",
  [Direction.North]: "north",
  [Direction.South]: "south",
  [Direction.West]: "west",
  [Direction.East]: "east",
};

function getMiniVerticalHalf(perm) {
  const bf = perm.getState("minecraft:block_face");
  const vh = perm.getState("minecraft:vertical_half");
  return bf === "down" || (bf !== "up" && vh === "top") ? "top" : "bottom";
}

function isMiniBlockOuterFace(perm, blockFace) {
  if (!perm || !blockFace) return false;
  const shape = perm.getState("addon:shape") || "single";
  const dir = perm.getState("minecraft:cardinal_direction") || "north";
  const half = getMiniVerticalHalf(perm);
  const outerVert = half === "bottom" ? Direction.Down : Direction.Up;

  if (shape === "octant") {
    return blockFace === outerVert || Boolean(OCTANT_OUTER_HORIZ[dir]?.has(blockFace));
  }
  if (shape === "corner_pillar") {
    return blockFace === Direction.Up || blockFace === Direction.Down || Boolean(OCTANT_OUTER_HORIZ[dir]?.has(blockFace));
  }
  if (shape === "beam_edge") {
    return blockFace === outerVert || Boolean(BEAM_EDGE_OUTER_HORIZ[dir]?.has(blockFace));
  }
  if (shape === "step_edge") {
    return blockFace === outerVert || blockFace === DIR_TO_DIRECTION[dir];
  }
  if (shape === "corner") {
    return blockFace === outerVert;
  }
  if (shape === "slab_half") {
    // Matches vanilla horizontal slabs: only the open inner face (Up on bottom / Down on top) combines!
    return blockFace !== (half === "bottom" ? Direction.Up : Direction.Down);
  }
  if (shape === "five" || shape === "six" || shape === "seven") {
    // Fully covered 16x16 faces (from LIQUID_SEALS) are outer faces; open stepped/notched faces combine!
    const sealName = DIRECTION_TO_SEAL_NAME[blockFace];
    const seals = LIQUID_SEALS.mini[`${shape}|${dir}|${half}`];
    return Boolean(sealName && seals?.includes(sealName));
  }
  // Legacy centered shapes: only outer vertical boundary extends outward.
  if (shape === "pillar") return blockFace === Direction.Up || blockFace === Direction.Down;
  return blockFace === outerVert;
}

// Aim-aware Lego growth toward the exact sub-cube the player aimed at (from a neighbouring block's face).
// Octant codes: north = NW, east = NE, south = SE, west = SW.
// Returns a transition, null when the aimed cube can't join (diagonal), or undefined when aim doesn't apply.
const OCTANT_X_NEIGHBOR = { north: "east", east: "north", west: "south", south: "west" }; // across x: NW<->NE, SW<->SE
const OCTANT_Z_NEIGHBOR = { north: "west", west: "north", east: "south", south: "east" }; // across z: NW<->SW, NE<->SE
const EDGE_OCTANTS = {
  north: new Set(["north", "east"]),
  south: new Set(["west", "south"]),
  west:  new Set(["north", "west"]),
  east:  new Set(["east", "south"]),
};

function aimedMiniTransition(perm, aim, miniTypeId = null) {
  if (!aim?.octantDir || !perm) return undefined;
  const shape = perm.getState("addon:shape") || "single";
  const dir = perm.getState("minecraft:cardinal_direction") || "north";
  const half = getMiniVerticalHalf(perm);
  const sameHalf = aim.verticalHalf === half;

  if (shape === "octant") {
    if (aim.octantDir === dir) {
      return sameHalf ? undefined : { nextShape: "corner_pillar", nextDir: dir };
    }
    if (!sameHalf) return null;
    if (OCTANT_X_NEIGHBOR[dir] === aim.octantDir) {
      return { nextShape: "beam_edge", nextDir: dir === "north" || dir === "east" ? "north" : "south" };
    }
    if (OCTANT_Z_NEIGHBOR[dir] === aim.octantDir) {
      return { nextShape: "beam_edge", nextDir: dir === "north" || dir === "west" ? "west" : "east" };
    }
    return null;
  }

  if (shape === "corner_pillar") {
    if (aim.octantDir === dir) return undefined;
    if (OCTANT_X_NEIGHBOR[dir] === aim.octantDir) {
      return { nextShape: "step_edge", nextDir: dir === "north" || dir === "east" ? "north" : "south" };
    }
    if (OCTANT_Z_NEIGHBOR[dir] === aim.octantDir) {
      return { nextShape: "step_edge", nextDir: dir === "north" || dir === "west" ? "west" : "east" };
    }
    return null;
  }

  if (shape === "beam_edge") {
    const onEdge = Boolean(EDGE_OCTANTS[dir]?.has(aim.octantDir));
    if (onEdge) {
      return sameHalf ? undefined : { nextShape: "step_edge", nextDir: dir };
    }
    return sameHalf ? { nextShape: "corner", nextDir: dir } : null;
  }

  if (shape === "corner") {
    return sameHalf ? { nextShape: "slab_half" } : undefined;
  }

  if (shape === "step_edge") {
    const onEdge = Boolean(EDGE_OCTANTS[dir]?.has(aim.octantDir));
    if (onEdge) {
      const hasWall = miniTypeId && MINI_BLOCK_TO_WALL_SLAB[miniTypeId];
      return { nextShape: hasWall ? "wall_slab" : "slab_half", nextDir: dir };
    }
    return undefined;
  }

  if (shape === "slab_half") {
    return !sameHalf ? { nextShape: "five", nextDir: aim.octantDir } : undefined;
  }

  return undefined;
}

const aimedOctantTransition = aimedMiniTransition;

function tryStackMiniBlock(player, targetBlock, blockFace, faceLocation, miniTypeId, aim = null) {
  if (!canBuild(player)) return false;

  const currentShape = targetBlock.permutation.getState("addon:shape") || "single";
  const aimedPre = aimedMiniTransition(targetBlock.permutation, aim, miniTypeId);
  if (aimedPre === null) {
    showHint(player, "§7Mini Blocks can only join side by side or stacked §8(not diagonally)");
    return false;
  }
  const preTrans =
    aimedPre || resolveMiniTransition(currentShape, blockFace, faceLocation, player, miniTypeId, targetBlock.permutation);
  if (!preTrans?.nextShape) return false;
  const nextShape = preTrans.nextShape;

  const location = targetBlock.location;
  const dimension = targetBlock.dimension;
  const mfPre = targetBlock.permutation.getState("minecraft:block_face");
  const vhPre = targetBlock.permutation.getState("minecraft:vertical_half");
  const isTopPre = mfPre === "down" || (mfPre !== "up" && vhPre === "top");
  let previewSlabDir = preTrans.nextDir || (mfPre && MINI_FACE_TO_SLAB_DIR[mfPre] ? MINI_FACE_TO_SLAB_DIR[mfPre] : null);
  if (!previewSlabDir && nextShape === "wall_slab") {
    const pDirPre = getPlayerCardinalDir(player);
    previewSlabDir =
      currentShape === "step_x"
        ? (pDirPre === "north" || pDirPre === "south" ? pDirPre : "north")
        : (pDirPre === "east" || pDirPre === "west" ? pDirPre : "west");
  }
  if (isUpgradingShapeObstructed(dimension, location, nextShape, previewSlabDir, isTopPre)) {
    showHint(player, "§7Can't grow this piece §8(something is standing in the way)");
    return false;
  }

  const selectedSlot = player.selectedSlotIndex;

  system.run(() => {
    if (!player?.isValid || !canBuild(player)) return;
    const current = dimension.getBlock(location);
    if (current?.typeId !== miniTypeId) return;

    const liveShape = current.permutation.getState("addon:shape") || "single";
    const liveTrans =
      aimedMiniTransition(current.permutation, aim, miniTypeId) ||
      resolveMiniTransition(liveShape, blockFace, faceLocation, player, miniTypeId, current.permutation);
    if (!liveTrans?.nextShape) return;
    const liveNext = liveTrans.nextShape;

    if (!consumeItem(player, miniTypeId, selectedSlot)) return;

    if (liveNext === "full") {
      const fullBlockId = SLAB_TO_FULL_BLOCK[miniTypeId];
      if (fullBlockId) {
        current.setType(fullBlockId);
      }
      refreshAdjacentWallSlabs(dimension, location);
    } else if (liveNext === "stair") {
      // 6/8 Mini Blocks -> real Vanilla Stair preserving the 5/8 block's cardinal orientation + floor/ceiling half!
      const stairId = MINI_BLOCK_TO_STAIR[miniTypeId];
      const mf = current.permutation.getState("minecraft:block_face");
      const vh = current.permutation.getState("minecraft:vertical_half");
      const upsideDown = mf === "down" || (mf !== "up" && vh === "top");
      const storedDir = current.permutation.getState("minecraft:cardinal_direction");
      const stairDir = storedDir || getPlayerCardinalDir(player);
      const weirdo = DIR_TO_STAIR_WEIRDO[stairDir] ?? 3;
      try {
        const perm = BlockPermutation.resolve(stairId, {
          weirdo_direction: weirdo,
          upside_down_bit: upsideDown,
        });
        setPermPreservingWater(current, perm);
      } catch {
        current.setType(stairId);
      }
      refreshAdjacentWallSlabs(dimension, location);
    } else if (liveNext === "wall_slab") {
      // 4 Mini Blocks in a vertical step -> real auto-connecting Wall Slab!
      const wallSlabId = MINI_BLOCK_TO_WALL_SLAB[miniTypeId];
      const mf = current.permutation.getState("minecraft:block_face");
      let slabDir = liveTrans.nextDir || (mf && MINI_FACE_TO_SLAB_DIR[mf] ? MINI_FACE_TO_SLAB_DIR[mf] : null);
      if (!slabDir) {
        const pDir = getPlayerCardinalDir(player);
        if (liveShape === "step_x") {
          slabDir = pDir === "north" || pDir === "south" ? pDir : "north";
        } else {
          slabDir = pDir === "east" || pDir === "west" ? pDir : "west";
        }
      }
      const wallShape = computeWallSlabShape(dimension, location, slabDir);
      const perm = BlockPermutation.resolve(wallSlabId, {
        "minecraft:cardinal_direction": slabDir,
        "addon:shape": wallShape,
      });
      setPermPreservingWater(current, perm);
      refreshAdjacentWallSlabs(dimension, location);
    } else {
      let nextPerm = current.permutation.withState("addon:shape", liveNext);
      if (liveTrans.nextDir) {
        try {
          nextPerm = nextPerm.withState("minecraft:cardinal_direction", liveTrans.nextDir);
        } catch {
          // Keep existing direction if state unavailable
        }
      } else if (liveNext === "five") {
        // Place the 5th cube into the exact corner your crosshair tapped on the 4/8 slab!
        const tapCorner = computeCornerFromFace(faceLocation) || getPlayerCardinalDir(player);
        try {
          nextPerm = nextPerm.withState("minecraft:cardinal_direction", tapCorner);
        } catch {
          // Keep existing direction if state unavailable
        }
      } else if (liveNext === "corner") {
        // Align asymmetric shapes to player's facing direction when first transitioning into them
        try {
          nextPerm = nextPerm.withState("minecraft:cardinal_direction", getPlayerCardinalDir(player));
        } catch {
          // Keep existing direction if state unavailable
        }
      }
      setPermPreservingWater(current, nextPerm);
      if (liveNext === "pillar" || liveShape === "pillar" || liveNext === "step_edge" || liveShape === "step_edge" || liveNext === "six" || liveShape === "six") {
        refreshAdjacentWallSlabs(dimension, location);
      }
    }

    if (SHAPE_LABELS[liveNext]) {
      showHint(player, `§bMini Block: §f${SHAPE_LABELS[liveNext]}`);
    }
    playSound(dimension, location, miniTypeId, SHAPE_PITCH[liveNext] || 1.0);
  });

  return true;
}

// ── Event Subscriptions ─────────────────────────────────────────────────────

world.beforeEvents.playerInteractWithBlock.subscribe((event) => {
  const { block, player, itemStack, blockFace, faceLocation } = event;
  if (!event.isFirstEvent) return;

  // Toggling a vanilla trapdoor next to wall slabs -> refresh adjacent wall slabs on next tick!
  if (isTrapdoorBlock(block) && !player.isSneaking) {
    const loc = block.location;
    const dim = block.dimension;
    system.run(() => refreshAdjacentWallSlabs(dim, loc));
  }

  if (!itemStack) return;

  // ── 0. Copper: Honeycomb waxes (stops oxidation); Axe removes wax first, then scrapes oxidation ──
  if (COPPER_PIECE_IDS.has(block.typeId)) {
    const waxed = isWaxed(block.permutation);
    if (itemStack.typeId === "minecraft:honeycomb" && !waxed) {
      if (trySetCopperWax(player, block, true, player.selectedSlotIndex)) {
        event.cancel = true;
        return;
      }
    } else if (waxed && isAxeItem(itemStack)) {
      if (trySetCopperWax(player, block, false, player.selectedSlotIndex)) {
        event.cancel = true;
        return;
      }
    }
  }
  if (COPPER_SCRAPE_NEXT[block.typeId] && isAxeItem(itemStack) && !isWaxed(block.permutation)) {
    if (tryScrapeCopperBlock(player, block, player.selectedSlotIndex)) {
      event.cancel = true;
      return;
    }
  }

  const itemTypeId = itemStack.typeId;
  if (!SLAB_TO_FULL_BLOCK[itemTypeId]) return;
  // Never steal right-clicks from interactive vanilla blocks (chests, furnaces, doors, buttons, signs...)
  // unless the player is crouching to place against them like default Minecraft!
  if (!player.isSneaking && isInteractiveBlock(block)) return;
  maybeShowFirstUseTips(player, MINI_BLOCK_IDS.has(itemTypeId) ? "mini" : WALL_SLAB_IDS.has(itemTypeId) ? "wall" : null);

  // Wall Slab onto a floor/ceiling: remember which edge the crosshair is nearest (outside a center deadzone).
  if (WALL_SLAB_IDS.has(itemTypeId)) {
    const edgeDir =
      (blockFace === Direction.Up || blockFace === Direction.Down) && faceLocation
        ? nearestEdgeDir(faceLocation)
        : null;
    const placeOff = FACE_OFFSET[blockFace];
    if (edgeDir && placeOff) {
      const targetLoc = isReplaceable(block)
        ? block.location
        : { x: block.location.x + placeOff.x, y: block.location.y + placeOff.y, z: block.location.z + placeOff.z };
      pendingWallSlabAim.set(player.id, { ...targetLoc, dir: edgeDir, tick: system.currentTick });
    } else {
      pendingWallSlabAim.delete(player.id);
    }
  }

  // ── 1. Holding a MINI BLOCK ───────────────────────────────────────────────
  if (MINI_BLOCK_IDS.has(itemTypeId)) {
    if (!player.isSneaking) {
      // 1A. Tapping an INNER open face of a matching Mini Block -> Lego-style directional stacking!
      //     Tapping an OUTER cell-boundary face falls through to place a new Mini Block in the adjacent cell!
      if (block.typeId === itemTypeId && !isMiniBlockOuterFace(block.permutation, blockFace)) {
        if (tryStackMiniBlock(player, block, blockFace, faceLocation, itemTypeId)) {
          event.cancel = true;
          return;
        }
      }

      // 1B. Tapping a Wall Slab with a Mini Block:
      if (WALL_SLAB_IDS.has(block.typeId)) {
        const slabDir = block.permutation.getState("minecraft:cardinal_direction");
        const slabShape = block.permutation.getState("addon:shape") || "straight";

        // Matching Mini Block tapped onto the Wall Slab's open inner face -> adds 1 Mini Block (4/8 -> 5/8)
        // on the left/right & top/bottom corner where you tapped!
        if (
          MINI_BLOCK_TO_WALL_SLAB[itemTypeId] === block.typeId &&
          isWallSlabCombineFace(slabDir, slabShape, blockFace)
        ) {
          const upsideDown = (faceLocation?.y ?? 0.4) >= 0.5;
          let cornerDir = slabDir;
          if (faceLocation) {
            if (slabDir === "north") cornerDir = faceLocation.x < 0.5 ? "north" : "east";
            else if (slabDir === "south") cornerDir = faceLocation.x < 0.5 ? "west" : "south";
            else if (slabDir === "west") cornerDir = faceLocation.z < 0.5 ? "north" : "west";
            else if (slabDir === "east") cornerDir = faceLocation.z < 0.5 ? "east" : "south";
          }
          if (tryAddMiniToSlab(player, block, itemTypeId, upsideDown, "Wall Slab", cornerDir)) {
            event.cancel = true;
            return;
          }
        }
      }

      // 1C. Tapping a matching Vanilla Stair's (6/8) open 2/8 cutout with 1 Mini Block -> 7/8 Block!
      // (Tapping 1 more Mini Block completes the 8/8 Full Vanilla Block!)
      if (STAIR_TO_MINI_BLOCK[block.typeId] === itemTypeId && isStairOpenFace(block, blockFace)) {
        if (tryAddMiniToStair(player, block, itemTypeId)) {
          event.cancel = true;
          return;
        }
      }

      // 1D. Tapping a matching Vanilla Horizontal Slab's (4/8) open inner face with 1 Mini Block -> 5/8 Block!
      // (Tapping 1 more builds into 6/8 Stairs -> 7/8 -> 8/8 Full Block!)
      if (VANILLA_SLAB_TO_MINI_BLOCK[block.typeId] === itemTypeId) {
        const half = block.permutation.getState("minecraft:vertical_half") || "bottom";
        const isCombineFace =
          (half === "bottom" && blockFace === Direction.Up) ||
          (half === "top" && blockFace === Direction.Down);
        if (isCombineFace) {
          const tapCorner = computeCornerFromFace(faceLocation);
          if (tryAddMiniToSlab(player, block, itemTypeId, half === "top", "Slab", tapCorner)) {
            event.cancel = true;
            return;
          }
        }
      }

      // 1E. Tapping an adjacent block face pointing into a matching Mini Block, Wall Slab, Vanilla Slab or Stair -> snap in!
      const offset = FACE_OFFSET[blockFace];
      if (offset) {
        const adjBlock = safeGetBlock(block.dimension, {
          x: block.location.x + offset.x,
          y: block.location.y + offset.y,
          z: block.location.z + offset.z,
        });
        if (adjBlock?.typeId === itemTypeId) {
          const aim = faceLocation ? computeMiniCornerPlacement(blockFace, faceLocation, block) : null;
          if (tryStackMiniBlock(player, adjBlock, blockFace, faceLocation, itemTypeId, aim?.useOctant ? aim : null)) {
            event.cancel = true;
            return;
          }
        } else if (
          adjBlock &&
          MINI_BLOCK_TO_WALL_SLAB[itemTypeId] === adjBlock.typeId &&
          isAdjacentTapEnteringOpenWallSlab(adjBlock, blockFace, faceLocation)
        ) {
          const slabDir = adjBlock.permutation.getState("minecraft:cardinal_direction");
          const aim = faceLocation ? computeMiniCornerPlacement(blockFace, faceLocation, block) : null;
          const upsideDown = aim?.useOctant ? aim.verticalHalf === "top" : (faceLocation?.y ?? 0.4) >= 0.5;
          let cornerDir = slabDir;
          if (faceLocation) {
            if (slabDir === "north") cornerDir = faceLocation.x < 0.5 ? "north" : "east";
            else if (slabDir === "south") cornerDir = faceLocation.x < 0.5 ? "west" : "south";
            else if (slabDir === "west") cornerDir = faceLocation.z < 0.5 ? "north" : "west";
            else if (slabDir === "east") cornerDir = faceLocation.z < 0.5 ? "east" : "south";
          }
          if (tryAddMiniToSlab(player, adjBlock, itemTypeId, upsideDown, "Wall Slab", cornerDir)) {
            event.cancel = true;
            return;
          }
        } else if (adjBlock && VANILLA_SLAB_TO_MINI_BLOCK[adjBlock.typeId] === itemTypeId && faceLocation) {
          const half = adjBlock.permutation.getState("minecraft:vertical_half") || "bottom";
          const aim = computeMiniCornerPlacement(blockFace, faceLocation, block);
          const aimingOpenHalf = aim?.useOctant && aim.verticalHalf !== half;
          if (aimingOpenHalf && tryAddMiniToSlab(player, adjBlock, itemTypeId, half === "top", "Slab", aim.octantDir)) {
            event.cancel = true;
            return;
          }
        } else if (adjBlock && STAIR_TO_MINI_BLOCK[adjBlock.typeId] === itemTypeId && faceLocation) {
          const upsideDown = Boolean(adjBlock.permutation.getState("upside_down_bit"));
          const aim = computeMiniCornerPlacement(blockFace, faceLocation, block);
          const aimingOpenHalf = aim?.useOctant && aim.verticalHalf === (upsideDown ? "bottom" : "top");
          if (aimingOpenHalf && tryAddMiniToStair(player, adjBlock, itemTypeId)) {
            event.cancel = true;
            return;
          }
        }
      }
    }
    // Record exact 8-corner octant placement for synchronous handoff to `addon:mini_block_place.beforeOnPlayerPlace`
    // (works both standing & sneaking; never cancels placement so zero see-through flash!)
    const placeOff = FACE_OFFSET[blockFace];
    if (placeOff && faceLocation) {
      const targetLoc = isReplaceable(block)
        ? block.location
        : {
            x: block.location.x + placeOff.x,
            y: block.location.y + placeOff.y,
            z: block.location.z + placeOff.z,
          };
      const cornerInfo = computeMiniCornerPlacement(blockFace, faceLocation, block);
      if (cornerInfo.useOctant) {
        pendingMiniPlace.set(player.id, {
          x: targetLoc.x,
          y: targetLoc.y,
          z: targetLoc.z,
          useOctant: true,
          octantDir: cornerInfo.octantDir,
          verticalHalf: cornerInfo.verticalHalf,
          tick: system.currentTick,
        });
      } else {
        pendingMiniPlace.delete(player.id);
      }
    }
    return;
  }

  // ── 2. Holding a WALL SLAB ────────────────────────────────────────────────
  // Note: All non-combine Wall Slab placements (wall-face snap, side/top/bottom extend, back-to-back,
  // floor/ceiling, crouch-to-lock, and corner shapes) run synchronously in `addon:wall_slab_connect.beforeOnPlayerPlace`
  // with zero cancel/re-place flicker! Only combining intercepts here.
  if (WALL_SLAB_IDS.has(itemTypeId)) {
    const dim = block.dimension;
    const offset = FACE_OFFSET[blockFace];

    // 2A. Tapping the open inner face of a matching Wall Slab -> combine 2:1 into full vanilla block!
    if (!player.isSneaking && WALL_SLAB_IDS.has(block.typeId) && block.typeId === itemTypeId) {
      const slabDir = block.permutation.getState("minecraft:cardinal_direction");
      const slabShape = block.permutation.getState("addon:shape") || "straight";
      if (isWallSlabCombineFace(slabDir, slabShape, blockFace)) {
        if (tryMergeToFullBlock(player, block, itemTypeId)) {
          event.cancel = true;
          return;
        }
      }
    }

    // 2B. Geometrically non-overlapping Wall Slab (4/8) + Mini Block (1/8..3/8) combinations:
    //   - single (1/8)   + Wall Slab (4/8) -> 5/8 Block
    //   - beam_x/z (2/8) + Wall Slab (4/8) -> 6/8 Real Vanilla Stair (or 6/8 Mini Stair)
    //   - pillar (2/8)   + Wall Slab (4/8) -> 6/8 Block
    //   - step_x/z (3/8) + Wall Slab (4/8) -> 7/8 Block
    // (Horizontal corner/slab_half/5-7/8 and Vanilla Slabs/Stairs overlap a vertical 4/8 half and never falsely merge.)
    if (
      !player.isSneaking &&
      MINI_BLOCK_IDS.has(block.typeId) &&
      WALL_SLAB_TO_MINI_BLOCK[itemTypeId] === block.typeId &&
      !isMiniBlockOuterFace(block.permutation, blockFace)
    ) {
      if (tryCombineWallSlabWithMini(player, block, itemTypeId)) {
        event.cancel = true;
        return;
      }
    }

    // 2C. Tapping an adjacent block face pointing INTO the open half/cavity of a matching Wall Slab -> combine!
    // (Prevents classic 2015 accidental combining when tapping from behind a Wall Slab's solid back!)
    if (!player.isSneaking && offset) {
      const adjBlock = safeGetBlock(dim, {
        x: block.location.x + offset.x,
        y: block.location.y + offset.y,
        z: block.location.z + offset.z,
      });
      if (adjBlock?.typeId === itemTypeId && isAdjacentTapEnteringOpenWallSlab(adjBlock, blockFace, faceLocation)) {
        if (tryMergeToFullBlock(player, adjBlock, itemTypeId)) {
          event.cancel = true;
          return;
        }
      }
    }
    return;
  }

  // ── 3. Holding COBBLESTONE FLOOR SLAB (Face-Aware Combining & Extending) ──
  if (block.typeId === itemTypeId) {
    const half = block.permutation.getState("minecraft:vertical_half") || "bottom";
    const isCombineFace =
      (half === "bottom" && blockFace === Direction.Up) ||
      (half === "top" && blockFace === Direction.Down);

    if (!player.isSneaking && isCombineFace) {
      if (tryMergeToFullBlock(player, block, itemTypeId)) {
        event.cancel = true;
        return;
      }
    }

    // Tapping horizontal sides extends the floor/ceiling slab row cleanly!
    if (FACE_TO_WALL_SLAB_DIR[blockFace]) {
      if (tryExtendFloorSlab(player, block, blockFace, itemTypeId)) {
        event.cancel = true;
        return;
      }
    }
  } else if (!player.isSneaking) {
    const offset = FACE_OFFSET[blockFace];
    if (offset) {
      const adjBlock = safeGetBlock(block.dimension, {
        x: block.location.x + offset.x,
        y: block.location.y + offset.y,
        z: block.location.z + offset.z,
      });
      if (adjBlock?.typeId === itemTypeId) {
        if (tryMergeToFullBlock(player, adjBlock, itemTypeId)) {
          event.cancel = true;
          return;
        }
      }
    }
  }
});

// Refresh adjacent Wall Slabs after placement (the newly placed Wall Slab's own direction & shape
// were already computed synchronously in `beforeOnPlayerPlace`, so no self-mutation flash occurs!)
world.afterEvents.playerPlaceBlock.subscribe((event) => {
  const { block, player } = event;
  if (!block?.isValid) return;

  const loc = block.location;
  const dim = block.dimension;
  const isCrouched = Boolean(player?.isValid && player.isSneaking);

  if (WALL_SLAB_IDS.has(block.typeId)) {
    if (isCrouched) {
      if (player?.isValid && !lockHintShown.has(player.id)) {
        lockHintShown.add(player.id);
        showHint(player, "§7Wall Slab Locked Straight §8(Crouch prevents auto-connect)");
      }
    } else {
      refreshAdjacentWallSlabs(dim, loc);
    }
    return;
  }

  if ((isStairBlock(block) || isTrapdoorBlock(block)) && !isCrouched) {
    refreshAdjacentWallSlabs(dim, loc);
  }
});

// Survival drop conservation, Wall Slab Silk Touch vs 4-Mini-Block loot, Sneak-Break Pop-1-Off undo,
// and Wall Slab neighbor refresh on break!
world.beforeEvents.playerBreakBlock.subscribe((event) => {
  const { block, player, dimension, itemStack } = event;
  if (!block?.isValid) return;

  const typeId = block.typeId;
  const loc = block.location;
  const isSurvival = Boolean(player?.isValid && player.getGameMode() === GameMode.Survival);
  const isSneaking = Boolean(player?.isValid && player.isSneaking);
  const selectedSlot = player?.selectedSlotIndex;
  const dropLoc = { x: loc.x + 0.5, y: loc.y + 0.5, z: loc.z + 0.5 };
  // Creative breaks are instant, so sneaking there only pops one cube when holding that piece's Mini Block
  // (otherwise a crouching builder couldn't clear a 7/8 piece without 7 clicks).
  const popMiniId = WALL_SLAB_IDS.has(typeId) ? WALL_SLAB_TO_MINI_BLOCK[typeId] : typeId;
  const wantsPop = isSneaking && (isSurvival || itemStack?.typeId === popMiniId);

  // ── A. Wall Slabs (4/8) ───────────────────────────────────────────────────
  if (WALL_SLAB_IDS.has(typeId)) {
    // A1. Sneak + Break ("Pop 1 Off"): carves Wall Slab (4/8) down to a flush 3/8 Wall Step + drops 1 Mini Block!
    if (wantsPop && canBuild(player)) {
      const miniTypeId = WALL_SLAB_TO_MINI_BLOCK[typeId];
      if (miniTypeId) {
        const slabDir = block.permutation.getState("minecraft:cardinal_direction") || "north";
        event.cancel = true;
        system.run(() => {
          const current = dimension.getBlock(loc);
          if (current?.typeId !== typeId) return;
          try {
            const perm = BlockPermutation.resolve(miniTypeId, {
              "minecraft:block_face": "up",
              "minecraft:vertical_half": "bottom",
              "minecraft:cardinal_direction": slabDir,
              "addon:shape": "step_edge",
            });
            setPermPreservingWater(current, perm);
          } catch {
            return;
          }
          if (isSurvival) {
            try {
              dimension.spawnItem(new ItemStack(miniTypeId, 1), dropLoc);
            } catch {
              // Fail-safe
            }
            damageHeldTool(player, selectedSlot);
          }
          refreshAdjacentWallSlabs(dimension, loc);
          playSound(dimension, loc, miniTypeId, SHAPE_PITCH.step_edge || 0.96, true);
          showHint(player, "§ePopped 1 Mini Block §7(3/8 remaining)");
        });
        return;
      }
    }

    // A2. Silk Touch in Survival: keeps 1 Wall Slab intact (overrides native 4-Mini-Block loot table!)
    if (isSurvival && hasSilkTouch(itemStack)) {
      event.cancel = true;
      system.run(() => {
        const current = dimension.getBlock(loc);
        if (current?.typeId !== typeId) return;
        let wasWaterlogged = false;
        try {
          wasWaterlogged = Boolean(current.isWaterlogged);
        } catch {
          // Ignore
        }
        current.setType("minecraft:air");
        if (wasWaterlogged) restoreWaterAfterRemoval(dimension, loc);
        try {
          dimension.spawnItem(new ItemStack(typeId, 1), dropLoc);
        } catch {
          // Fail-safe
        }
        damageHeldTool(player, selectedSlot);
        refreshAdjacentWallSlabs(dimension, loc);
        playSound(dimension, loc, typeId, 0.95, true);
        showHint(player, "§dSilk Touch: §fKept Wall Slab intact");
      });
      return;
    }

    // A3. Normal break: native loot table drops 4 Mini Blocks automatically!
    // (Neighbor refresh runs in afterEvents.playerBreakBlock + minecraft:neighbor_change.)
    return;
  }

  // ── B. Vanilla Stairs (6/8) & Vanilla Horizontal Slabs (4/8): Lego Sneak + Break undo ──
  // Strictly gated to holding the matching Mini Block so normal crouched mining with tools is untouched.
  if (isSneaking && canBuild(player) && itemStack?.typeId) {
    const stairMiniId = STAIR_TO_MINI_BLOCK[typeId];
    if (stairMiniId && itemStack.typeId === stairMiniId) {
      const upsideDown = Boolean(block.permutation.getState("upside_down_bit"));
      const weirdo = block.permutation.getState("weirdo_direction");
      const stairDir = STAIR_WEIRDO_TO_DIR[weirdo] || "north";
      event.cancel = true;
      system.run(() => {
        const current = dimension.getBlock(loc);
        if (current?.typeId !== typeId) return;
        try {
          const perm = BlockPermutation.resolve(stairMiniId, {
            "minecraft:block_face": upsideDown ? "down" : "up",
            "minecraft:vertical_half": upsideDown ? "top" : "bottom",
            "minecraft:cardinal_direction": stairDir,
            "addon:shape": "five",
          });
          setPermPreservingWater(current, perm);
        } catch {
          return;
        }
        if (isSurvival) {
          try {
            dimension.spawnItem(new ItemStack(stairMiniId, 1), dropLoc);
          } catch {
            // Fail-safe
          }
        }
        refreshAdjacentWallSlabs(dimension, loc);
        playSound(dimension, loc, stairMiniId, SHAPE_PITCH.five || 1.0, true);
        showHint(player, "§ePopped 1 Mini Block §7(5/8 remaining)");
      });
      return;
    }

    const slabMiniId = VANILLA_SLAB_TO_MINI_BLOCK[typeId];
    if (slabMiniId && itemStack.typeId === slabMiniId) {
      const half = block.permutation.getState("minecraft:vertical_half") || "bottom";
      const isTop = half === "top";
      const facing = getPlayerCardinalDir(player);
      event.cancel = true;
      system.run(() => {
        const current = dimension.getBlock(loc);
        if (current?.typeId !== typeId) return;
        try {
          const perm = BlockPermutation.resolve(slabMiniId, {
            "minecraft:block_face": isTop ? "down" : "up",
            "minecraft:vertical_half": isTop ? "top" : "bottom",
            "minecraft:cardinal_direction": facing,
            "addon:shape": "corner",
          });
          setPermPreservingWater(current, perm);
        } catch {
          return;
        }
        if (isSurvival) {
          try {
            dimension.spawnItem(new ItemStack(slabMiniId, 1), dropLoc);
          } catch {
            // Fail-safe
          }
        }
        playSound(dimension, loc, slabMiniId, SHAPE_PITCH.corner || 0.94, true);
        showHint(player, "§ePopped 1 Mini Block §7(3/8 remaining)");
      });
      return;
    }
  }

  // ── C. Mini Blocks (1/8..7/8): Sneak + Break ("Pop 1 Off") undo ───────────
  if (!MINI_BLOCK_IDS.has(typeId)) return;

  const shape = block.permutation.getState("addon:shape") || "single";

  // B1. Sneak + Break ("Pop 1 Off"): removes just 1 Mini Block instead of shattering the whole cluster!
  if (wantsPop && PREV_MINI_SHAPE[shape] && canBuild(player)) {
    const prevShape = PREV_MINI_SHAPE[shape];
    event.cancel = true;
    system.run(() => {
      const current = dimension.getBlock(loc);
      if (current?.typeId !== typeId) return;
      // Re-verify exact live shape so same-tick double-events can never duplicate popped Mini Blocks!
      if ((current.permutation.getState("addon:shape") || "single") !== shape) return;
      try {
        setPermPreservingWater(current, current.permutation.withState("addon:shape", prevShape));
      } catch {
        return;
      }
      if (isSurvival) {
        try {
          dimension.spawnItem(new ItemStack(typeId, 1), dropLoc);
        } catch {
          // Fail-safe
        }
        damageHeldTool(player, selectedSlot);
      }
      if (shape === "pillar" || shape === "step_edge" || shape === "six") {
        refreshAdjacentWallSlabs(dimension, loc);
      }
      if (FALLING_MINI_IDS.has(typeId)) {
        scheduleMiniSandFall(dimension, loc);
      }
      playSound(dimension, loc, typeId, SHAPE_PITCH[prevShape] || 0.9, true);
      showHint(player, `§ePopped 1 Mini Block §7(${SHAPE_COUNT[prevShape] || 1}/8 remaining)`);
    });
    return;
  }
});

// Confirmed-break handler (afterEvents): prevents Survival multi-drop dupes if a break is cancelled,
// and refreshes adjacent Wall Slabs cleanly after any Wall Slab / Stair / Trapdoor / Mini Pillar breaks!
world.afterEvents.playerBreakBlock.subscribe((event) => {
  const { block, brokenBlockPermutation, player, dimension } = event;
  if (!brokenBlockPermutation) return;

  const typeId = brokenBlockPermutation.type.id;
  const loc = block.location;

  if (WALL_SLAB_IDS.has(typeId)) {
    refreshAdjacentWallSlabs(dimension, loc);
    return;
  }

  if (typeId.endsWith("_stairs") || typeId.endsWith("_trapdoor") || typeId === "minecraft:trapdoor") {
    refreshAdjacentWallSlabs(dimension, loc);
    return;
  }

  if (!MINI_BLOCK_IDS.has(typeId)) return;

  const shape = brokenBlockPermutation.getState("addon:shape") || "single";
  if (shape === "pillar" || shape === "step_edge" || shape === "six") {
    refreshAdjacentWallSlabs(dimension, loc);
  }

  if (!player?.isValid || player.getGameMode() !== GameMode.Survival) return;

  const count = SHAPE_COUNT[shape] || 1;
  if (count <= 1) return;

  try {
    dimension.spawnItem(new ItemStack(typeId, count - 1), {
      x: loc.x + 0.5,
      y: loc.y + 0.5,
      z: loc.z + 0.5,
    });
  } catch {
    // Fail-safe
  }
});

// Explosion drop conservation for multi-cube Mini Blocks (Wall Slabs drop 4 Mini natively via loot table!)
// + refresh adjacent Wall Slabs after blasts.
// Deduplicated across same-tick multi-TNT explosions so overlapping blasts can never duplicate drops!
const pendingExplodedMinis = new Set();

world.beforeEvents.explosion.subscribe((event) => {
  const dimension = event.dimension;
  let impacted;
  try {
    impacted = event.getImpactedBlocks();
  } catch {
    return;
  }
  if (!impacted?.length) return;

  const multiMiniDrops = [];
  const refreshLocs = [];
  const fallCheckKeys = new Set();
  const fallCheckLocs = [];

  for (const block of impacted) {
    if (!block?.isValid) continue;
    const typeId = block.typeId;
    const loc = { x: block.location.x, y: block.location.y, z: block.location.z };
    const aboveKey = `${loc.x},${loc.y + 1},${loc.z}`;
    if (!fallCheckKeys.has(aboveKey)) {
      fallCheckKeys.add(aboveKey);
      fallCheckLocs.push({ x: loc.x, y: loc.y + 1, z: loc.z });
    }

    if (MINI_BLOCK_IDS.has(typeId)) {
      const shape = block.permutation.getState("addon:shape") || "single";
      const count = SHAPE_COUNT[shape] || 1;
      if (count > 1) {
        const key = `${dimension.id}:${loc.x},${loc.y},${loc.z}`;
        if (!pendingExplodedMinis.has(key)) {
          pendingExplodedMinis.add(key);
          multiMiniDrops.push({ key, loc, typeId, extra: count - 1 });
        }
      }
      if (shape === "pillar" || shape === "step_edge") {
        refreshLocs.push(loc);
      }
    } else if (WALL_SLAB_IDS.has(typeId) || isStairBlock(block) || isTrapdoorBlock(block)) {
      refreshLocs.push(loc);
    }
  }

  if (!multiMiniDrops.length && !refreshLocs.length && !fallCheckLocs.length) return;

  system.run(() => {
    for (const entry of multiMiniDrops) {
      pendingExplodedMinis.delete(entry.key);
      try {
        const after = dimension.getBlock(entry.loc);
        // Only spawn extra drops if the explosion actually destroyed the block
        if (after?.typeId !== entry.typeId) {
          dimension.spawnItem(new ItemStack(entry.typeId, entry.extra), {
            x: entry.loc.x + 0.5,
            y: entry.loc.y + 0.5,
            z: entry.loc.z + 0.5,
          });
        }
      } catch {
        // Fail-safe
      }
    }
    for (const loc of refreshLocs) {
      try {
        refreshAdjacentWallSlabs(dimension, loc);
      } catch {
        // Ignore unloaded chunks
      }
    }
    for (const loc of fallCheckLocs) {
      const b = safeGetBlock(dimension, loc);
      if (b && FALLING_MINI_IDS.has(b.typeId)) {
        scheduleMiniSandFall(dimension, loc);
      }
    }
  });
});
