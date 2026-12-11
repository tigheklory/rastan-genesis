"""Compare 0607 compiled PC090OJ coverage with the source audit and paired captures."""
import json
from collections import defaultdict
from pathlib import Path
from struct import iter_unpack, unpack
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
OPT = OUT.parent
AUDIT = OPT / "r3s1_pc090oj_color_audit"
TRACE = ROOT / "states/traces/build0310_sprites"
CAPTURES = TRACE.parent / "build0314_sprite_coverage"


def read(path):
    return json.loads(path.read_text())


def source_keys(entity):
    return {(piece["bank"], piece["tile"])
            for frame in entity["frames"] for piece in frame["pieces"]
            if piece["nonzero_pixel_counts"]}


def authored_coverage():
    profile = read(OPT / "editor_policy/Test_3_0.json")["progressive"]
    scene = profile["scenes"]["PAL-R3-S1-PLANEA-OUTDOOR"]
    manifest = read(TRACE / "build0607_sprite_manifest.json")
    assigned = defaultdict(set)
    for key, pieces in scene["sprite_assignments"].items():
        entity = key.split(":")[1]
        for piece in pieces:
            binding = profile["bindings"][piece["binding"]]
            assigned[entity].add((binding["source_bank"], binding["source_code"]))
    overlay = {(row["bank"], row["code"]) for row in manifest["r3s1"]["keys"]}
    assert overlay <= set().union(*assigned.values())
    legacy = defaultdict(list)
    for uid, decision in manifest["usage_decisions"].items():
        if ":bank0x" in uid:
            bank = int(uid.split(":bank0x")[1], 16)
            legacy[bank].append((uid, decision["line"], {int(code, 16) for code in decision["codes"]}))

    with (OUT / "coverage.tsv").open("w") as stream:
        print("entity\tframes\tbanks\tidentities\tsame_entity_authored\toverlay_keys"
              "\tinherited_legacy_usage_hits", file=stream)
        for path in sorted((AUDIT / "entities").glob("*.json")):
            entity = read(path)
            name = entity["entity"]
            keys = source_keys(entity)
            banks = sorted({bank for bank, _ in keys})
            hits = []
            for bank in banks:
                for uid, line, codes in legacy[bank]:
                    count = sum((bank, code) in keys for code in codes)
                    if count:
                        hits.append(f"{uid}/L{line}={count}")
            print(name, len(entity["frames"]), ",".join(f"{b:02X}" for b in banks),
                  len(keys), len(keys & assigned[name]), len(keys & overlay),
                  ",".join(hits), sep="\t", file=stream)


def capture(platform, case):
    return CAPTURES / f"{platform}-0607-{case}"


def check_water():
    case = "50-16-0314-water"
    arcade, genesis = (capture(platform, case) for platform in ("arcade", "genesis"))
    source = read(AUDIT / "entities/hazard.r3.01fc.json")
    frame = next(frame for frame in source["frames"] if frame["animation"] == 0x89)
    codes = {piece["tile"] for piece in frame["pieces"]}
    assert len(codes) == 8
    ctrl, = unpack(">H", (arcade / "arcade_sprite_ctrl.bin").read_bytes())
    high_bank = (ctrl & 0xE0) >> 1
    published = {(code, x, y - 8, high_bank | (attr & 15))
                 for attr, y, code, x in iter_unpack(">4H", (arcade / "arcade_sat.bin").read_bytes())
                 if code in codes and 248 <= x <= 264 and y < 240}
    assert {bank for _, _, _, bank in published} == {0x3F}
    assert len(published) == len(codes)
    vram = (genesis / "actual_vram.bin").read_bytes()
    slots = [key for key, in iter_unpack(">H", (genesis / "resident.bin").read_bytes())]
    sat = list(iter_unpack(">4H", vram[0xF800:0xFA80]))
    manifest = read(TRACE / "build0607_sprite_manifest.json")
    raw = (ROOT / manifest["source"]).read_bytes()
    native = set()
    index, visited = 0, set()
    while index not in visited:
        visited.add(index)
        y, link, attr, x = sat[index]
        tile = attr & 0x7FF
        if link >> 8 == 5 and 1339 <= tile < 1535 and (tile - 1339) % 4 == 0:
            key = slots[(tile - 1339) // 4]
            if key in codes:
                assert vram[tile*32:tile*32+128] == raw[key*128:key*128+128]
                native.add((key, x-128, y-128, (attr >> 13) & 3))
        index = link & 127
        if not index:
            break
    assert native == {(code, x, y, 3) for code, x, y, _ in published}
    original = unpack(">2048H", (arcade / "arcade_palette.bin").read_bytes())
    cram = unpack(">64H", (genesis / "actual_cram.bin").read_bytes())
    pens = range(1, 9)
    assert all(original[0x3F*16+p] == int(source["entries"][str(0x3F*16+p)]["arcade_xbgr555"], 16)
               for p in pens)
    print("Water SAT, native payloads and arcade colors match source:", len(native), "pieces")
    print("Arcade bank $3F, pens 1–8:", " ".join(f"${original[0x3F*16+p]:04X}" for p in pens))
    print("Genesis L3, same pens:", " ".join(f"${cram[48+p]:04X}" for p in pens))


def comparison():
    cases = (
        ("Falling water · $01FC / $3F · cursor 50", "50-16-0314-water", (210, 116, 306, 211)),
        ("Swinging rope · $00F4 / $30 · cursor 55", "55-27-0314-rope", (96, 115, 243, 220)),
        ("Flying Demon type 9 · $39 · cursor 59", "59-20-0314sat", (92, 83, 186, 179)),
        ("Large and small bats · $3E · cursor 48", "48-46-0314sat-y128", (114, 145, 232, 206)),
        ("Firepit flames · cursor 57", "57-8-0314-rock", (49, 150, 226, 216)),
    )
    # MAME snapshots have different top crop conventions. Preserve the pixels
    # from each hardware image and retain the surrounding artwork as context.
    height = 40 + sum(26 + 2*(rect[3]-rect[1]) for _, _, rect in cases)
    sheet = Image.new("RGB", (780, height), (19, 23, 31))
    draw = ImageDraw.Draw(sheet)
    draw.text((16, 12), "Original Arcade MAME", fill="white")
    draw.text((406, 12), "Genesis NTSC MAME · Build 0607", fill="white")
    y = 38
    for label, case, bounds in cases:
        draw.text((16, y), label, fill="white")
        y += 21
        for i, platform in enumerate(("arcade", "genesis")):
            crop = Image.open(capture(platform, case) / "actual_frame.png").crop(bounds)
            sheet.paste(crop.resize((2*crop.width, 2*crop.height), Image.Resampling.NEAREST),
                        (16 + 390*i, y))
        y += 2*crop.height + 5
    sheet.save(OUT / "arcade_vs_genesis_0607.png")


if __name__ == "__main__":
    authored_coverage()
    check_water()
    comparison()
