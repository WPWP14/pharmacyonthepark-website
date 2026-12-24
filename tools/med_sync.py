"""Compare dispensing / compound pickup exports with the medication library.

Usage:
    python tools/med_sync.py EXPORT.csv [EXPORT2.csv ...] [--json out.json]

Reads pharmacy-system CSV exports (the "picked up" compound exports and the
"Daily log exclude HIPAA" reports uploaded to the Pharmacy Record Drop) and
prints, for compounded medications only:

  * NEW      - active ingredients that have no page in src/library.json yet
  * BLOCKED  - ingredients that must never be listed publicly (CLAUDE.md
               content rules: GLP-1s, phentermine, ketamine, opioids,
               benzodiazepines), or new ingredients that are DEA controlled
               (flagged for the owner to decide)
  * FORMS    - existing pages where a dosage form was dispensed that the page
               does not list yet

PRIVACY: only the "Drug Name", "Dosage Form", "Compound" and "Schedule"
columns are ever read. Patient, prescriber, Rx number, date, quantity and
payment columns are skipped and nothing row-level is printed or saved; the
output is aggregated ingredient names and counts only. Never commit the
export files themselves.
"""
import csv
import difflib
import io
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIBRARY = ROOT / "src" / "library.json"

# Never list these publicly (CLAUDE.md content rules + compliance review).
BLOCKED = {
    "tirzepatide": "GLP-1 (owner rule: never list publicly)",
    "semaglutide": "GLP-1 (owner rule: never list publicly)",
    "liraglutide": "GLP-1 (owner rule: never list publicly)",
    "retatrutide": "GLP-1 type peptide (owner rule: never list publicly)",
    "phentermine": "weight-loss drug (owner rule: never list publicly)",
    "ketamine": "owner rule: never list publicly",
    "oxycodone": "opioid (owner rule: never list publicly)",
    "hydrocodone": "opioid (owner rule: never list publicly)",
    "morphine": "opioid (owner rule: never list publicly)",
    "methadone": "opioid (owner rule: never list publicly)",
    "buprenorphine": "opioid (owner rule: never list publicly)",
    "tramadol": "opioid (owner rule: never list publicly)",
    "fentanyl": "opioid (owner rule: never list publicly)",
    "hydromorphone": "opioid (owner rule: never list publicly)",
    "codeine": "opioid (owner rule: never list publicly)",
    "butorphanol": "opioid (owner rule: never list publicly)",
    "diazepam": "benzodiazepine (owner rule: never list publicly)",
    "midazolam": "benzodiazepine (owner rule: never list publicly)",
    "alprazolam": "benzodiazepine (owner rule: never list publicly)",
    "lorazepam": "benzodiazepine (owner rule: never list publicly)",
    "clonazepam": "benzodiazepine (owner rule: never list publicly)",
    "abh-gel": "contains lorazepam, a benzodiazepine (owner rule: never list publicly)",
}

# Peptides, research chemicals and other items that need the owner's call
# before they go on the site (FDA 503A bulks list / advertising risk).
REVIEW = {
    "ghk-cu": "copper peptide; FDA has flagged some peptides for 503A bulk use, owner to confirm",
    "bpc-157": "peptide on FDA category 2 bulks list, do not list",
    "sermorelin": "peptide, owner to confirm",
    "ipamorelin": "peptide on FDA category 2 bulks list, do not list",
    "nad": "owner to confirm",
    "pyridoxine": "only seen mixed into a GLP-1 product",
    "modafinil": "DEA schedule IV stimulant, owner to confirm",
}

# Pharmacy-system spellings and abbreviations -> library id.
SYNONYMS = {
    "t4": "levothyroxine", "t3": "liothyronine", "bi-est": "biest", "bi est": "biest",
    "gentamycin": "gentamicin", "gababpentin": "gabapentin", "sildenfail": "sildenafil",
    "niacinamde": "niacinamide", "niacinaminde": "niacinamide",
    "ubiqinone": "coenzyme-q10", "ubiquinone": "coenzyme-q10", "coq10": "coenzyme-q10",
    "calcium pan": "calcium-pantothenate", "calcium pantothenate": "calcium-pantothenate",
    "nac": "n-acetylcysteine", "acetylcysteine": "n-acetylcysteine",
    "sacub/vals": "sacubitril-valsartan", "sacubitril": "sacubitril-valsartan",
    "sulfamethoxazole/trimethoprim": "sulfamethoxazole-trimethoprim", "smz/tmp": "sulfamethoxazole-trimethoprim",
    "hyaluronate": "hyaluronic-acid", "sodium hyaluronate": "hyaluronic-acid",
    "magic mouth wash": "magic-mouthwash", "magic mouthwash": "magic-mouthwash",
    "vitamin c": "vitamin-c", "ascorbic acid": "vitamin-c", "vitamin e": "vitamin-e",
    "vitamin b6": "pyridoxine", "vitamin b-6": "pyridoxine", "pyridoxine": "pyridoxine", "diphenoxylate atropine": "diphenoxylate-atropine",
    "diphenoxylate": "diphenoxylate-atropine", "amoxicillin clavulanate": "amoxicillin-clavulanate",
    "clavamox": "amoxicillin-clavulanate", "sam-e": "sam-e", "same": "sam-e",
    "milk thistle": "milk-thistle", "silymarin": "milk-thistle",
    "atovaquone": "atovaquone-proguanil", "proguanil": "atovaquone-proguanil",
    "ergoloid mesylate": "ergoloid-mesylates", "ergoloid": "ergoloid-mesylates",
    "sildenafil cit": "sildenafil", "dhea": "dhea", "edta": "edta",
    "ghk-cu": "ghk-cu", "gs-441524": "gs-441524", "gs 441524": "gs-441524",
    "abh": "abh-gel", "levetircateam": "levetiracetam", "thistile": "milk-thistle",
    "zinc": "zinc-oxide", "zinc oxide": "zinc-oxide", "atropine": "diphenoxylate-atropine", "lipoic acid": "alpha-lipoic-acid", "alpha lipoic acid": "alpha-lipoic-acid",
    "hyluaronic acid": "hyaluronic-acid", "hyluaronic": "hyaluronic-acid", "lido": "lidocaine",
    "trimeth": "sulfamethoxazole-trimethoprim",
}

# Words that are vehicles, flavors, packaging or units, not ingredients.
NOISE = set("""
mg mcg gm g ml ml% unit units million meq iu % sr er odt rdt tab tabs tablet tablets cap caps capsule
capsules capules cream gel ointment foam serum solution suspension susp sus liquid paste powder
troche troches triturate sl lozenge suppository vaginal rectal nasal spray spay ear pack packs syringe
syringes prefilled pen pump tube shell pearl topiclick versapro plo transdmeral transdermal fos water
sterile treat treats chicken tuna beef duck bacon salmon marshmallow marsmallow apple cherry wild
peppermint peanut butter heart flavor and in with clear white veg veggie size micronized olive oil
facial dye free hrt mini base ora-sweet vanicream mylanta sucrose equal parts each per cap/ /ml
injection vial vials of the for compound aqueous anhydrous anhydro banana catnip chew chewable bee
see grape strawberry raspberry bubblegum tutti frutti liver lollipop sugar oral topical gram grams
pet dog cat kit applicator applicators chicke chi chick tun marsh marshmal cherr pepper bacn salm
elixir drop drops flour rice tiny quarter scored scalp otic mucosal hypoallergenic seashell
toothpaste wash mouth vegetarian green/black white/white quadtab orablend grilled milk lact
cholesterol methylcellulose fos-a copasil
glycerin propylene glycol lipoderm pentravan ora-plus syrup simple vehicle
petrolatum maalox blue emu bottle glass jar injar sample suppositories mlcream mlear chic clea
marshmellow pepp peppe suspen suspenion tabl trans transd tritur unfla unflavored versapr vitami mesy
""".split())

# Pharmacy-system dosage form words -> library form names.
FORM_RULES = [
    (r"\bFOS\b|SUSP|SUSPENSION", "Flavored oral suspension"),
    (r"\bPLO\b|TRANSD", "Transdermal gel (PLO)"),
    (r"\bTREAT\b", "Chewable treat"),
    (r"\bSR\b", "Slow-release capsule"),
    (r"\bRDT\b|\bODT\b", "Rapid-dissolve tablet"),
    (r"TROCHE|TRITURATE|LOZENGE", "Troche"),
    (r"EAR PACK|EAR OINT", "Ear pack"),
    (r"NASAL", "Nasal spray"),
    (r"SUPPOSITORY", "Suppository"),
    (r"VAGINAL", "Vaginal preparation"),
    (r"MOUTH ?WASH", "Mouthwash"),
    (r"TOOTHPASTE|PASTE", "Paste"),
    (r"SERUM", "Serum"),
    (r"FOAM", "Foam"),
    (r"OINTMENT", "Ointment"),
    (r"\bGEL\b", "Gel"),
    (r"CREAM", "Cream"),
    (r"\bCAPS?\b|CAPSULE|CAPULES", "Capsule"),
    (r"\bTABS?\b|TABLET", "Tablet"),
    (r"/ML|LIQUID|WATER", "Oral liquid"),
]


def library_index():
    lib = json.loads(LIBRARY.read_text())
    idx = {}
    forms = {}
    for d in lib:
        if d.get("isCombo"):
            continue
        forms[d["id"]] = set(d.get("forms", []))
        for key in [d["id"], d["id"].replace("-", " "), d["name"]] + list(d.get("aka", [])):
            idx[key.lower().strip()] = d["id"]
    for k, v in SYNONYMS.items():
        idx.setdefault(k, v)
    return idx, forms


def read_rows(path):
    """Yield (drug_name, dosage_form, compound_flag, schedule) only."""
    raw = Path(path).read_bytes().decode("utf-8", errors="replace")
    lines = raw.splitlines()
    start = next((i for i, l in enumerate(lines[:10]) if "Drug Name" in l), None)
    if start is None:
        return
    reader = csv.DictReader(io.StringIO("\n".join(lines[start:])))
    for r in reader:
        name = (r.get("Drug Name") or "").strip()
        if not name:
            continue
        # The "Daily log" report cuts drug names at 30 characters; drop the
        # last (possibly cut) word so it isn't mistaken for a new ingredient.
        if "Compound" not in r and len(name) >= 30 and " " in name:
            name = name.rsplit(" ", 1)[0]
        comp = (r.get("Compound") or "").strip().upper()
        is_comp = comp == "COMPOUND" or name.startswith("*")
        yield name, (r.get("Dosage Form") or "").strip(), is_comp, (r.get("Schedule") or "").strip()


def ingredients(name, idx):
    """Split a compound name into library ids or unknown ingredient phrases."""
    s = name.lstrip("* ").lower()
    s = re.sub(r"\(.*?\)", " ", s)                         # (80/20), (3ml vial)
    s = re.sub(r"(?<![a-z])\d[\d.,:/%\-]*\s*(?:mg|mcg|gm|g|ml|meq|units?|million|%)?\b", " ", s)
    s = re.sub(r"[()*\[\]]", " ", s)
    words = [w for w in re.split(r"[\s,+]+", s) if w]
    found, unknown, i = [], [], 0
    while i < len(words):
        for n in (4, 3, 2, 1):
            phrase = " ".join(words[i:i + n])
            if phrase in idx:
                found.append(idx[phrase])
                i += n
                break
        else:
            w = words[i].strip("/-")
            if w and w not in NOISE and not w.isdigit() and len(w) > 3 and re.fullmatch(r"[a-z][a-z\-/]*", w):
                hit = fuzzy(w, idx)
                if hit:
                    found.append(hit)
                else:
                    unknown.append(w)
            i += 1
    return found, unknown


def fuzzy(word, idx):
    """Match typos ("benazapril") and names the daily log cut short ("zonisami")."""
    if word in NOISE:
        return None
    if len(word) >= 5:
        pre = {v for k, v in idx.items() if k.startswith(word)}
        if len(pre) == 1:
            return pre.pop()
    m = difflib.get_close_matches(word, list(idx), n=1, cutoff=0.85)
    return idx[m[0]] if m else None


def forms_of(name):
    up = name.upper()
    for pat, form in FORM_RULES:
        if re.search(pat, up):
            return form
    return None


def main(argv):
    out_json = None
    if "--json" in argv:
        k = argv.index("--json")
        out_json = argv[k + 1]
        argv = argv[:k] + argv[k + 2:]
    idx, lib_forms = library_index()
    new = defaultdict(lambda: {"count": 0, "forms": Counter(), "controlled": False, "examples": set()})
    blocked = Counter()
    review = Counter()
    form_gaps = defaultdict(Counter)
    seen = Counter()
    for path in argv:
        for name, form, is_comp, sched in read_rows(path):
            if not is_comp:
                continue
            found, unknown = ingredients(name, idx)
            f = forms_of(name)
            for ing in found + unknown:
                seen[ing] += 1
                if ing in BLOCKED:
                    blocked[ing] += 1
                elif ing in REVIEW:
                    review[ing] += 1
                elif ing in lib_forms:
                    if f and f not in lib_forms[ing]:
                        form_gaps[ing][f] += 1
                else:
                    e = new[ing]
                    e["count"] += 1
                    if f:
                        e["forms"][f] += 1
                    if sched and sched not in ("0", ""):
                        e["controlled"] = True
    # A word that never resolves to a library id and appears once is usually
    # a typo or vehicle word; keep it but mark it low-confidence.
    report = {
        "new": {k: {"count": v["count"], "forms": dict(v["forms"]), "controlled": v["controlled"],
                    "lowConfidence": v["count"] < 2 and not v["forms"]}
                for k, v in sorted(new.items())},
        "blocked": {k: {"count": c, "reason": BLOCKED[k]} for k, c in sorted(blocked.items())},
        "review": {k: {"count": c, "reason": REVIEW[k]} for k, c in sorted(review.items())},
        "formGaps": {k: dict(v) for k, v in sorted(form_gaps.items())},
    }
    print(json.dumps(report, indent=2))
    if out_json:
        Path(out_json).write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main(sys.argv[1:])
