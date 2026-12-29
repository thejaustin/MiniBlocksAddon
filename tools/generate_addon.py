#!/usr/bin/env python3
"""Generator for MiniBlocks Addon v2.9.0 — targets Minecraft Bedrock 26.70 (1.26.70).

Run from anywhere: `python3 tools/generate_addon.py` (or `--package` to build .mcaddon).
Regenerates block JSONs, geometries, recipes, crafting item catalog (expandable creative
inventory groups), terrain textures, block sounds, lang strings, and the JS block maps.
"""

import json
import os
import itertools
import re

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BP = os.path.join(REPO, "behavior_pack")
RP = os.path.join(REPO, "resource_pack")

BLOCK_FORMAT = "1.26.70"    # Mojang bedrock-samples v1.26.70.3
CATALOG_FORMAT = "1.26.50"  # Mojang bedrock-samples v1.26.70.3 crafting_catalog
RECIPE_FORMAT = "1.20.10"   # Matches vanilla recipes in v1.26.70.3
GEO_FORMAT = "1.21.0"       # Matches vanilla block models in v1.26.70.3
TEX_PREFIX = "miniblocks_"  # Prefix prevents collisions with vanilla terrain_texture keys

# ── Catalog Definitions ──────────────────────────────────────────────────────

# Wall Slabs: (slug, source_block, hardness, stonecutter_allowed, rp_sound, tool_type, flammable)
# Ordered thoughtfully for the Creative Menu "Wall Slabs (+)" drawer.
WALL_SLABS = [
    # Woods
    ("oak",                  "minecraft:oak_planks",           1.5, False, "wood",         "axe",     True),
    ("spruce",               "minecraft:spruce_planks",        1.5, False, "wood",         "axe",     True),
    ("birch",                "minecraft:birch_planks",         1.5, False, "wood",         "axe",     True),
    ("jungle",               "minecraft:jungle_planks",        1.5, False, "wood",         "axe",     True),
    ("acacia",               "minecraft:acacia_planks",        1.5, False, "wood",         "axe",     True),
    ("dark_oak",             "minecraft:dark_oak_planks",      1.5, False, "wood",         "axe",     True),
    ("mangrove",             "minecraft:mangrove_planks",      1.5, False, "wood",         "axe",     True),
    ("cherry",               "minecraft:cherry_planks",        1.5, False, "cherry_wood",  "axe",     True),
    ("bamboo",               "minecraft:bamboo_planks",        1.5, False, "bamboo_wood",  "axe",     True),
    ("pale_oak",             "minecraft:pale_oak_planks",      1.5, False, "wood",         "axe",     True),
    ("crimson",              "minecraft:crimson_planks",       1.5, False, "nether_wood",  "axe",     False),
    ("warped",               "minecraft:warped_planks",        1.5, False, "nether_wood",  "axe",     False),
    # Stones & Bricks
    ("stone",                "minecraft:stone",                1.5, True,  "stone",        "pickaxe", False),
    ("smooth_stone",         "minecraft:smooth_stone",         2.0, True,  "stone",        "pickaxe", False),
    ("cobblestone",          "minecraft:cobblestone",          2.0, True,  "stone",        "pickaxe", False),
    ("mossy_cobblestone",    "minecraft:mossy_cobblestone",    2.0, True,  "stone",        "pickaxe", False),
    ("stone_brick",          "minecraft:stone_bricks",         1.5, True,  "stone",        "pickaxe", False),
    ("mossy_stone_brick",    "minecraft:mossy_stone_bricks",   1.5, True,  "stone",        "pickaxe", False),
    ("granite",              "minecraft:granite",              1.5, True,  "stone",        "pickaxe", False),
    ("polished_granite",     "minecraft:polished_granite",     1.5, True,  "stone",        "pickaxe", False),
    ("diorite",              "minecraft:diorite",              1.5, True,  "stone",        "pickaxe", False),
    ("polished_diorite",     "minecraft:polished_diorite",     1.5, True,  "stone",        "pickaxe", False),
    ("andesite",             "minecraft:andesite",             1.5, True,  "stone",        "pickaxe", False),
    ("polished_andesite",    "minecraft:polished_andesite",    1.5, True,  "stone",        "pickaxe", False),
    ("deepslate",                 "minecraft:cobbled_deepslate",        3.5, True,  "deepslate",        "pickaxe", False),
    ("polished_deepslate",        "minecraft:polished_deepslate",       3.5, True,  "deepslate",        "pickaxe", False),
    ("deepslate_brick",           "minecraft:deepslate_bricks",         3.5, True,  "deepslate_bricks", "pickaxe", False),
    ("deepslate_tile",            "minecraft:deepslate_tiles",          3.5, True,  "deepslate_bricks", "pickaxe", False),
    ("tuff",                      "minecraft:tuff",                     1.5, True,  "tuff",             "pickaxe", False),
    ("polished_tuff",             "minecraft:polished_tuff",            1.5, True,  "polished_tuff",    "pickaxe", False),
    ("tuff_brick",                "minecraft:tuff_bricks",              1.5, True,  "tuff_bricks",      "pickaxe", False),
    ("brick",                     "minecraft:brick_block",              2.0, True,  "stone",            "pickaxe", False),
    ("mud_brick",                 "minecraft:mud_bricks",               1.5, True,  "mud_bricks",       "pickaxe", False),
    ("resin_brick",               "minecraft:resin_bricks",             1.5, True,  "resin_brick",      "pickaxe", False),
    # Sandstone & Quartz
    ("sandstone",                 "minecraft:sandstone",                0.8, True,  "stone",            "pickaxe", False),
    ("cut_sandstone",             "minecraft:cut_sandstone",            0.8, True,  "stone",            "pickaxe", False),
    ("smooth_sandstone",          "minecraft:smooth_sandstone",         0.8, True,  "stone",            "pickaxe", False),
    ("red_sandstone",             "minecraft:red_sandstone",            0.8, True,  "stone",            "pickaxe", False),
    ("cut_red_sandstone",         "minecraft:cut_red_sandstone",        0.8, True,  "stone",            "pickaxe", False),
    ("smooth_red_sandstone",      "minecraft:smooth_red_sandstone",     0.8, True,  "stone",            "pickaxe", False),
    ("quartz",                    "minecraft:quartz_block",             0.8, True,  "stone",            "pickaxe", False),
    ("smooth_quartz",             "minecraft:smooth_quartz",            0.8, True,  "stone",            "pickaxe", False),
    # Prismarine, Nether, End, Copper & Glass
    ("prismarine",                "minecraft:prismarine",               1.5, True,  "stone",            "pickaxe", False),
    ("prismarine_brick",          "minecraft:prismarine_bricks",        1.5, True,  "stone",            "pickaxe", False),
    ("dark_prismarine",           "minecraft:dark_prismarine",          1.5, True,  "stone",            "pickaxe", False),
    ("nether_brick",              "minecraft:nether_brick",             2.0, True,  "nether_brick",     "pickaxe", False),
    ("red_nether_brick",          "minecraft:red_nether_brick",         2.0, True,  "nether_brick",     "pickaxe", False),
    ("blackstone",                "minecraft:blackstone",               1.5, True,  "stone",            "pickaxe", False),
    ("polished_blackstone",       "minecraft:polished_blackstone",      2.0, True,  "stone",            "pickaxe", False),
    ("polished_blackstone_brick", "minecraft:polished_blackstone_bricks", 2.0, True, "stone",           "pickaxe", False),
    ("end_stone_brick",           "minecraft:end_bricks",               3.0, True,  "stone",            "pickaxe", False),
    ("purpur",                    "minecraft:purpur_block",             1.5, True,  "stone",            "pickaxe", False),
    ("cut_copper",                "minecraft:cut_copper",               3.0, True,  "copper",           "pickaxe", False),
    ("exposed_cut_copper",        "minecraft:exposed_cut_copper",       3.0, True,  "copper",           "pickaxe", False),
    ("weathered_cut_copper",      "minecraft:weathered_cut_copper",     3.0, True,  "copper",           "pickaxe", False),
    ("oxidized_cut_copper",       "minecraft:oxidized_cut_copper",      3.0, True,  "copper",           "pickaxe", False),
    ("glass",                     "minecraft:glass",                    0.3, False, "glass",            None,      False),
]

# Mini Blocks: (slug, source_block, hardness, rp_sound, stonecutter_allowed, tool_type, flammable, light_emission)
# First matches ALL 57 Wall Slabs in identical 1:1 order, then extends into extra decor/lights/metals/nature!
MINI_BLOCKS = [
    # ── 1:1 Wall Slab Parity: Woods (12) ──
    ("oak_planks",                "minecraft:oak_planks",               1.5,  "wood",             False, "axe",     True,  0),
    ("spruce_planks",             "minecraft:spruce_planks",            1.5,  "wood",             False, "axe",     True,  0),
    ("birch_planks",              "minecraft:birch_planks",             1.5,  "wood",             False, "axe",     True,  0),
    ("jungle_planks",             "minecraft:jungle_planks",            1.5,  "wood",             False, "axe",     True,  0),
    ("acacia_planks",             "minecraft:acacia_planks",            1.5,  "wood",             False, "axe",     True,  0),
    ("dark_oak_planks",           "minecraft:dark_oak_planks",          1.5,  "wood",             False, "axe",     True,  0),
    ("mangrove_planks",           "minecraft:mangrove_planks",          1.5,  "wood",             False, "axe",     True,  0),
    ("cherry_planks",             "minecraft:cherry_planks",            1.5,  "cherry_wood",      False, "axe",     True,  0),
    ("bamboo_planks",             "minecraft:bamboo_planks",            1.5,  "bamboo_wood",      False, "axe",     True,  0),
    ("pale_oak_planks",           "minecraft:pale_oak_planks",          1.5,  "wood",             False, "axe",     True,  0),
    ("crimson_planks",            "minecraft:crimson_planks",           1.5,  "nether_wood",      False, "axe",     False, 0),
    ("warped_planks",             "minecraft:warped_planks",            1.5,  "nether_wood",      False, "axe",     False, 0),
    # ── 1:1 Wall Slab Parity: Stones, Deepslate, Tuff & Bricks (22) ──
    ("stone",                     "minecraft:stone",                    1.5,  "stone",            True,  "pickaxe", False, 0),
    ("smooth_stone",              "minecraft:smooth_stone",             2.0,  "stone",            True,  "pickaxe", False, 0),
    ("cobblestone",               "minecraft:cobblestone",              2.0,  "stone",            True,  "pickaxe", False, 0),
    ("mossy_cobblestone",         "minecraft:mossy_cobblestone",        2.0,  "stone",            True,  "pickaxe", False, 0),
    ("stone_bricks",              "minecraft:stone_bricks",             1.5,  "stone",            True,  "pickaxe", False, 0),
    ("mossy_stone_bricks",        "minecraft:mossy_stone_bricks",       1.5,  "stone",            True,  "pickaxe", False, 0),
    ("granite",                   "minecraft:granite",                  1.5,  "stone",            True,  "pickaxe", False, 0),
    ("polished_granite",          "minecraft:polished_granite",         1.5,  "stone",            True,  "pickaxe", False, 0),
    ("diorite",                   "minecraft:diorite",                  1.5,  "stone",            True,  "pickaxe", False, 0),
    ("polished_diorite",          "minecraft:polished_diorite",         1.5,  "stone",            True,  "pickaxe", False, 0),
    ("andesite",                  "minecraft:andesite",                 1.5,  "stone",            True,  "pickaxe", False, 0),
    ("polished_andesite",         "minecraft:polished_andesite",        1.5,  "stone",            True,  "pickaxe", False, 0),
    ("cobbled_deepslate",         "minecraft:cobbled_deepslate",        3.5,  "deepslate",        True,  "pickaxe", False, 0),
    ("polished_deepslate",        "minecraft:polished_deepslate",       3.5,  "deepslate",        True,  "pickaxe", False, 0),
    ("deepslate_bricks",          "minecraft:deepslate_bricks",         3.5,  "deepslate_bricks", True,  "pickaxe", False, 0),
    ("deepslate_tiles",           "minecraft:deepslate_tiles",          3.5,  "deepslate_bricks", True,  "pickaxe", False, 0),
    ("tuff",                      "minecraft:tuff",                     1.5,  "tuff",             True,  "pickaxe", False, 0),
    ("polished_tuff",             "minecraft:polished_tuff",            1.5,  "polished_tuff",    True,  "pickaxe", False, 0),
    ("tuff_bricks",               "minecraft:tuff_bricks",              1.5,  "tuff_bricks",      True,  "pickaxe", False, 0),
    ("brick",                     "minecraft:brick_block",              2.0,  "stone",            True,  "pickaxe", False, 0),
    ("mud_bricks",                "minecraft:mud_bricks",               1.5,  "mud_bricks",       True,  "pickaxe", False, 0),
    ("resin_bricks",              "minecraft:resin_bricks",             1.5,  "resin_brick",      True,  "pickaxe", False, 0),
    # ── 1:1 Wall Slab Parity: Sandstone & Quartz (8) ──
    ("sandstone",                 "minecraft:sandstone",                0.8,  "stone",            True,  "pickaxe", False, 0),
    ("cut_sandstone",             "minecraft:cut_sandstone",            0.8,  "stone",            True,  "pickaxe", False, 0),
    ("smooth_sandstone",          "minecraft:smooth_sandstone",         0.8,  "stone",            True,  "pickaxe", False, 0),
    ("red_sandstone",             "minecraft:red_sandstone",            0.8,  "stone",            True,  "pickaxe", False, 0),
    ("cut_red_sandstone",         "minecraft:cut_red_sandstone",        0.8,  "stone",            True,  "pickaxe", False, 0),
    ("smooth_red_sandstone",      "minecraft:smooth_red_sandstone",     0.8,  "stone",            True,  "pickaxe", False, 0),
    ("quartz_block",              "minecraft:quartz_block",             0.8,  "stone",            True,  "pickaxe", False, 0),
    ("smooth_quartz",             "minecraft:smooth_quartz",            0.8,  "stone",            True,  "pickaxe", False, 0),
    # ── 1:1 Wall Slab Parity: Prismarine, Nether, End, Copper & Glass (15) ──
    ("prismarine",                "minecraft:prismarine",               1.5,  "stone",            True,  "pickaxe", False, 0),
    ("prismarine_bricks",         "minecraft:prismarine_bricks",        1.5,  "stone",            True,  "pickaxe", False, 0),
    ("dark_prismarine",           "minecraft:dark_prismarine",          1.5,  "stone",            True,  "pickaxe", False, 0),
    ("nether_brick",              "minecraft:nether_brick",             2.0,  "nether_brick",     True,  "pickaxe", False, 0),
    ("red_nether_brick",          "minecraft:red_nether_brick",         2.0,  "nether_brick",     True,  "pickaxe", False, 0),
    ("blackstone",                "minecraft:blackstone",               1.5,  "stone",            True,  "pickaxe", False, 0),
    ("polished_blackstone",       "minecraft:polished_blackstone",      2.0,  "stone",            True,  "pickaxe", False, 0),
    ("polished_blackstone_bricks","minecraft:polished_blackstone_bricks", 2.0, "stone",           True,  "pickaxe", False, 0),
    ("end_stone_brick",           "minecraft:end_bricks",               3.0,  "stone",            True,  "pickaxe", False, 0),
    ("purpur_block",              "minecraft:purpur_block",             1.5,  "stone",            True,  "pickaxe", False, 0),
    ("cut_copper",                "minecraft:cut_copper",               3.0,  "copper",           True,  "pickaxe", False, 0),
    ("exposed_cut_copper",        "minecraft:exposed_cut_copper",       3.0,  "copper",           True,  "pickaxe", False, 0),
    ("weathered_cut_copper",      "minecraft:weathered_cut_copper",     3.0,  "copper",           True,  "pickaxe", False, 0),
    ("oxidized_cut_copper",       "minecraft:oxidized_cut_copper",      3.0,  "copper",           True,  "pickaxe", False, 0),
    ("glass",                     "minecraft:glass",                    0.3,  "glass",            False, None,      False, 0),
    # ── Extended Territory: Decor, Lights, Metals & Nature (14) ──
    ("obsidian",                  "minecraft:obsidian",                 10.0, "stone",            False, "pickaxe", False, 0),
    ("bookshelf",                 "minecraft:bookshelf",                1.5,  "wood",             False, "axe",     True,  0),
    ("glowstone",                 "minecraft:glowstone",                0.3,  "glass",            False, None,      False, 15),
    ("sea_lantern",               "minecraft:sea_lantern",              0.3,  "glass",            False, None,      False, 15),
    ("iron_block",                "minecraft:iron_block",               5.0,  "iron",             True,  "pickaxe", False, 0),
    ("gold_block",                "minecraft:gold_block",               3.0,  "metal",            True,  "pickaxe", False, 0),
    ("diamond_block",             "minecraft:diamond_block",            5.0,  "metal",            True,  "pickaxe", False, 0),
    ("emerald_block",             "minecraft:emerald_block",            5.0,  "metal",            True,  "pickaxe", False, 0),
    ("copper_block",              "minecraft:copper_block",             3.0,  "copper",           True,  "pickaxe", False, 0),
    ("exposed_copper",            "minecraft:exposed_copper",           3.0,  "copper",           True,  "pickaxe", False, 0),
    ("weathered_copper",          "minecraft:weathered_copper",         3.0,  "copper",           True,  "pickaxe", False, 0),
    ("oxidized_copper",           "minecraft:oxidized_copper",          3.0,  "copper",           True,  "pickaxe", False, 0),
    ("amethyst_block",            "minecraft:amethyst_block",           1.5,  "amethyst_block",   True,  "pickaxe", False, 0),
    ("dirt",                      "minecraft:dirt",                     0.5,  "gravel",           False, "shovel",  False, 0),
    ("grass_block",               "minecraft:grass_block",              0.6,  "grass",            False, "shovel",  False, 0),
    ("moss_block",                "minecraft:moss_block",               0.1,  "moss_block",       False, "hoe",     False, 0),
    ("sand",                      "minecraft:sand",                     0.5,  "sand",             False, "shovel",  False, 0),
]

# ── Colored families (16 dye colors): Concrete, Wool, Stained Glass ──
# Vanilla 1.26.70 has concrete & wool slabs/stairs (verified in bedrock-samples v1.26.70.3), so these link to
# vanilla slabs and stairs like the stone families. Stained glass has none (custom 6/8 "six" + no vanilla slab).
DYE_COLORS = ["white", "orange", "magenta", "light_blue", "yellow", "lime", "pink", "gray",
              "light_gray", "cyan", "purple", "blue", "brown", "green", "red", "black"]
DYE_TEXTURE_NAME = {c: ("silver" if c == "light_gray" else c) for c in DYE_COLORS}
DYE_DISPLAY = {c: c.replace("_", " ").title() for c in DYE_COLORS}
# Vanilla map colors copied from the 1.26.70 concrete/wool slab definitions.
CONCRETE_MAP_COLORS = {
    "white": "#FFFFFF", "orange": "#D87F33", "magenta": "#B24CD8", "light_blue": "#6699D8",
    "yellow": "#E5E533", "lime": "#7FCC19", "pink": "#F27FA5", "gray": "#4C4C4C",
    "light_gray": "#999999", "cyan": "#4C7F99", "purple": "#995ACD", "blue": "#334CB2",
    "brown": "#664C33", "green": "#667F33", "red": "#993333", "black": "#191919",
}
WOOL_MAP_COLORS = {
    "white": "#E9ECEC", "orange": "#F9801D", "magenta": "#C74EBD", "light_blue": "#3AB3DA",
    "yellow": "#FED83D", "lime": "#80C71F", "pink": "#F38BAA", "gray": "#474F52",
    "light_gray": "#9D9D97", "cyan": "#169C9C", "purple": "#8932B8", "blue": "#2E388D",
    "brown": "#835432", "green": "#5E7C16", "red": "#A02722", "black": "#1D1D21",
}
WOOL_SLUGS = {f"{c}_wool" for c in DYE_COLORS}
STAINED_GLASS_SLUGS = {f"{c}_stained_glass" for c in DYE_COLORS}

for _c in DYE_COLORS:
    WALL_SLABS.append((f"{_c}_concrete", f"minecraft:{_c}_concrete", 1.8, True, "stone", "pickaxe", False))
    MINI_BLOCKS.append((f"{_c}_concrete", f"minecraft:{_c}_concrete", 1.8, "stone", True, "pickaxe", False, 0))
for _c in DYE_COLORS:
    WALL_SLABS.append((f"{_c}_wool", f"minecraft:{_c}_wool", 0.8, False, "cloth", "shears", False))
    MINI_BLOCKS.append((f"{_c}_wool", f"minecraft:{_c}_wool", 0.8, "cloth", False, "shears", False, 0))
for _c in DYE_COLORS:
    WALL_SLABS.append((f"{_c}_stained_glass", f"minecraft:{_c}_stained_glass", 0.3, False, "glass", None, False))
    MINI_BLOCKS.append((f"{_c}_stained_glass", f"minecraft:{_c}_stained_glass", 0.3, "glass", False, None, False, 0))


# ── More vanilla 1.26.70 families (data-driven blocks verified in bedrock-samples v1.26.70.3) ──
# (wall slab slug, mini slug, source, hardness, stonecut, sound, tool, flammable, texture, map color, vanilla slab, stairs)
EXTRA_FAMILIES = [
    ("calcite",                 "calcite",                 "minecraft:calcite",                 0.75, True,  "calcite",     "pickaxe", False,
     "textures/blocks/calcite",                 "#d1b1a1", "minecraft:calcite_slab",                 "minecraft:calcite_stairs"),
    ("polished_calcite",        "polished_calcite",        "minecraft:polished_calcite",        0.75, True,  "calcite",     "pickaxe", False,
     "textures/blocks/polished_calcite",        "#d1b1a1", "minecraft:polished_calcite_slab",        "minecraft:polished_calcite_stairs"),
    ("polished_calcite_brick",  "polished_calcite_bricks", "minecraft:polished_calcite_bricks", 0.75, True,  "calcite",     "pickaxe", False,
     "textures/blocks/polished_calcite_bricks", "#d1b1a1", "minecraft:polished_calcite_brick_slab",  "minecraft:polished_calcite_brick_stairs"),
    ("packed_ice_brick",        "packed_ice_bricks",       "minecraft:packed_ice_bricks",       0.5,  True,  "glass",       "pickaxe", False,
     "textures/blocks/packed_ice_bricks",       "#a0a0ff", "minecraft:packed_ice_brick_slab",        "minecraft:packed_ice_brick_stairs"),
    ("snow_brick",              "snow_bricks",             "minecraft:snow_bricks",             0.5,  False, "snow",        "shovel",  False,
     "textures/blocks/snow_bricks",             "#ffffff", "minecraft:snow_brick_slab",              "minecraft:snow_brick_stairs"),
    ("bamboo_mosaic",           "bamboo_mosaic",           "minecraft:bamboo_mosaic",           1.5,  False, "bamboo_wood", "axe",     True,
     "textures/blocks/bamboo_mosaic",           "#e5e533", "minecraft:bamboo_mosaic_slab",           "minecraft:bamboo_mosaic_stairs"),
    ("tinted_glass",            "tinted_glass",            "minecraft:tinted_glass",            0.3,  False, "glass",       None,      False,
     "textures/blocks/tinted_glass",            "#4c4c4c", None,                                     None),
]
EXTRA_TEXTURES = {}
EXTRA_MAP_COLORS = {}
EXTRA_VANILLA_SLABS = {}
EXTRA_STAIRS = {}
EXTRA_NAMES = {
    "calcite": "Calcite", "polished_calcite": "Polished Calcite", "polished_calcite_brick": "Polished Calcite Brick",
    "polished_calcite_bricks": "Polished Calcite Bricks", "packed_ice_brick": "Packed Ice Brick",
    "packed_ice_bricks": "Packed Ice Bricks", "snow_brick": "Snow Brick", "snow_bricks": "Snow Bricks",
    "bamboo_mosaic": "Bamboo Mosaic", "tinted_glass": "Tinted Glass",
}
for (_ws, _ms, _src, _h, _cut, _snd, _tool, _fl, _tex, _col, _vslab, _stairs) in EXTRA_FAMILIES:
    WALL_SLABS.append((_ws, _src, _h, _cut, _snd, _tool, _fl))
    MINI_BLOCKS.append((_ms, _src, _h, _snd, _cut, _tool, _fl, 0))
    EXTRA_TEXTURES[_ws] = EXTRA_TEXTURES[_ms] = _tex
    EXTRA_MAP_COLORS[_ws] = EXTRA_MAP_COLORS[_ms] = _col
    EXTRA_VANILLA_SLABS[_ws] = _vslab
    if _stairs:
        EXTRA_STAIRS[_ms] = _stairs

# Falling Mini Blocks (mini only): Gravel + 16 Concrete Powders. Powder hardens into Mini Concrete in water.
FALLING_EXTRA = [("gravel", "minecraft:gravel", 0.6, "gravel", "textures/blocks/gravel", "#707070")]
for _c in DYE_COLORS:
    FALLING_EXTRA.append((f"{_c}_concrete_powder", f"minecraft:{_c}_concrete_powder", 0.5, "sand",
                          f"textures/blocks/concrete_powder_{DYE_TEXTURE_NAME[_c]}", CONCRETE_MAP_COLORS[_c]))
    EXTRA_NAMES[f"{_c}_concrete_powder"] = f"{DYE_DISPLAY[_c]} Concrete Powder"
EXTRA_NAMES["gravel"] = "Gravel"
for (_ms, _src, _h, _snd, _tex, _col) in FALLING_EXTRA:
    MINI_BLOCKS.append((_ms, _src, _h, _snd, False, "shovel", False, 0))
    EXTRA_TEXTURES[_ms] = _tex
    EXTRA_MAP_COLORS[_ms] = _col
FALLING_MINI_SLUGS = {"sand"} | {m for m, *_ in FALLING_EXTRA}

# Light sources, ice & magma (mini only). (slug, source, hardness, sound, tool, light, texture(s), map color)
LIGHT_ICE_EXTRA = [
    ("shroomlight",           "minecraft:shroomlight",           1.0, "shroomlight", "hoe",     15, "textures/blocks/shroomlight", "#993333"),
    ("ochre_froglight",       "minecraft:ochre_froglight",       0.3, "froglight",   None,      15, None, "#f7e9a3"),
    ("verdant_froglight",     "minecraft:verdant_froglight",     0.3, "froglight",   None,      15, None, "#7fa796"),
    ("pearlescent_froglight", "minecraft:pearlescent_froglight", 0.3, "froglight",   None,      15, None, "#f27fa5"),
    ("magma_block",           "minecraft:magma",                 0.5, "stone",       "pickaxe",  3, "textures/blocks/magma", "#993333"),
    ("packed_ice",            "minecraft:packed_ice",            0.5, "glass",       "pickaxe",  0, "textures/blocks/ice_packed", "#a0a0ff"),
    ("blue_ice",              "minecraft:blue_ice",              2.8, "glass",       "pickaxe",  0, "textures/blocks/blue_ice", "#a0a0ff"),
]
FROGLIGHT_SLUGS = {"ochre_froglight", "verdant_froglight", "pearlescent_froglight"}
LIGHT_SLUGS = {"glowstone", "sea_lantern", "shroomlight", "magma_block"} | FROGLIGHT_SLUGS
# minecraft:friction (MS Learn: default 0.4, ice 0.02). Blue ice is slipperier than packed ice in vanilla.
FRICTION = {"packed_ice": 0.02, "blue_ice": 0.01}
EXTRA_NAMES.update({
    "shroomlight": "Shroomlight", "ochre_froglight": "Ochre Froglight", "verdant_froglight": "Verdant Froglight",
    "pearlescent_froglight": "Pearlescent Froglight", "magma_block": "Magma Block", "packed_ice": "Packed Ice",
    "blue_ice": "Blue Ice",
})
for (_ms, _src, _h, _snd, _tool, _light, _tex, _col) in LIGHT_ICE_EXTRA:
    MINI_BLOCKS.append((_ms, _src, _h, _snd, False, _tool, False, _light))
    if _tex:
        EXTRA_TEXTURES[_ms] = _tex
    EXTRA_MAP_COLORS[_ms] = _col
for _f in sorted(FROGLIGHT_SLUGS):
    EXTRA_TEXTURES[f"{_f}_side"] = f"textures/blocks/{_f}_side"
    EXTRA_TEXTURES[f"{_f}_top"] = f"textures/blocks/{_f}_top"

# Cubes per Mini Block shape (mirrors SHAPE_COUNT in main.js; the validator checks the shape list).
MINI_SHAPE_COUNT = {
    "single": 1, "octant": 1, "pillar": 2, "corner_pillar": 2, "beam_x": 2, "beam_z": 2, "beam_edge": 2,
    "corner": 3, "step_x": 3, "step_z": 3, "step_edge": 3, "slab_half": 4, "five": 5, "six": 6, "seven": 7,
}


def scaled_light(base, cubes):
    """A single cube glows a bit dimmer than a full block; light grows with the number of cubes."""
    return max(1, min(base, round(base * (0.55 + 0.45 * cubes / 8))))
TINTED_GLASS_SLUGS = {"tinted_glass"}


def is_glass_slug(slug):
    return slug == "glass" or slug in STAINED_GLASS_SLUGS or slug in TINTED_GLASS_SLUGS


# Verified vanilla Bedrock RP texture paths from Mojang/bedrock-samples v1.26.70.3.
# Every path resolves cleanly from the built-in vanilla pack (and respects user texture packs!).
TEXTURE_ENTRIES = {
    # Woods
    "oak":                  "textures/blocks/planks_oak",
    "spruce":               "textures/blocks/planks_spruce",
    "birch":                "textures/blocks/planks_birch",
    "jungle":               "textures/blocks/planks_jungle",
    "acacia":               "textures/blocks/planks_acacia",
    "dark_oak":             "textures/blocks/planks_big_oak",
    "mangrove":             "textures/blocks/mangrove_planks",
    "cherry":               "textures/blocks/cherry_planks",
    "bamboo":               "textures/blocks/bamboo_planks",
    "pale_oak":             "textures/blocks/pale_oak_planks",
    "crimson":              "textures/blocks/huge_fungus/crimson_planks",
    "warped":               "textures/blocks/huge_fungus/warped_planks",
    # Stones & Bricks
    "stone":                "textures/blocks/stone",
    "smooth_stone_top":     "textures/blocks/stone_slab_top",
    "smooth_stone_side":    "textures/blocks/stone_slab_side",
    "cobblestone":          "textures/blocks/cobblestone",
    "mossy_cobblestone":    "textures/blocks/cobblestone_mossy",
    "stone_brick":          "textures/blocks/stonebrick",
    "mossy_stone_brick":    "textures/blocks/stonebrick_mossy",
    "granite":              "textures/blocks/stone_granite",
    "polished_granite":     "textures/blocks/stone_granite_smooth",
    "diorite":              "textures/blocks/stone_diorite",
    "polished_diorite":     "textures/blocks/stone_diorite_smooth",
    "andesite":             "textures/blocks/stone_andesite",
    "polished_andesite":    "textures/blocks/stone_andesite_smooth",
    "deepslate":                  "textures/blocks/deepslate/cobbled_deepslate",
    "polished_deepslate":         "textures/blocks/deepslate/polished_deepslate",
    "deepslate_brick":            "textures/blocks/deepslate/deepslate_bricks",
    "deepslate_tile":             "textures/blocks/deepslate/deepslate_tiles",
    "tuff":                       "textures/blocks/tuff",
    "polished_tuff":              "textures/blocks/polished_tuff",
    "tuff_brick":                 "textures/blocks/tuff_bricks",
    "brick":                      "textures/blocks/brick",
    "mud_brick":                  "textures/blocks/mud_bricks",
    "resin_brick":                "textures/blocks/resin_bricks",
    "obsidian":                   "textures/blocks/obsidian",
    # Sandstone & Quartz
    "sandstone_top":              "textures/blocks/sandstone_top",
    "sandstone_side":             "textures/blocks/sandstone_normal",
    "sandstone_bottom":           "textures/blocks/sandstone_bottom",
    "cut_sandstone":              "textures/blocks/sandstone_smooth",
    "red_sandstone_top":          "textures/blocks/red_sandstone_top",
    "red_sandstone_side":         "textures/blocks/red_sandstone_normal",
    "red_sandstone_bottom":       "textures/blocks/red_sandstone_bottom",
    "cut_red_sandstone":          "textures/blocks/red_sandstone_smooth",
    "quartz_top":                 "textures/blocks/quartz_block_top",
    "quartz_side":                "textures/blocks/quartz_block_side",
    "quartz_bottom":              "textures/blocks/quartz_block_bottom",
    # Prismarine, Nether, End, Copper, Glass
    "prismarine":                 "textures/blocks/prismarine_rough",
    "prismarine_brick":           "textures/blocks/prismarine_bricks",
    "dark_prismarine":            "textures/blocks/prismarine_dark",
    "nether_brick":               "textures/blocks/nether_brick",
    "red_nether_brick":           "textures/blocks/red_nether_brick",
    "blackstone":                 "textures/blocks/blackstone",
    "polished_blackstone":        "textures/blocks/polished_blackstone",
    "polished_blackstone_brick":  "textures/blocks/polished_blackstone_bricks",
    "end_stone_brick":            "textures/blocks/end_bricks",
    "purpur":                     "textures/blocks/purpur_block",
    "cut_copper":                 "textures/blocks/cut_copper",
    "exposed_cut_copper":         "textures/blocks/exposed_cut_copper",
    "weathered_cut_copper":       "textures/blocks/weathered_cut_copper",
    "oxidized_cut_copper":        "textures/blocks/oxidized_cut_copper",
    "glass":                      "textures/blocks/glass",
    # Nature, Lights, Decor, Metals
    "dirt":                 "textures/blocks/dirt",
    "grass_top":            "textures/blocks/grass_top",
    "grass_side":           "textures/blocks/grass_side",
    "grass_carried_top":    "textures/blocks/grass_carried",
    "grass_carried_side":   {"path": "textures/blocks/grass_side", "overlay_color": "#79c05a"},
    "moss_block":           "textures/blocks/moss_block",
    "sand":                 "textures/blocks/sand",
    "glowstone":            "textures/blocks/glowstone",
    "sea_lantern":          "textures/blocks/sea_lantern",
    "bookshelf":            "textures/blocks/bookshelf",
    "iron_block":           "textures/blocks/iron_block",
    "gold_block":           "textures/blocks/gold_block",
    "diamond_block":        "textures/blocks/diamond_block",
    "emerald_block":        "textures/blocks/emerald_block",
    "copper_block":         "textures/blocks/copper_block",
    "exposed_copper":       "textures/blocks/exposed_copper",
    "weathered_copper":     "textures/blocks/weathered_copper",
    "oxidized_copper":      "textures/blocks/oxidized_copper",
    "amethyst_block":       "textures/blocks/amethyst_block",
}
TEXTURE_ENTRIES.update(EXTRA_TEXTURES)
for _c in DYE_COLORS:
    TEXTURE_ENTRIES[f"{_c}_concrete"] = f"textures/blocks/concrete_{DYE_TEXTURE_NAME[_c]}"
    TEXTURE_ENTRIES[f"{_c}_wool"] = f"textures/blocks/wool_colored_{DYE_TEXTURE_NAME[_c]}"
    TEXTURE_ENTRIES[f"{_c}_stained_glass"] = f"textures/blocks/glass_{DYE_TEXTURE_NAME[_c]}"


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")


def clean_generated_dir(dir_path, expected_files):
    if not os.path.isdir(dir_path):
        return
    for fname in os.listdir(dir_path):
        if fname.endswith(".json") and fname not in expected_files:
            os.remove(os.path.join(dir_path, fname))
            print(f"  removed stale {os.path.relpath(os.path.join(dir_path, fname), REPO)}")


# ── 1. Geometries (Explicit Per-Face UVs + Material Instances) ───────────────

def uv_face(u, v, w, h, mat="side"):
    return {"uv": [u, v], "uv_size": [w, h], "material_instance": mat}


def full_cube_uv():
    return {
        "north": uv_face(0, 0, 16, 16, "side"),
        "south": uv_face(0, 0, 16, 16, "side"),
        "east":  uv_face(0, 0, 16, 16, "side"),
        "west":  uv_face(0, 0, 16, 16, "side"),
        "up":    uv_face(0, 0, 16, 16, "up"),
        "down":  uv_face(0, 0, 16, 16, "down"),
    }


def make_geo_doc(identifier, cubes, bounds=(1, 1, 0), item_display_transforms=None):
    geo_entry = {
        "description": {
            "identifier": identifier,
            "texture_width": 16,
            "texture_height": 16,
            "visible_bounds_width": bounds[0],
            "visible_bounds_height": bounds[1],
            "visible_bounds_offset": [0, bounds[2], 0],
        },
        "bones": [{
            "name": "bb_main",
            "pivot": [0, 0, 0],
            "cubes": cubes,
        }],
    }
    if item_display_transforms:
        geo_entry["item_display_transforms"] = item_display_transforms
    return {
        "format_version": GEO_FORMAT,
        "minecraft:geometry": [geo_entry],
    }


MINI_ICON_DISPLAY = {
    "gui": {
        "fit_to_frame": False,
        "rotation": [30.0, 225.0, 0.0],
        "translation": [0.0, 0.0, 0.0],
        "scale": [0.625, 0.625, 0.625],
    },
    "firstperson_righthand": {
        "rotation": [0.0, 45.0, 0.0],
        "translation": [0.0, 1.5, 0.0],
        "scale": [0.38, 0.38, 0.38],
    },
    "firstperson_lefthand": {
        "rotation": [0.0, 225.0, 0.0],
        "translation": [0.0, 1.5, 0.0],
        "scale": [0.38, 0.38, 0.38],
    },
    "thirdperson_righthand": {
        "rotation": [75.0, 45.0, 0.0],
        "translation": [0.0, 2.25, 0.0],
        "scale": [0.35, 0.35, 0.35],
    },
    "thirdperson_lefthand": {
        "rotation": [75.0, 45.0, 0.0],
        "translation": [0.0, 2.25, 0.0],
        "scale": [0.35, 0.35, 0.35],
    },
    "ground": {
        "rotation": [0.0, 0.0, 0.0],
        "translation": [0.0, 2.25, 0.0],
        "scale": [0.22, 0.22, 0.22],
    },
    "fixed": {
        "rotation": [0.0, 0.0, 0.0],
        "translation": [0.0, 0.0, 0.0],
        "scale": [0.48, 0.48, 0.48],
    },
}

WALL_SLAB_ICON_DISPLAY = {
    "gui": {
        "fit_to_frame": False,
        "rotation": [30.0, 225.0, 0.0],
        "translation": [0.0, 0.0, 0.0],
        "scale": [0.625, 0.625, 0.625],
    },
    "firstperson_righthand": {
        "rotation": [0.0, 45.0, 0.0],
        "translation": [0.0, 0.0, 0.0],
        "scale": [0.4, 0.4, 0.4],
    },
    "firstperson_lefthand": {
        "rotation": [0.0, 225.0, 0.0],
        "translation": [0.0, 0.0, 0.0],
        "scale": [0.4, 0.4, 0.4],
    },
    "thirdperson_righthand": {
        "rotation": [75.0, 45.0, 0.0],
        "translation": [0.0, 2.5, 0.0],
        "scale": [0.375, 0.375, 0.375],
    },
    "thirdperson_lefthand": {
        "rotation": [75.0, 45.0, 0.0],
        "translation": [0.0, 2.5, 0.0],
        "scale": [0.375, 0.375, 0.375],
    },
    "ground": {
        "rotation": [0.0, 0.0, 0.0],
        "translation": [0.0, 3.0, 0.0],
        "scale": [0.25, 0.25, 0.25],
    },
    "fixed": {
        "rotation": [0.0, 0.0, 0.0],
        "translation": [0.0, 0.0, 0.0],
        "scale": [0.5, 0.5, 0.5],
    },
}


def wall_slab_uv():
    return {
        "north": uv_face(0, 0, 16, 16, "side"),
        "south": uv_face(0, 0, 16, 16, "side"),
        "east":  uv_face(8, 0,  8, 16, "side"),
        "west":  uv_face(0, 0,  8, 16, "side"),
        "up":    uv_face(0, 0, 16,  8, "up"),
        "down":  uv_face(0, 0, 16,  8, "down"),
    }


def slab_uv(is_top=False):
    v = 0 if is_top else 8
    return {
        "north": uv_face(0, v, 16, 8, "side"),
        "south": uv_face(0, v, 16, 8, "side"),
        "east":  uv_face(0, v, 16, 8, "side"),
        "west":  uv_face(0, v, 16, 8, "side"),
        "up":    uv_face(0, 0, 16, 16, "up"),
        "down":  uv_face(0, 0, 16, 16, "down"),
    }


def quarter_uv(north=True, south=True, east=True, west=True, up=True, down=True, u_x=0, v_z=0):
    """Per-face UVs for an 8x16x8 vertical quarter-column; omitting internal faces eliminates glass seams."""
    faces = {}
    if north: faces["north"] = uv_face(u_x, 0, 8, 16, "side")
    if south: faces["south"] = uv_face(u_x, 0, 8, 16, "side")
    if east:  faces["east"]  = uv_face(v_z, 0, 8, 16, "side")
    if west:  faces["west"]  = uv_face(v_z, 0, 8, 16, "side")
    if up:    faces["up"]    = uv_face(u_x, v_z, 8, 8, "up")
    if down:  faces["down"]  = uv_face(u_x, v_z, 8, 8, "down")
    return faces


def geo_box_to_collision_box(origin, size):
    """Convert a Bedrock .geo.json / selection_box (origin, size) where +X=West, -X=East, -Z=North, +Z=South
    into a Bedrock 1.26.70 minecraft:collision_box {min, max} on [0..16, 0..24, 0..16] where 0=West, 16=East.
    """
    ox, oy, oz = origin
    sx, sy, sz = size
    return {
        "min": [8 - (ox + sx), oy, oz + 8],
        "max": [8 - ox, oy + sy, oz + sz + 8],
    }


def make_multi_cube_geo(identifier, origins, cube_size=8, bounds=(2, 2, 0.5)):
    """Build a multi-cube mini-block geometry with shared interior touching faces culled
    (eliminates internal glass seams & Z-fighting in Bedrock).
    Bedrock .geo.json axes: +X = West, -X = East, +Y = Up, -Y = Down, +Z = South, -Z = North.
    """
    occ = {tuple(o) for o in origins}
    cubes = []
    for ox, oy, oz in origins:
        faces = {}
        if (ox, oy, oz - cube_size) not in occ:
            faces["north"] = uv_face(0, 0, 16, 16, "side")
        if (ox, oy, oz + cube_size) not in occ:
            faces["south"] = uv_face(0, 0, 16, 16, "side")
        if (ox - cube_size, oy, oz) not in occ:
            faces["east"] = uv_face(0, 0, 16, 16, "side")
        if (ox + cube_size, oy, oz) not in occ:
            faces["west"] = uv_face(0, 0, 16, 16, "side")
        if (ox, oy + cube_size, oz) not in occ:
            faces["up"] = uv_face(0, 0, 16, 16, "up")
        if (ox, oy - cube_size, oz) not in occ:
            faces["down"] = uv_face(0, 0, 16, 16, "down")
        cubes.append({"origin": [ox, oy, oz], "size": [cube_size, cube_size, cube_size], "uv": faces})
    return make_geo_doc(identifier, cubes, bounds=bounds)


GEOMETRIES = {
    # Wall slab: North half (z = -8..0); rotated by minecraft:transformation for W/S/E!
    "wall_slab.geo.json": make_geo_doc(
        "geometry.wall_slab",
        [{"origin": [-8, 0, -8], "size": [16, 16, 8], "uv": wall_slab_uv()}],
        bounds=(2, 2, 0.5),
    ),
    # Auto-connecting Wall Slab Outer Corners (1/4 vertical corner posts)
    # Note: In Bedrock .geo.json, +X is West (left of North) and -X is East (right of North)!
    "wall_slab_outer_left.geo.json": make_geo_doc(
        "geometry.wall_slab_outer_left",
        [{"origin": [0, 0, -8], "size": [8, 16, 8], "uv": quarter_uv(u_x=0, v_z=0)}],
        bounds=(2, 2, 0.5),
    ),
    "wall_slab_outer_right.geo.json": make_geo_doc(
        "geometry.wall_slab_outer_right",
        [{"origin": [-8, 0, -8], "size": [8, 16, 8], "uv": quarter_uv(u_x=8, v_z=0)}],
        bounds=(2, 2, 0.5),
    ),
    # Auto-connecting Wall Slab Inner Corners (3/4 L-shaped wall with ZERO internal faces for clean glass!)
    # inner_left = North back + West-South leg (+X = West, -X = East):
    "wall_slab_inner_left.geo.json": make_geo_doc(
        "geometry.wall_slab_inner_left",
        [
            {"origin": [ 0, 0, -8], "size": [8, 16, 8], "uv": quarter_uv(east=False, south=False, u_x=0, v_z=0)},
            {"origin": [-8, 0, -8], "size": [8, 16, 8], "uv": quarter_uv(west=False, u_x=8, v_z=0)},
            {"origin": [ 0, 0,  0], "size": [8, 16, 8], "uv": quarter_uv(north=False, u_x=0, v_z=8)},
        ],
        bounds=(2, 2, 0.5),
    ),
    # inner_right = North back + East-South leg (-X = East):
    "wall_slab_inner_right.geo.json": make_geo_doc(
        "geometry.wall_slab_inner_right",
        [
            {"origin": [-8, 0, -8], "size": [8, 16, 8], "uv": quarter_uv(west=False, south=False, u_x=8, v_z=0)},
            {"origin": [ 0, 0, -8], "size": [8, 16, 8], "uv": quarter_uv(east=False, u_x=0, v_z=0)},
            {"origin": [-8, 0,  0], "size": [8, 16, 8], "uv": quarter_uv(north=False, u_x=8, v_z=8)},
        ],
        bounds=(2, 2, 0.5),
    ),
    # Centered wall slab icon for inventory/hotbar/creative UI via minecraft:item_visual (true half-block proportions!)
    "wall_slab_icon.geo.json": make_geo_doc(
        "geometry.wall_slab_icon",
        [{"origin": [-8, 0, -4], "size": [16, 16, 8], "uv": wall_slab_uv()}],
        bounds=(2, 2, 0.5),
        item_display_transforms=WALL_SLAB_ICON_DISPLAY,
    ),
    # True 1/2-scale Mini Block icon for inventory/hotbar/hand via item_display_transforms (fit_to_frame: false!)
    "mini_block_icon.geo.json": make_geo_doc(
        "geometry.mini_block_icon",
        [{"origin": [-4, 4, -4], "size": [8, 8, 8], "uv": full_cube_uv()}],
        bounds=(1, 1, 0.5),
        item_display_transforms=MINI_ICON_DISPLAY,
    ),
    # Floor / ceiling slab
    "slab.geo.json": make_geo_doc(
        "geometry.slab",
        [{"origin": [-8, 0, -8], "size": [16, 8, 16], "uv": slab_uv(False)}],
        bounds=(2, 1.5, 0.25),
    ),
    "slab_top.geo.json": make_geo_doc(
        "geometry.slab_top",
        [{"origin": [-8, 8, -8], "size": [16, 8, 16], "uv": slab_uv(True)}],
        bounds=(2, 1.5, 0.75),
    ),
    # Mini blocks: Single (floor, ceiling, wall bottom, wall top)
    "mini_block_single.geo.json": make_geo_doc(
        "geometry.mini_block_single",
        [{"origin": [-4, 0, -4], "size": [8, 8, 8], "uv": full_cube_uv()}],
        bounds=(1, 1, 0.25),
    ),
    "mini_block_ceiling.geo.json": make_geo_doc(
        "geometry.mini_block_ceiling",
        [{"origin": [-4, 8, -4], "size": [8, 8, 8], "uv": full_cube_uv()}],
        bounds=(1, 1, 0.75),
    ),
    "mini_block_wall_bottom.geo.json": make_geo_doc(
        "geometry.mini_block_wall_bottom",
        [{"origin": [-4, 0, -8], "size": [8, 8, 8], "uv": full_cube_uv()}],
        bounds=(1, 1, 0.25),
    ),
    "mini_block_wall_top.geo.json": make_geo_doc(
        "geometry.mini_block_wall_top",
        [{"origin": [-4, 8, -8], "size": [8, 8, 8], "uv": full_cube_uv()}],
        bounds=(1, 1, 0.75),
    ),
    # Mini blocks: 8-Corner Octant (NW bottom/top; rotated by minecraft:cardinal_direction for all 8 corners!)
    "mini_block_corner_bottom.geo.json": make_geo_doc(
        "geometry.mini_block_corner_bottom",
        [{"origin": [0, 0, -8], "size": [8, 8, 8], "uv": full_cube_uv()}],
        bounds=(1, 1, 0.25),
    ),
    "mini_block_corner_top.geo.json": make_geo_doc(
        "geometry.mini_block_corner_top",
        [{"origin": [0, 8, -8], "size": [8, 8, 8], "uv": full_cube_uv()}],
        bounds=(1, 1, 0.75),
    ),
    # Mini blocks: Vertical Pillar (2 stacked 8x8x8 cubes — centered, flush against wall, or flush in corner!)
    "mini_block_pillar.geo.json": make_multi_cube_geo(
        "geometry.mini_block_pillar",
        [(-4, 0, -4), (-4, 8, -4)],
        bounds=(1, 2, 0.5),
    ),
    "mini_block_pillar_wall.geo.json": make_multi_cube_geo(
        "geometry.mini_block_pillar_wall",
        [(-4, 0, -8), (-4, 8, -8)],
        bounds=(1, 2, 0.5),
    ),
    "mini_block_corner_pillar.geo.json": make_multi_cube_geo(
        "geometry.mini_block_corner_pillar",
        [(0, 0, -8), (0, 8, -8)],
        bounds=(1, 2, 0.5),
    ),
    # Mini blocks: Horizontal Beam (2 cubes side-by-side — centered or flush along outer edge!)
    "mini_block_double_bottom.geo.json": make_multi_cube_geo(
        "geometry.mini_block_double_bottom",
        [(0, 0, -4), (-8, 0, -4)],
        bounds=(2, 1, 0.25),
    ),
    "mini_block_double_top.geo.json": make_multi_cube_geo(
        "geometry.mini_block_double_top",
        [(0, 8, -4), (-8, 8, -4)],
        bounds=(2, 1, 0.75),
    ),
    "mini_block_edge_bottom.geo.json": make_multi_cube_geo(
        "geometry.mini_block_edge_bottom",
        [(0, 0, -8), (-8, 0, -8)],
        bounds=(2, 1, 0.25),
    ),
    "mini_block_edge_top.geo.json": make_multi_cube_geo(
        "geometry.mini_block_edge_top",
        [(0, 8, -8), (-8, 8, -8)],
        bounds=(2, 1, 0.75),
    ),
    # Mini blocks: Flat L-Corner (3 cubes on floor/ceiling: North bar + West-South leg)
    "mini_block_triple_bottom.geo.json": make_multi_cube_geo(
        "geometry.mini_block_triple_bottom",
        [(0, 0, -8), (-8, 0, -8), (0, 0, 0)],
        bounds=(2, 1, 0.25),
    ),
    "mini_block_triple_top.geo.json": make_multi_cube_geo(
        "geometry.mini_block_triple_top",
        [(0, 8, -8), (-8, 8, -8), (0, 8, 0)],
        bounds=(2, 1, 0.75),
    ),
    # Mini blocks: Vertical Step / Bracket (3 cubes — centered or flush along outer wall edge!)
    "mini_block_step_bottom.geo.json": make_multi_cube_geo(
        "geometry.mini_block_step_bottom",
        [(0, 0, -4), (-8, 0, -4), (0, 8, -4)],
        bounds=(2, 2, 0.5),
    ),
    "mini_block_step_top.geo.json": make_multi_cube_geo(
        "geometry.mini_block_step_top",
        [(0, 8, -4), (-8, 8, -4), (0, 0, -4)],
        bounds=(2, 2, 0.5),
    ),
    "mini_block_edge_step_bottom.geo.json": make_multi_cube_geo(
        "geometry.mini_block_edge_step_bottom",
        [(0, 0, -8), (-8, 0, -8), (0, 8, -8)],
        bounds=(2, 2, 0.5),
    ),
    "mini_block_edge_step_top.geo.json": make_multi_cube_geo(
        "geometry.mini_block_edge_step_top",
        [(0, 8, -8), (-8, 8, -8), (0, 0, -8)],
        bounds=(2, 2, 0.5),
    ),
    # Mini blocks: 4/8 Horizontal Half-Block (4 cubes filling bottom or top layer, zero internal seams)
    "mini_block_slab_bottom.geo.json": make_multi_cube_geo(
        "geometry.mini_block_slab_bottom",
        [(0, 0, -8), (-8, 0, -8), (0, 0, 0), (-8, 0, 0)],
        bounds=(2, 1, 0.25),
    ),
    "mini_block_slab_top.geo.json": make_multi_cube_geo(
        "geometry.mini_block_slab_top",
        [(0, 8, -8), (-8, 8, -8), (0, 8, 0), (-8, 8, 0)],
        bounds=(2, 1, 0.75),
    ),
    # Mini blocks: 5/8 Block (full half-layer + 1 West-North cube on upper/lower layer)
    "mini_block_five_bottom.geo.json": make_multi_cube_geo(
        "geometry.mini_block_five_bottom",
        [(0, 0, -8), (-8, 0, -8), (0, 0, 0), (-8, 0, 0), (0, 8, -8)],
        bounds=(2, 2, 0.5),
    ),
    "mini_block_five_top.geo.json": make_multi_cube_geo(
        "geometry.mini_block_five_top",
        [(0, 8, -8), (-8, 8, -8), (0, 8, 0), (-8, 8, 0), (0, 0, -8)],
        bounds=(2, 2, 0.5),
    ),
    # Mini blocks: 6/8 Mini Stair (full half-layer + 2 cubes along North back edge)
    "mini_block_six_bottom.geo.json": make_multi_cube_geo(
        "geometry.mini_block_six_bottom",
        [(0, 0, -8), (-8, 0, -8), (0, 0, 0), (-8, 0, 0), (0, 8, -8), (-8, 8, -8)],
        bounds=(2, 2, 0.5),
    ),
    "mini_block_six_top.geo.json": make_multi_cube_geo(
        "geometry.mini_block_six_top",
        [(0, 8, -8), (-8, 8, -8), (0, 8, 0), (-8, 8, 0), (0, 0, -8), (-8, 0, -8)],
        bounds=(2, 2, 0.5),
    ),
    # Mini blocks: 7/8 Block (7 of 8 octants filled — East-South corner notch open!)
    "mini_block_seven_bottom.geo.json": make_multi_cube_geo(
        "geometry.mini_block_seven_bottom",
        [(0, 0, -8), (-8, 0, -8), (0, 0, 0), (-8, 0, 0), (0, 8, -8), (-8, 8, -8), (0, 8, 0)],
        bounds=(2, 2, 0.5),
    ),
    "mini_block_seven_top.geo.json": make_multi_cube_geo(
        "geometry.mini_block_seven_top",
        [(0, 8, -8), (-8, 8, -8), (0, 8, 0), (-8, 8, 0), (0, 0, -8), (-8, 0, -8), (0, 0, 0)],
        bounds=(2, 2, 0.5),
    ),
}

models_dir = os.path.join(RP, "models/blocks")
clean_generated_dir(models_dir, set(GEOMETRIES.keys()))
for fname, geo_data in GEOMETRIES.items():
    write_json(os.path.join(models_dir, fname), geo_data)
print(f"  wrote {len(GEOMETRIES)} block geometries")


# ── 2. Material Instance Helpers ─────────────────────────────────────────────

def mat_inst(tex_key, render_method="opaque", ao=1.0, face_dimming=True, tint_method=None, alpha_masked_tint=False):
    inst = {
        "texture": f"{TEX_PREFIX}{tex_key}",
        "render_method": render_method,
        "ambient_occlusion": ao,
        "face_dimming": face_dimming,
    }
    if tint_method:
        inst["tint_method"] = tint_method
    if alpha_masked_tint:
        inst["alpha_masked_tint"] = True
    return inst


def wall_slab_materials(slug):
    is_glass = is_glass_slug(slug)
    rm = ("blend" if slug in STAINED_GLASS_SLUGS or slug in TINTED_GLASS_SLUGS else "alpha_test_single_sided") if is_glass else "opaque"
    ao = 0.0 if is_glass else 1.0
    fd = not is_glass

    if slug == "sandstone":
        return {
            "*":    mat_inst("sandstone_side"),
            "side": mat_inst("sandstone_side"),
            "up":   mat_inst("sandstone_top"),
            "down": mat_inst("sandstone_bottom"),
        }
    if slug == "smooth_sandstone":
        m = mat_inst("sandstone_top")
        return {"*": m, "side": m, "up": m, "down": m}
    if slug == "red_sandstone":
        return {
            "*":    mat_inst("red_sandstone_side"),
            "side": mat_inst("red_sandstone_side"),
            "up":   mat_inst("red_sandstone_top"),
            "down": mat_inst("red_sandstone_bottom"),
        }
    if slug == "smooth_red_sandstone":
        m = mat_inst("red_sandstone_top")
        return {"*": m, "side": m, "up": m, "down": m}
    if slug == "quartz":
        return {
            "*":    mat_inst("quartz_side"),
            "side": mat_inst("quartz_side"),
            "up":   mat_inst("quartz_top"),
            "down": mat_inst("quartz_bottom"),
        }
    if slug == "smooth_quartz":
        m = mat_inst("quartz_bottom")
        return {"*": m, "side": m, "up": m, "down": m}
    if slug == "smooth_stone":
        return {
            "*":    mat_inst("smooth_stone_top"),
            "side": mat_inst("smooth_stone_top"),
            "up":   mat_inst("smooth_stone_top"),
            "down": mat_inst("smooth_stone_top"),
        }

    m = mat_inst(slug, render_method=rm, ao=ao, face_dimming=fd)
    return {"*": m, "side": m, "up": m, "down": m}


def mini_block_materials(slug):
    """Returns (world_materials, item_materials, particle_texture_key)."""
    if slug == "grass_block":
        world_mats = {
            "*":    mat_inst("grass_side", tint_method="grass", alpha_masked_tint=True),
            "side": mat_inst("grass_side", tint_method="grass", alpha_masked_tint=True),
            "up":   mat_inst("grass_top",  tint_method="grass"),
            "down": mat_inst("dirt"),
        }
        item_mats = {
            "*":    mat_inst("grass_carried_side"),
            "side": mat_inst("grass_carried_side"),
            "up":   mat_inst("grass_carried_top"),
            "down": mat_inst("dirt"),
        }
        return world_mats, item_mats, "dirt"

    if slug in FROGLIGHT_SLUGS:
        side = mat_inst(f"{slug}_side", ao=0.0, face_dimming=False)
        top = mat_inst(f"{slug}_top", ao=0.0, face_dimming=False)
        mats = {"*": side, "side": side, "up": top, "down": top}
        return mats, mats, f"{slug}_side"

    if slug == "bookshelf":
        mats = {
            "*":    mat_inst("bookshelf"),
            "side": mat_inst("bookshelf"),
            "up":   mat_inst("oak"),
            "down": mat_inst("oak"),
        }
        return mats, mats, "bookshelf"

    if slug == "sandstone":
        mats = {
            "*":    mat_inst("sandstone_side"),
            "side": mat_inst("sandstone_side"),
            "up":   mat_inst("sandstone_top"),
            "down": mat_inst("sandstone_bottom"),
        }
        return mats, mats, "sandstone_side"

    if slug == "smooth_sandstone":
        m = mat_inst("sandstone_top")
        mats = {"*": m, "side": m, "up": m, "down": m}
        return mats, mats, "sandstone_top"

    if slug == "red_sandstone":
        mats = {
            "*":    mat_inst("red_sandstone_side"),
            "side": mat_inst("red_sandstone_side"),
            "up":   mat_inst("red_sandstone_top"),
            "down": mat_inst("red_sandstone_bottom"),
        }
        return mats, mats, "red_sandstone_side"

    if slug == "smooth_red_sandstone":
        m = mat_inst("red_sandstone_top")
        mats = {"*": m, "side": m, "up": m, "down": m}
        return mats, mats, "red_sandstone_top"

    if slug == "quartz_block":
        mats = {
            "*":    mat_inst("quartz_side"),
            "side": mat_inst("quartz_side"),
            "up":   mat_inst("quartz_top"),
            "down": mat_inst("quartz_bottom"),
        }
        return mats, mats, "quartz_side"

    if slug == "smooth_quartz":
        m = mat_inst("quartz_bottom")
        mats = {"*": m, "side": m, "up": m, "down": m}
        return mats, mats, "quartz_bottom"

    if slug == "smooth_stone":
        m = mat_inst("smooth_stone_top")
        mats = {"*": m, "side": m, "up": m, "down": m}
        return mats, mats, "smooth_stone_top"

    tex_map = {
        "oak_planks":                 "oak",
        "spruce_planks":              "spruce",
        "birch_planks":               "birch",
        "jungle_planks":              "jungle",
        "acacia_planks":              "acacia",
        "dark_oak_planks":            "dark_oak",
        "mangrove_planks":            "mangrove",
        "cherry_planks":              "cherry",
        "bamboo_planks":              "bamboo",
        "pale_oak_planks":            "pale_oak",
        "crimson_planks":             "crimson",
        "warped_planks":              "warped",
        "stone_bricks":               "stone_brick",
        "mossy_stone_bricks":         "mossy_stone_brick",
        "cobbled_deepslate":          "deepslate",
        "deepslate_bricks":           "deepslate_brick",
        "deepslate_tiles":            "deepslate_tile",
        "tuff_bricks":                "tuff_brick",
        "mud_bricks":                 "mud_brick",
        "resin_bricks":               "resin_brick",
        "prismarine_bricks":          "prismarine_brick",
        "polished_blackstone_bricks": "polished_blackstone_brick",
        "purpur_block":               "purpur",
    }
    tex_key = tex_map.get(slug, slug)
    is_glass = is_glass_slug(slug)
    is_light = slug in LIGHT_SLUGS
    rm = ("blend" if slug in STAINED_GLASS_SLUGS or slug in TINTED_GLASS_SLUGS else "alpha_test_single_sided") if is_glass else "opaque"
    ao = 0.0 if (is_glass or is_light) else 1.0
    fd = not (is_glass or is_light)
    m = mat_inst(tex_key, render_method=rm, ao=ao, face_dimming=fd)
    mats = {"*": m, "side": m, "up": m, "down": m}
    return mats, mats, tex_key


def make_waterloggable(stop_dirs=None, use_clipping=True):
    # "no_reaction" lets water flow INTO the empty part of the cell (instead of "blocking", which treats
    # the whole cell as a wall). stops_liquid_flowing_from_direction then seals only the sides the piece
    # fully covers, both for water flowing in and for water flowing out of a waterlogged piece.
    # use_liquid_clipping clips water to the encompassing single AABB: enable for convex 1-box shapes, and
    # disable for concave multi-box shapes (inner corners, L-corners, steps, 5/8-7/8) so water visibly fills
    # the open notch instead of being clipped away by the oversized bounding box.
    rule = {
        "liquid_type": "water",
        "can_contain_liquid": True,
        "on_liquid_touches": "no_reaction",
        "use_liquid_clipping": use_clipping,
    }
    if stop_dirs:
        rule["stops_liquid_flowing_from_direction"] = list(stop_dirs)
    return {"detection_rules": [rule]}


WATERLOGGABLE = make_waterloggable()


# ── Shape-aware liquid sealing ───────────────────────────────────────────────
# For every reachable state combination, resolve the permutations exactly like the game does (all matching
# permutations apply in order, later keys win), rotate the resulting collision boxes by minecraft:transformation,
# and find which of the 6 cell faces are completely covered. Those faces become stops_liquid_flowing_from_direction.
# Directions are world-space. If in-game testing shows the engine rotates them with minecraft:transformation,
# flip this flag to emit them in the block's unrotated frame instead.
LIQUID_DIRS_ROTATE_WITH_TRANSFORM = False
LIQUID_SEAL_TABLE = {}  # family -> {state key -> sealed faces}, exported to slab_map.js
MINI_HALF_EXPR = {
    "bottom": "(q.block_state('minecraft:block_face') == 'up' || (q.block_state('minecraft:block_face') != 'down' && q.block_state('minecraft:vertical_half') == 'bottom'))",
    "top": "(q.block_state('minecraft:block_face') == 'down' || (q.block_state('minecraft:block_face') != 'up' && q.block_state('minecraft:vertical_half') == 'top'))",
}

_STATE_VALUES = {
    "minecraft:cardinal_direction": ["north", "south", "east", "west"],
    "minecraft:block_face": ["down", "up", "north", "south", "east", "west"],
    "minecraft:vertical_half": ["bottom", "top"],
}
_FACE_ORDER = ["down", "up", "north", "south", "west", "east"]


def _molang_to_py(cond):
    expr = re.sub(r"q\.block_state\('([^']+)'\)", r"S['\1']", cond)
    return expr.replace("&&", " and ").replace("||", " or ")


def _rot_y(box, deg):
    """Rotate a {min,max} box (x: 0=W..16=E, z: 0=N..16=S) about the cell centre by Bedrock's CCW-from-above
    Y rotation (0=north-aligned, 90 -> west, 180 -> south, 270 -> east)."""
    (x0, y0, z0), (x1, y1, z1) = box["min"], box["max"]
    for _ in range((int(round(deg)) // 90) % 4):
        # (x, z) -> (z, 16 - x)
        x0, z0, x1, z1 = min(z0, z1), min(16 - x0, 16 - x1), max(z0, z1), max(16 - x0, 16 - x1)
    return (x0, y0, z0, x1, y1, z1)


def _covered(boxes, face):
    """True if the union of boxes fully covers the given 16x16 cell face (8-px grid is enough for all shapes)."""
    axis, at = {"down": (1, 0), "up": (1, 16), "north": (2, 0), "south": (2, 16), "west": (0, 0), "east": (0, 16)}[face]
    a, b = [i for i in range(3) if i != axis]
    for ua in range(0, 16, 4):
        for ub in range(0, 16, 4):
            pa, pb = ua + 2, ub + 2
            hit = False
            for bx in boxes:
                lo, hi = bx[:3], bx[3:]
                if (lo[axis] == at or hi[axis] == at) and lo[a] <= pa <= hi[a] and lo[b] <= pb <= hi[b]:
                    hit = True
                    break
            if not hit:
                return False
    return True


def _unrotate_face(face, deg):
    if face in ("up", "down"):
        return face
    ring = ["north", "west", "south", "east"]  # +90 CCW steps
    return ring[(ring.index(face) - (int(round(deg)) // 90)) % 4]


def apply_shape_liquid_sealing(block):
    """Rewrites minecraft:liquid_detection on a generated block so each shape seals only its covered faces."""
    blk = block["minecraft:block"]
    comps = blk["components"]
    perms = blk.get("permutations", [])
    for p in perms:
        p["components"].pop("minecraft:liquid_detection", None)
        p["components"].pop("minecraft:connection_rule", None)
    comps["minecraft:liquid_detection"] = make_waterloggable()
    # Fences, walls, iron bars and glass panes only connect to solid full-height faces (never empty air).
    comps["minecraft:connection_rule"] = {"accepts_connections_from": "none"}

    states = dict(_STATE_VALUES)
    for name, vals in blk["description"].get("states", {}).items():
        states[name] = vals
    used = [s for s in states if any(s in p["condition"] for p in perms)]
    compiled = [(compile(_molang_to_py(p["condition"]), "<cond>", "eval"), p["components"]) for p in perms]

    groups = {}  # (tuple(stops), use_clipping) -> list of state dicts
    for combo in itertools.product(*(states[s] for s in used)):
        S = dict(zip(used, combo))
        resolved = {"minecraft:collision_box": comps.get("minecraft:collision_box"),
                    "minecraft:transformation": comps.get("minecraft:transformation", {})}
        for code, pc in compiled:
            if eval(code, {}, {"S": S}):
                for k in resolved:
                    if k in pc:
                        resolved[k] = pc[k]
        cbox = resolved["minecraft:collision_box"]
        if not cbox:
            continue
        cbox = cbox if isinstance(cbox, list) else [cbox]
        deg = (resolved["minecraft:transformation"] or {}).get("rotation", [0, 0, 0])[1]
        boxes = [_rot_y(b, deg) for b in cbox]
        stops = [f for f in _FACE_ORDER if _covered(boxes, f)]
        use_clipping = len(boxes) == 1
        if LIQUID_DIRS_ROTATE_WITH_TRANSFORM:
            stops = [_unrotate_face(f, deg) for f in stops]
        family = "wall" if blk["description"]["identifier"].endswith("_wall_slab") else (
            "mini" if blk["description"]["identifier"].startswith("addon:mini_") else None)
        if family:
            if family == "wall":
                key = f"{S.get('addon:shape')}|{S.get('minecraft:cardinal_direction')}"
            else:
                bfv, vhv = S.get("minecraft:block_face"), S.get("minecraft:vertical_half")
                half = "bottom" if (bfv == "up" or (bfv != "down" and vhv == "bottom")) else "top"
                key = f"{S.get('addon:shape')}|{S.get('minecraft:cardinal_direction')}|{half}"
            table = LIQUID_SEAL_TABLE.setdefault(family, {})
            prev = table.setdefault(key, stops)
            assert prev == stops, (blk["description"]["identifier"], key, prev, stops)
        if stops or not use_clipping:
            groups.setdefault((tuple(stops), use_clipping), []).append(S)

    def cond_for(state_list):
        # Drop states that don't matter for this group to keep the Molang short.
        keep = list(used)
        for s in list(keep):
            rest = [x for x in keep if x != s]
            proj = {tuple(d[r] for r in rest) for d in state_list}
            total = len(proj) * len(states[s])
            full = {tuple(d[r] for r in rest) + (d[s],) for d in state_list}
            if len(full) == total:
                keep = rest
        bf, vh = "minecraft:block_face", "minecraft:vertical_half"
        if bf in keep and vh in keep:
            # Collapse (block_face, vertical_half) into the mini block's "bottom/top half" expression when exact.
            def half_of(d):
                if d[bf] == "up" or (d[bf] != "down" and d[vh] == "bottom"):
                    return "bottom"
                return "top"
            rest = [x for x in keep if x not in (bf, vh)]
            by_rest = {}
            for d in state_list:
                by_rest.setdefault(tuple(d[r] for r in rest), set()).add((d[bf], d[vh]))
            all_pairs = {(f, h) for f in states[bf] for h in states[vh]}
            half_sets = {hv: {pr for pr in all_pairs if half_of({bf: pr[0], vh: pr[1]}) == hv} for hv in ("bottom", "top")}
            if all(v in half_sets.values() for v in by_rest.values()):
                terms = set()
                for rt, pairs in by_rest.items():
                    hv = "bottom" if pairs == half_sets["bottom"] else "top"
                    parts = [f"q.block_state('{r}') == '{v}'" for r, v in zip(rest, rt)]
                    parts.append(MINI_HALF_EXPR[hv])
                    terms.add(" && ".join(parts))
                return " || ".join(f"({t})" for t in sorted(terms))
        terms = sorted({" && ".join(f"q.block_state('{s}') == '{d[s]}'" for s in keep) for d in state_list})
        return " || ".join(f"({t})" for t in terms) if terms else "true"

    for (stops, use_clipping), state_list in groups.items():
        pc = {"minecraft:liquid_detection": make_waterloggable(list(stops), use_clipping=use_clipping)}
        if "up" in stops:
            # A fully covered top behaves like vanilla slabs/stairs in snowfall: snow layers can build up on it.
            pc["minecraft:precipitation_interactions"] = {"precipitation_behavior": "obstruct_rain_accumulate_snow"}
        horiz = [f for f in stops if f in ("north", "south", "east", "west")]
        if horiz:
            pc["minecraft:connection_rule"] = {
                "accepts_connections_from": "all",
                "enabled_directions": horiz,
            }
        perms.append({"condition": cond_for(state_list), "components": pc})
    blk["permutations"] = perms
    return block
PRECIPITATION_OBSTRUCT = {"precipitation_behavior": "obstruct_rain"}

# Authentic vanilla Bedrock map colors (hex RGB) keyed by material slug
MAP_COLORS = {
    # Woods
    "oak":                       "#8f7748",
    "spruce":                    "#815631",
    "birch":                     "#f7e9a3",
    "jungle":                    "#976d4d",
    "acacia":                    "#d87f33",
    "dark_oak":                  "#664c33",
    "mangrove":                  "#993333",
    "cherry":                    "#d1b1a1",
    "bamboo":                    "#e5e533",
    "pale_oak":                  "#d9d9d9",
    "crimson":                   "#943f61",
    "warped":                    "#3a8e8c",
    # Stones & Masonry
    "stone":                     "#707070",
    "smooth_stone":              "#8f8f8f",
    "cobblestone":               "#707070",
    "mossy_cobblestone":         "#6c7a56",
    "stone_brick":               "#707070",
    "mossy_stone_brick":         "#6c7a56",
    "granite":                   "#976d4d",
    "polished_granite":          "#976d4d",
    "diorite":                   "#fffcf5",
    "polished_diorite":          "#fffcf5",
    "andesite":                  "#707070",
    "polished_andesite":         "#707070",
    "deepslate":                 "#646464",
    "polished_deepslate":        "#646464",
    "deepslate_brick":           "#646464",
    "deepslate_tile":            "#525252",
    "tuff":                      "#6b6b64",
    "polished_tuff":             "#6b6b64",
    "tuff_brick":                "#6b6b64",
    "brick":                     "#993333",
    "mud_brick":                 "#876b62",
    "resin_brick":               "#d87f33",
    # Sandstone & Quartz
    "sandstone":                 "#f7e9a3",
    "cut_sandstone":             "#f7e9a3",
    "smooth_sandstone":          "#f7e9a3",
    "red_sandstone":             "#d87f33",
    "cut_red_sandstone":         "#d87f33",
    "smooth_red_sandstone":      "#d87f33",
    "quartz":                    "#fffcf5",
    "smooth_quartz":             "#fffcf5",
    # Prismarine, Nether, End, Copper, Glass
    "prismarine":                "#4c7f99",
    "prismarine_brick":          "#5cdbd5",
    "dark_prismarine":           "#3b6355",
    "nether_brick":              "#700200",
    "red_nether_brick":          "#700200",
    "blackstone":                "#191919",
    "polished_blackstone":       "#191919",
    "polished_blackstone_brick": "#191919",
    "end_stone_brick":           "#f7e9a3",
    "purpur":                    "#b24cd8",
    "cut_copper":                "#d87f33",
    "exposed_cut_copper":        "#876b62",
    "weathered_cut_copper":      "#3a8e8c",
    "oxidized_cut_copper":       "#167e86",
    "glass":                     "#d8f0f5",
    # Extended Mini Blocks
    "obsidian":                  "#191919",
    "bookshelf":                 "#8f7748",
    "glowstone":                 "#f7e9a3",
    "sea_lantern":               "#fffcf5",
    "iron_block":                "#a7a7a7",
    "gold_block":                "#faee4d",
    "diamond_block":             "#5cdbd5",
    "emerald_block":             "#00d93a",
    "copper_block":              "#d87f33",
    "exposed_copper":            "#876b62",
    "weathered_copper":          "#3a8e8c",
    "oxidized_copper":           "#167e86",
    "amethyst_block":            "#7f3fb2",
    "dirt":                      "#976d4d",
    "grass_block":               {"color": "#7fb238", "tint_method": "grass"},
    "moss_block":                "#667f33",
    "sand":                      "#f7e9a3",
}


# Authentic vanilla Bedrock 1.26.70 Note Block instrument sounds (verified against Instrument.json).
def instrument_sound_for(slug, sound, tool_type):
    if slug in ("copper_block", "cut_copper"):
        return "note.trumpet"
    if slug in ("exposed_copper", "exposed_cut_copper"):
        return "note.trumpet_exposed"
    if slug in ("weathered_copper", "weathered_cut_copper"):
        return "note.trumpet_weathered"
    if slug in ("oxidized_copper", "oxidized_cut_copper"):
        return "note.trumpet_oxidized"
    if slug == "gold_block":
        return "note.bell"
    if slug == "iron_block":
        return "note.iron_xylophone"
    if slug == "emerald_block":
        return "note.bit"
    if slug == "glowstone":
        return "note.pling"
    if slug in ("packed_ice", "blue_ice"):
        return "note.chime"
    if slug in WOOL_SLUGS:
        return "note.guitar"
    if slug in FALLING_MINI_SLUGS:
        return "note.snare"
    if is_glass_slug(slug) or slug == "sea_lantern":
        return "note.hat"
    if tool_type == "axe":
        return "note.bassattack"
    if tool_type == "pickaxe" and slug not in ("diamond_block", "amethyst_block", "packed_ice_brick", "packed_ice_bricks"):
        return "note.bd"
    return None


def get_map_color(slug):
    alias = {
        "oak_planks": "oak", "spruce_planks": "spruce", "birch_planks": "birch",
        "jungle_planks": "jungle", "acacia_planks": "acacia", "dark_oak_planks": "dark_oak",
        "mangrove_planks": "mangrove", "cherry_planks": "cherry", "bamboo_planks": "bamboo",
        "pale_oak_planks": "pale_oak", "crimson_planks": "crimson", "warped_planks": "warped",
        "stone_bricks": "stone_brick", "mossy_stone_bricks": "mossy_stone_brick",
        "cobbled_deepslate": "deepslate", "deepslate_bricks": "deepslate_brick",
        "deepslate_tiles": "deepslate_tile", "tuff_bricks": "tuff_brick",
        "mud_bricks": "mud_brick", "resin_bricks": "resin_brick",
        "quartz_block": "quartz", "prismarine_bricks": "prismarine_brick",
        "polished_blackstone_bricks": "polished_blackstone_brick", "purpur_block": "purpur",
    }
    if slug in EXTRA_MAP_COLORS:
        return EXTRA_MAP_COLORS[slug]
    for _c in DYE_COLORS:
        if slug == f"{_c}_concrete":
            return CONCRETE_MAP_COLORS[_c]
        if slug in (f"{_c}_wool", f"{_c}_stained_glass"):
            return WOOL_MAP_COLORS[_c]
    return MAP_COLORS.get(alias.get(slug, slug), "#707070")


# ── 3. Block Definitions (format_version 1.26.70) ────────────────────────────

expected_blocks = set()


# ── Creative inventory: one expandable group per material family (Wall Slabs first, then Mini Blocks) ──
MENU_FAMILIES = [
    ("wood",      "Wood Mini Blocks & Wall Slabs"),
    ("stone",     "Stone Mini Blocks & Wall Slabs"),
    ("deepslate", "Deepslate & Tuff Mini Blocks & Wall Slabs"),
    ("sandstone", "Brick & Sandstone Mini Blocks & Wall Slabs"),
    ("nether",    "Quartz, Ocean, Nether & End Mini Blocks & Wall Slabs"),
    ("copper",    "Copper & Metal Mini Blocks & Wall Slabs"),
    ("glass",     "Glass & Light Mini Blocks & Wall Slabs"),
    ("stained_glass", "Stained Glass Mini Blocks & Wall Slabs"),
    ("concrete",  "Concrete Mini Blocks & Wall Slabs"),
    ("wool",      "Wool Mini Blocks & Wall Slabs"),
    ("nature",    "Nature Mini Blocks"),
]


def menu_family(slug):
    if slug.endswith("_concrete_powder"):
        return "concrete"
    if slug in ("calcite", "polished_calcite", "polished_calcite_brick", "polished_calcite_bricks"):
        return "stone"
    if slug in ("packed_ice_brick", "packed_ice_bricks", "snow_brick", "snow_bricks", "gravel"):
        return "nature"
    if slug == "bamboo_mosaic":
        return "wood"
    if slug == "tinted_glass" or slug in LIGHT_SLUGS:
        return "glass"
    if slug in ("packed_ice", "blue_ice"):
        return "nature"
    if slug in STAINED_GLASS_SLUGS:
        return "stained_glass"
    if slug.endswith("_concrete"):
        return "concrete"
    if slug in WOOL_SLUGS:
        return "wool"
    if slug.endswith("_planks") or slug in ("oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove",
                                            "cherry", "bamboo", "pale_oak", "crimson", "warped"):
        return "wood"
    if "deepslate" in slug or "tuff" in slug:
        return "deepslate"
    if "sandstone" in slug or slug.startswith(("brick", "mud_brick", "resin_brick")):
        return "sandstone"
    if any(k in slug for k in ("quartz", "prismarine", "nether", "blackstone", "end_stone", "purpur", "obsidian")):
        return "nether"
    if any(k in slug for k in ("copper", "iron", "gold", "diamond", "emerald")):
        return "copper"
    if slug in ("glass", "glowstone", "sea_lantern", "amethyst_block", "bookshelf"):
        return "glass"
    if slug in ("dirt", "grass_block", "moss_block", "sand"):
        return "nature"
    return "stone"


def menu_group(slug):
    return f"addon:itemGroup.name.{menu_family(slug)}"


def make_wall_slab_block(slug, hardness, sound, tool_type, flammable):
    identifier = f"addon:{slug}_wall_slab"
    mats = wall_slab_materials(slug)

    # Rotate base North-aligned geometries + collision/selection boxes together via minecraft:transformation!
    # Bedrock Y rotation is CCW from above (+Y):
    #   0   -> North (z = -8..0)
    #   90  -> West  (x = -8..0)
    #   180 -> South (z =  0..8)
    #   270 -> East  (x =  0..8)
    rotations = [
        ("north", [0,   0, 0]),
        ("west",  [0,  90, 0]),
        ("south", [0, 180, 0]),
        ("east",  [0, 270, 0]),
    ]

    # Note: selection_box & .geo.json have +X=West, -X=East; geo_box_to_collision_box mirrors X to 1.26.70 min/max [0..16]!
    shape_specs = {
        "outer_left": {
            "minecraft:geometry": "geometry.wall_slab_outer_left",
            "minecraft:collision_box": [geo_box_to_collision_box([0, 0, -8], [8, 16, 8])],
            "minecraft:selection_box": {"origin": [0, 0, -8], "size": [8, 16, 8]},
        },
        "outer_right": {
            "minecraft:geometry": "geometry.wall_slab_outer_right",
            "minecraft:collision_box": [geo_box_to_collision_box([-8, 0, -8], [8, 16, 8])],
            "minecraft:selection_box": {"origin": [-8, 0, -8], "size": [8, 16, 8]},
        },
        "inner_left": {
            "minecraft:geometry": "geometry.wall_slab_inner_left",
            "minecraft:collision_box": [
                geo_box_to_collision_box([-8, 0, -8], [16, 16, 8]),
                geo_box_to_collision_box([ 0, 0,  0], [ 8, 16, 8]),
            ],
            "minecraft:selection_box": {"origin": [-8, 0, -8], "size": [16, 16, 16]},
        },
        "inner_right": {
            "minecraft:geometry": "geometry.wall_slab_inner_right",
            "minecraft:collision_box": [
                geo_box_to_collision_box([-8, 0, -8], [16, 16, 8]),
                geo_box_to_collision_box([-8, 0,  0], [ 8, 16, 8]),
            ],
            "minecraft:selection_box": {"origin": [-8, 0, -8], "size": [16, 16, 16]},
        },
    }

    permutations = []
    # Apply cardinal rotation first, then override corner shapes (liquid sealing is computed later per shape)!
    for direction, rot in rotations:
        permutations.append({
            "condition": f"q.block_state('minecraft:cardinal_direction') == '{direction}'",
            "components": {
                "minecraft:transformation": {"rotation": rot},
            },
        })
    for shape_name, shape_comps in shape_specs.items():
        permutations.append({
            "condition": f"q.block_state('addon:shape') == '{shape_name}'",
            "components": shape_comps,
        })

    if is_glass_slug(slug):
        wall_blast = 0.3
    elif slug.endswith("_concrete"):
        wall_blast = 1.8
    elif slug in WOOL_SLUGS:
        wall_blast = 0.8
    elif slug == "end_stone_brick":
        wall_blast = 9.0
    elif slug in (
        "deepslate", "polished_deepslate", "deepslate_brick", "deepslate_tile",
        "blackstone", "polished_blackstone", "polished_blackstone_brick",
        "cut_copper", "exposed_cut_copper", "weathered_cut_copper", "oxidized_cut_copper",
    ):
        wall_blast = 6.0
    else:
        wall_blast = round(hardness * 3, 2)

    components = {
        "minecraft:material_instances": mats,
        "minecraft:geometry": "geometry.wall_slab",
        "minecraft:item_visual": {
            "geometry": "geometry.wall_slab_icon",
            "material_instances": mats,
        },
        "minecraft:collision_box": [geo_box_to_collision_box([-8, 0, -8], [16, 16, 8])],
        "minecraft:selection_box": {"origin": [-8, 0, -8], "size": [16, 16, 8]},
        "minecraft:destructible_by_mining": {"base_time_to_destroy": hardness},
        "minecraft:destructible_by_explosion": {"explosion_resistance": wall_blast},
        "minecraft:loot": f"loot_tables/blocks/{slug}_wall_slab.json",
        "minecraft:light_dampening": 0,
        "minecraft:liquid_detection": WATERLOGGABLE,
        "minecraft:precipitation_interactions": PRECIPITATION_OBSTRUCT,
        "minecraft:chest_obstruction": {"obstruction_rule": "never"},
        "minecraft:redstone_conductivity": {"redstone_conductor": False},
        "minecraft:enchantment_power_transmitter": True,
        "minecraft:map_color": get_map_color(slug),
        "minecraft:destruction_particles": {"particle_count": 48},
        "minecraft:neighbor_change": {"neighbor_directions": ["all"]},
        "addon:wall_slab_connect": {},
    }
    _inst = instrument_sound_for(slug, sound, tool_type)
    if _inst:
        components["minecraft:instrument_sound"] = {"up": _inst}

    if flammable:
        components["minecraft:flammable"] = {
            "catch_chance_modifier": 5,
            "destroy_chance_modifier": 20,
            "lava_flammable": "always",
        }
    if tool_type == "axe":
        components["minecraft:tags"] = ["minecraft:is_axe_item_destructible"]
    elif tool_type == "pickaxe":
        components["minecraft:tags"] = ["minecraft:is_pickaxe_item_destructible"]
    elif tool_type == "shovel":
        components["minecraft:tags"] = ["minecraft:is_shovel_item_destructible"]
    elif tool_type == "hoe":
        components["minecraft:tags"] = ["minecraft:is_hoe_item_destructible"]
    elif tool_type == "shears":
        components["minecraft:tags"] = ["minecraft:is_shears_item_destructible"]
    if slug in WOOL_SLUGS:
        # Same as vanilla wool slabs (burns + catches from lava, dampens/occludes Sculk vibrations, not furnace fuel).
        components["minecraft:flammable"] = {
            "catch_chance_modifier": 30,
            "destroy_chance_modifier": 60,
            "lava_flammable": "always",
        }
        components["minecraft:vibration_properties"] = {
            "dampen_vibrations": True,
            "occlude_vibrations": True,
        }

    desc = {
        "identifier": identifier,
        "states": {
            # 'locked' renders straight and never auto-connects (placed while crouching!)
            "addon:shape": ["straight", "locked", "inner_left", "inner_right", "outer_left", "outer_right"],
            **({"addon:waxed": [False, True]} if "copper" in slug else {}),
        },
        "traits": {
            "minecraft:placement_direction": {
                "enabled_states": ["minecraft:cardinal_direction"],
                "y_rotation_offset": 0,
            },
        },
    }
    # Flammable Overworld wood slabs use a replaced block-item JSON (behavior_pack/items/) for minecraft:fuel;
    # non-fuel slabs declare menu_category directly on the block definition.
    if not flammable:
        desc["menu_category"] = {
            "category": "construction",
            "group": menu_group(slug),
        }

    return {
        "format_version": BLOCK_FORMAT,
        "minecraft:block": {
            "description": desc,
            "components": components,
            "permutations": permutations,
        },
    }


source_to_mini_block_id = {source: f"addon:mini_{slug}" for slug, source, *_ in MINI_BLOCKS}
expected_loot = set()
for slug, source, hardness, stone_cut, sound, tool_type, flammable in WALL_SLABS:
    fname = f"{slug}_wall_slab.json"
    expected_blocks.add(fname)
    write_json(os.path.join(BP, "blocks", fname),
               apply_shape_liquid_sealing(make_wall_slab_block(slug, hardness, sound, tool_type, flammable)))
    # Survival drop rule (mirrors vanilla double slabs): breaking a Wall Slab returns 4 Mini Blocks!
    # (Mining with Silk Touch is handled in main.js to return 1 Wall Slab intact.)
    mini_drop = source_to_mini_block_id[source]
    expected_loot.add(fname)
    write_json(os.path.join(BP, "loot_tables/blocks", fname), {
        "pools": [
            {
                "rolls": 1,
                "entries": [
                    {
                        "type": "item",
                        "name": mini_drop,
                        "weight": 1,
                        "functions": [{"function": "set_count", "count": 4}],
                    }
                ],
            }
        ]
    })
# Legacy cobblestone floor slab (hidden from Creative & Survival crafting in favor of vanilla cobblestone_slab;
# kept registered solely for backward compatibility with older worlds — drops vanilla cobblestone_slab on break!)
expected_loot.add("cobblestone_slab.json")
write_json(os.path.join(BP, "loot_tables/blocks/cobblestone_slab.json"), {
    "pools": [
        {
            "rolls": 1,
            "entries": [
                {
                    "type": "item",
                    "name": "minecraft:cobblestone_slab",
                    "weight": 1,
                }
            ],
        }
    ]
})
clean_generated_dir(os.path.join(BP, "loot_tables/blocks"), expected_loot)
print(f"  wrote {len(expected_loot)} block loot tables (57 wall slabs + legacy cobblestone slab)")

cobble_mat = mat_inst("cobblestone")
cobble_mats = {"*": cobble_mat, "side": cobble_mat, "up": cobble_mat, "down": cobble_mat}
floor_slab = {
    "format_version": BLOCK_FORMAT,
    "minecraft:block": {
        "description": {
            "identifier": "addon:cobblestone_slab",
            "menu_category": {
                "category": "none",
            },
            "traits": {
                "minecraft:placement_position": {
                    "enabled_states": ["minecraft:vertical_half"],
                },
            },
        },
        "components": {
            "minecraft:material_instances": cobble_mats,
            "minecraft:geometry": "geometry.slab",
            "minecraft:item_visual": {
                "geometry": "geometry.slab",
                "material_instances": cobble_mats,
            },
            "minecraft:collision_box": [geo_box_to_collision_box([-8, 0, -8], [16, 8, 16])],
            "minecraft:selection_box": {"origin": [-8, 0, -8], "size": [16, 8, 16]},
            "minecraft:destructible_by_mining": {"base_time_to_destroy": 2.0},
            "minecraft:destructible_by_explosion": {"explosion_resistance": 6.0},
            "minecraft:loot": "loot_tables/blocks/cobblestone_slab.json",
            "minecraft:light_dampening": 0,
            "minecraft:liquid_detection": WATERLOGGABLE,
            "minecraft:chest_obstruction": {"obstruction_rule": "never"},
            "minecraft:redstone_conductivity": {"redstone_conductor": False},
            "minecraft:destruction_particles": {"particle_count": 48},
            "minecraft:instrument_sound": {"up": "note.bd"},
            "minecraft:tags": ["minecraft:is_pickaxe_item_destructible"],
        },
        "permutations": [
            {
                "condition": "q.block_state('minecraft:vertical_half') == 'top'",
                "components": {
                    "minecraft:geometry": "geometry.slab_top",
                    "minecraft:collision_box": [geo_box_to_collision_box([-8, 8, -8], [16, 8, 16])],
                    "minecraft:selection_box": {"origin": [-8, 8, -8], "size": [16, 8, 16]},
                },
            }
        ],
    },
}
expected_blocks.add("cobblestone_slab.json")
write_json(os.path.join(BP, "blocks/cobblestone_slab.json"), apply_shape_liquid_sealing(floor_slab))


def make_mini_block(slug, hardness, sound, tool_type, flammable, light_emission):
    identifier = f"addon:mini_{slug}"
    world_mats, item_mats, particle_tex = mini_block_materials(slug)

    # Multi-surface placement (floor, ceiling, 4 walls × bottom/top) + tap-aware directional shapes!
    # Shapes: single (1) -> pillar / beam_x / beam_z (2) -> corner / step_x / step_z (3) -> slab_half (4) -> five (5) -> six (6) -> seven (7) -> full (8)
    wall_rotations = [
        ("south", [0,   0, 0]),  # Tapped South face -> cell at z+1 -> mounts on North side (z = -8..0)
        ("east",  [0,  90, 0]),  # Tapped East face  -> cell at x+1 -> mounts on West side  (x = -8..0)
        ("north", [0, 180, 0]),  # Tapped North face -> cell at z-1 -> mounts on South side (z =  0..8)
        ("west",  [0, 270, 0]),  # Tapped West face  -> cell at x-1 -> mounts on East side  (x =  0..8)
    ]

    is_bottom = "(q.block_state('minecraft:block_face') == 'up' || (q.block_state('minecraft:block_face') != 'down' && q.block_state('minecraft:vertical_half') == 'bottom'))"
    is_top = "(q.block_state('minecraft:block_face') == 'down' || (q.block_state('minecraft:block_face') != 'up' && q.block_state('minecraft:vertical_half') == 'top'))"

    permutations = [
        # ── 1. Single (1 mini block) ──
        {
            "condition": "q.block_state('addon:shape') == 'single' && q.block_state('minecraft:block_face') == 'up'",
            "components": {
                "minecraft:geometry": "geometry.mini_block_single",
                "minecraft:collision_box": [geo_box_to_collision_box([-4, 0, -4], [8, 8, 8])],
                "minecraft:selection_box": {"origin": [-4, 0, -4], "size": [8, 8, 8]},
            },
        },
        {
            "condition": "q.block_state('addon:shape') == 'single' && q.block_state('minecraft:block_face') == 'down'",
            "components": {
                "minecraft:geometry": "geometry.mini_block_ceiling",
                "minecraft:collision_box": [geo_box_to_collision_box([-4, 8, -4], [8, 8, 8])],
                "minecraft:selection_box": {"origin": [-4, 8, -4], "size": [8, 8, 8]},
            },
        },
        # ── 1B. Octant Corner (1 mini block snapped into any of the 8 block corners via cardinal_direction!) ──
        {
            "condition": f"q.block_state('addon:shape') == 'octant' && {is_bottom}",
            "components": {
                "minecraft:geometry": "geometry.mini_block_corner_bottom",
                "minecraft:collision_box": [geo_box_to_collision_box([0, 0, -8], [8, 8, 8])],
                "minecraft:selection_box": {"origin": [0, 0, -8], "size": [8, 8, 8]},
            },
        },
        {
            "condition": f"q.block_state('addon:shape') == 'octant' && {is_top}",
            "components": {
                "minecraft:geometry": "geometry.mini_block_corner_top",
                "minecraft:collision_box": [geo_box_to_collision_box([0, 8, -8], [8, 8, 8])],
                "minecraft:selection_box": {"origin": [0, 8, -8], "size": [8, 8, 8]},
            },
        },
        # ── 2. Pillar (2 stacked vertically, 8x16x8 — centered, wall-mounted, or flush corner pillar!) ──
        {
            "condition": "q.block_state('addon:shape') == 'pillar' && (q.block_state('minecraft:block_face') == 'up' || q.block_state('minecraft:block_face') == 'down')",
            "components": {
                "minecraft:geometry": "geometry.mini_block_pillar",
                "minecraft:collision_box": [geo_box_to_collision_box([-4, 0, -4], [8, 16, 8])],
                "minecraft:selection_box": {"origin": [-4, 0, -4], "size": [8, 16, 8]},
            },
        },
        {
            "condition": "q.block_state('addon:shape') == 'corner_pillar'",
            "components": {
                "minecraft:geometry": "geometry.mini_block_corner_pillar",
                "minecraft:collision_box": [geo_box_to_collision_box([0, 0, -8], [8, 16, 8])],
                "minecraft:selection_box": {"origin": [0, 0, -8], "size": [8, 16, 8]},
            },
        },
    ]

    for face, rot in wall_rotations:
        permutations.append({
            "condition": f"q.block_state('addon:shape') == 'single' && q.block_state('minecraft:block_face') == '{face}' && q.block_state('minecraft:vertical_half') == 'bottom'",
            "components": {
                "minecraft:geometry": "geometry.mini_block_wall_bottom",
                "minecraft:collision_box": [geo_box_to_collision_box([-4, 0, -8], [8, 8, 8])],
                "minecraft:selection_box": {"origin": [-4, 0, -8], "size": [8, 8, 8]},
                "minecraft:transformation": {"rotation": rot},
            },
        })
        permutations.append({
            "condition": f"q.block_state('addon:shape') == 'single' && q.block_state('minecraft:block_face') == '{face}' && q.block_state('minecraft:vertical_half') == 'top'",
            "components": {
                "minecraft:geometry": "geometry.mini_block_wall_top",
                "minecraft:collision_box": [geo_box_to_collision_box([-4, 8, -8], [8, 8, 8])],
                "minecraft:selection_box": {"origin": [-4, 8, -8], "size": [8, 8, 8]},
                "minecraft:transformation": {"rotation": rot},
            },
        })
        permutations.append({
            "condition": f"q.block_state('addon:shape') == 'pillar' && q.block_state('minecraft:block_face') == '{face}'",
            "components": {
                "minecraft:geometry": "geometry.mini_block_pillar_wall",
                "minecraft:collision_box": [geo_box_to_collision_box([-4, 0, -8], [8, 16, 8])],
                "minecraft:selection_box": {"origin": [-4, 0, -8], "size": [8, 16, 8]},
                "minecraft:transformation": {"rotation": rot},
            },
        })

    # ── 3. Horizontal Beams (beam_x: East-West 16x8x8, beam_z: North-South 8x8x16) ──
    permutations.extend([
        {
            "condition": f"q.block_state('addon:shape') == 'beam_x' && {is_bottom}",
            "components": {
                "minecraft:geometry": "geometry.mini_block_double_bottom",
                "minecraft:collision_box": [geo_box_to_collision_box([-8, 0, -4], [16, 8, 8])],
                "minecraft:selection_box": {"origin": [-8, 0, -4], "size": [16, 8, 8]},
            },
        },
        {
            "condition": f"q.block_state('addon:shape') == 'beam_x' && {is_top}",
            "components": {
                "minecraft:geometry": "geometry.mini_block_double_top",
                "minecraft:collision_box": [geo_box_to_collision_box([-8, 8, -4], [16, 8, 8])],
                "minecraft:selection_box": {"origin": [-8, 8, -4], "size": [16, 8, 8]},
            },
        },
        {
            "condition": f"q.block_state('addon:shape') == 'beam_z' && {is_bottom}",
            "components": {
                "minecraft:geometry": "geometry.mini_block_double_bottom",
                "minecraft:collision_box": [geo_box_to_collision_box([-8, 0, -4], [16, 8, 8])],
                "minecraft:selection_box": {"origin": [-8, 0, -4], "size": [16, 8, 8]},
                "minecraft:transformation": {"rotation": [0, 90, 0]},
            },
        },
        {
            "condition": f"q.block_state('addon:shape') == 'beam_z' && {is_top}",
            "components": {
                "minecraft:geometry": "geometry.mini_block_double_top",
                "minecraft:collision_box": [geo_box_to_collision_box([-8, 8, -4], [16, 8, 8])],
                "minecraft:selection_box": {"origin": [-8, 8, -4], "size": [16, 8, 8]},
                "minecraft:transformation": {"rotation": [0, 90, 0]},
            },
        },
        {
            "condition": f"q.block_state('addon:shape') == 'beam_edge' && {is_bottom}",
            "components": {
                "minecraft:geometry": "geometry.mini_block_edge_bottom",
                "minecraft:collision_box": [geo_box_to_collision_box([-8, 0, -8], [16, 8, 8])],
                "minecraft:selection_box": {"origin": [-8, 0, -8], "size": [16, 8, 8]},
            },
        },
        {
            "condition": f"q.block_state('addon:shape') == 'beam_edge' && {is_top}",
            "components": {
                "minecraft:geometry": "geometry.mini_block_edge_top",
                "minecraft:collision_box": [geo_box_to_collision_box([-8, 8, -8], [16, 8, 8])],
                "minecraft:selection_box": {"origin": [-8, 8, -8], "size": [16, 8, 8]},
            },
        },
    ])

    # ── 4. Flat L-Corner (3 mini blocks horizontal, multi-box 1.26.70 collision) ──
    permutations.extend([
        {
            "condition": f"q.block_state('addon:shape') == 'corner' && {is_bottom}",
            "components": {
                "minecraft:geometry": "geometry.mini_block_triple_bottom",
                "minecraft:collision_box": [
                    geo_box_to_collision_box([-8, 0, -8], [16, 8, 8]),
                    geo_box_to_collision_box([ 0, 0,  0], [ 8, 8, 8]),
                ],
                "minecraft:selection_box": {"origin": [-8, 0, -8], "size": [16, 8, 16]},
            },
        },
        {
            "condition": f"q.block_state('addon:shape') == 'corner' && {is_top}",
            "components": {
                "minecraft:geometry": "geometry.mini_block_triple_top",
                "minecraft:collision_box": [
                    geo_box_to_collision_box([-8, 8, -8], [16, 8, 8]),
                    geo_box_to_collision_box([ 0, 8,  0], [ 8, 8, 8]),
                ],
                "minecraft:selection_box": {"origin": [-8, 8, -8], "size": [16, 8, 16]},
            },
        },
    ])

    # ── 5. Vertical Steps / Brackets (step_x along X, step_z along Z; multi-box 1.26.70 collision) ──
    permutations.extend([
        {
            "condition": f"q.block_state('addon:shape') == 'step_x' && {is_bottom}",
            "components": {
                "minecraft:geometry": "geometry.mini_block_step_bottom",
                "minecraft:collision_box": [
                    geo_box_to_collision_box([-8, 0, -4], [16, 8, 8]),
                    geo_box_to_collision_box([ 0, 8, -4], [ 8, 8, 8]),
                ],
                "minecraft:selection_box": {"origin": [-8, 0, -4], "size": [16, 16, 8]},
            },
        },
        {
            "condition": f"q.block_state('addon:shape') == 'step_x' && {is_top}",
            "components": {
                "minecraft:geometry": "geometry.mini_block_step_top",
                "minecraft:collision_box": [
                    geo_box_to_collision_box([-8, 8, -4], [16, 8, 8]),
                    geo_box_to_collision_box([ 0, 0, -4], [ 8, 8, 8]),
                ],
                "minecraft:selection_box": {"origin": [-8, 0, -4], "size": [16, 16, 8]},
            },
        },
        {
            "condition": f"q.block_state('addon:shape') == 'step_z' && {is_bottom}",
            "components": {
                "minecraft:geometry": "geometry.mini_block_step_bottom",
                "minecraft:collision_box": [
                    geo_box_to_collision_box([-8, 0, -4], [16, 8, 8]),
                    geo_box_to_collision_box([ 0, 8, -4], [ 8, 8, 8]),
                ],
                "minecraft:selection_box": {"origin": [-8, 0, -4], "size": [16, 16, 8]},
                "minecraft:transformation": {"rotation": [0, 90, 0]},
            },
        },
        {
            "condition": f"q.block_state('addon:shape') == 'step_z' && {is_top}",
            "components": {
                "minecraft:geometry": "geometry.mini_block_step_top",
                "minecraft:collision_box": [
                    geo_box_to_collision_box([-8, 8, -4], [16, 8, 8]),
                    geo_box_to_collision_box([ 0, 0, -4], [ 8, 8, 8]),
                ],
                "minecraft:selection_box": {"origin": [-8, 0, -4], "size": [16, 16, 8]},
                "minecraft:transformation": {"rotation": [0, 90, 0]},
            },
        },
        {
            "condition": f"q.block_state('addon:shape') == 'step_edge' && {is_bottom}",
            "components": {
                "minecraft:geometry": "geometry.mini_block_edge_step_bottom",
                "minecraft:collision_box": [
                    geo_box_to_collision_box([-8, 0, -8], [16, 8, 8]),
                    geo_box_to_collision_box([ 0, 8, -8], [ 8, 8, 8]),
                ],
                "minecraft:selection_box": {"origin": [-8, 0, -8], "size": [16, 16, 8]},
            },
        },
        {
            "condition": f"q.block_state('addon:shape') == 'step_edge' && {is_top}",
            "components": {
                "minecraft:geometry": "geometry.mini_block_edge_step_top",
                "minecraft:collision_box": [
                    geo_box_to_collision_box([-8, 8, -8], [16, 8, 8]),
                    geo_box_to_collision_box([ 0, 0, -8], [ 8, 8, 8]),
                ],
                "minecraft:selection_box": {"origin": [-8, 0, -8], "size": [16, 16, 8]},
            },
        },
    ])

    # ── 6. 4/8 through 7/8 Progressive Octant Stages (Exact 8 Mini = 1 Full Block!) ──
    permutations.extend([
        {
            "condition": f"q.block_state('addon:shape') == 'slab_half' && {is_bottom}",
            "components": {
                "minecraft:geometry": "geometry.mini_block_slab_bottom",
                "minecraft:collision_box": [geo_box_to_collision_box([-8, 0, -8], [16, 8, 16])],
                "minecraft:selection_box": {"origin": [-8, 0, -8], "size": [16, 8, 16]},
            },
        },
        {
            "condition": f"q.block_state('addon:shape') == 'slab_half' && {is_top}",
            "components": {
                "minecraft:geometry": "geometry.mini_block_slab_top",
                "minecraft:collision_box": [geo_box_to_collision_box([-8, 8, -8], [16, 8, 16])],
                "minecraft:selection_box": {"origin": [-8, 8, -8], "size": [16, 8, 16]},
            },
        },
        {
            "condition": f"q.block_state('addon:shape') == 'five' && {is_bottom}",
            "components": {
                "minecraft:geometry": "geometry.mini_block_five_bottom",
                "minecraft:collision_box": [
                    geo_box_to_collision_box([-8, 0, -8], [16, 8, 16]),
                    geo_box_to_collision_box([ 0, 8, -8], [ 8, 8,  8]),
                ],
                "minecraft:selection_box": {"origin": [-8, 0, -8], "size": [16, 16, 16]},
            },
        },
        {
            "condition": f"q.block_state('addon:shape') == 'five' && {is_top}",
            "components": {
                "minecraft:geometry": "geometry.mini_block_five_top",
                "minecraft:collision_box": [
                    geo_box_to_collision_box([-8, 8, -8], [16, 8, 16]),
                    geo_box_to_collision_box([ 0, 0, -8], [ 8, 8,  8]),
                ],
                "minecraft:selection_box": {"origin": [-8, 0, -8], "size": [16, 16, 16]},
            },
        },
        {
            "condition": f"q.block_state('addon:shape') == 'six' && {is_bottom}",
            "components": {
                "minecraft:geometry": "geometry.mini_block_six_bottom",
                "minecraft:collision_box": [
                    geo_box_to_collision_box([-8, 0, -8], [16, 8, 16]),
                    geo_box_to_collision_box([-8, 8, -8], [16, 8,  8]),
                ],
                "minecraft:selection_box": {"origin": [-8, 0, -8], "size": [16, 16, 16]},
            },
        },
        {
            "condition": f"q.block_state('addon:shape') == 'six' && {is_top}",
            "components": {
                "minecraft:geometry": "geometry.mini_block_six_top",
                "minecraft:collision_box": [
                    geo_box_to_collision_box([-8, 8, -8], [16, 8, 16]),
                    geo_box_to_collision_box([-8, 0, -8], [16, 8,  8]),
                ],
                "minecraft:selection_box": {"origin": [-8, 0, -8], "size": [16, 16, 16]},
            },
        },
        {
            "condition": f"q.block_state('addon:shape') == 'seven' && {is_bottom}",
            "components": {
                "minecraft:geometry": "geometry.mini_block_seven_bottom",
                "minecraft:collision_box": [
                    geo_box_to_collision_box([-8, 0, -8], [16, 8, 16]),
                    geo_box_to_collision_box([-8, 8, -8], [16, 8,  8]),
                    geo_box_to_collision_box([ 0, 8,  0], [ 8, 8,  8]),
                ],
                "minecraft:selection_box": {"origin": [-8, 0, -8], "size": [16, 16, 16]},
            },
        },
        {
            "condition": f"q.block_state('addon:shape') == 'seven' && {is_top}",
            "components": {
                "minecraft:geometry": "geometry.mini_block_seven_top",
                "minecraft:collision_box": [
                    geo_box_to_collision_box([-8, 8, -8], [16, 8, 16]),
                    geo_box_to_collision_box([-8, 0, -8], [16, 8,  8]),
                    geo_box_to_collision_box([ 0, 0,  0], [ 8, 8,  8]),
                ],
                "minecraft:selection_box": {"origin": [-8, 0, -8], "size": [16, 16, 16]},
            },
        },
    ])

    # ── 7. Cardinal Orientation for Asymmetric, Octant & Flush-Edge Shapes (all 8 corners + directional stages!) ──
    # Rotates octant / corner_pillar / beam_edge / step_edge / corner / five / six / seven via minecraft:cardinal_direction.
    asym_shapes = (
        "(q.block_state('addon:shape') == 'octant' || q.block_state('addon:shape') == 'corner_pillar'"
        " || q.block_state('addon:shape') == 'beam_edge' || q.block_state('addon:shape') == 'step_edge'"
        " || q.block_state('addon:shape') == 'corner' || q.block_state('addon:shape') == 'five'"
        " || q.block_state('addon:shape') == 'six' || q.block_state('addon:shape') == 'seven')"
    )
    for direction, rot in [("west", [0, 90, 0]), ("south", [0, 180, 0]), ("east", [0, 270, 0])]:
        permutations.append({
            "condition": f"{asym_shapes} && q.block_state('minecraft:cardinal_direction') == '{direction}'",
            "components": {
                "minecraft:transformation": {"rotation": rot},
            },
        })

    if slug == "obsidian":
        blast_res = 1200.0
    elif is_glass_slug(slug) or slug in ("glowstone", "sea_lantern") or slug in FROGLIGHT_SLUGS:
        blast_res = 0.3
    elif slug.endswith("_concrete"):
        blast_res = 1.8
    elif slug in WOOL_SLUGS:
        blast_res = 0.8
    elif slug == "end_stone_brick":
        blast_res = 9.0
    elif slug in (
        "iron_block", "gold_block", "diamond_block", "emerald_block",
        "copper_block", "exposed_copper", "weathered_copper", "oxidized_copper",
        "cobbled_deepslate", "polished_deepslate", "deepslate_bricks", "deepslate_tiles",
        "blackstone", "polished_blackstone", "polished_blackstone_bricks",
        "cut_copper", "exposed_cut_copper", "weathered_cut_copper", "oxidized_cut_copper",
    ):
        blast_res = 6.0
    else:
        blast_res = round(hardness * 3, 2)

    components = {
        "minecraft:material_instances": world_mats,
        "minecraft:geometry": "geometry.mini_block_corner_bottom",
        "minecraft:item_visual": {
            "geometry": "geometry.mini_block_icon",
            "material_instances": item_mats,
        },
        "minecraft:collision_box": [geo_box_to_collision_box([0, 0, -8], [8, 8, 8])],
        "minecraft:selection_box": {"origin": [0, 0, -8], "size": [8, 8, 8]},
        "minecraft:destructible_by_mining": {"base_time_to_destroy": hardness},
        "minecraft:destructible_by_explosion": {"explosion_resistance": blast_res},
        "minecraft:light_dampening": 0,
        "minecraft:liquid_detection": WATERLOGGABLE,
        "minecraft:precipitation_interactions": PRECIPITATION_OBSTRUCT,
        "minecraft:chest_obstruction": {"obstruction_rule": "never"},
        "minecraft:redstone_conductivity": {"redstone_conductor": False},
        "minecraft:enchantment_power_transmitter": True,
        "minecraft:map_color": get_map_color(slug),
        "minecraft:destruction_particles": {
            "texture": f"{TEX_PREFIX}{particle_tex}",
            "particle_count": 32,
        },
        "minecraft:neighbor_change": {"neighbor_directions": ["all"]},
        "addon:mini_block_place": {},
    }
    _inst = instrument_sound_for(slug, sound, tool_type)
    if _inst:
        components["minecraft:instrument_sound"] = {"up": _inst}

    if slug == "obsidian":
        components["minecraft:movable"] = {"movement_type": "immovable"}

    # Step/landing sounds handled in main.js (addon:mini_landing_sounds) only where they matter.
    if slug in ("amethyst_block", "moss_block", "magma_block") or slug in FALLING_MINI_SLUGS:
        components["addon:mini_landing_sounds"] = {}

    if light_emission > 0:
        components["minecraft:light_emission"] = light_emission
    if slug in FRICTION:
        components["minecraft:friction"] = FRICTION[slug]
    # Per-shape: light scales with the number of cubes, and so does the burst of break particles.
    for _shape, _cubes in MINI_SHAPE_COUNT.items():
        _pc = {
            "minecraft:destruction_particles": {
                "texture": f"{TEX_PREFIX}{particle_tex}",
                "particle_count": max(8, round(100 * _cubes / 8)),
            },
        }
        if light_emission > 0:
            _pc["minecraft:light_emission"] = scaled_light(light_emission, _cubes)
        permutations.append({"condition": f"q.block_state('addon:shape') == '{_shape}'", "components": _pc})
    if flammable:
        components["minecraft:flammable"] = {
            "catch_chance_modifier": 5,
            "destroy_chance_modifier": 20,
            "lava_flammable": "always",
        }
    if tool_type == "axe":
        components["minecraft:tags"] = ["minecraft:is_axe_item_destructible"]
    elif tool_type == "pickaxe":
        components["minecraft:tags"] = ["minecraft:is_pickaxe_item_destructible"]
    elif tool_type == "shovel":
        components["minecraft:tags"] = ["minecraft:is_shovel_item_destructible"]
    elif tool_type == "hoe":
        components["minecraft:tags"] = ["minecraft:is_hoe_item_destructible"]
    elif tool_type == "shears":
        components["minecraft:tags"] = ["minecraft:is_shears_item_destructible"]
    if slug in WOOL_SLUGS:
        # Same as vanilla wool slabs (burns + catches from lava, dampens/occludes Sculk vibrations, not furnace fuel).
        components["minecraft:flammable"] = {
            "catch_chance_modifier": 30,
            "destroy_chance_modifier": 60,
            "lava_flammable": "always",
        }
        components["minecraft:vibration_properties"] = {
            "dampen_vibrations": True,
            "occlude_vibrations": True,
        }

    desc = {
        "identifier": identifier,
        "states": {
            # Default state is 'octant' (8-corner placement); legacy centered shapes kept at tail for world compatibility.
            "addon:shape": [
                "octant", "corner_pillar", "beam_edge", "step_edge", "corner",
                "slab_half", "five", "six", "seven",
                "single", "pillar", "beam_x", "beam_z", "step_x", "step_z",
            ],
            **({"addon:waxed": [False, True]} if "copper" in slug else {}),
        },
        "traits": {
            "minecraft:placement_position": {
                "enabled_states": ["minecraft:block_face", "minecraft:vertical_half"],
            },
            "minecraft:placement_direction": {
                "enabled_states": ["minecraft:cardinal_direction"],
                "y_rotation_offset": 0,
            },
        },
    }
    if not flammable:
        desc["menu_category"] = {
            "category": "construction",
            "group": menu_group(slug),
        }

    return {
        "format_version": BLOCK_FORMAT,
        "minecraft:block": {
            "description": desc,
            "components": components,
            "permutations": permutations,
        },
    }


for slug, source, hardness, sound, stone_cut, tool_type, flammable, light_emission in MINI_BLOCKS:
    fname = f"mini_{slug}.json"
    expected_blocks.add(fname)
    write_json(os.path.join(BP, "blocks", fname),
               apply_shape_liquid_sealing(make_mini_block(slug, hardness, sound, tool_type, flammable, light_emission)))

clean_generated_dir(os.path.join(BP, "blocks"), expected_blocks)
print(f"  wrote {len(expected_blocks)} block definitions ({len(WALL_SLABS)} wall slabs + 1 floor slab + {len(MINI_BLOCKS)} mini blocks)")


# ── 3B. Furnace Fuel Block-Item Replacements (Overworld Wood Parity) ────────
# Vanilla Overworld wood planks burn for 15s (1.5 items) and horizontal slabs for 7.5s (0.75 items);
# Nether wood (Crimson / Warped) is non-flammable and does not burn in furnaces.
# Exact 8-octant volume fuel conservation:
#   - Overworld Wood Wall Slab (4/8):  7.5s  (matches vanilla wood slab!)
#   - Overworld Wood Mini Block (1/8): 1.875s (exact 1/8 of 15s = 1/4 of 7.5s, zero fuel exploits!)

def make_fuel_block_item(identifier, group_name, fuel_seconds):
    return {
        "format_version": BLOCK_FORMAT,
        "minecraft:item": {
            "description": {
                "identifier": identifier,
                "menu_category": {
                    "category": "construction",
                    "group": group_name,
                },
            },
            "components": {
                "minecraft:block_placer": {
                    "block": identifier,
                    "aligned_placement": True,
                    "replace_block_item": True,
                },
                "minecraft:display_name": {
                    "value": f"tile.{identifier}.name",
                },
                "minecraft:fuel": {
                    "duration": fuel_seconds,
                },
            },
        },
    }


expected_items = set()
for slug, source, hardness, stone_cut, sound, tool_type, flammable in WALL_SLABS:
    if flammable:
        fname = f"{slug}_wall_slab.json"
        expected_items.add(fname)
        write_json(
            os.path.join(BP, "items", fname),
            make_fuel_block_item(f"addon:{slug}_wall_slab", menu_group(slug), 7.5),
        )

for slug, source, hardness, sound, stone_cut, tool_type, flammable, light_emission in MINI_BLOCKS:
    if flammable:
        fname = f"mini_{slug}.json"
        expected_items.add(fname)
        write_json(
            os.path.join(BP, "items", fname),
            make_fuel_block_item(f"addon:mini_{slug}", menu_group(slug), 1.875),
        )

clean_generated_dir(os.path.join(BP, "items"), expected_items)
print(f"  wrote {len(expected_items)} furnace-fuel block items (10 wood wall slabs @ 7.5s + 11 wood mini blocks @ 1.875s)")


# ── 4. Creative Inventory Expandable Groups (crafting_item_catalog.json) ─────

wall_slab_ids = [f"addon:{slug}_wall_slab" for slug, *_ in WALL_SLABS]
mini_block_ids = [f"addon:mini_{slug}" for slug, *_ in MINI_BLOCKS]

catalog = {
    "format_version": CATALOG_FORMAT,
    "minecraft:crafting_items_catalog": {
        "categories": [
            {
                "category_name": "construction",
                "groups": [
                    {
                        "group_identifier": {
                            "icon": items[0],
                            "name": f"addon:itemGroup.name.{fam}",
                        },
                        "items": items,
                    }
                    for fam, _title in MENU_FAMILIES
                    for items in [
                        [f"addon:{slug}_wall_slab" for slug, *_ in WALL_SLABS if menu_family(slug) == fam]
                        + [f"addon:mini_{slug}" for slug, *_ in MINI_BLOCKS if menu_family(slug) == fam]
                    ]
                    if items
                ],
            }
        ]
    },
}
write_json(os.path.join(BP, "item_catalog/crafting_item_catalog.json"), catalog)
print("  wrote behavior_pack/item_catalog/crafting_item_catalog.json")


# ── 5. Recipes ───────────────────────────────────────────────────────────────

def shaped(recipe_id, pattern, source, result, count):
    return {
        "format_version": RECIPE_FORMAT,
        "minecraft:recipe_shaped": {
            "description": {"identifier": recipe_id},
            "tags": ["crafting_table"],
            "pattern": pattern,
            "key": {"#": {"item": source}},
            "unlock": [{"item": source}],
            "result": {"item": result, "count": count},
        },
    }


def shapeless(recipe_id, source, result, count):
    return {
        "format_version": RECIPE_FORMAT,
        "minecraft:recipe_shapeless": {
            "description": {"identifier": recipe_id},
            "tags": ["crafting_table"],
            "priority": 0,
            "ingredients": [{"item": source}],
            "unlock": [{"item": source}],
            "result": {"item": result, "count": count},
        },
    }


def stonecutter(recipe_id, source, result, count):
    return {
        "format_version": RECIPE_FORMAT,
        "minecraft:recipe_shapeless": {
            "description": {"identifier": recipe_id},
            "tags": ["stonecutter"],
            "priority": 0,
            "ingredients": [{"item": source}],
            "unlock": [{"item": source}],
            "result": {"item": result, "count": count},
        },
    }


def furnace(recipe_id, source, result):
    return {
        "format_version": RECIPE_FORMAT,
        "minecraft:recipe_furnace": {
            "description": {"identifier": recipe_id},
            "tags": ["furnace"],
            "input": {"item": source},
            "output": result,
            "unlock": [{"item": source}],
        },
    }


def dye_ring(recipe_id, base_item, dye_item, result, count=8):
    return {
        "format_version": RECIPE_FORMAT,
        "minecraft:recipe_shaped": {
            "description": {"identifier": recipe_id},
            "tags": ["crafting_table"],
            "pattern": ["###", "#X#", "###"],
            "key": {"#": {"item": base_item}, "X": {"item": dye_item}},
            "unlock": [{"item": base_item}],
            "result": {"item": result, "count": count},
        },
    }


def shapeless_multi(recipe_id, ingredients, result, count, unlock_item):
    return {
        "format_version": RECIPE_FORMAT,
        "minecraft:recipe_shapeless": {
            "description": {"identifier": recipe_id},
            "tags": ["crafting_table"],
            "priority": 0,
            "ingredients": [{"item": item} for item in ingredients],
            "unlock": [{"item": unlock_item}],
            "result": {"item": result, "count": count},
        },
    }


COLUMN = ["#", "#", "#"]
DIAGONAL = ["# ", " #"]          # 2x2 safe, zero vanilla conflicts; 2 blocks -> 16 mini blocks (exact 1:8 volume!)
PAIR_2 = ["##"]                  # 2x2 safe; 2 wall slabs -> 1 full block (exact 4+4=8 volume!)
SQUARE_2X2 = ["##", "##"]        # 2x2 safe; 4 mini blocks -> 1 wall slab (exact 4:1 volume!)
STAIR_6 = ["#  ", "## ", "###"]  # 6 mini blocks -> 1 vanilla stair (exact 6:6 volume!)
RING_8 = ["###", "# #", "###"]   # 8 mini blocks -> 1 full block (exact 8:8 volume!)

# Verified vanilla Bedrock single horizontal slab identifiers from Mojang/bedrock-samples v1.26.70.3.
# All 56 non-glass Wall Slabs map 1:1 to a vanilla single slab (state: minecraft:vertical_half = bottom|top).
WALL_SLAB_VANILLA_SLAB_OVERRIDES = {
    "stone": "minecraft:normal_stone_slab",
    "deepslate": "minecraft:cobbled_deepslate_slab",
    "glass": None,
    **{slug: None for slug in STAINED_GLASS_SLUGS},
    **EXTRA_VANILLA_SLABS,
}
WALL_SLAB_SLUG_TO_VANILLA_SLAB = {
    slug: (
        WALL_SLAB_VANILLA_SLAB_OVERRIDES[slug]
        if slug in WALL_SLAB_VANILLA_SLAB_OVERRIDES
        else f"minecraft:{slug}_slab"
    )
    for slug, *_ in WALL_SLABS
}

# Verified vanilla Bedrock stair identifiers from Mojang/bedrock-samples v1.26.70.3.
# (All 53 slab-matching mini blocks that have a vanilla stair; smooth_stone/cut_sandstone/glass use custom 6/8 mini stair.)
MINI_SLUG_TO_STAIR = {
    "oak_planks":                 "minecraft:oak_stairs",
    "spruce_planks":              "minecraft:spruce_stairs",
    "birch_planks":               "minecraft:birch_stairs",
    "jungle_planks":              "minecraft:jungle_stairs",
    "acacia_planks":              "minecraft:acacia_stairs",
    "dark_oak_planks":            "minecraft:dark_oak_stairs",
    "mangrove_planks":            "minecraft:mangrove_stairs",
    "cherry_planks":              "minecraft:cherry_stairs",
    "bamboo_planks":              "minecraft:bamboo_stairs",
    "pale_oak_planks":            "minecraft:pale_oak_stairs",
    "crimson_planks":             "minecraft:crimson_stairs",
    "warped_planks":              "minecraft:warped_stairs",
    "stone":                      "minecraft:normal_stone_stairs",
    "cobblestone":                "minecraft:stone_stairs",
    "mossy_cobblestone":          "minecraft:mossy_cobblestone_stairs",
    "stone_bricks":               "minecraft:stone_brick_stairs",
    "mossy_stone_bricks":         "minecraft:mossy_stone_brick_stairs",
    "granite":                    "minecraft:granite_stairs",
    "polished_granite":           "minecraft:polished_granite_stairs",
    "diorite":                    "minecraft:diorite_stairs",
    "polished_diorite":           "minecraft:polished_diorite_stairs",
    "andesite":                   "minecraft:andesite_stairs",
    "polished_andesite":          "minecraft:polished_andesite_stairs",
    "cobbled_deepslate":          "minecraft:cobbled_deepslate_stairs",
    "polished_deepslate":         "minecraft:polished_deepslate_stairs",
    "deepslate_bricks":           "minecraft:deepslate_brick_stairs",
    "deepslate_tiles":            "minecraft:deepslate_tile_stairs",
    "tuff":                       "minecraft:tuff_stairs",
    "polished_tuff":              "minecraft:polished_tuff_stairs",
    "tuff_bricks":                "minecraft:tuff_brick_stairs",
    "brick":                      "minecraft:brick_stairs",
    "mud_bricks":                 "minecraft:mud_brick_stairs",
    "resin_bricks":               "minecraft:resin_brick_stairs",
    "sandstone":                  "minecraft:sandstone_stairs",
    "smooth_sandstone":           "minecraft:smooth_sandstone_stairs",
    "red_sandstone":              "minecraft:red_sandstone_stairs",
    "smooth_red_sandstone":       "minecraft:smooth_red_sandstone_stairs",
    "quartz_block":               "minecraft:quartz_stairs",
    "smooth_quartz":              "minecraft:smooth_quartz_stairs",
    "prismarine":                 "minecraft:prismarine_stairs",
    "prismarine_bricks":          "minecraft:prismarine_bricks_stairs",
    "dark_prismarine":            "minecraft:dark_prismarine_stairs",
    "nether_brick":               "minecraft:nether_brick_stairs",
    "red_nether_brick":           "minecraft:red_nether_brick_stairs",
    "blackstone":                 "minecraft:blackstone_stairs",
    "polished_blackstone":        "minecraft:polished_blackstone_stairs",
    "polished_blackstone_bricks": "minecraft:polished_blackstone_brick_stairs",
    "end_stone_brick":            "minecraft:end_brick_stairs",
    "purpur_block":               "minecraft:purpur_stairs",
    "cut_copper":                 "minecraft:cut_copper_stairs",
    "exposed_cut_copper":         "minecraft:exposed_cut_copper_stairs",
    "weathered_cut_copper":       "minecraft:weathered_cut_copper_stairs",
    "oxidized_cut_copper":        "minecraft:oxidized_cut_copper_stairs",
}
MINI_SLUG_TO_STAIR.update(EXTRA_STAIRS)
for _c in DYE_COLORS:
    MINI_SLUG_TO_STAIR[f"{_c}_concrete"] = f"minecraft:{_c}_concrete_stairs"
    MINI_SLUG_TO_STAIR[f"{_c}_wool"] = f"minecraft:{_c}_wool_stairs"

expected_recipes = set()
source_to_mini_id = {source: f"addon:mini_{slug}" for slug, source, *_ in MINI_BLOCKS}

for slug, source, hardness, stone_cut, sound, tool_type, flammable in WALL_SLABS:
    identifier = f"addon:{slug}_wall_slab"
    craft_file = f"{slug}_wall_slab_crafting.json"
    expected_recipes.add(craft_file)
    write_json(os.path.join(BP, "recipes", craft_file),
               shaped(f"addon:{slug}_wall_slab_crafting", COLUMN, source, identifier, 6))
    if stone_cut:
        cut_file = f"{slug}_wall_slab_stonecutting.json"
        expected_recipes.add(cut_file)
        write_json(os.path.join(BP, "recipes", cut_file),
                   stonecutter(f"addon:{slug}_wall_slab_stonecutting", source, identifier, 2))
    # 2x2 pocket grid: 2 Wall Slabs -> 1 Full Block (4 + 4 = 8!)
    to_full_file = f"{slug}_wall_slab_to_full_crafting.json"
    expected_recipes.add(to_full_file)
    write_json(os.path.join(BP, "recipes", to_full_file),
               shaped(f"addon:{slug}_wall_slab_to_full_crafting", PAIR_2, identifier, source, 1))
    # Bidirectional Wall Slab <-> Mini Block recipes (1 Wall Slab = 4 Mini Blocks!)
    mini_id = source_to_mini_id.get(source)
    if mini_id:
        from_mini_file = f"{slug}_wall_slab_from_mini.json"
        expected_recipes.add(from_mini_file)
        write_json(os.path.join(BP, "recipes", from_mini_file),
                   shaped(f"addon:{slug}_wall_slab_from_mini", SQUARE_2X2, mini_id, identifier, 1))
        # 2x2 pocket grid: 1 Wall Slab -> 4 Mini Blocks (no Stonecutter needed for wood or field edits!)
        to_mini_craft_file = f"{slug}_wall_slab_to_mini_crafting.json"
        expected_recipes.add(to_mini_craft_file)
        write_json(os.path.join(BP, "recipes", to_mini_craft_file),
                   shapeless(f"addon:{slug}_wall_slab_to_mini_crafting", identifier, mini_id, 4))
        to_mini_file = f"{slug}_wall_slab_to_mini_stonecutting.json"
        expected_recipes.add(to_mini_file)
        write_json(os.path.join(BP, "recipes", to_mini_file),
                   stonecutter(f"addon:{slug}_wall_slab_to_mini_stonecutting", identifier, mini_id, 4))
    # Vanilla Horizontal Slab <-> Wall Slab & Mini Blocks (exact 4/8 volume!)
    vanilla_slab = WALL_SLAB_SLUG_TO_VANILLA_SLAB.get(slug)
    if vanilla_slab:
        # 2x2 pocket grid: 1 Vanilla Horizontal Slab -> 1 Wall Slab (instant vertical rotation!)
        from_vslab_file = f"{slug}_wall_slab_from_vanilla_slab.json"
        expected_recipes.add(from_vslab_file)
        write_json(os.path.join(BP, "recipes", from_vslab_file),
                   shapeless(f"addon:{slug}_wall_slab_from_vanilla_slab", vanilla_slab, identifier, 1))
        # Stonecutter: 1 Wall Slab -> 1 Vanilla Horizontal Slab
        to_vslab_file = f"{slug}_wall_slab_to_vanilla_slab_stonecutting.json"
        expected_recipes.add(to_vslab_file)
        write_json(os.path.join(BP, "recipes", to_vslab_file),
                   stonecutter(f"addon:{slug}_wall_slab_to_vanilla_slab_stonecutting", identifier, vanilla_slab, 1))
        # Stonecutter: 1 Vanilla Horizontal Slab -> 4 Mini Blocks
        if mini_id:
            vslab_to_mini_file = f"{slug}_vanilla_slab_to_mini_stonecutting.json"
            expected_recipes.add(vslab_to_mini_file)
            write_json(os.path.join(BP, "recipes", vslab_to_mini_file),
                       stonecutter(f"addon:{slug}_vanilla_slab_to_mini_stonecutting", vanilla_slab, mini_id, 4))

for slug, source, hardness, sound, stone_cut, tool_type, flammable, light_emission in MINI_BLOCKS:
    identifier = f"addon:mini_{slug}"
    craft_file = f"mini_{slug}_crafting.json"
    expected_recipes.add(craft_file)
    write_json(os.path.join(BP, "recipes", craft_file),
               shaped(f"addon:mini_{slug}_crafting", DIAGONAL, source, identifier, 16))
    if stone_cut:
        cut_file = f"mini_{slug}_stonecutting.json"
        expected_recipes.add(cut_file)
        write_json(os.path.join(BP, "recipes", cut_file),
                   stonecutter(f"addon:mini_{slug}_stonecutting", source, identifier, 8))
    # 3x3 Crafting Table: 8 Mini Blocks (hollow ring) -> 1 Full Block (exact 8 = 8!)
    to_full_file = f"mini_{slug}_to_full_crafting.json"
    expected_recipes.add(to_full_file)
    write_json(os.path.join(BP, "recipes", to_full_file),
               shaped(f"addon:mini_{slug}_to_full_crafting", RING_8, identifier, source, 1))
    # Bidirectional Mini Block <-> Vanilla Stair recipes (6 Mini Blocks = 1 Stair!)
    stair_id = MINI_SLUG_TO_STAIR.get(slug)
    if stair_id:
        to_stair_file = f"mini_{slug}_to_stair_crafting.json"
        expected_recipes.add(to_stair_file)
        write_json(os.path.join(BP, "recipes", to_stair_file),
                   shaped(f"addon:mini_{slug}_to_stair_crafting", STAIR_6, identifier, stair_id, 1))
        # 2x2 pocket grid: 1 Vanilla Stair -> 6 Mini Blocks (zero-dupe salvage, no Stonecutter needed!)
        from_stair_craft_file = f"mini_{slug}_from_stair_crafting.json"
        expected_recipes.add(from_stair_craft_file)
        write_json(os.path.join(BP, "recipes", from_stair_craft_file),
                   shapeless(f"addon:mini_{slug}_from_stair_crafting", stair_id, identifier, 6))
        from_stair_file = f"mini_{slug}_from_stair_stonecutting.json"
        expected_recipes.add(from_stair_file)
        write_json(os.path.join(BP, "recipes", from_stair_file),
                   stonecutter(f"addon:mini_{slug}_from_stair_stonecutting", stair_id, identifier, 6))

# Survival furnace smelting parity (Mini Blocks & Wall Slabs)
SMELTING_RECIPES = [
    ("mini_sand_to_glass", "addon:mini_sand", "addon:mini_glass"),
    ("mini_cobblestone_to_stone", "addon:mini_cobblestone", "addon:mini_stone"),
    ("mini_stone_to_smooth_stone", "addon:mini_stone", "addon:mini_smooth_stone"),
    ("mini_sandstone_to_smooth_sandstone", "addon:mini_sandstone", "addon:mini_smooth_sandstone"),
    ("mini_red_sandstone_to_smooth_red_sandstone", "addon:mini_red_sandstone", "addon:mini_smooth_red_sandstone"),
    ("mini_quartz_to_smooth_quartz", "addon:mini_quartz_block", "addon:mini_smooth_quartz"),
    ("cobblestone_wall_slab_to_stone", "addon:cobblestone_wall_slab", "addon:stone_wall_slab"),
    ("stone_wall_slab_to_smooth_stone", "addon:stone_wall_slab", "addon:smooth_stone_wall_slab"),
    ("sandstone_wall_slab_to_smooth_sandstone", "addon:sandstone_wall_slab", "addon:smooth_sandstone_wall_slab"),
    ("red_sandstone_wall_slab_to_smooth_red_sandstone", "addon:red_sandstone_wall_slab", "addon:smooth_red_sandstone_wall_slab"),
    ("quartz_wall_slab_to_smooth_quartz", "addon:quartz_wall_slab", "addon:smooth_quartz_wall_slab"),
]
for rname, src, dst in SMELTING_RECIPES:
    fname = f"furnace_{rname}.json"
    expected_recipes.add(fname)
    write_json(os.path.join(BP, "recipes", fname), furnace(f"addon:furnace_{rname}", src, dst))

# Survival dyeing parity for Stained Glass, Wool, and Concrete Powder
for _c in DYE_COLORS:
    dye = f"minecraft:{_c}_dye"
    # 8 Mini Glass + 1 Dye -> 8 Mini Stained Glass
    fname = f"mini_{_c}_stained_glass_dyeing.json"
    expected_recipes.add(fname)
    write_json(os.path.join(BP, "recipes", fname),
               dye_ring(f"addon:mini_{_c}_stained_glass_dyeing", "addon:mini_glass", dye, f"addon:mini_{_c}_stained_glass", 8))
    # 8 Glass Wall Slabs + 1 Dye -> 8 Stained Glass Wall Slabs
    fname = f"{_c}_stained_glass_wall_slab_dyeing.json"
    expected_recipes.add(fname)
    write_json(os.path.join(BP, "recipes", fname),
               dye_ring(f"addon:{_c}_stained_glass_wall_slab_dyeing", "addon:glass_wall_slab", dye, f"addon:{_c}_stained_glass_wall_slab", 8))
    # 4 Mini Sand + 4 Mini Gravel + 1 Dye -> 8 Mini Concrete Powder (matches vanilla concrete powder recipe!)
    fname = f"mini_{_c}_concrete_powder_mixing.json"
    expected_recipes.add(fname)
    write_json(os.path.join(BP, "recipes", fname),
               shapeless_multi(
                   f"addon:mini_{_c}_concrete_powder_mixing",
                   ["addon:mini_sand"] * 4 + ["addon:mini_gravel"] * 4 + [dye],
                   f"addon:mini_{_c}_concrete_powder",
                   8,
                   "addon:mini_sand",
               ))
    # 1 White Wool + 1 Dye -> 1 Colored Wool (Mini Block & Wall Slab)
    if _c != "white":
        fname = f"mini_{_c}_wool_dyeing.json"
        expected_recipes.add(fname)
        write_json(os.path.join(BP, "recipes", fname),
                   shapeless_multi(
                       f"addon:mini_{_c}_wool_dyeing",
                       ["addon:mini_white_wool", dye],
                       f"addon:mini_{_c}_wool",
                       1,
                       "addon:mini_white_wool",
                   ))
        fname = f"{_c}_wool_wall_slab_dyeing.json"
        expected_recipes.add(fname)
        write_json(os.path.join(BP, "recipes", fname),
                   shapeless_multi(
                       f"addon:{_c}_wool_wall_slab_dyeing",
                       ["addon:white_wool_wall_slab", dye],
                       f"addon:{_c}_wool_wall_slab",
                       1,
                       "addon:white_wool_wall_slab",
                   ))

clean_generated_dir(os.path.join(BP, "recipes"), expected_recipes)
print(f"  wrote {len(expected_recipes)} recipes")


# ── 6. terrain_texture.json ─────────────────────────────────────────────────

terrain_texture = {
    "resource_pack_name": "MiniBlocksAddon",
    "texture_name": "atlas.terrain",
    "padding": 8,
    "num_mip_levels": 4,
    "texture_data": {f"{TEX_PREFIX}{k}": {"textures": v} for k, v in TEXTURE_ENTRIES.items()},
}
write_json(os.path.join(RP, "textures/terrain_texture.json"), terrain_texture)
print(f"  wrote resource_pack/textures/terrain_texture.json ({len(TEXTURE_ENTRIES)} entries)")


# ── 7. blocks.json (sounds) ─────────────────────────────────────────────────

blocks_json = {"format_version": "1.21.40"}
blocks_json["addon:cobblestone_slab"] = {"sound": "stone"}
for slug, source, hardness, sound, stone_cut, tool_type, flammable, light_emission in MINI_BLOCKS:
    blocks_json[f"addon:mini_{slug}"] = {"sound": sound}
for slug, source, hardness, stone_cut, sound, tool_type, flammable in WALL_SLABS:
    blocks_json[f"addon:{slug}_wall_slab"] = {"sound": sound}
write_json(os.path.join(RP, "blocks.json"), blocks_json)
print("  wrote resource_pack/blocks.json")


# ── 8. Slab & Mini Block Script Maps ────────────────────────────────────────

# Verified Bedrock v1.26.70.3 sound_definitions.json place/combine and break/pop sound events
SOUND_EVENTS = {
    "shroomlight":      "place.shroomlight",
    "froglight":        "place.froglight",
    "calcite":          "place.calcite",
    "snow":             "use.snow",
    "cloth":            "use.cloth",
    "stone":            "use.stone",
    "wood":             "use.wood",
    "cherry_wood":      "place.cherry_wood",
    "bamboo_wood":      "place.bamboo_wood",
    "nether_wood":      "place.nether_wood",
    "deepslate":        "place.deepslate",
    "deepslate_bricks": "place.deepslate_bricks",
    "tuff":             "place.tuff",
    "polished_tuff":    "place.tuff",
    "tuff_bricks":      "place.tuff_bricks",
    "mud_bricks":       "use.stone",
    "resin_brick":      "use.stone",
    "copper":           "place.copper",
    "nether_brick":     "place.nether_brick",
    "glass":            "use.stone",
    "grass":            "use.grass",
    "gravel":           "use.gravel",
    "moss_block":       "place.moss",
    "sand":             "use.sand",
    "iron":             "place.iron",
    "metal":            "place.iron",
    "amethyst_block":   "place.amethyst_block",
}

BREAK_SOUND_EVENTS = {
    "shroomlight":      "dig.shroomlight",
    "froglight":        "break.froglight",
    "calcite":          "break.calcite",
    "snow":             "dig.snow",
    "cloth":            "dig.cloth",
    "stone":            "dig.stone",
    "wood":             "dig.wood",
    "cherry_wood":      "break.cherry_wood",
    "bamboo_wood":      "break.bamboo_wood",
    "nether_wood":      "break.nether_wood",
    "deepslate":        "dig.deepslate",
    "deepslate_bricks": "dig.deepslate_bricks",
    "tuff":             "break.tuff",
    "polished_tuff":    "break.tuff",
    "tuff_bricks":      "break.tuff",
    "mud_bricks":       "dig.stone",
    "resin_brick":      "dig.stone",
    "copper":           "dig.copper",
    "nether_brick":     "dig.nether_brick",
    "glass":            "random.glass",
    "grass":            "dig.grass",
    "gravel":           "dig.gravel",
    "moss_block":       "dig.moss",
    "sand":             "dig.sand",
    "iron":             "break.iron",
    "metal":            "break.iron",
    "amethyst_block":   "break.amethyst_block",
}

slab_map_path = os.path.join(BP, "scripts/slab_map.js")
with open(slab_map_path, "w", encoding="utf-8") as f:
    f.write("// Generated by tools/generate_addon.py — do not edit by hand.\n")
    f.write("export const WALL_SLAB_IDS = new Set([\n")
    for slug, *_ in WALL_SLABS:
        f.write(f'  "addon:{slug}_wall_slab",\n')
    f.write("]);\n\n")

    f.write("export const MINI_BLOCK_IDS = new Set([\n")
    for slug, *_ in MINI_BLOCKS:
        f.write(f'  "addon:mini_{slug}",\n')
    f.write("]);\n\n")

    f.write("export const SLAB_TO_FULL_BLOCK = {\n")
    for slug, source, *_ in WALL_SLABS:
        f.write(f'  "addon:{slug}_wall_slab": "{source}",\n')
    f.write('  "addon:cobblestone_slab": "minecraft:cobblestone",\n')
    for slug, source, *_ in MINI_BLOCKS:
        f.write(f'  "addon:mini_{slug}": "{source}",\n')
    f.write("};\n\n")

    source_to_mini = {source: f"addon:mini_{slug}" for slug, source, *_ in MINI_BLOCKS}
    f.write("export const WALL_SLAB_TO_MINI_BLOCK = {\n")
    for slug, source, *_ in WALL_SLABS:
        if source in source_to_mini:
            f.write(f'  "addon:{slug}_wall_slab": "{source_to_mini[source]}",\n')
    f.write("};\n\n")

    f.write("export const MINI_BLOCK_TO_WALL_SLAB = {\n")
    for slug, source, *_ in WALL_SLABS:
        if source in source_to_mini:
            f.write(f'  "{source_to_mini[source]}": "addon:{slug}_wall_slab",\n')
    f.write("};\n\n")

    f.write("export const MINI_BLOCK_TO_STAIR = {\n")
    for slug, source, *_ in MINI_BLOCKS:
        if slug in MINI_SLUG_TO_STAIR:
            f.write(f'  "addon:mini_{slug}": "{MINI_SLUG_TO_STAIR[slug]}",\n')
    f.write("};\n\n")

    f.write("export const STAIR_TO_MINI_BLOCK = {\n")
    for slug, source, *_ in MINI_BLOCKS:
        if slug in MINI_SLUG_TO_STAIR:
            f.write(f'  "{MINI_SLUG_TO_STAIR[slug]}": "addon:mini_{slug}",\n')
    f.write("};\n\n")

    f.write("export const STAIR_TO_FULL_BLOCK = {\n")
    for slug, source, *_ in MINI_BLOCKS:
        if slug in MINI_SLUG_TO_STAIR:
            f.write(f'  "{MINI_SLUG_TO_STAIR[slug]}": "{source}",\n')
    f.write("};\n\n")

    f.write("export const VANILLA_SLAB_TO_MINI_BLOCK = {\n")
    for slug, source, *_ in WALL_SLABS:
        vslab = WALL_SLAB_SLUG_TO_VANILLA_SLAB.get(slug)
        if vslab and source in source_to_mini:
            f.write(f'  "{vslab}": "{source_to_mini[source]}",\n')
    f.write("};\n\n")

    f.write("export const VANILLA_SLAB_TO_FULL_BLOCK = {\n")
    for slug, source, *_ in WALL_SLABS:
        vslab = WALL_SLAB_SLUG_TO_VANILLA_SLAB.get(slug)
        if vslab:
            f.write(f'  "{vslab}": "{source}",\n')
    f.write("};\n\n")

    f.write("export const SLAB_SOUNDS = {\n")
    for slug, source, hardness, stone_cut, sound, *_ in WALL_SLABS:
        f.write(f'  "addon:{slug}_wall_slab": "{SOUND_EVENTS.get(sound, "use.stone")}",\n')
    f.write('  "addon:cobblestone_slab": "use.stone",\n')
    for slug, source, hardness, sound, *_ in MINI_BLOCKS:
        f.write(f'  "addon:mini_{slug}": "{SOUND_EVENTS.get(sound, "use.stone")}",\n')
    f.write("};\n\n")

    f.write("export const SLAB_BREAK_SOUNDS = {\n")
    for slug, source, hardness, stone_cut, sound, *_ in WALL_SLABS:
        f.write(f'  "addon:{slug}_wall_slab": "{BREAK_SOUND_EVENTS.get(sound, "dig.stone")}",\n')
    f.write('  "addon:cobblestone_slab": "dig.stone",\n')
    for slug, source, hardness, sound, *_ in MINI_BLOCKS:
        f.write(f'  "addon:mini_{slug}": "{BREAK_SOUND_EVENTS.get(sound, "dig.stone")}",\n')
    f.write("};\n\n")

    f.write("export const COPPER_SCRAPE_NEXT = {\n")
    f.write('  "addon:oxidized_cut_copper_wall_slab": "addon:weathered_cut_copper_wall_slab",\n')
    f.write('  "addon:weathered_cut_copper_wall_slab": "addon:exposed_cut_copper_wall_slab",\n')
    f.write('  "addon:exposed_cut_copper_wall_slab": "addon:cut_copper_wall_slab",\n')
    f.write('  "addon:mini_oxidized_cut_copper": "addon:mini_weathered_cut_copper",\n')
    f.write('  "addon:mini_weathered_cut_copper": "addon:mini_exposed_cut_copper",\n')
    f.write('  "addon:mini_exposed_cut_copper": "addon:mini_cut_copper",\n')
    f.write('  "addon:mini_oxidized_copper": "addon:mini_weathered_copper",\n')
    f.write('  "addon:mini_weathered_copper": "addon:mini_exposed_copper",\n')
    f.write('  "addon:mini_exposed_copper": "addon:mini_copper_block",\n')
    f.write("};\n\n")

    f.write("export const COPPER_OXIDIZE_NEXT = {\n")
    f.write('  "addon:cut_copper_wall_slab": "addon:exposed_cut_copper_wall_slab",\n')
    f.write('  "addon:exposed_cut_copper_wall_slab": "addon:weathered_cut_copper_wall_slab",\n')
    f.write('  "addon:weathered_cut_copper_wall_slab": "addon:oxidized_cut_copper_wall_slab",\n')
    f.write('  "addon:mini_cut_copper": "addon:mini_exposed_cut_copper",\n')
    f.write('  "addon:mini_exposed_cut_copper": "addon:mini_weathered_cut_copper",\n')
    f.write('  "addon:mini_weathered_cut_copper": "addon:mini_oxidized_cut_copper",\n')
    f.write('  "addon:mini_copper_block": "addon:mini_exposed_copper",\n')
    f.write('  "addon:mini_exposed_copper": "addon:mini_weathered_copper",\n')
    f.write('  "addon:mini_weathered_copper": "addon:mini_oxidized_copper",\n')
    f.write("};\n\n")

    f.write("export const FALLING_MINI_IDS = new Set([\n")
    for slug in sorted(FALLING_MINI_SLUGS):
        f.write(f'  "addon:mini_{slug}",\n')
    f.write("]);\n\n")

    f.write("export const POWDER_TO_CONCRETE = {\n")
    for _c in DYE_COLORS:
        f.write(f'  "addon:mini_{_c}_concrete_powder": "addon:mini_{_c}_concrete",\n')
    f.write("};\n\n")

    # Sealed faces per shape (only non-empty entries); main.js uses these so lava/water scripts respect solid sides.
    f.write("export const LIQUID_SEALS = {\n")
    for fam in ("wall", "mini"):
        f.write(f"  {fam}: {{\n")
        for key, faces in sorted(LIQUID_SEAL_TABLE.get(fam, {}).items()):
            if faces:
                f.write(f'    "{key}": {json.dumps(faces)},\n')
        f.write("  },\n")
    f.write("};\n\n")

    f.write("export const FLAMMABLE_IDS = new Set([\n")
    for slug, source, hardness, stone_cut, sound, tool_type, flammable in WALL_SLABS:
        if flammable:
            f.write(f'  "addon:{slug}_wall_slab",\n')
    for slug, source, hardness, sound, stone_cut, tool_type, flammable, light_emission in MINI_BLOCKS:
        if flammable:
            f.write(f'  "addon:mini_{slug}",\n')
    f.write("]);\n")
print("  wrote behavior_pack/scripts/slab_map.js")

# Showcase world builder material lists (tools/showcase_bp), grouped like the Creative menu.
_show_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "showcase_bp", "scripts", "materials.js")
os.makedirs(os.path.dirname(_show_path), exist_ok=True)
with open(_show_path, "w", encoding="utf-8") as f:
    f.write("// Generated by tools/generate_addon.py — do not edit by hand.\n")
    _fam_order = [fam for fam, _t in MENU_FAMILIES]
    _ws = sorted(WALL_SLABS, key=lambda e: _fam_order.index(menu_family(e[0])))
    _mb = sorted(MINI_BLOCKS, key=lambda e: _fam_order.index(menu_family(e[0])))
    f.write("export const WALL_SLAB_IDS = [\n")
    for slug, *_ in _ws:
        f.write(f'  "addon:{slug}_wall_slab",\n')
    f.write("];\n\nexport const MINI_BLOCK_IDS = [\n")
    for slug, *_ in _mb:
        f.write(f'  "addon:mini_{slug}",\n')
    f.write("];\n")
print("  wrote tools/showcase_bp/scripts/materials.js")


# ── 9. Lang File & languages.json ───────────────────────────────────────────

WALL_SLAB_NAMES = {
    "acacia":                    "Acacia Wall Slab",
    "andesite":                  "Andesite Wall Slab",
    "bamboo":                    "Bamboo Wall Slab",
    "birch":                     "Birch Wall Slab",
    "blackstone":                "Blackstone Wall Slab",
    "brick":                     "Brick Wall Slab",
    "cherry":                    "Cherry Wall Slab",
    "cobblestone":               "Cobblestone Wall Slab",
    "crimson":                   "Crimson Wall Slab",
    "cut_copper":                "Cut Copper Wall Slab",
    "exposed_cut_copper":        "Exposed Cut Copper Wall Slab",
    "weathered_cut_copper":      "Weathered Cut Copper Wall Slab",
    "oxidized_cut_copper":       "Oxidized Cut Copper Wall Slab",
    "cut_red_sandstone":         "Cut Red Sandstone Wall Slab",
    "cut_sandstone":             "Cut Sandstone Wall Slab",
    "dark_oak":                  "Dark Oak Wall Slab",
    "dark_prismarine":           "Dark Prismarine Wall Slab",
    "deepslate":                 "Cobbled Deepslate Wall Slab",
    "polished_deepslate":        "Polished Deepslate Wall Slab",
    "deepslate_brick":           "Deepslate Brick Wall Slab",
    "deepslate_tile":            "Deepslate Tile Wall Slab",
    "diorite":                   "Diorite Wall Slab",
    "end_stone_brick":           "End Stone Brick Wall Slab",
    "glass":                     "Glass Wall Slab",
    "granite":                   "Granite Wall Slab",
    "jungle":                    "Jungle Wall Slab",
    "mangrove":                  "Mangrove Wall Slab",
    "mossy_cobblestone":         "Mossy Cobblestone Wall Slab",
    "mossy_stone_brick":         "Mossy Stone Brick Wall Slab",
    "mud_brick":                 "Mud Brick Wall Slab",
    "nether_brick":              "Nether Brick Wall Slab",
    "oak":                       "Oak Wall Slab",
    "pale_oak":                  "Pale Oak Wall Slab",
    "polished_andesite":         "Polished Andesite Wall Slab",
    "polished_blackstone":       "Polished Blackstone Wall Slab",
    "polished_blackstone_brick": "Polished Blackstone Brick Wall Slab",
    "polished_diorite":          "Polished Diorite Wall Slab",
    "polished_granite":          "Polished Granite Wall Slab",
    "polished_tuff":             "Polished Tuff Wall Slab",
    "prismarine":                "Prismarine Wall Slab",
    "prismarine_brick":          "Prismarine Brick Wall Slab",
    "purpur":                    "Purpur Wall Slab",
    "quartz":                    "Quartz Wall Slab",
    "red_nether_brick":          "Red Nether Brick Wall Slab",
    "red_sandstone":             "Red Sandstone Wall Slab",
    "resin_brick":               "Resin Brick Wall Slab",
    "sandstone":                 "Sandstone Wall Slab",
    "smooth_quartz":             "Smooth Quartz Wall Slab",
    "smooth_red_sandstone":      "Smooth Red Sandstone Wall Slab",
    "smooth_sandstone":          "Smooth Sandstone Wall Slab",
    "smooth_stone":              "Smooth Stone Wall Slab",
    "spruce":                    "Spruce Wall Slab",
    "stone_brick":               "Stone Brick Wall Slab",
    "stone":                     "Stone Wall Slab",
    "tuff":                      "Tuff Wall Slab",
    "tuff_brick":                "Tuff Brick Wall Slab",
    "warped":                    "Warped Wall Slab",
}

MINI_BLOCK_NAMES = {
    # 1:1 Wall Slab Parity (57)
    "oak_planks":                 "Mini Oak Planks",
    "spruce_planks":              "Mini Spruce Planks",
    "birch_planks":               "Mini Birch Planks",
    "jungle_planks":              "Mini Jungle Planks",
    "acacia_planks":              "Mini Acacia Planks",
    "dark_oak_planks":            "Mini Dark Oak Planks",
    "mangrove_planks":            "Mini Mangrove Planks",
    "cherry_planks":              "Mini Cherry Planks",
    "bamboo_planks":              "Mini Bamboo Planks",
    "pale_oak_planks":            "Mini Pale Oak Planks",
    "crimson_planks":             "Mini Crimson Planks",
    "warped_planks":              "Mini Warped Planks",
    "stone":                      "Mini Stone",
    "smooth_stone":               "Mini Smooth Stone",
    "cobblestone":                "Mini Cobblestone",
    "mossy_cobblestone":          "Mini Mossy Cobblestone",
    "stone_bricks":               "Mini Stone Bricks",
    "mossy_stone_bricks":         "Mini Mossy Stone Bricks",
    "granite":                    "Mini Granite",
    "polished_granite":           "Mini Polished Granite",
    "diorite":                    "Mini Diorite",
    "polished_diorite":           "Mini Polished Diorite",
    "andesite":                   "Mini Andesite",
    "polished_andesite":          "Mini Polished Andesite",
    "cobbled_deepslate":          "Mini Cobbled Deepslate",
    "polished_deepslate":         "Mini Polished Deepslate",
    "deepslate_bricks":           "Mini Deepslate Bricks",
    "deepslate_tiles":            "Mini Deepslate Tiles",
    "tuff":                       "Mini Tuff",
    "polished_tuff":              "Mini Polished Tuff",
    "tuff_bricks":                "Mini Tuff Bricks",
    "brick":                      "Mini Brick",
    "mud_bricks":                 "Mini Mud Bricks",
    "resin_bricks":               "Mini Resin Bricks",
    "sandstone":                  "Mini Sandstone",
    "cut_sandstone":              "Mini Cut Sandstone",
    "smooth_sandstone":           "Mini Smooth Sandstone",
    "red_sandstone":              "Mini Red Sandstone",
    "cut_red_sandstone":          "Mini Cut Red Sandstone",
    "smooth_red_sandstone":       "Mini Smooth Red Sandstone",
    "quartz_block":               "Mini Quartz Block",
    "smooth_quartz":              "Mini Smooth Quartz",
    "prismarine":                 "Mini Prismarine",
    "prismarine_bricks":          "Mini Prismarine Bricks",
    "dark_prismarine":            "Mini Dark Prismarine",
    "nether_brick":               "Mini Nether Brick",
    "red_nether_brick":           "Mini Red Nether Brick",
    "blackstone":                 "Mini Blackstone",
    "polished_blackstone":        "Mini Polished Blackstone",
    "polished_blackstone_bricks": "Mini Polished Blackstone Bricks",
    "end_stone_brick":            "Mini End Stone Brick",
    "purpur_block":               "Mini Purpur Block",
    "cut_copper":                 "Mini Cut Copper",
    "exposed_cut_copper":         "Mini Exposed Cut Copper",
    "weathered_cut_copper":       "Mini Weathered Cut Copper",
    "oxidized_cut_copper":        "Mini Oxidized Cut Copper",
    "glass":                      "Mini Glass",
    # Extended Territory (14)
    "obsidian":                   "Mini Obsidian",
    "bookshelf":                  "Mini Bookshelf",
    "glowstone":                  "Mini Glowstone",
    "sea_lantern":                "Mini Sea Lantern",
    "iron_block":                 "Mini Block of Iron",
    "gold_block":                 "Mini Block of Gold",
    "diamond_block":              "Mini Block of Diamond",
    "emerald_block":              "Mini Block of Emerald",
    "copper_block":               "Mini Block of Copper",
    "exposed_copper":             "Mini Exposed Copper",
    "weathered_copper":           "Mini Weathered Copper",
    "oxidized_copper":            "Mini Oxidized Copper",
    "amethyst_block":             "Mini Block of Amethyst",
    "dirt":                       "Mini Dirt",
    "grass_block":                "Mini Grass Block",
    "moss_block":                 "Mini Moss Block",
    "sand":                       "Mini Sand",
}
for (_ws, _ms, *_rest) in EXTRA_FAMILIES:
    WALL_SLAB_NAMES[_ws] = f"{EXTRA_NAMES[_ws]} Wall Slab"
    MINI_BLOCK_NAMES[_ms] = f"Mini {EXTRA_NAMES[_ms]}"
for (_ms, *_rest) in FALLING_EXTRA + LIGHT_ICE_EXTRA:
    MINI_BLOCK_NAMES[_ms] = f"Mini {EXTRA_NAMES[_ms]}"
for _c in DYE_COLORS:
    for _kind, _label in (("concrete", "Concrete"), ("wool", "Wool"), ("stained_glass", "Stained Glass")):
        WALL_SLAB_NAMES[f"{_c}_{_kind}"] = f"{DYE_DISPLAY[_c]} {_label} Wall Slab"
        MINI_BLOCK_NAMES[f"{_c}_{_kind}"] = f"Mini {DYE_DISPLAY[_c]} {_label}"

lang_entries = [
    "## Mini Blocks Add-on — en_US Localization",
    "",
    "pack.name=Mini Blocks Add-on",
    "pack.description=Wall slabs, progressive mini blocks, directional placement, and combining! Bedrock 26.70 successor to the classic MCPE Mini Blocks Mod.",
    "",
    "## Creative Menu Expandable Groups",
    *[f"addon:itemGroup.name.{fam}={title}" for fam, title in MENU_FAMILIES],
    "",
    "tile.addon:cobblestone_slab.name=Cobblestone Slab",
    "",
    "## Mini Blocks",
]
for slug, *_ in MINI_BLOCKS:
    lang_entries.append(f"tile.addon:mini_{slug}.name={MINI_BLOCK_NAMES[slug]}")

lang_entries.append("")
lang_entries.append("## Wall Slabs")
for slug, *_ in WALL_SLABS:
    lang_entries.append(f"tile.addon:{slug}_wall_slab.name={WALL_SLAB_NAMES[slug]}")

for pack_dir in (RP, BP):
    lang_path = os.path.join(pack_dir, "texts/en_US.lang")
    os.makedirs(os.path.dirname(lang_path), exist_ok=True)
    with open(lang_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lang_entries) + "\n")
    write_json(os.path.join(pack_dir, "texts/languages.json"), ["en_US"])
print("  wrote resource_pack/texts/en_US.lang & behavior_pack/texts/en_US.lang")


# ── 10. Packaging Helper ────────────────────────────────────────────────────

def package_addon(dist_dir=None, download_dir="/storage/emulated/0/Download", channel="stable", beta_label=None):
    import shutil
    import subprocess
    import uuid
    import zipfile

    if not dist_dir:
        dist_dir = os.path.join(REPO, "dist")
    os.makedirs(dist_dir, exist_ok=True)

    is_beta = channel == "beta"
    if is_beta:
        with open(os.path.join(BP, "manifest.json"), encoding="utf-8") as fh:
            base_ver = ".".join(str(x) for x in json.load(fh)["header"]["version"])
        label = beta_label or f"{base_ver}-beta.1"
        suffix = f"-beta"
        bp_name = f"MiniBlocks_Behavior{suffix}.mcpack"
        rp_name = f"MiniBlocks_Resource{suffix}.mcpack"
        addon_name = f"MiniBlocksAddon-{label}.mcaddon"
    else:
        label = None
        bp_name = "MiniBlocks_Behavior.mcpack"
        rp_name = "MiniBlocks_Resource.mcpack"
        addon_name = "MiniBlocksAddon.mcaddon"

    bp_pack = os.path.join(dist_dir, bp_name)
    rp_pack = os.path.join(dist_dir, rp_name)
    addon_file = os.path.join(dist_dir, addon_name)

    def beta_uuid(orig):
        return str(uuid.uuid5(uuid.NAMESPACE_URL, f"miniblocks-beta:{orig}"))

    def transform_manifest(path, is_bp):
        with open(path, encoding="utf-8") as fh:
            doc = json.load(fh)
        doc["header"]["uuid"] = beta_uuid(doc["header"]["uuid"])
        doc["header"]["name"] = f"{doc['header']['name']} [Beta {label}]"
        doc["header"]["description"] = (
            f"[BETA {label} - use a separate test world] {doc['header']['description']}"
        )
        for mod in doc.get("modules", []):
            mod["uuid"] = beta_uuid(mod["uuid"])
        if is_bp:
            for dep in doc.get("dependencies", []):
                if "uuid" in dep:
                    dep["uuid"] = beta_uuid(dep["uuid"])
        return json.dumps(doc, indent=4, ensure_ascii=False).encode("utf-8")

    def zip_folder(folder_path, output_path, is_bp=False):
        with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as z:
            for root, dirs, files in os.walk(folder_path):
                dirs.sort()
                for file in sorted(files):
                    full_path = os.path.join(root, file)
                    rel_path = os.path.relpath(full_path, folder_path)
                    if is_beta and rel_path == "manifest.json":
                        z.writestr(rel_path, transform_manifest(full_path, is_bp))
                    else:
                        z.write(full_path, rel_path)

    print(f"Packaging behavior pack ({bp_name})...")
    zip_folder(BP, bp_pack, is_bp=True)
    print(f"Packaging resource pack ({rp_name})...")
    zip_folder(RP, rp_pack, is_bp=False)

    print(f"Packaging combined .mcaddon bundle ({addon_name})...")
    with zipfile.ZipFile(addon_file, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(bp_pack, os.path.basename(bp_pack))
        z.write(rp_pack, os.path.basename(rp_pack))

    print(f"  [OK] Built {os.path.relpath(addon_file, REPO)}")

    if os.path.exists(download_dir) and os.access(download_dir, os.W_OK):
        print(f"Syncing to Android shared storage ({download_dir})...")
        for src in [bp_pack, rp_pack, addon_file]:
            dst = os.path.join(download_dir, os.path.basename(src))
            shutil.copy2(src, dst)
            print(f"  [OK] Copied {os.path.basename(src)} -> {download_dir}/")

        try:
            subprocess.run([
                "am", "broadcast", "-a", "android.intent.action.MEDIA_SCANNER_SCAN_FILE",
                "-d", f"file://{os.path.join(download_dir, addon_name)}",
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            print("  [OK] Triggered Android media scanner broadcast")
        except Exception:
            pass


if __name__ == "__main__":
    import sys
    if "--beta" in sys.argv:
        package_addon(channel="beta")
    elif "--package" in sys.argv or "-p" in sys.argv:
        package_addon()
