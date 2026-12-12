#!/usr/bin/env python3
"""Create a clean, ready-to-play Bedrock 1.26.70 Flat Creative Showcase World for Mini Blocks.

Installs `MiniBlocks Showcase` into every local Minecraft Bedrock user profile on Windows,
enabling MiniBlocks_Dev (v2.9.0), MiniBlocks_Showcase_BP (tools/showcase_bp; auto-builds the gallery
on first spawn and rebuilds it when the layout changes), and TreeFeller_Dev (if installed).
"""

import json
import os
import shutil
import struct
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MC_USERS = os.path.expandvars(r"%APPDATA%\Minecraft Bedrock\Users")
SHARED_MOJANG = os.path.join(MC_USERS, "Shared", "games", "com.mojang")
SHOWCASE_FOLDER = "MiniBlocksShowcase="


# ── Exact Little-Endian Bedrock NBT Reader / Writer ──────────────────────────

def read_nbt(buf):
    pos = 0

    def r_str():
        nonlocal pos
        n, = struct.unpack_from("<H", buf, pos); pos += 2
        s = buf[pos:pos + n].decode("utf-8"); pos += n
        return s

    def r_payload(tid):
        nonlocal pos
        if tid == 1: v, = struct.unpack_from("<b", buf, pos); pos += 1; return v
        if tid == 2: v, = struct.unpack_from("<h", buf, pos); pos += 2; return v
        if tid == 3: v, = struct.unpack_from("<i", buf, pos); pos += 4; return v
        if tid == 4: v, = struct.unpack_from("<q", buf, pos); pos += 8; return v
        if tid == 5: v, = struct.unpack_from("<f", buf, pos); pos += 4; return v
        if tid == 6: v, = struct.unpack_from("<d", buf, pos); pos += 8; return v
        if tid == 7:
            n, = struct.unpack_from("<i", buf, pos); pos += 4
            v = buf[pos:pos + n]; pos += n; return v
        if tid == 8: return r_str()
        if tid == 9:
            et, n = struct.unpack_from("<bi", buf, pos); pos += 5
            return (et, [r_payload(et) for _ in range(n)])
        if tid == 10:
            items = []
            while True:
                t = buf[pos]; pos += 1
                if t == 0: break
                k = r_str()
                items.append([k, t, r_payload(t)])
            return items
        if tid == 11:
            n, = struct.unpack_from("<i", buf, pos); pos += 4
            v = list(struct.unpack_from(f"<{n}i", buf, pos)); pos += 4 * n; return v
        if tid == 12:
            n, = struct.unpack_from("<i", buf, pos); pos += 4
            v = list(struct.unpack_from(f"<{n}q", buf, pos)); pos += 8 * n; return v
        raise ValueError(f"Unsupported NBT tag {tid} at {pos}")

    root_tid = buf[pos]; pos += 1
    root_name = r_str()
    root_val = r_payload(root_tid)
    assert pos == len(buf), f"NBT trailing bytes: {pos} != {len(buf)}"
    return root_tid, root_name, root_val


def write_nbt(root_tid, root_name, root_val):
    out = bytearray()

    def w_str(s):
        b = s.encode("utf-8")
        out.extend(struct.pack("<H", len(b)))
        out.extend(b)

    def w_payload(tid, val):
        if tid == 1: out.extend(struct.pack("<b", val))
        elif tid == 2: out.extend(struct.pack("<h", val))
        elif tid == 3: out.extend(struct.pack("<i", val))
        elif tid == 4: out.extend(struct.pack("<q", val))
        elif tid == 5: out.extend(struct.pack("<f", val))
        elif tid == 6: out.extend(struct.pack("<d", val))
        elif tid == 7: out.extend(struct.pack("<i", len(val))); out.extend(val)
        elif tid == 8: w_str(val)
        elif tid == 9:
            et, lst = val
            out.extend(struct.pack("<bi", et, len(lst)))
            for item in lst:
                w_payload(et, item)
        elif tid == 10:
            for k, t, v in val:
                out.append(t)
                w_str(k)
                w_payload(t, v)
            out.append(0)
        elif tid == 11:
            out.extend(struct.pack("<i", len(val)))
            if val: out.extend(struct.pack(f"<{len(val)}i", *val))
        elif tid == 12:
            out.extend(struct.pack("<i", len(val)))
            if val: out.extend(struct.pack(f"<{len(val)}q", *val))
        else:
            raise ValueError(f"Unsupported NBT tag {tid}")

    out.append(root_tid)
    w_str(root_name)
    w_payload(root_tid, root_val)
    return bytes(out)


def find_template_level_dat():
    for uid in sorted(os.listdir(MC_USERS)):
        if uid == "Shared":
            continue
        wdir = os.path.join(MC_USERS, uid, "games", "com.mojang", "minecraftWorlds")
        if not os.path.isdir(wdir):
            continue
        for w in sorted(os.listdir(wdir)):
            if w == SHOWCASE_FOLDER:
                continue
            p = os.path.join(wdir, w, "level.dat")
            if os.path.isfile(p):
                return p
    raise FileNotFoundError("No existing Bedrock level.dat found to use as schema template.")


def build_showcase_level_dat(template_path):
    raw = open(template_path, "rb").read()
    header_ver, payload_len = struct.unpack_from("<II", raw, 0)
    payload = raw[8:8 + payload_len]
    root_tid, root_name, entries = read_nbt(payload)

    overrides = {
        "LevelName": "MiniBlocks Showcase",
        "Generator": 2,                  # Flat world
        "GameType": 1,                   # Creative
        "Difficulty": 0,                 # Peaceful
        "SpawnX": 0,
        "SpawnY": 32767,                 # Auto surface spawn (Y=-60 on post-1.18 flat)
        "SpawnZ": 0,
        "commandsEnabled": 1,
        "dodaylightcycle": 0,
        "doweathercycle": 0,
        "domobspawning": 0,
        "Time": 6000,                    # High noon
        "hasBeenLoadedInCreative": 1,
        "LastPlayed": int(time.time()),
        "RandomSeed": 20260900,
    }
    for entry in entries:
        if entry[0] in overrides:
            entry[2] = overrides[entry[0]]

    new_payload = write_nbt(root_tid, root_name, entries)
    # Round-trip sanity check
    read_nbt(new_payload)
    return struct.pack("<II", header_ver, len(new_payload)) + new_payload


def main():
    template = find_template_level_dat()
    level_dat_bytes = build_showcase_level_dat(template)

    # Install the Showcase builder pack from the repo (tools/showcase_bp) + the MiniBlocks icon
    icon_src = os.path.join(REPO, "behavior_pack", "pack_icon.png")
    showcase_bp = os.path.join(SHARED_MOJANG, "development_behavior_packs", "MiniBlocks_Showcase_BP")
    showcase_src = os.path.join(REPO, "tools", "showcase_bp")
    if os.path.isdir(showcase_src):
        if os.path.isdir(showcase_bp):
            shutil.rmtree(showcase_bp)
        shutil.copytree(showcase_src, showcase_bp)
    if os.path.isfile(icon_src) and os.path.isdir(showcase_bp):
        shutil.copy2(icon_src, os.path.join(showcase_bp, "pack_icon.png"))

    bp_man = json.load(open(os.path.join(REPO, "behavior_pack", "manifest.json"), encoding="utf-8"))
    rp_man = json.load(open(os.path.join(REPO, "resource_pack", "manifest.json"), encoding="utf-8"))
    show_man = json.load(open(os.path.join(REPO, "tools", "showcase_bp", "manifest.json"), encoding="utf-8"))

    world_bps = [
        {"pack_id": bp_man["header"]["uuid"], "version": bp_man["header"]["version"]},
        {"pack_id": show_man["header"]["uuid"], "version": show_man["header"]["version"]},
    ]
    world_rps = [
        {"pack_id": rp_man["header"]["uuid"], "version": rp_man["header"]["version"]},
    ]

    # Include TreeFeller_Dev if installed (for Zone 8 Tree Feller Grove)
    tf_bp = os.path.join(SHARED_MOJANG, "development_behavior_packs", "TreeFeller_Dev", "manifest.json")
    tf_rp = os.path.join(SHARED_MOJANG, "development_resource_packs", "TreeFeller_Dev", "manifest.json")
    if os.path.isfile(tf_bp) and os.path.isfile(tf_rp):
        tfb = json.load(open(tf_bp, encoding="utf-8"))
        tfr = json.load(open(tf_rp, encoding="utf-8"))
        world_bps.append({"pack_id": tfb["header"]["uuid"], "version": tfb["header"]["version"]})
        world_rps.append({"pack_id": tfr["header"]["uuid"], "version": tfr["header"]["version"]})

    installed = 0
    for uid in sorted(os.listdir(MC_USERS)):
        if uid == "Shared":
            continue
        wdir = os.path.join(MC_USERS, uid, "games", "com.mojang", "minecraftWorlds")
        if not os.path.isdir(wdir):
            continue
        target = os.path.join(wdir, SHOWCASE_FOLDER)
        if os.path.isdir(target):
            shutil.rmtree(target)
        os.makedirs(os.path.join(target, "db"), exist_ok=True)
        with open(os.path.join(target, "level.dat"), "wb") as f:
            f.write(level_dat_bytes)
        with open(os.path.join(target, "levelname.txt"), "w", encoding="utf-8") as f:
            f.write("MiniBlocks Showcase")
        with open(os.path.join(target, "world_behavior_packs.json"), "w", encoding="utf-8") as f:
            json.dump(world_bps, f, indent=2)
            f.write("\n")
        with open(os.path.join(target, "world_resource_packs.json"), "w", encoding="utf-8") as f:
            json.dump(world_rps, f, indent=2)
            f.write("\n")
        print(f"[OK] Created 'MiniBlocks Showcase' for profile {uid} -> {target}")
        installed += 1

    print(f"Done! Created Showcase World in {installed} Minecraft profile(s).")


if __name__ == "__main__":
    main()
