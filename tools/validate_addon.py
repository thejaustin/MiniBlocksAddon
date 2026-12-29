#!/usr/bin/env python3
"""Automated validator for MiniBlocksAddon (Bedrock 1.26.70).

Checks:
  1. JSON syntax across all behavior_pack/ and resource_pack/ files
  2. Bedrock 1.26.70 block schema compliance (min/max collision_box, base_time_to_destroy,
     selection_box bounds, textures, loot tables, geometries, custom components)
  3. Multi-cube geometry interior-face culling (zero internal seams, zero missing exterior faces)
  4. Exact 8-octant volume conservation across all recipes (0 imbalances)
  5. Exact furnace-fuel volume conservation across all flammable wood items (0 exploits)
  6. JS import/export matching and bracket balance across scripts/
  7. Manifest version & min_engine_version consistency
"""

import json
import os
import re
import sys
import zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BP = os.path.join(REPO, "behavior_pack")
RP = os.path.join(REPO, "resource_pack")


def octants(item_id):
    if item_id.startswith("addon:mini_"):
        return 1
    if item_id.endswith("_wall_slab") or item_id == "addon:cobblestone_slab":
        return 4
    if item_id.startswith("minecraft:") and item_id.endswith("_dye"):
        return 0
    if item_id.startswith("minecraft:") and item_id.endswith("_slab"):
        return 4
    if item_id.startswith("minecraft:") and item_id.endswith("_stairs"):
        return 6
    if item_id.startswith("minecraft:"):
        return 8
    return None


def strip_js(src):
    out = []
    i = 0
    n = len(src)
    while i < n:
        c = src[i]
        if c == "/" and i + 1 < n and src[i + 1] == "/":
            while i < n and src[i] != "\n":
                i += 1
        elif c == "/" and i + 1 < n and src[i + 1] == "*":
            i += 2
            while i + 1 < n and not (src[i] == "*" and src[i + 1] == "/"):
                i += 1
            i += 2
        elif c in ('"', "'", "`"):
            q = c
            i += 1
            while i < n and src[i] != q:
                if src[i] == "\\":
                    i += 2
                else:
                    i += 1
            i += 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def main():
    errors = []
    json_count = 0

    # 1. Parse every JSON file
    for root_dir in (BP, RP):
        for root, _, files in os.walk(root_dir):
            for fname in files:
                if fname.endswith(".json"):
                    path = os.path.join(root, fname)
                    try:
                        with open(path, encoding="utf-8") as fh:
                            json.load(fh)
                        json_count += 1
                    except Exception as exc:
                        errors.append(f"Invalid JSON {os.path.relpath(path, REPO)}: {exc}")

    # 2. Load geometries and textures
    geos = {}
    models_dir = os.path.join(RP, "models", "blocks")
    for fname in sorted(os.listdir(models_dir)):
        if fname.endswith(".geo.json"):
            with open(os.path.join(models_dir, fname), encoding="utf-8") as fh:
                doc = json.load(fh)
            gid = doc["minecraft:geometry"][0]["description"]["identifier"]
            geos[gid] = doc["minecraft:geometry"][0]["bones"][0]["cubes"]

    with open(os.path.join(RP, "textures", "terrain_texture.json"), encoding="utf-8") as fh:
        tex_keys = set(json.load(fh)["texture_data"].keys())

    # 3. Validate all blocks against Bedrock 1.26.70 rules
    def check_col(col, ctx):
        if not isinstance(col, list) or len(col) == 0 or len(col) > 32:
            errors.append(f"{ctx}: invalid collision_box array")
            return
        for box in col:
            if "origin" in box or "size" in box:
                errors.append(f"{ctx}: legacy origin/size in collision_box: {box}")
            if "min" not in box or "max" not in box:
                errors.append(f"{ctx}: missing min/max in collision_box: {box}")
                continue
            mn, mx = box["min"], box["max"]
            if not (0 <= mn[0] < mx[0] <= 16 and 0 <= mn[1] < mx[1] <= 24 and 0 <= mn[2] < mx[2] <= 16):
                errors.append(f"{ctx}: collision_box out of bounds: {box}")

    def check_sel(sel, ctx):
        if not isinstance(sel, dict) or "origin" not in sel or "size" not in sel:
            errors.append(f"{ctx}: invalid selection_box: {sel}")
            return
        o, s = sel["origin"], sel["size"]
        if not (-8 <= o[0] and o[0] + s[0] <= 8 and 0 <= o[1] and o[1] + s[1] <= 16 and -8 <= o[2] and o[2] + s[2] <= 8):
            errors.append(f"{ctx}: selection_box out of bounds: {sel}")

    blocks_dir = os.path.join(BP, "blocks")
    block_files = sorted(f for f in os.listdir(blocks_dir) if f.endswith(".json"))
    for fname in block_files:
        with open(os.path.join(blocks_dir, fname), encoding="utf-8") as fh:
            doc = json.load(fh)
        if doc.get("format_version") != "1.26.70":
            errors.append(f"{fname}: format_version != 1.26.70")
        blk = doc["minecraft:block"]
        desc = blk["description"]
        comps = blk["components"]
        mining = comps.get("minecraft:destructible_by_mining", {})
        if "seconds_to_destroy" in mining or "base_time_to_destroy" not in mining:
            errors.append(f"{fname}: destructible_by_mining must use base_time_to_destroy")
        check_col(comps["minecraft:collision_box"], fname)
        check_sel(comps["minecraft:selection_box"], fname)
        if comps["minecraft:geometry"] not in geos:
            errors.append(f"{fname}: unknown geometry {comps['minecraft:geometry']}")
        iv = comps.get("minecraft:item_visual", {})
        if iv.get("geometry") not in geos:
            errors.append(f"{fname}: unknown item_visual geometry {iv.get('geometry')}")
        if "minecraft:loot" in comps and not os.path.isfile(os.path.join(BP, comps["minecraft:loot"])):
            errors.append(f"{fname}: missing loot table {comps['minecraft:loot']}")
        for m in comps["minecraft:material_instances"].values():
            if m["texture"] not in tex_keys:
                errors.append(f"{fname}: unknown texture {m['texture']}")
        dp = comps.get("minecraft:destruction_particles", {})
        if "texture" in dp and dp["texture"] not in tex_keys:
            errors.append(f"{fname}: unknown particle texture {dp['texture']}")
        cr = comps.get("minecraft:connection_rule")
        if cr is not None:
            if cr.get("accepts_connections_from") not in ("none", "only_fences", "all"):
                errors.append(f"{fname}: invalid connection_rule {cr}")
        inst = comps.get("minecraft:instrument_sound")
        if inst is not None:
            valid_inst = {
                "note.harp", "note.bd", "note.snare", "note.hat", "note.bassattack",
                "note.flute", "note.bell", "note.guitar", "note.chime", "note.xylophone",
                "note.iron_xylophone", "note.cow_bell", "note.didgeridoo", "note.bit",
                "note.banjo", "note.pling", "note.trumpet", "note.trumpet_exposed",
                "note.trumpet_weathered", "note.trumpet_oxidized", "note.none",
            }
            for face_k, snd_v in inst.items():
                if face_k not in ("up", "down") or snd_v not in valid_inst:
                    errors.append(f"{fname}: invalid instrument_sound {inst}")
        if fname.endswith("_wool_wall_slab.json") or fname.endswith("_wool.json"):
            vp = comps.get("minecraft:vibration_properties", {})
            if not (vp.get("dampen_vibrations") and vp.get("occlude_vibrations")):
                errors.append(f"{fname}: wool block missing vibration_properties dampen/occlude")
        flam = comps.get("minecraft:flammable")
        if flam is not None and flam.get("lava_flammable") not in ("always", "never"):
            errors.append(f"{fname}: invalid flammable.lava_flammable {flam}")
        if fname.endswith("_wall_slab.json"):
            if "minecraft:neighbor_change" not in comps or "addon:wall_slab_connect" not in comps:
                errors.append(f"{fname}: missing neighbor_change / addon:wall_slab_connect")
        if fname.startswith("mini_"):
            if "minecraft:placement_direction" not in desc.get("traits", {}):
                errors.append(f"{fname}: missing placement_direction trait")
            if "addon:mini_block_place" not in comps:
                errors.append(f"{fname}: missing addon:mini_block_place")
            if fname not in ("mini_glass.json", "mini_glowstone.json", "mini_sea_lantern.json") and not fname.endswith(("_stained_glass.json", "_tinted_glass.json", "_froglight.json")):
                tags = comps.get("minecraft:tags", [])
                valid_tools = {
                    "minecraft:is_axe_item_destructible",
                    "minecraft:is_pickaxe_item_destructible",
                    "minecraft:is_shovel_item_destructible",
                    "minecraft:is_hoe_item_destructible",
                    "minecraft:is_shears_item_destructible",
                }
                if not any(t in valid_tools for t in tags):
                    errors.append(f"{fname}: missing valid tool destructibility tag")
        for idx, perm in enumerate(blk.get("permutations", [])):
            pc = perm["components"]
            if "minecraft:collision_box" in pc:
                check_col(pc["minecraft:collision_box"], f"{fname}[perm {idx}]")
            if "minecraft:selection_box" in pc:
                check_sel(pc["minecraft:selection_box"], f"{fname}[perm {idx}]")
            if "minecraft:geometry" in pc and pc["minecraft:geometry"] not in geos:
                errors.append(f"{fname}[perm {idx}]: unknown geometry {pc['minecraft:geometry']}")

    # 4. Multi-cube geometry seam / face check
    for gid, cubes in geos.items():
        if len(cubes) > 1:
            occ = {(tuple(c["origin"]), tuple(c["size"])) for c in cubes}
            for c in cubes:
                ox, oy, oz = c["origin"]
                sx, sy, sz = c["size"]
                uv = c["uv"]
                checks = [
                    ("north", (ox, oy, oz - sz)),
                    ("south", (ox, oy, oz + sz)),
                    ("east",  (ox - sx, oy, oz)),
                    ("west",  (ox + sx, oy, oz)),
                    ("up",    (ox, oy + sy, oz)),
                    ("down",  (ox, oy - sy, oz)),
                ]
                for face, nb in checks:
                    if (nb, (sx, sy, sz)) in occ and face in uv:
                        errors.append(f"{gid}: cube {c['origin']} has unculled internal face '{face}'")
                    if (nb, (sx, sy, sz)) not in occ and face not in uv:
                        errors.append(f"{gid}: cube {c['origin']} missing exterior face '{face}'")

    # 5. Recipe 8-octant volume conservation
    recipes_dir = os.path.join(BP, "recipes")
    recipe_files = sorted(f for f in os.listdir(recipes_dir) if f.endswith(".json"))
    for fname in recipe_files:
        with open(os.path.join(recipes_dir, fname), encoding="utf-8") as fh:
            doc = json.load(fh)
        if "minecraft:recipe_shaped" in doc:
            r = doc["minecraft:recipe_shaped"]
            in_vol = sum(octants(r["key"][ch]["item"]) for row in r["pattern"] for ch in row if ch != " ")
            out_vol = octants(r["result"]["item"]) * r["result"].get("count", 1)
            if in_vol != out_vol:
                errors.append(f"Recipe volume mismatch {fname}: in={in_vol} out={out_vol}")
        elif "minecraft:recipe_shapeless" in doc:
            r = doc["minecraft:recipe_shapeless"]
            in_vol = sum(octants(ing["item"]) * ing.get("count", 1) for ing in r["ingredients"])
            out_vol = octants(r["result"]["item"]) * r["result"].get("count", 1)
            if in_vol != out_vol:
                errors.append(f"Recipe volume mismatch {fname}: in={in_vol} out={out_vol}")
        elif "minecraft:recipe_furnace" in doc:
            r = doc["minecraft:recipe_furnace"]
            inp = r["input"]["item"] if isinstance(r["input"], dict) else r["input"]
            out = r["output"]["item"] if isinstance(r["output"], dict) else r["output"]
            if octants(inp) != octants(out):
                errors.append(f"Furnace recipe volume mismatch {fname}: in={octants(inp)} out={octants(out)}")

    # 6. Fuel item conservation
    items_dir = os.path.join(BP, "items")
    fuel_count = 0
    if os.path.isdir(items_dir):
        for fname in sorted(f for f in os.listdir(items_dir) if f.endswith(".json")):
            with open(os.path.join(items_dir, fname), encoding="utf-8") as fh:
                doc = json.load(fh)
            it = doc["minecraft:item"]
            iid = it["description"]["identifier"]
            dur = it["components"]["minecraft:fuel"]["duration"]
            expected = 15.0 * (octants(iid) / 8.0)
            if abs(dur - expected) > 1e-6:
                errors.append(f"Fuel mismatch {fname}: {dur}s != expected {expected}s")
            fuel_count += 1

    # 7. JS import/export, SHAPE_COUNT parity & bracket balance
    with open(os.path.join(BP, "scripts", "slab_map.js"), encoding="utf-8") as fh:
        slab_map_src = fh.read()
    with open(os.path.join(BP, "scripts", "main.js"), encoding="utf-8") as fh:
        main_src = fh.read()

    m_sc = re.search(r"const SHAPE_COUNT\s*=\s*\{([^}]+)\}", main_src)
    shape_count_keys = set(re.findall(r"(\w+)\s*:\s*\d+", m_sc.group(1))) if m_sc else set()
    with open(os.path.join(BP, "blocks", "mini_oak_planks.json"), encoding="utf-8") as fh:
        mini_shapes = set(json.load(fh)["minecraft:block"]["description"]["states"]["addon:shape"])
    missing_shapes = mini_shapes - shape_count_keys
    if missing_shapes:
        errors.append(f"main.js SHAPE_COUNT missing mini block shapes: {sorted(missing_shapes)}")

    exports = set(re.findall(r"export const (\w+)", slab_map_src))
    m_imp = re.search(r'import\s*\{([^}]+)\}\s*from\s*"\.\/slab_map\.js"', main_src)
    imports = {x.strip() for x in m_imp.group(1).split(",") if x.strip()} if m_imp else set()
    missing_imp = imports - exports
    if missing_imp:
        errors.append(f"main.js imports missing from slab_map.js: {missing_imp}")

    for label, src in (("main.js", main_src), ("slab_map.js", slab_map_src)):
        stack = []
        pairs = {")": "(", "]": "[", "}": "{"}
        for ch in strip_js(src):
            if ch in "([{":
                stack.append(ch)
            elif ch in ")]}":
                if not stack or stack[-1] != pairs[ch]:
                    errors.append(f"{label}: mismatched closing '{ch}'")
                    break
                stack.pop()
        if stack:
            errors.append(f"{label}: unclosed brackets: {stack}")

    # 8. Manifest consistency
    with open(os.path.join(BP, "manifest.json"), encoding="utf-8") as fh:
        bp_m = json.load(fh)
    with open(os.path.join(RP, "manifest.json"), encoding="utf-8") as fh:
        rp_m = json.load(fh)
    if bp_m["header"]["version"] != rp_m["header"]["version"]:
        errors.append("BP/RP manifest header versions differ")
    if bp_m["header"]["min_engine_version"] != rp_m["header"]["min_engine_version"]:
        errors.append("BP/RP min_engine_version differ")
    rp_uuid = rp_m["header"]["uuid"]
    for dep in bp_m.get("dependencies", []):
        if dep.get("uuid") == rp_uuid and dep.get("version") != rp_m["header"]["version"]:
            errors.append(f"BP dependency RP version {dep.get('version')} != RP header {rp_m['header']['version']}")

    manifest_ver = ".".join(str(x) for x in bp_m["header"]["version"])
    m_av = re.search(r'const ADDON_VERSION\s*=\s*"([^"]+)"', main_src)
    if not m_av:
        errors.append("main.js missing ADDON_VERSION constant")
    elif m_av.group(1) != manifest_ver:
        errors.append(f"main.js ADDON_VERSION ({m_av.group(1)}) != manifest version ({manifest_ver})")
    if "Mini Blocks Add-on v${ADDON_VERSION}" not in main_src:
        errors.append("main.js welcome message should interpolate v${ADDON_VERSION}")

    # 9. Packaged archive integrity (if dist/ exists)
    dist_dir = os.path.join(REPO, "dist")
    if os.path.isdir(dist_dir):
        for pkg in ("MiniBlocks_Behavior.mcpack", "MiniBlocks_Resource.mcpack", "MiniBlocksAddon.mcaddon"):
            p_path = os.path.join(dist_dir, pkg)
            if os.path.isfile(p_path):
                try:
                    with zipfile.ZipFile(p_path, "r") as zf:
                        names = set(zf.namelist())
                        if pkg.endswith(".mcpack") and "manifest.json" not in names:
                            errors.append(f"dist/{pkg}: missing manifest.json")
                        if pkg.endswith(".mcaddon") and not {"MiniBlocks_Behavior.mcpack", "MiniBlocks_Resource.mcpack"}.issubset(names):
                            errors.append(f"dist/{pkg}: missing nested .mcpack archives")
                except zipfile.BadZipFile:
                    errors.append(f"dist/{pkg}: corrupted zip archive")

    print(
        f"Validated {json_count} JSON files | {len(block_files)} blocks | {len(geos)} geometries | "
        f"{len(recipe_files)} recipes | {fuel_count} fuel items | 2 JS modules."
    )
    if errors:
        print(f"FAILED with {len(errors)} error(s):")
        for e in errors[:30]:
            print("  -", e)
        sys.exit(1)
    print("[OK] All Bedrock 1.26.70 schema, geometry, volume, fuel, and script checks passed!")


if __name__ == "__main__":
    main()
