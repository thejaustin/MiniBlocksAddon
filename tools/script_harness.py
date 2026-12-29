#!/usr/bin/env python3
"""Run behavior_pack/scripts/main.js in QuickJS against a fake @minecraft/server and a tiny in-memory world.

Catches what a syntax check can't: ReferenceErrors / scope mistakes at load and startup registration, and
regressions in the physics helpers (Mini Sand falling through liquids, half settling, liquid seals, lava cooling,
copper waxing). No Minecraft needed.

Usage:  pip install quickjs   then   python tools/script_harness.py
Exit code 0 = all checks passed.
"""
import os
import re
import subprocess
import sys

try:
    import quickjs
except ImportError:
    quickjs = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "behavior_pack", "scripts")

MOCK = r"""
const __log = [];
const console = { warn: (...a) => __log.push("WARN " + a.join(" ")), log: () => {}, error: (...a) => __log.push("ERR " + a.join(" ")) };
const Direction = { Up: "Up", Down: "Down", North: "North", South: "South", East: "East", West: "West" };
const GameMode = { Survival: "Survival", Creative: "Creative", Adventure: "Adventure", Spectator: "Spectator" };
const EquipmentSlot = { Mainhand: "Mainhand", Feet: "Feet" };
const PlayerPermissionLevel = { Visitor: 0, Member: 1, Operator: 2 };

const __subs = {};
function __signal(name) { return { subscribe(fn) { (__subs[name] = __subs[name] || []).push(fn); return fn; }, unsubscribe() {} }; }
const world = {
  afterEvents: new Proxy({}, { get: (_, k) => __signal("after." + String(k)) }),
  beforeEvents: new Proxy({}, { get: (_, k) => __signal("before." + String(k)) }),
  getDimension: () => __dim, getAllPlayers: () => [], sendMessage() {},
};
let __runQueue = [], __intervals = new Map(), __nextId = 1;
const system = {
  beforeEvents: { startup: __signal("startup") },
  afterEvents: new Proxy({}, { get: (_, k) => __signal("sys." + String(k)) }),
  run(fn) { __runQueue.push(fn); return __nextId++; },
  runTimeout(fn) { __runQueue.push(fn); return __nextId++; },
  runInterval(fn) { const id = __nextId++; __intervals.set(id, fn); return id; },
  clearRun(id) { __intervals.delete(id); },
  currentTick: 0,
};
function __tick(n = 1) {
  for (let i = 0; i < n; i++) {
    const q = __runQueue; __runQueue = [];
    for (const f of q) f();
    for (const [, f] of [...__intervals]) f();
  }
}

class BlockPermutation {
  constructor(type, states) { this.type = type; this.states = { ...states }; }
  static resolve(type, states = {}) { return new BlockPermutation(type, states); }
  getState(k) { return this.states[k]; }
  getAllStates() { return { ...this.states }; }
  withState(k, v) { return new BlockPermutation(this.type, { ...this.states, [k]: v }); }
  matches(t) { return t === this.type; }
}
class MolangVariableMap { setColorRGB() {} setVector3() {} setFloat() {} }
class ItemStack { constructor(typeId, amount = 1) { this.typeId = typeId; this.amount = amount; } }

const __blocks = new Map();
const __k = (l) => `${l.x},${l.y},${l.z}`;
const LIQ = new Set(["minecraft:water", "minecraft:flowing_water", "minecraft:lava", "minecraft:flowing_lava"]);
class FakeBlock {
  constructor(loc) { this.location = { ...loc }; this.dimension = __dim; }
  get _d() { return __blocks.get(__k(this.location)) || { perm: new BlockPermutation("minecraft:air", {}), wl: false }; }
  get isValid() { return true; }
  get typeId() { return this._d.perm.type; }
  get permutation() { return this._d.perm; }
  get isAir() { return this.typeId === "minecraft:air"; }
  get isLiquid() { return LIQ.has(this.typeId); }
  get isWaterlogged() { return this._d.wl; }
  setType(t) { const st = (t === "minecraft:water" || t === "minecraft:lava") ? { liquid_depth: 0 } : {}; __blocks.set(__k(this.location), { perm: new BlockPermutation(t, st), wl: false }); }
  setPermutation(p) { const keep = this._d.wl && !this.isLiquid && !p.type.startsWith("minecraft:"); __blocks.set(__k(this.location), { perm: p, wl: keep }); }
  setWaterlogged(v) { const d = this._d; __blocks.set(__k(this.location), { perm: d.perm, wl: v }); }
  getLightLevel() { return 15; }
  above() { return __dim.getBlock({ ...this.location, y: this.location.y + 1 }); }
  below() { return __dim.getBlock({ ...this.location, y: this.location.y - 1 }); }
}
const __drops = [];
const __entities = [];
const __dim = {
  id: "minecraft:overworld",
  heightRange: { min: -64, max: 320 },
  getBlock(l) { if (l.y < -64 || l.y >= 320) throw new Error("LocationOutOfWorldBoundariesError"); return new FakeBlock(l); },
  playSound() {}, spawnParticle() {}, spawnItem(it, loc) { __drops.push({ typeId: it.typeId, amount: it.amount, loc }); }, getEntities() { return __entities; },
};
function __set(loc, type, states = {}, wl = false) { __blocks.set(__k(loc), { perm: new BlockPermutation(type, states), wl }); }
function __get(loc) { return __blocks.get(__k(loc)) || { perm: new BlockPermutation("minecraft:air", {}), wl: false }; }
"""


def strip_module(src, names_from_server):
    src = re.sub(r'^import\s*\{[\s\S]*?\}\s*from\s*"@minecraft/server";', "", src, flags=re.M)
    src = re.sub(r'^import\s*\{[\s\S]*?\}\s*from\s*"\./slab_map\.js";', "", src, flags=re.M)
    return re.sub(r"^export\s+", "", src, flags=re.M)


TESTS = r"""
const __results = [];
function check(name, cond, detail = "") { __results.push((cond ? "PASS " : "FAIL ") + name + (cond ? "" : "  -> " + detail)); }

// 1. Startup registration runs and registers every custom component the blocks reference.
const __reg = {};
for (const fn of (__subs["startup"] || [])) fn({ blockComponentRegistry: { registerCustomComponent(n, o) { __reg[n] = o; } }, itemComponentRegistry: { registerCustomComponent() {} } });
for (const n of ["addon:wall_slab_connect", "addon:mini_block_place", "addon:mini_landing_sounds"]) check("registers " + n, !!__reg[n]);

// 2. Generated seal table lookups.
__set({ x: 0, y: 0, z: 0 }, "addon:oak_wall_slab", { "addon:shape": "straight", "minecraft:cardinal_direction": "north" });
let sf = getSealedFaces(__dim.getBlock({ x: 0, y: 0, z: 0 }));
check("straight north wall slab seals north only", sf.size === 1 && sf.has("north"), [...sf].join());
__set({ x: 1, y: 0, z: 0 }, "addon:mini_stone", { "addon:shape": "octant", "minecraft:cardinal_direction": "north", "minecraft:block_face": "up", "minecraft:vertical_half": "bottom" });
sf = getSealedFaces(__dim.getBlock({ x: 1, y: 0, z: 0 }));
check("octant seals nothing", sf.size === 0, [...sf].join());

// 3. Mini Sand falls through a water source and puts it back; lands on stone.
__set({ x: 5, y: 2, z: 5 }, "minecraft:stone");
__set({ x: 5, y: 4, z: 5 }, "minecraft:water", { liquid_depth: 0 });
__set({ x: 5, y: 7, z: 5 }, "addon:mini_sand", { "addon:shape": "octant", "minecraft:cardinal_direction": "north", "minecraft:block_face": "up", "minecraft:vertical_half": "bottom" });
scheduleMiniSandFall(__dim, { x: 5, y: 7, z: 5 });
__tick(20);
check("sand lands on stone", __get({ x: 5, y: 3, z: 5 }).perm.type === "addon:mini_sand", __get({ x: 5, y: 3, z: 5 }).perm.type);
check("water source restored after sand passes", __get({ x: 5, y: 4, z: 5 }).perm.type === "minecraft:water", __get({ x: 5, y: 4, z: 5 }).perm.type);
check("no sand left behind", __get({ x: 5, y: 7, z: 5 }).perm.type === "minecraft:air");
check("no leaked fall keys", fallingSandKeys.size === 0, fallingSandKeys.size);

// 4. Top-half Mini Sand settles to the bottom half of its cell.
__set({ x: 8, y: 0, z: 8 }, "minecraft:stone");
__set({ x: 8, y: 1, z: 8 }, "addon:mini_sand", { "addon:shape": "octant", "minecraft:cardinal_direction": "east", "minecraft:block_face": "down", "minecraft:vertical_half": "top" });
scheduleMiniSandFall(__dim, { x: 8, y: 1, z: 8 });
__tick(3);
const st = __get({ x: 8, y: 1, z: 8 }).perm.states;
check("top-half sand settles to bottom", st["minecraft:block_face"] === "up" && st["minecraft:vertical_half"] === "bottom", JSON.stringify(st));

// 5. Waterlogged straight wall slab cools lava beside an open face, not through its sealed back.
__set({ x: 20, y: 0, z: 20 }, "addon:stone_brick_wall_slab", { "addon:shape": "straight", "minecraft:cardinal_direction": "north" }, true);
__set({ x: 20, y: 0, z: 19 }, "minecraft:lava", { liquid_depth: 0 });  // north = sealed back
__set({ x: 21, y: 0, z: 20 }, "minecraft:lava", { liquid_depth: 0 });  // east = open
handleFluidAndLavaPhysics(__dim, __dim.getBlock({ x: 20, y: 0, z: 20 }));
check("lava behind sealed back untouched", __get({ x: 20, y: 0, z: 19 }).perm.type === "minecraft:lava", __get({ x: 20, y: 0, z: 19 }).perm.type);
check("lava beside open face -> obsidian", __get({ x: 21, y: 0, z: 20 }).perm.type === "minecraft:obsidian", __get({ x: 21, y: 0, z: 20 }).perm.type);

// 6. Waxed copper never oxidizes.
__set({ x: 30, y: 0, z: 30 }, "addon:mini_cut_copper", { "addon:shape": "octant", "minecraft:cardinal_direction": "north", "minecraft:block_face": "up", "minecraft:vertical_half": "bottom", "addon:waxed": true });
for (let i = 0; i < 400; i++) handleRandomTickPhysics(__dim, __dim.getBlock({ x: 30, y: 0, z: 30 }));
check("waxed copper stays clean", __get({ x: 30, y: 0, z: 30 }).perm.type === "addon:mini_cut_copper", __get({ x: 30, y: 0, z: 30 }).perm.type);
__set({ x: 31, y: 0, z: 30 }, "addon:mini_cut_copper", { "addon:shape": "octant", "minecraft:cardinal_direction": "north", "minecraft:block_face": "up", "minecraft:vertical_half": "bottom", "addon:waxed": false });
for (let i = 0; i < 400; i++) handleRandomTickPhysics(__dim, __dim.getBlock({ x: 31, y: 0, z: 30 }));
check("unwaxed copper oxidizes", __get({ x: 31, y: 0, z: 30 }).perm.type !== "addon:mini_cut_copper", __get({ x: 31, y: 0, z: 30 }).perm.type);

// 6b. Reshaping keeps wax; an explicit unwax removes it.
const __wl = { x: 32, y: 0, z: 30 };
__set(__wl, "addon:mini_cut_copper", { "addon:shape": "octant", "addon:waxed": true });
setPermPreservingWater(__dim.getBlock(__wl), BlockPermutation.resolve("addon:mini_cut_copper", { "addon:shape": "corner_pillar", "addon:waxed": false }));
check("stacking keeps wax", __get(__wl).perm.states["addon:waxed"] === true, JSON.stringify(__get(__wl).perm.states));
setPermPreservingWater(__dim.getBlock(__wl), __get(__wl).perm.withState("addon:waxed", false), false);
check("axe unwax works", __get(__wl).perm.states["addon:waxed"] === false);

// 6c. Aim-aware octant growth (NW bottom octant).
const __oct = BlockPermutation.resolve("addon:mini_stone", { "addon:shape": "octant", "minecraft:cardinal_direction": "north", "minecraft:block_face": "up", "minecraft:vertical_half": "bottom" });
let __t = aimedOctantTransition(__oct, { octantDir: "east", verticalHalf: "bottom" });
check("aim NE from NW -> beam_edge north", __t?.nextShape === "beam_edge" && __t.nextDir === "north", JSON.stringify(__t));
__t = aimedOctantTransition(__oct, { octantDir: "west", verticalHalf: "bottom" });
check("aim SW from NW -> beam_edge west", __t?.nextShape === "beam_edge" && __t.nextDir === "west", JSON.stringify(__t));
__t = aimedOctantTransition(__oct, { octantDir: "north", verticalHalf: "top" });
check("aim above -> corner_pillar", __t?.nextShape === "corner_pillar", JSON.stringify(__t));
check("aim diagonal SE -> refused", aimedOctantTransition(__oct, { octantDir: "south", verticalHalf: "bottom" }) === null);

// 6d. Colored families & oxidized copper blocks are wired into the maps; 7/8 completes cleanly like vanilla/Legos.
check("concrete mini -> vanilla stair", MINI_BLOCK_TO_STAIR["addon:mini_light_blue_concrete"] === "minecraft:light_blue_concrete_stairs");
check("wool wall slab <-> vanilla slab", VANILLA_SLAB_TO_MINI_BLOCK["minecraft:red_wool_slab"] === "addon:mini_red_wool");
check("stained glass 7/8 completes", resolveMiniTransition("seven", "Up", null, { id: "p", isValid: false }, "addon:mini_red_stained_glass", null)?.nextShape === "full");
check("concrete 7/8 completes", resolveMiniTransition("seven", "Up", null, { id: "p", isValid: false }, "addon:mini_red_concrete", null)?.nextShape === "full");
check("copper_block oxidizes to exposed_copper", COPPER_OXIDIZE_NEXT["addon:mini_copper_block"] === "addon:mini_exposed_copper");
check("oxidized_copper scrapes to weathered_copper", COPPER_SCRAPE_NEXT["addon:mini_oxidized_copper"] === "addon:mini_weathered_copper");

// 6d2. Lego outer-face vs inner-face rule & multi-shape aimed snapping.
check("octant NW north face is outer", isMiniBlockOuterFace(__oct, "North") === true);
check("octant NW down face is outer", isMiniBlockOuterFace(__oct, "Down") === true);
check("octant NW east face is inner", isMiniBlockOuterFace(__oct, "East") === false);
check("octant NW up face is inner", isMiniBlockOuterFace(__oct, "Up") === false);
const __slabB = BlockPermutation.resolve("addon:mini_stone", { "addon:shape": "slab_half", "minecraft:cardinal_direction": "north", "minecraft:block_face": "up", "minecraft:vertical_half": "bottom" });
check("slab_half bottom side face is outer", isMiniBlockOuterFace(__slabB, "North") === true);
check("slab_half bottom up face is inner", isMiniBlockOuterFace(__slabB, "Up") === false);
const __cp = BlockPermutation.resolve("addon:mini_stone", { "addon:shape": "corner_pillar", "minecraft:cardinal_direction": "north", "minecraft:block_face": "up", "minecraft:vertical_half": "bottom" });
check("corner_pillar up face is outer", isMiniBlockOuterFace(__cp, "Up") === true);
check("corner_pillar east face is inner", isMiniBlockOuterFace(__cp, "East") === false);
const __cpT = aimedMiniTransition(__cp, { octantDir: "east", verticalHalf: "bottom" }, "addon:mini_stone");
check("corner_pillar aim NE -> step_edge north", __cpT?.nextShape === "step_edge" && __cpT.nextDir === "north", JSON.stringify(__cpT));
const __slabT = aimedMiniTransition(__slabB, { octantDir: "south", verticalHalf: "top" }, "addon:mini_stone");
check("slab_half aim SE top -> five south", __slabT?.nextShape === "five" && __slabT.nextDir === "south", JSON.stringify(__slabT));

// 6d3. Falling Mini Sand onto a torch breaks into item drops (vanilla physics).
__drops.length = 0;
__set({ x: 35, y: 0, z: 35 }, "minecraft:stone");
__set({ x: 35, y: 1, z: 35 }, "minecraft:torch");
__set({ x: 35, y: 4, z: 35 }, "addon:mini_sand", { "addon:shape": "octant", "minecraft:cardinal_direction": "north", "minecraft:block_face": "up", "minecraft:vertical_half": "bottom" });
scheduleMiniSandFall(__dim, { x: 35, y: 4, z: 35 });
__tick(12);
check("sand hitting torch drops item", __drops.some((d) => d.typeId === "addon:mini_sand" && d.amount === 1), JSON.stringify(__drops));
check("sand cleared after torch crush", __get({ x: 35, y: 2, z: 35 }).perm.type === "minecraft:air");

// 6d4. Magma immunity: Frost Walker boots and Creative mode skip damage.
let __magmaHits = 0;
const __fwPlayer = {
  id: "fw", isValid: true, isSneaking: false, typeId: "minecraft:player",
  getGameMode: () => GameMode.Survival,
  getEffect: () => null,
  getComponent: (c) => c === "minecraft:equippable" ? { getEquipment: () => ({ getComponent: () => ({ hasEnchantment: (n) => n === "frost_walker" }) }) } : null,
  applyDamage: () => { __magmaHits++; return true; },
};
stingFromMagma(__fwPlayer, __dim, __dim.getBlock({ x: 0, y: 0, z: 0 }));
check("frost walker boots block magma damage", __magmaHits === 0, __magmaHits);

// 6d5. Lightning cleans unwaxed oxidized copper nearby and skips waxed copper.
__set({ x: 70, y: 0, z: 70 }, "addon:mini_oxidized_copper", { "addon:shape": "octant", "addon:waxed": false });
__set({ x: 71, y: 0, z: 70 }, "addon:mini_oxidized_copper", { "addon:shape": "octant", "addon:waxed": true });
for (const fn of (__subs["after.entitySpawn"] || [])) {
  fn({ entity: { isValid: true, typeId: "minecraft:lightning_bolt", dimension: __dim, location: { x: 70.5, y: 0, z: 70.5 } } });
}
__tick(2);
check("lightning cleans unwaxed copper", __get({ x: 70, y: 0, z: 70 }).perm.type === "addon:mini_copper_block", __get({ x: 70, y: 0, z: 70 }).perm.type);
check("lightning skips waxed copper", __get({ x: 71, y: 0, z: 70 }).perm.type === "addon:mini_oxidized_copper", __get({ x: 71, y: 0, z: 70 }).perm.type);

// 6d6. Octant obstruction check blocks placement inside a player's AABB, allows clear corner in same cell.
__entities.length = 0;
__entities.push({ isValid: true, typeId: "minecraft:player", getAABB: () => ({ center: { x: 80.25, y: 10.25, z: 80.25 }, extent: { x: 0.2, y: 0.2, z: 0.2 } }) });
check("octant NW bottom obstructed by player", isOctantObstructed(__dim, { x: 80, y: 10, z: 80 }, "north", "bottom") === true);
check("octant SE top clear in same cell", isOctantObstructed(__dim, { x: 80, y: 10, z: 80 }, "south", "top") === false);
__entities.length = 0;

// 6d7. Explosion clearing support under Mini Sand makes the sand fall into the crater.
__set({ x: 90, y: 0, z: 90 }, "minecraft:stone");
__set({ x: 90, y: 2, z: 90 }, "minecraft:air");
__set({ x: 90, y: 3, z: 90 }, "addon:mini_sand", { "addon:shape": "octant", "minecraft:cardinal_direction": "north", "minecraft:block_face": "up", "minecraft:vertical_half": "bottom" });
for (const fn of (__subs["before.explosion"] || [])) {
  fn({ dimension: __dim, getImpactedBlocks: () => [__dim.getBlock({ x: 90, y: 2, z: 90 })] });
}
__tick(15);
check("explosion triggers sand fall above crater", __get({ x: 90, y: 1, z: 90 }).perm.type === "addon:mini_sand", __get({ x: 90, y: 1, z: 90 }).perm.type);

// 6d8. Interactive block guard (chests, furnaces, signs) + corner_pillar/beam_edge obstruction + 6/8 stair wall-slab connect.
check("chest is interactive", isInteractiveBlock({ typeId: "minecraft:chest" }) === true);
check("oak_sign is interactive", isInteractiveBlock({ typeId: "minecraft:oak_sign" }) === true);
check("bed is interactive", isInteractiveBlock({ typeId: "minecraft:bed" }) === true);
check("bedrock is not interactive", isInteractiveBlock({ typeId: "minecraft:bedrock" }) === false);
check("stone is not interactive", isInteractiveBlock({ typeId: "minecraft:stone" }) === false);
__entities.length = 0;
__entities.push({ isValid: true, typeId: "minecraft:player", getAABB: () => ({ center: { x: 85.25, y: 10.75, z: 85.25 }, extent: { x: 0.2, y: 0.2, z: 0.2 } }) });
check("corner_pillar NW obstructed by head", isUpgradingShapeObstructed(__dim, { x: 85, y: 10, z: 85 }, "corner_pillar", "north", false) === true);
check("corner_pillar SE clear", isUpgradingShapeObstructed(__dim, { x: 85, y: 10, z: 85 }, "corner_pillar", "south", false) === false);
__entities.length = 0;
__set({ x: 95, y: 0, z: 95 }, "addon:mini_glass", { "addon:shape": "six", "minecraft:cardinal_direction": "north", "minecraft:block_face": "up", "minecraft:vertical_half": "bottom" });
check("6/8 mini stair connects with wall slabs", getConnectableSlabDir(__dim, 95, 0, 95) === "north", getConnectableSlabDir(__dim, 95, 0, 95));

// 6d9. Sneak + Break on Vanilla Stair (6/8 -> 5/8) and Vanilla Slab (4/8 -> 3/8) while holding matching Mini Block.
__drops.length = 0;
__set({ x: 98, y: 0, z: 95 }, "minecraft:oak_stairs", { weirdo_direction: 3, upside_down_bit: false }, true);
const __brkPlayer = {
  id: "bp", isValid: true, isSneaking: true, selectedSlotIndex: 0,
  getGameMode: () => GameMode.Survival,
  playerPermissionLevel: 2,
  getViewDirection: () => ({ x: 0, y: 0, z: -1 }),
  onScreenDisplay: { setActionBar() {} },
};
let __ev = { block: __dim.getBlock({ x: 98, y: 0, z: 95 }), player: __brkPlayer, dimension: __dim, itemStack: new ItemStack("addon:mini_oak_planks", 1), cancel: false };
for (const fn of (__subs["before.playerBreakBlock"] || [])) fn(__ev);
__tick(2);
check("sneak-pop vanilla stair -> 5/8 mini", __ev.cancel && __get({ x: 98, y: 0, z: 95 }).perm.type === "addon:mini_oak_planks" && __get({ x: 98, y: 0, z: 95 }).perm.states["addon:shape"] === "five", JSON.stringify(__get({ x: 98, y: 0, z: 95 })));
check("sneak-pop vanilla stair preserves water", __get({ x: 98, y: 0, z: 95 }).wl === true);
check("sneak-pop vanilla stair drops 1 mini", __drops.some((d) => d.typeId === "addon:mini_oak_planks" && d.amount === 1));
__set({ x: 99, y: 0, z: 95 }, "minecraft:oak_slab", { "minecraft:vertical_half": "top" });
__ev = { block: __dim.getBlock({ x: 99, y: 0, z: 95 }), player: __brkPlayer, dimension: __dim, itemStack: new ItemStack("addon:mini_oak_planks", 1), cancel: false };
for (const fn of (__subs["before.playerBreakBlock"] || [])) fn(__ev);
__tick(2);
check("sneak-pop vanilla top slab -> 3/8 top corner", __ev.cancel && __get({ x: 99, y: 0, z: 95 }).perm.type === "addon:mini_oak_planks" && __get({ x: 99, y: 0, z: 95 }).perm.states["addon:shape"] === "corner" && __get({ x: 99, y: 0, z: 95 }).perm.states["minecraft:vertical_half"] === "top", JSON.stringify(__get({ x: 99, y: 0, z: 95 })));

// 6e. Mini Gravel falls; Mini Concrete Powder falling into water hardens there; powder beside water hardens.
const __g0 = { x: 40, y: 0, z: 40 };
__set(__g0, "minecraft:stone");
__set({ x: 40, y: 4, z: 40 }, "addon:mini_gravel", { "addon:shape": "octant", "minecraft:block_face": "up", "minecraft:vertical_half": "bottom" });
scheduleMiniSandFall(__dim, { x: 40, y: 4, z: 40 });
__tick(12);
check("gravel falls to the floor", __get({ x: 40, y: 1, z: 40 }).perm.type === "addon:mini_gravel", __get({ x: 40, y: 1, z: 40 }).perm.type);
__set({ x: 42, y: 0, z: 40 }, "minecraft:stone");
__set({ x: 42, y: 1, z: 40 }, "minecraft:water", { liquid_depth: 0 });
__set({ x: 42, y: 4, z: 40 }, "addon:mini_red_concrete_powder", { "addon:shape": "octant", "minecraft:block_face": "up", "minecraft:vertical_half": "bottom" });
scheduleMiniSandFall(__dim, { x: 42, y: 4, z: 40 });
__tick(12);
check("powder hardens in water", __get({ x: 42, y: 1, z: 40 }).perm.type === "addon:mini_red_concrete", __get({ x: 42, y: 1, z: 40 }).perm.type);
check("powder leaves no trail", __get({ x: 42, y: 2, z: 40 }).perm.type === "minecraft:air" && __get({ x: 42, y: 4, z: 40 }).perm.type === "minecraft:air");
__set({ x: 44, y: 0, z: 40 }, "addon:mini_blue_concrete_powder", { "addon:shape": "octant" });
__set({ x: 45, y: 0, z: 40 }, "minecraft:flowing_water", { liquid_depth: 3 });
check("powder beside water hardens", tryHardenPowder(__dim, __dim.getBlock({ x: 44, y: 0, z: 40 })) && __get({ x: 44, y: 0, z: 40 }).perm.type === "addon:mini_blue_concrete");
check("fall keys clean", fallingSandKeys.size === 0, fallingSandKeys.size);

// 6f. A falling octant onto the same corner of the same material forms a corner pillar (1 + 1 cubes).
__set({ x: 50, y: 0, z: 50 }, "minecraft:stone");
const __oc = { "addon:shape": "octant", "minecraft:cardinal_direction": "west", "minecraft:block_face": "up", "minecraft:vertical_half": "bottom" };
__set({ x: 50, y: 1, z: 50 }, "addon:mini_sand", __oc);
__set({ x: 50, y: 4, z: 50 }, "addon:mini_sand", __oc);
scheduleMiniSandFall(__dim, { x: 50, y: 4, z: 50 });
__tick(12);
check("same-corner sand settles into pillar", __get({ x: 50, y: 1, z: 50 }).perm.states["addon:shape"] === "corner_pillar", JSON.stringify(__get({ x: 50, y: 1, z: 50 }).perm.states));
check("settled sand leaves nothing above", __get({ x: 50, y: 2, z: 50 }).perm.type === "minecraft:air");
__set({ x: 52, y: 1, z: 50 }, "addon:mini_sand", __oc);
__set({ x: 52, y: 2, z: 50 }, "addon:mini_sand", { ...__oc, "minecraft:cardinal_direction": "east" });
scheduleMiniSandFall(__dim, { x: 52, y: 2, z: 50 });
check("different-corner sand stays put", __get({ x: 52, y: 2, z: 50 }).perm.type === "addon:mini_sand" && __get({ x: 52, y: 1, z: 50 }).perm.states["addon:shape"] === "octant");

// 6g. Placement preview: holding a Mini Block and aiming at a floor shows a sparkle in the aimed corner.
__set({ x: 60, y: 0, z: 60 }, "minecraft:stone");
const __parts = [];
const __pl = {
  isValid: true, isSneaking: false, selectedSlotIndex: 0, dimension: __dim,
  getComponent: () => ({ container: { getItem: () => new ItemStack("addon:mini_stone", 4) } }),
  getBlockFromViewDirection: () => ({ block: __dim.getBlock({ x: 60, y: 0, z: 60 }), face: "Up", faceLocation: { x: 0.8, y: 1, z: 0.2 } }),
  spawnParticle: (id, loc) => __parts.push(loc),
};
previewMiniPlacement(__pl);
check("preview sparkle in NE bottom corner", __parts.length === 1 && __parts[0].x === 60.75 && __parts[0].y === 1.25 && __parts[0].z === 60.25, JSON.stringify(__parts));
const __wparts = [];
const __wpl = {
  isValid: true, isSneaking: false, selectedSlotIndex: 0, dimension: __dim,
  getComponent: () => ({ container: { getItem: () => new ItemStack("addon:oak_wall_slab", 4) } }),
  getBlockFromViewDirection: () => ({ block: __dim.getBlock({ x: 60, y: 0, z: 60 }), face: "Up", faceLocation: { x: 0.5, y: 1, z: 0.1 } }),
  spawnParticle: (id, loc) => __wparts.push(loc),
};
previewMiniPlacement(__wpl);
check("wall slab floor preview marks north edge", __wparts.length === 1 && __wparts[0].x === 60.5 && __wparts[0].z === 60.25, JSON.stringify(__wparts));

// 7. Pieces at the world's height limit don't throw.
let threw = false;
try { refreshAdjacentWallSlabs(__dim, { x: 0, y: 319, z: 0 }); refreshAdjacentWallSlabs(__dim, { x: 0, y: -64, z: 0 }); } catch (e) { threw = String(e); }
check("no throw at height limits", !threw, threw);

__results.concat(__log).join("\n");
"""


def main():
    slab_map = strip_module(open(os.path.join(SCRIPTS, "slab_map.js"), encoding="utf-8").read(), None)
    main_js = strip_module(open(os.path.join(SCRIPTS, "main.js"), encoding="utf-8").read(), None)
    bundle = MOCK + "\n" + slab_map + "\n" + main_js + "\n" + TESTS
    if quickjs is not None:
        ctx = quickjs.Context()
        try:
            out = ctx.eval(bundle)
        except Exception as e:  # load-time error (ReferenceError, TypeError, ...)
            print("FAIL load/startup:", e)
            return 1
    else:
        proc = subprocess.run(
            ["node", "-e", "process.stdout.write(String(eval(require('fs').readFileSync(0, 'utf8'))));"],
            input=bundle,
            text=True,
            capture_output=True,
        )
        if proc.returncode != 0:
            print("FAIL load/startup:", proc.stderr or proc.stdout)
            return 1
        out = proc.stdout
    print(out)
    return 1 if "FAIL" in out else 0


if __name__ == "__main__":
    sys.exit(main())
