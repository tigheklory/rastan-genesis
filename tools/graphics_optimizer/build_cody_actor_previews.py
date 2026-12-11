#!/usr/bin/env python3
"""Render four independently checked actor routes from the original arcade ROM."""
import base64
from html import escape
import io
from pathlib import Path
from struct import unpack_from

from PIL import Image, ImageDraw
from compositor_vm import ActorRenderState, MAINCPU as mc, decode_tile as dec, visible_pieces


def source_records():
    # Parameter sets from the original dispatch and constructor instructions.
    # Template-backed bases and initial selectors are read from $045592.
    cases = (
        ("Blue wave hazard", "$0D06", 0x0D06, 2, (3, 5, 6), (0x25, 0x26, *range(0x29, 0x30)),
         "$04145A materializes the matching marker. $043636 controls the pose cycle. R3 colors are an S2 reference."),
        ("Striped flying insect", "type $12", None, 1, (2,), (),
         "$045B3A–$045B54 selects type $12 and compositor 1 in Round 2. This is the constructor pose."),
        ("Leaping fish", "type $1C", None, 1, (2, 5), tuple(range(0xBA, 0xC3, 2)),
         "$04BBCA selects type $1C. $042422 selects the poses. $C0/$C2 decode as fragments, with live clipping and timing still open."),
        ("Rotating rock", "type $1D", None, 0, (5,), (*range(0xC5, 0xC9), *range(0xF8, 0xFC)),
         "$04BA8E selects type $1D. $0424C8 advances movement and $042698 selects the poses."),
    )
    for name, identity, base, mode, rounds, selectors, scope in cases:
        if base is None:
            record_type = int(identity.rsplit("$", 1)[1], 16)
            base, _, initial = unpack_from(">HBB", mc, 0x45592 + (record_type-8)*8)
            selectors = selectors or (initial,)
        frames = []
        for selector in selectors:
            state = ActorRenderState(base, selector, mode, facing_02=1)
            pieces = [
                {"source_code": p.tile, "x": ((p.x+256) & 511)-256, "y": ((p.y+256) & 511)-256,
                 "flip_x": p.hflip, "flip_y": p.vflip, "palette_nibble": p.palette}
                for p in visible_pieces(state)
            ]
            frames.append({"selector": selector, "components": pieces})
        yield {"canonical_name": f"{name} (provisional, {identity})",
               "source_preview": {"rounds": rounds, "frames": frames, "scope": scope}}


def pal5(n): v=n*2; return (v<<3)|(v>>2)
def rom_field_palette(rnd, nibble):
    pidx = mc[0x3BA88 + (rnd-1)*32 + nibble]; b = 0x4FD02 + pidx*32
    cols=[(pal5((int.from_bytes(mc[b+i*2:b+i*2+2],'big')>>8)&0xF),
           pal5((int.from_bytes(mc[b+i*2:b+i*2+2],'big')>>4)&0xF),
           pal5(int.from_bytes(mc[b+i*2:b+i*2+2],'big')&0xF)) for i in range(16)]
    return cols, pidx

def datauri(img):
    bio=io.BytesIO(); img.save(bio,'PNG'); return "data:image/png;base64,"+base64.b64encode(bio.getvalue()).decode()

def source_preview_frames(record):
    """Resolve each component's round palette after retaining source SAT order."""
    spec = record["source_preview"]
    seen = {}
    for rnd in spec["rounds"]:
        for frame in spec["frames"]:
            pieces = frame["components"]
            if not pieces:
                continue
            nibbles = sorted({p["palette_nibble"] for p in pieces})
            palettes = {n: rom_field_palette(rnd, n)[0] for n in nibbles}
            identity = (frame["selector"], tuple(tuple(palettes[n]) for n in nibbles))
            if identity in seen:
                seen[identity]["rounds"].append(rnd)
                continue
            left = min(p["x"] for p in pieces)
            top = min(p["y"] for p in pieces)
            width = max(p["x"] for p in pieces) - left + 16
            height = max(p["y"] for p in pieces) - top + 16
            img = Image.new("RGBA", (width, height))
            for p in reversed(pieces):
                pixels = dec(p["source_code"])
                palette = palettes[p["palette_nibble"]]
                for y in range(16):
                    for x in range(16):
                        pen = pixels[15-y if p["flip_y"] else y][15-x if p["flip_x"] else x]
                        if pen:
                            img.putpixel((p["x"]-left+x, p["y"]-top+y), (*palette[pen], 255))
            seen[identity] = {"selector": frame["selector"], "rounds": [rnd], "image": img,
                              "banks": [0x30 | n for n in nibbles]}
    return list(seen.values())


def preview_label(frame):
    rounds = "/".join(f"R{r}" for r in frame["rounds"])
    banks = "/".join(f"${b:02X}" for b in frame["banks"])
    return f'${frame["selector"]:02X} · {rounds} · bank {banks}'


def source_preview_section(objects):
    cards = []
    for record in objects:
        if not record.get("source_preview"):
            continue
        frames = source_preview_frames(record)
        figures = "".join(
            f'<figure><img alt="{preview_label(f)}" width="{f["image"].width*3}" '
            f'height="{f["image"].height*3}" src="{datauri(f["image"])}">'
            f'<figcaption>{preview_label(f)}</figcaption></figure>' for f in frames)
        cards.append(f'<h3 class="grp">{escape(record["canonical_name"])}</h3>'
                     f'<p>{escape(record["source_preview"]["scope"])}</p>'
                     f'<div style="display:flex;flex-wrap:wrap">{figures}</div>')
    return '<section class="round"><h2>Source-decoded scripted poses</h2>' + "".join(cards) + '</section>'


def write_source_preview_sheet(path, objects):
    groups = [(record["canonical_name"], source_preview_frames(record))
              for record in objects if record.get("source_preview")]
    columns = 5
    images = [frame["image"] for _, frames in groups for frame in frames]
    cell_width = max(160, max(img.width for img in images)*2 + 16)
    cell_height = max(img.height for img in images)*2 + 22
    width = columns*cell_width
    height = 34 + sum(24 + cell_height*((len(frames)+columns-1)//columns) for _, frames in groups)
    sheet = Image.new("RGB", (width, height), (24, 28, 35))
    draw = ImageDraw.Draw(sheet)
    draw.text((12, 10), "Original arcade PC090OJ source poses · field palette words", fill="white")
    top = 34
    for name, frames in groups:
        draw.text((12, top), name, fill="white")
        top += 24
        for i, f in enumerate(frames):
            x, y = (i % columns)*cell_width, top+(i//columns)*cell_height
            img = f["image"]
            img = img.resize((img.width*2, img.height*2), Image.Resampling.NEAREST)
            sheet.paste(img, (x + (cell_width-img.width)//2, y), img)
            draw.text((x+8, y+cell_height-17), preview_label(f), fill="white")
        top += cell_height*((len(frames)+columns-1)//columns)
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)


def main():
    root = Path(__file__).resolve().parents[2]
    evidence = root / "analysis/graphics_optimizer"
    objects = list(source_records())
    write_source_preview_sheet(evidence / "actor_route_previews_0318/arcade_scripted_poses.png", objects)
    from build_cody_pc090oj_census import main as build_census
    build_census()


if __name__ == "__main__":
    main()
