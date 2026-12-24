#!/usr/bin/env python3
"""Build the Senior Life Decoded package: Why Retirees Slowly Stop Wanting to Leave the House (And 5 Gentle Habits That Bring Life Back).
Sources: build/script_draft.md (narration with ### section headers), build/shots.psv (106 raw shots),
build/package_meta.md (titles, thumbnails, shorts, description, tags).
Run:  python3 build/build.py
"""
import csv, re, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"
WPM = 145

STYLE = ("warm storybook illustration, gouache and soft colored-pencil texture, gentle golden window light, "
         "muted palette of sage green, cream, terracotta and dusty blue, cozy peaceful mood, soft edges, "
         "no text, no letters, no logos, no flags, no watermark, 16:9")
CHARS = {
 "WALTER": "WALTER: a contented white man in his early 70s, short neat white hair, short trimmed white beard, round tortoiseshell glasses, kind crinkled eyes and a gentle smile, oatmeal-colored cable-knit cardigan over a soft blue collared shirt, tan trousers",
 "JUNE": "JUNE: Walter's wife, a cheerful woman in her early 70s, silver chin-length bob, small pearl earrings, sage-green knit sweater, warm laugh lines",
 "BISCUIT": "BISCUIT: a small scruffy golden terrier-mix dog with one floppy ear and a red collar",
 "CLAIRE": "CLAIRE: their adult daughter in her early 40s, auburn hair in a low ponytail, denim jacket over a striped top",
}
LOCS = {
 "Bedroom": "quiet bedroom in the same cozy house, wooden bed with a cream quilt and a folded sage-green blanket, wooden headboard, window with sheer curtains, small nightstand with a lamp and a glass of water",
 "Hallway": "quiet upstairs hallway of the same cozy house, wooden floor, soft morning light, a small runner rug",
 "Kitchen table": "sunlit farmhouse kitchen, round oak table, window over the sink with potted herbs on the sill, cream cabinets, wall clock",
 "Front porch": "white wooden front porch with two rocking chairs and a porch swing, hanging fern, view of a quiet tree-lined street",
 "Backyard garden": "small backyard garden with raised wooden beds, tomato vines, a wooden bird feeder and a weathered bench",
 "Living room": "cozy living room, worn mustard armchair, full bookshelf, brass reading lamp, small TV in the corner, plants on the windowsill",
 "Small-town main street": "quiet small-town main street with brick storefronts, a public library, a café and a newsstand, autumn maple trees",
 "Claire's kitchen": "Claire's own bright apartment kitchen, small table by a window with plants, morning light",
 "Park": "small neighborhood park with a calm pond, a wooden bench, ducks on the water, leafy trees, warm light",
 "Entryway": "front entryway of the same cozy house just inside the front door, wooden coat hooks on the wall beside the door, a small bench with shoes underneath, warm light through the door glass",
 "Driveway and mailbox": "front driveway of the same cozy house, a wooden mailbox post at the end by the sidewalk, quiet tree-lined street, neighboring houses with tidy front yards",
 "Night drive": "quiet suburban street at dusk seen from inside a car, soft blue evening light, streetlights glowing, warm dashboard light",
 "Parking lot": "small-town parking lot beside brick shops, parked cars, trees along the edge, soft daylight",
 "Restaurant": "cozy small-town restaurant with wooden tables, warm pendant lights, other diners in the background, windows onto the street",
 "Café": "friendly neighborhood café with small round tables, a window seat, potted plants, a counter with pastries, warm light",
 "Grocery store": "small neighborhood grocery store and bakery with wooden shelves, baskets of bread and fruit, warm lighting",
 "Library": "bright public library with tall wooden bookshelves, a reading table by a window, a circulation desk, soft light",
 "Community center": "welcoming community center room with round tables, folding chairs, large windows, potted plants, warm light",
 "Farmers market": "outdoor Saturday farmers market with wooden stalls, baskets of apples and vegetables, buckets of flowers, string lights, autumn trees",
 "Insert / symbolic": "simple warm still-life composition on a cream background with soft golden light",
}
LOC_LABEL = {}

HIGGS_PREFIX = "ANIMATE IN HIGGSFIELD (slight motion only, ~5 s): "
STATIC_CYCLE = ["Static image, slow zoom in (Ken Burns, ~5%)", "Static image, slow zoom out",
                "Static image, slow pan left to right", "Static image, slow tilt up"]

# Merge pairs of raw shots (1-based index of first shot -> 0 keep first scene, 1 keep second scene)
MERGES = {12:0, 15:0, 18:1, 22:1, 24:0, 28:1, 32:0, 34:0, 42:0, 44:1, 55:1, 64:0, 76:0, 80:1, 87:0, 95:0}
# Merged shots (by narration start) that should NOT be Higgsfield, to land on 10 motion shots
HIGGS_DROP = []
# Final shots (by narration start, after merging) added to the Higgsfield list, with their motion instruction
HIGGS_ADD = {
 "And slow shifts can be reversed": "Sunlight moves slowly along the stepping stones from the back door toward the gate; grass sways gently",
 "And suggest something simple that repeats. Coffee on Tuesday mornings. A walk": "Steam rises from the coffee cups; Walter and June laugh softly; light through the café window slowly brightens",
}

# On-screen text added in the edit (never drawn into the images)
OST_STARTS = [
 ("So today, why retirees slowly", "Why retirees stop wanting to leave the house"),
 ("The reason disappeared.", "1. The reason disappeared"),
 ("The effort went up, and the reward went down.", "2. The effort went up, the reward went down"),
 ("Small worries pile up.", "3. Small worries pile up"),
 ("The circle gets smaller.", "4. The circle gets smaller"),
 ("You get out of practice.", "5. You get out of practice"),
 ("Home gets very comfortable.", "6. Home gets very comfortable"),
 ("Habit number one", "1. Step outside before you decide anything"),
 ("If you'd like to add longer walks", "Check with your doctor before adding longer walks"),
 ("Try this this week: every day", "TRY THIS THIS WEEK"),
 ("Habit number two", "2. Give yourself a reason to go"),
 ("Try this this week: each evening", "TRY THIS THIS WEEK"),
 ("Habit number three", "3. Make going out easier on yourself"),
 ("Try this this week: plan one outing", "TRY THIS THIS WEEK"),
 ("Habit number four", "4. Put one weekly plan on the calendar"),
 ("Try this this week: text or call", "TRY THIS THIS WEEK"),
 ("Habit number five", "5. Say yes to the small invitation"),
 ("Try this this week: the next time", "TRY THIS THIS WEEK"),
 ("So here's what bringing life back", "Your week, all together"),
 ("So tell us in the comments", "What place would you like to visit again?"),
]

def wc(t): return len([w for w in t.split() if re.search(r"\w", w)])
def fmt(sec):
    sec = int(round(sec)); return f"{sec//60}:{sec%60:02d}"

def load_script():
    txt = (BUILD/"script_draft.md").read_text()
    sections = []
    for block in re.split(r"^### ", txt, flags=re.M)[1:]:
        head, body = block.split("\n", 1)
        title = re.sub(r"^\[.*?\]\s*", "", head).strip()
        sections.append((title, body.strip()))
    return sections

def load_shots():
    raw = [l.split("|") for l in (BUILD/"shots.psv").read_text().strip().split("\n")]
    out = []; i = 0
    while i < len(raw):
        r = raw[i]; n = i+1
        shot = {"section": r[0], "narr": r[1], "scene": r[2], "loc": r[3],
                "higgs": len(r) > 4 and r[4] == "H", "motion": r[5] if len(r) > 5 else ""}
        if n in MERGES:
            b = raw[i+1]; assert b[0] == r[0]
            keep = r if MERGES[n] == 0 else b
            hs = r if (len(r) > 4 and r[4] == "H") else (b if (len(b) > 4 and b[4] == "H") else None)
            shot.update(narr=r[1] + " " + b[1], scene=keep[2], loc=keep[3],
                        higgs=hs is not None, motion=(hs[5] if hs is not None and len(hs) > 5 else ""))
            i += 1
        out.append(shot); i += 1
    for s in out:
        if any(s["narr"].startswith(d) for d in HIGGS_DROP): s["higgs"] = False
        for k, m in HIGGS_ADD.items():
            if s["narr"].startswith(k): s["higgs"] = True; s["motion"] = m
    return out

def chars_in(scene):
    low = scene.lower(); found = []
    if "walter" in low: found.append("WALTER")
    if "june" in low: found.append("JUNE")
    if "biscuit" in low: found.append("BISCUIT")
    if "claire" in low: found.append("CLAIRE")
    return found

def prompt(scene, loc):
    ch = chars_in(scene)
    p = scene.rstrip(".") + "."
    if ch: p += " Characters: " + "; ".join(CHARS[c] for c in ch) + "."
    p += f" Setting: {LOCS[loc]}."
    p += f" Style: {STYLE}."
    return p

def main():
    sections = load_script()
    shots = load_shots()
    narration = " ".join(b for _, b in sections)
    joined = " ".join(s["narr"] for s in shots)
    assert re.sub(r"\s+", " ", narration).strip() == re.sub(r"\s+", " ", joined).strip(), "shot narration does not match script"
    total_words = wc(narration)
    runtime = total_words / WPM * 60

    cum = 0; static_i = 0
    for k, s in enumerate(shots, 1):
        s["num"] = k
        s["start"] = cum / WPM * 60
        cum += wc(s["narr"])
        s["end"] = cum / WPM * 60
        s["tc"] = f"{fmt(s['start'])}–{fmt(s['end'])}"
        if s["higgs"]:
            s["motion_note"] = HIGGS_PREFIX + s["motion"] + "; no camera whip, no lip-sync"
        else:
            s["motion_note"] = STATIC_CYCLE[static_i % 4]; static_i += 1
        s["prompt"] = prompt(s["scene"], s["loc"])
        s["ost"] = ""
    for start, txt in OST_STARTS:
        m = [s for s in shots if s["narr"].startswith(start)]
        assert len(m) == 1, start
        m[0]["ost"] = txt

    sec_times = []; w = 0
    for title, body in sections:
        sec_times.append((title, w / WPM * 60, body)); w += wc(body)

    higgs = [s["num"] for s in shots if s["higgs"]]

    with open(ROOT/"shot_list.csv", "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["shot_#","approx_timecode","section","narration_line","scene_description","location","image_prompt","motion_note","on_screen_text","higgsfield"])
        for s in shots:
            wr.writerow([s["num"], s["tc"], s["section"], s["narr"], s["scene"], LOC_LABEL.get(s["loc"], s["loc"]),
                         s["prompt"], s["motion_note"], s["ost"], "YES" if s["higgs"] else ""])

    pdir = ROOT/"image_prompts"; pdir.mkdir(exist_ok=True)
    nb = 4; size = -(-len(shots)//nb)
    bible = f"""=== STYLE BIBLE — paste ONCE at the start of a new chat/session (or into your generator's "style"/"reference" field) ===
Senior Life Decoded house style. Aspect ratio 16:9. Every image: {STYLE}
Recurring characters (always draw them exactly like this):
- {CHARS['WALTER']}
- {CHARS['JUNE']}
- {CHARS['BISCUIT']}
- {CHARS['CLAIRE']}
Rules: no text, letters, numbers, logos or flags anywhere (no readable phone screens, calendars, sticky notes or book pages). Faces soft and friendly. Same lighting and palette in every shot.
Story note: in this video Walter is retired and lives with Biscuit. June appears as his friendly next-door neighbor and friend. Claire appears as his adult daughter.
=== END STYLE BIBLE ===
Each prompt below is self-contained. Paste one prompt per image. File name = shot_###.png.
Shots marked [HIGGSFIELD] get animated later; see the MOTION line.
"""
    batch_files = []
    for b in range(nb):
        chunk = shots[b*size:(b+1)*size]
        if not chunk: continue
        name = f"batch_{b+1}.txt"; batch_files.append(name)
        lines = [f"=== BATCH {b+1} of {nb} (shots {chunk[0]['num']}–{chunk[-1]['num']}) ===", bible]
        for s in chunk:
            tag = " [HIGGSFIELD]" if s["higgs"] else ""
            lines.append(f"SHOT {s['num']:03d}{tag} — shot_{s['num']:03d}.png")
            lines.append(s["prompt"])
            if s["higgs"]: lines.append("MOTION: " + s["motion_note"])
            lines.append("")
        (pdir/name).write_text("\n".join(lines))

    hl = ", ".join(f"{n:03d}" for n in higgs)
    readme = f"""HOW TO MAKE THE IMAGES: Why Retirees Slowly Stop Wanting to Leave the House (And 5 Gentle Habits That Bring Life Back)
{len(shots)} shots in {len(batch_files)} batches. {len(higgs)} get animated in Higgsfield.

1. Open batch_1.txt. Copy the STYLE BIBLE block (between the === lines) and paste it ONCE into a new chat/session. Set the image size to 16:9 (landscape).
2. Helpful first step: make one reference picture each of Walter, June, Biscuit and Claire (or one sheet with all four), and attach it as a reference image for the shots. This keeps faces and clothes the same.
3. Generate the shots in order, one SHOT prompt at a time. Paste the whole prompt, from the scene sentence to the ending "16:9."
4. Save each image with its shot number: shot_001.png, shot_002.png ... shot_{len(shots):03d}.png. Always use three digits.
5. When a batch is done, open the next batch file. Paste the STYLE BIBLE again if you start a new chat.
6. Keep characters the same: never change the character wording in a prompt. If a face, the glasses, the cardigan or Biscuit's collar drifts, regenerate that shot.
7. Check every image for stray text, letters, numbers, logos or flags (phones, calendars, sticky notes and notebooks should show no readable writing). Regenerate any that have them.
8. Story note: Walter is retired and lives with Biscuit in this video. June is drawn as his friendly next-door neighbor and friend, and Claire is his daughter.
9. Animate these {len(higgs)} shots in Higgsfield (use the MOTION line under each, about 5 seconds, subtle motion only): {hl}. Save the clips as shot_###.mp4.
10. Timing and narration for each shot: ../shot_list.csv. Full script and edit notes: ../leave_the_house_package.docx.
"""
    (pdir/"README.txt").write_text(readme)
    with zipfile.ZipFile(ROOT/"image_prompts.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for n in ["README.txt"] + batch_files:
            z.write(pdir/n, f"image_prompts/{n}")

    def rng(a, b): return f"{fmt(shots[a-1]['start'])}–{fmt(shots[b-1]['end'])}"
    meta = (BUILD/"package_meta.md").read_text()
    meta = meta.replace("{{RUNTIME}}", fmt(runtime)).replace("{{WORDS}}", f"{total_words:,}").replace("{{SHOTS}}", str(len(shots)))
    meta = meta.replace("{{HIGGS}}", hl)
    for title, t, body in sec_times:
        meta = meta.replace("{{SEC:" + title + "}}", fmt(t))
    meta = re.sub(r"\{\{SHOTS:(\d+)-(\d+)\}\}", lambda m: rng(int(m.group(1)), int(m.group(2))), meta)
    meta = meta.replace("{{THUMBSTYLE}}", STYLE.replace("16:9", "bold thumbnail composition, 16:9"))
    for c, d in CHARS.items(): meta = meta.replace("{{" + c + "}}", d)
    assert "{{" not in meta, re.findall(r"\{\{.*?\}\}", meta)

    md = ["# Senior Life Decoded — Why Retirees Slowly Stop Wanting to Leave the House (And 5 Gentle Habits That Bring Life Back)",
          "*Retirement mindset lane. Built Dec 24, 2026 (ET). Faceless format: illustrated stills + narration, no on-camera presenter, no AI avatar.*\n",
          f"**Narration:** {total_words:,} words · **Runtime:** ~{fmt(runtime)} at {WPM} wpm · **Shots:** {len(shots)} · **Higgsfield motion shots:** {len(higgs)} ({hl})\n",
          meta.split("<!--SCRIPT-->")[0].rstrip() + "\n",
          "## 3. Script (with timestamps and shot markers)\n*Bracketed headers and [Shot N] markers are not read aloud. On-screen text for the edit is listed in the shot list.*\n"]
    for title, t, body in sec_times:
        md.append(f"### [{fmt(t)}] {title}")
        md.append(" ".join(f"**[Shot {s['num']}{' · HIGGSFIELD' if s['higgs'] else ''}]** {s['narr']}" for s in shots if s["section"] == title) + "\n")

    md.append(meta.split("<!--SCRIPT-->")[1].strip() + "\n")
    md.append("## 9. Shot list summary\nFull prompts in " + chr(96) + "shot_list.csv" + chr(96) + ". Paste-ready prompts in " + chr(96) + "image_prompts/" + chr(96) + ".\n")
    md.append("| # | Time | Narration | Scene | Motion | On-screen text |")
    md.append("|---|---|---|---|---|---|")
    esc = lambda x: x.replace("|", "/")
    for s in shots:
        md.append(f"| {s['num']} | {fmt(s['start'])} | {esc(s['narr'])} | {esc(s['scene'])} ({LOC_LABEL.get(s['loc'], s['loc'])}) | {'HIGGSFIELD' if s['higgs'] else s['motion_note'].replace('Static image, ','')} | {s['ost']} |")
    md_text = "\n".join(md) + "\n"
    (ROOT/"leave_the_house_package.md").write_text(md_text)
    make_docx(md_text, ROOT/"leave_the_house_package.docx")

    print(f"words={total_words} runtime={fmt(runtime)} shots={len(shots)} higgs={higgs}")
    for title, t, body in sec_times: print(f"  {fmt(t)} {title} ({wc(body)} words)")
    for s in shots:
        d = s["end"] - s["start"]
        if d > 16 or d < 2.5: print(f"  note: shot {s['num']} lasts {d:.1f}s")

def make_docx(md_text, path):
    import docx
    from docx.shared import Pt
    doc = docx.Document()
    lines = md_text.split("\n"); i = 0
    def add_runs(par, text):
        for part in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*|" + chr(96) + "[^" + chr(96) + "]+" + chr(96) + ")", text):
            if not part: continue
            if part.startswith("**") and part.endswith("**"): par.add_run(part[2:-2]).bold = True
            elif part.startswith(chr(96)) and part.endswith(chr(96)): r = par.add_run(part[1:-1]); r.font.name = "Consolas"
            elif part.startswith("*") and part.endswith("*") and len(part) > 2: par.add_run(part[1:-1]).italic = True
            else: par.add_run(part)
    while i < len(lines):
        l = lines[i]
        if l.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r"-+", c) for c in cells): rows.append(cells)
                i += 1
            t = doc.add_table(rows=len(rows), cols=len(rows[0])); t.style = "Table Grid"
            for ri, row in enumerate(rows):
                for ci, c in enumerate(row[:len(rows[0])]):
                    cell = t.cell(ri, ci); cell.text = ""
                    add_runs(cell.paragraphs[0], c)
                    for r in cell.paragraphs[0].runs:
                        r.font.size = Pt(8)
                        if ri == 0: r.bold = True
            continue
        if l.startswith("# "): doc.add_heading(l[2:], 0)
        elif l.startswith("## "): doc.add_heading(l[3:], 1)
        elif l.startswith("### "): doc.add_heading(l[4:], 2)
        elif l.strip() in ("", "---"): pass
        elif l.startswith("- "): add_runs(doc.add_paragraph(style="List Bullet"), l[2:])
        else: add_runs(doc.add_paragraph(), l)
        i += 1
    doc.save(path)

if __name__ == "__main__":
    main()
