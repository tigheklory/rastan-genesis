"""Render the independent arcade census as a standalone HTML gallery."""
from collections import defaultdict
from functools import cache
from html import escape

from PIL import Image, ImageDraw
from io import BytesIO
from base64 import b64decode

from build_cody_actor_previews import datauri
from compositor_vm import decode_tile

CSS = """
:root{color-scheme:dark}body{font:15px/1.45 system-ui,sans-serif;margin:0 auto;max-width:1500px;padding:24px;background:#11171b;color:#e1eaf0}
a{color:#90d1fb}h1{margin:0;font-size:2rem}h2{margin-top:34px}h3{margin-top:26px}p{max-width:90ch}
nav{display:flex;gap:15px;flex-wrap:wrap}.matrix{overflow:auto;max-height:58vh;border:1px solid #334650}
table{border-collapse:separate;border-spacing:0;width:100%;white-space:nowrap}th,td{text-align:center;padding:.3em .5em;border-bottom:1px solid #26353d}
thead th{position:sticky;top:0;background:#202b31;z-index:2}tr th:first-child{position:sticky;left:0;background:#202b31;text-align:left}
summary{cursor:pointer}.actor{border:1px solid #31434d;border-radius:8px;margin:8px 0;background:#172127;padding:10px}
.actor summary{display:flex;align-items:center;gap:12px;flex-wrap:wrap}.actor summary>img{max-width:74px;max-height:60px;width:auto;height:auto}
.gallery{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px}.gallery figure{margin:0;background:#202c32;border-radius:5px;overflow:hidden}
.art{min-height:100px;display:grid;place-items:center;background:repeating-conic-gradient(#253137 0% 25%,#192227 0% 50%) 50% / 16px 16px}
.art img{image-rendering:pixelated;max-width:100%;height:auto;object-fit:contain}.actor img{image-rendering:pixelated}
figcaption{padding:8px;overflow-wrap:anywhere}.palette{display:inline-flex;margin:3px 4px 2px 0;gap:1px}.pen{height:13px;width:10px;display:inline-block}
.muted{color:#adbeca}.pending{color:#ffd79a}.scope{padding:8px 12px;background:#202b31;border-radius:6px}
input,select{font:inherit;margin:5px;padding:4px}details details{padding-block:6px}
"""
JS = """
const box = document.querySelector('#filter'), scope = document.querySelector('#scope');
function filter() {
  const q = box.value.trim().toLowerCase(), s = scope.value;
  for (const node of document.querySelectorAll('.actor, .matrix tbody tr')) {
    node.hidden = !node.dataset.label.includes(q) || (s && !node.dataset.stages.split(' ').includes(s));
  }
  for (const group of document.querySelectorAll('.category')) group.hidden = !group.querySelector('.actor:not([hidden])');
  for (const figure of document.querySelectorAll('.gallery figure'))
    figure.hidden = !!s && (!figure.dataset.rounds.split(' ').includes(s[1]) ||
      (!figure.dataset.fallback.split(' ').includes(s[1]) && !figure.dataset.sections.split(' ').includes(s)));
}
box.addEventListener('input', filter); scope.addEventListener('change', filter);
for (const link of document.querySelectorAll('a[data-stage]')) link.onclick = () => {scope.value = link.dataset.stage; filter();};
for (const link of document.querySelectorAll('a[data-actor]')) link.onclick = () => {
  document.getElementById(link.dataset.actor).open = true;
};
for (const actor of document.querySelectorAll('.actor')) actor.addEventListener('toggle', () => {
  const gallery = actor.querySelector('template');
  if (actor.open && gallery) {
    gallery.replaceWith(gallery.content.cloneNode(true));
    filter();
  }
});
"""


def hx(value):
    return f"${value:02X}"


@cache
def tile(code):
    return decode_tile(code)


PUBLICATION_RANK = {"normal": 0, "conditional": 1, "transient": 2, "initializer": 3, "unresolved": 4}
PUBLICATION_LABEL = {"normal": "Normal gameplay", "conditional": "Conditional appearance",
                     "transient": "Transient published state", "initializer": "Initializer resource",
                     "unresolved": "Publication unresolved"}


def frame_publication(frame):
    return min((sel["publication"] for sel in frame["selectors"]),
               key=lambda p: (PUBLICATION_RANK[p["kind"]], not p.get("assembled",False)))


def representative(actor, graphics, variants):
    def rank(key):
        proof = frame_publication(actor["frames"][key])
        parts = graphics[variants[key]["graphics"]]["components"]
        return (PUBLICATION_RANK[proof["kind"]], not proof.get("assembled",False), -len(parts), key)
    eligible = [key for key in actor["frames"] if None not in variants[key]["component_palettes"]]
    return min(eligible, key=rank) if eligible else None


def render(data, path, review_path=None):
    actors, variants, palettes, graphics = (data[k] for k in ("actors", "variants", "palettes", "graphics"))

    @cache
    def image(key):
        variation = variants[key]
        pieces = graphics[variation["graphics"]]["components"]
        if any(p is None for p in variation["component_palettes"]):
            return None
        l, t = min(p["x"] for p in pieces), min(p["y"] for p in pieces)
        w, h = max(p["x"] for p in pieces)+16-l, max(p["y"] for p in pieces)+16-t
        canvas = Image.new("RGBA", (w, h))
        for piece, pal in reversed(list(zip(pieces, variation["component_palettes"]))):
            pixels, colors = tile(piece["code"]), palettes[pal]["rgb"]
            for y in range(16):
                for x in range(16):
                    pen = pixels[15-y if piece["vflip"] else y][15-x if piece["hflip"] else x]
                    if pen:
                        canvas.putpixel((piece["x"]-l+x, piece["y"]-t+y), (*colors[pen], 255))
        return (w, h, datauri(canvas))

    def tag(key, alt="", preview_for=None):
        img = image(key)
        if img is None:
            return '<span class="pending">Palette unresolved</span>'
        w, h, uri = img
        preview = f' data-preview-for="{preview_for}"' if preview_for else ""
        return (f'<img alt="{escape(alt)}" loading="lazy" width="{w*2}" height="{h*2}"{preview} '
                f'data-variant="{key}" src="{uri}">')

    def palette_bar(key):
        if key is None:
            return ""
        pal = palettes[key]
        chips = []
        for i, (col, raw) in enumerate(zip(pal["rgb"], pal["words"])):
            background = f"rgb({','.join(map(str,col))})" if i else "transparent"
            label = f'Pen {i} {hx(raw)} RGB {col}' if i else "Pen 0 transparent"
            chips.append(f'<span class="pen" style="background:{background}" title="{label}"></span>')
        return f'<div title="{escape(pal["state"])}">Bank {hx(pal["bank"])} <span class="palette">{"".join(chips)}</span></div>'

    stages = list(data["subrounds"])
    options = "".join(f'<option>{s}</option>' for s in stages)
    links = " ".join(f'<a href="#gallery" data-stage="{s}">{s}</a>' for s in stages)
    header = "".join(f"<th>{s}</th>" for s in stages)
    rows, by_category, thumbnails = [], {}, {}
    for ident, actor in sorted(actors.items(), key=lambda pair: (pair[1]["category"], pair[1]["name"])):
        label = escape((f'{ident} {actor["name"]} {actor["category"]}').lower(), quote=True)
        match_stages = " ".join(actor["appearances"])
        attributes = f'data-label="{label}" data-stages="{match_stages}"'
        def stage_mark(section):
            entries = actor["appearances"].get(section,[])
            if entries:
                if all(entry.get("placement_status") == "needs_requalification" for entry in entries):
                    return '<td title="Backing marker coordinates changed. Live placement requires requalification.">?</td>'
                kinds = [str(entry.get("kind","")) for entry in entries]
                conditional = all(any(term in kind.lower() for term in
                                      ("conditional", "guard", "checkpoint", "natural", "marker",
                                       "equipped if", "scripted or child"))
                                  for kind in kinds)
                return f'<td title="{escape(" · ".join(kinds), quote=True)}">{"◐" if conditional else "●"}</td>'
            return '<td title="Unresolved or unchecked">·</td>'
        mark = "".join(stage_mark(s) for s in stages)
        title = escape(actor["name"])
        rows.append(f'<tr {attributes}><th><a data-actor="{ident}" href="#{ident}">{title}</a></th>{mark}</tr>')
        figures = []
        groups = defaultdict(list)
        sorted_frames = sorted(actor["frames"].items(), key=lambda item: (
            PUBLICATION_RANK[frame_publication(item[1])["kind"]],
            min((sel["publication"].get("sequence_step", 999) for sel in item[1]["selectors"]), default=999),
            item[0]))
        for key, frame in sorted_frames:
            groups[(frame_publication(frame)["kind"], image(key) or key)].append((key, frame))
        for group in groups.values():
            key = group[0][0]
            selectors = sorted({sel.get("selector", sel.get("animation")) for _, f in group for sel in f["selectors"]
                                if sel.get("selector", sel.get("animation")) is not None})
            seqs = sorted({sel[k] for _, f in group for sel in f["selectors"]
                           for k in ("hazard_sequence","source_sequence") if k in sel})
            palette_keys = dict.fromkeys(pal for variant, _ in group for pal in variants[variant]["component_palettes"])
            visible_banks = " / ".join(hx(b) for b in sorted({palettes[p]["bank"] for p in palette_keys if p}))
            palette_key_groups = defaultdict(list)
            for p in palette_keys:
                if p:
                    rec = palettes[p]
                    palette_key_groups[(rec["bank"], tuple(map(tuple,rec["rgb"])), rec["encoding"])].append(p)
            palbars = "".join(palette_bar(pals[0]) for pals in palette_key_groups.values())
            reference = variants[key]["graphics"]
            codes = " ".join(hx(c["code"]) for c in graphics[reference]["components"])
            rounds = sorted({r for _, f in group for r in f["rounds"]})
            sections = sorted({section for _, f in group for section in f["sections"]})
            fallback = sorted({r for _,f in group for r in f["rounds"]
                               if not any(int(section[1])==r for section in f["sections"])})
            labels = " / ".join(map(hx, selectors)) or "Direct SAT"
            statuses = " · ".join(dict.fromkeys(s for _, f in group for s in f["status"]))
            classification = PUBLICATION_LABEL[frame_publication(group[0][1])["kind"]]
            sources = []
            for variant, frame in group:
                for sel in frame["selectors"]:
                    v = sel.get("selector", sel.get("animation"))
                    program = sel.get("program", sel.get("program_rom_address"))
                    detail = " · ".join([*( (hx(v),) if v is not None else () ),
                                          *( (f"Program {hx(program)}",) if program is not None else () ),
                                          *( (f"Source {hx(sel['source']) if isinstance(sel['source'],int) else sel['source']}",)
                                             if sel.get("source") else () ),
                                          *( (f"step {sel['position_step']}",) if "position_step" in sel else () ),
                                          *( (f"{sel['publication'].get('geometry_phase','sequence')} {sel['publication']['sequence_step']}",)
                                             if "sequence_step" in sel["publication"] else () ),
                                          *( (f"facing {sel['facing']}",) if "facing" in sel else () )])
                    if detail and detail not in sources:
                        sources.append(detail)
            figures.append(f'<figure data-rounds="{" ".join(map(str,rounds))}" data-sections="{" ".join(sections)}" '
                           f'data-fallback="{" ".join(map(str,fallback))}"><div class="art">'
                           f'{tag(key, title+" "+labels)}</div><figcaption><strong>{labels}</strong> · '
                           f'{" · ".join(f"R{r}" for r in rounds)}<div>{visible_banks}</div>'
                           f'<div class="muted">{classification} · {escape(statuses)}</div><div>{escape(" · ".join(seqs))}</div>'
                           f'<details><summary>Palettes and source pieces</summary>{palbars}'
                           f'<p>{codes} · Graphics {reference[:12]}</p><p>{escape(" · ".join(sources))}</p>'
                           '</details></figcaption></figure>')
        scope = " · ".join(actor["appearances"]) or "Stage placement unresolved"
        route_notes = []
        if ident.startswith("environment-"):
            for stage, routes in actor["appearances"].items():
                for route in routes:
                    if "marker_writer" in route:
                        source = (f'live marker write {hx(route["marker_writer"])} '
                                  f'to {hx(route["marker_address"])} · installer {hx(route["installer"])}')
                    else:
                        records = ", ".join(map(str, route["backing_records"]))
                        source = f'backing records {records} · installer operand {hx(route["constructor_operand"])}'
                        if route.get("live_qualified_records"):
                            join = data["r1s1_environmental_live_joins"][route["base"]]
                            positions = ", ".join(f"({x},{y})" for x, y in
                                                  (cell["collision_ring_xy"] for cell in join["target_cells"]))
                            source += f' · live scan qualified at ring cells {positions}'
                        if route.get("requalification_records"):
                            changed = ", ".join(map(str, route["requalification_records"]))
                            source += f' · live placement requires requalification in records {changed}'
                    route_notes.append(f'{stage} · marker {hx(route["marker"])} · {source} · {route["guard"]}')
        route_details = ""
        if route_notes:
            items = "".join(f"<li>{escape(note)}</li>" for note in route_notes)
            route_details = f"<details><summary>Original arcade activation routes</summary><ul>{items}</ul></details>"
        summaries = list(dict.fromkeys(p["reason"] for p in actor["unresolved"] if "reason" in p))
        unresolved = "".join(f'<li>{escape(reason)}</li>' for reason in summaries[:6])
        preview_key = representative(actor, graphics, variants)
        preview_label = PUBLICATION_LABEL[frame_publication(actor["frames"][preview_key])["kind"]] if preview_key else ""
        preview = tag(preview_key, title, ident) if preview_key else ""
        if preview_key and image(preview_key):
            thumbnails[ident] = image(preview_key)[2]
        by_category.setdefault(actor["category"], []).append(
            f'<details class="actor" id="{ident}" {attributes}><summary>{preview}<strong>{title}</strong>'
            f'<span class="muted">{ident} · {preview_label} · {len(figures)} gallery cards</span></summary>'
            f'<p>{scope}</p><p>{escape(actor.get("evidence", ""))}</p>{route_details}'
            f'<ul class="pending">{unresolved}</ul><template><div class="gallery">{"".join(figures)}</div></template></details>')
    categories = "".join(f'<section class="category"><h2>{escape(name)}</h2>{"".join(contents)}</section>'
                         for name, contents in by_category.items())
    m = data["metrics"]
    path.write_text(f'''<!DOCTYPE html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Cody’s original arcade PC090OJ actor census</title><style>{CSS}</style>
<h1>Cody’s original arcade PC090OJ actor census</h1>
<p class="scope"><strong>Partial inventory</strong> · {m["game_index_rows"]} index rows · {m["actor_rows_with_frames"]} with decoded graphics ·
{m["graphics_assemblies"]} assembled graphics resources · {m["compositor_selector_rows"]} ROM selector table rows indexed.</p>
<p>Swatches use original ROM palette colors. Initializer colors and source-proven palette-writer phases are labeled separately.
Gallery cards group pixel-identical previews and retain their original selectors and palette references.
Mirrored facings, visible palette changes and position updates can produce separate images.
Selector and publication coverage is still open. <a href="../../analysis/graphics_optimizer/cody_pc090oj_census/census.json">Source census JSON</a></p>
<nav><a href="#matrix">Appearance matrix</a> <a href="#gallery">Actor galleries</a> {links}</nav>
<p><label>Find an actor <input id="filter" type="search" placeholder="Name, family or ID"></label>
<label>Subround <select id="scope"><option value="">Entire game</option>{options}</select></label></p>
<h2 id="matrix">Subround appearance matrix</h2>
<p>● Source-linked stage placement. ◐ Conditional source route.
? Corrected backing markers require live placement requalification.
· Stage placement remains unresolved or unchecked.</p>
<div class="matrix"><table><thead><tr><th>Actor or resource</th>{header}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>
<h2 id="gallery">Actor galleries</h2>{categories}<script>{JS}</script></html>''')


    if review_path:
        review_sheet(thumbnails,actors,review_path)


def review_sheet(thumbnails, actors, path):
    """Lay out the exact gallery thumbnail PNGs for quick offline visual review."""
    keys = [*(f"boss-{n}" for n in range(1,7)), "player-rastan", "held-1", "field-00", "field-01",
            "field-03", "field-08", "type-0a", "type-0b", "r3-00f4", "r3-01fc", "r3-0224",
            "r3-09ea", "type-1c", "type-1d", "reward-01", "reward-08", "reward-09", "reward-17",
            "type-12", "boss-projectile-16", "boss-projectile-05", "boss-aux-18", "boss-aux-19", "r3-0266",
            "environment-0179", "environment-0235", "environment-0236", "environment-0546", "environment-0dab",
            "environment-05e9"]
    sheet = Image.new("RGB",(1650,44+211*((len(keys)+5)//6)),"#11171b")
    draw = ImageDraw.Draw(sheet)
    draw.text((18,17),"Original arcade PC090OJ census | Gallery thumbnails",fill="white",font_size=19)
    width,height=258,173
    for i, key in enumerate(keys):
        if key not in thumbnails:
            continue
        x,y=(i%6)*275+9,(i//6)*211+44
        for dy in range(0,height,8):
            for dx in range(0,width,8):
                color="#24333b" if (dx+dy)//8%2 else "#1c272d"
                draw.rectangle((x+dx,y+dy,min(x+width-1,x+dx+7),min(y+height-1,y+dy+7)),fill=color)
        picture=Image.open(BytesIO(b64decode(thumbnails[key].split(",",1)[1]))).convert("RGBA")
        zoom=min(3,max(1,min(width//picture.width,height//picture.height)))
        picture=picture.resize((picture.width*zoom,picture.height*zoom),Image.Resampling.NEAREST)
        sheet.paste(picture,(x+(width-picture.width)//2,y+(height-picture.height)//2),picture)
        draw.text((x,y+height+5),actors[key]["name"][:38],fill="white",font_size=14)
    sheet.save(path)
