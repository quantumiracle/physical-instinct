"""Build companies.json from the blurb lists. Run from the repo root: python3 company/data/build_companies.py

Each company page is assembled in the browser from the site's other tables; this registry only adds
what the tables cannot give: a short description, the other names a company appears under, and which
leaderboard entries belong to which of its models.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from blurbs_cn import B as CN
from blurbs_intl import B as INTL
from blurbs_other import B as OTHER

# Same normalization as company/index.html (slug for URLs, ckey for joining names across tables).
def slug(s):
    s = re.sub(r"\(.*?\)", " ", str(s or "").lower())
    return re.sub(r"[^a-z0-9一-鿿]+", "-", s).strip("-")

SUF = re.compile(r"\b(robotics?|robot|technolog(y|ies)|tech|inc|ltd|co|corp|ai|intelligence|labs?|group|limited|gmbh)\b")
def ckey(s):
    s = re.sub(r"\(.*?\)", " ", str(s or "").lower().replace("&", " "))
    k = re.sub(r"[^a-z0-9一-鿿]+", "", SUF.sub(" ", s))
    return k or slug(s)

# Leaderboard entry names per model. Keys are models.json ids, or a plain label for entries not in the model spectrum.
LB = {
    "NVIDIA": {"gr00t-n17": {"dojo": "GROOT-N1.7"}, "gr00t-n16": {"lab": "GR00T N1.6"},
               "cosmos3": {"arena": "Cosmos3-Nano-Policy", "lab": "Cosmos3-Nano-Policy"},
               "Cosmos3-Edge-Policy": {"lab": "Cosmos3-Edge-Policy"}, "dreamzero": {"lab": "DreamZero"}, "VoLo": {"lab": "VoLo"}},
    "AgiBot": {"GO-3 Nano Preview": {"dojo": "GO-3 Nano Preview"}, "agibot-go1": {"dojo": "GO-1"}},
    "Galaxea": {"galaxea-g05": {"arena": "G0.5-Droid-AR", "dojo": "GalaxeaVLA (G0.5)"}, "galaxea-g0": {"dojo": "GalaxeaVLA (G0)"}},
    "X Square Robot": {"wall-oss-10-lite": {"dojo": "WALL-OSS-1.0-lite"}},
    "Xiaomi": {"xiaomi-robotics-1": {"dojo": "Xiaomi-Robotics-1"}, "xiaomi-robotics-0": {"dojo": "Xiaomi-Robotics-0"}},
    "Dexmal": {"DM0.5": {"dojo": "DM0.5"}, "DM0": {"dojo": "DM0"}},
    "Robot Era": {"VPP2": {"dojo": "VPP2"}, "VPP2-Preview": {"dojo": "VPP2-Preview"}},
    "Spirit AI": {"spirit-v15": {"dojo": "Spirit v1.5"}},
    "Robbyant (Ant Group)": {"lingbot-vla": {"dojo": "LingBot-VLA"}},
    "Shanghai AI Lab": {"InternVLA-A1.5": {"dojo": "InternVLA-A1.5"}, "InternVLA-A1": {"dojo": "InternVLA-A1"}, "InternW0-Δ": {"dojo": "InternW0-Δ"}},
    "Horizon Robotics": {"HWM-0 Preview": {"dojo": "HWM-0 Preview"}, "HWM-CogWAM": {"dojo": "HWM-CogWAM"}},
    "Tencent Robotics X + Hy Team": {"hy-vla-05": {"dojo": "Hy-Embodied-0.5-VLA"}},
    "Allen Institute for AI (Ai2)": {"molmoact2": {"arena": "allenai/MolmoAct2-DROID", "dojo": "MolmoAct2"}},
    "Tsinghua University (TSAIL)": {"x-vla": {"dojo": "X-VLA"}, "rdt-1b": {"dojo": "RDT"}},
    "Hugging Face (The Robot Studio)": {"smolvla": {"dojo": "SmolVLA (Single Task)"}},
    "Alibaba": {"abot-m0": {"dojo": "ABot-M0"}},
    "Stanford": {"openvla-oft": {"dojo": "OpenVLA-OFT"}, "act": {"dojo": "ACT (Single Task)"}},
}

def load(p):
    with open(os.path.join(ROOT, p), encoding="utf-8-sig") as f:
        return json.load(f)

names = set()
for r in load("robot-hardware-spectrum/data/robots.json"): names.add(r["co"])
for r in load("robot-model-spectrum/data/models.json"): names.add(r["org"])
for r in load("robot-dataset-spectrum/data/datasets.json"): names.add(r["org"])
for r in load("robot-funding-tracker/data/funding.json"): names.add(r["company"])
known = {ckey(n) for n in names}

reg = json.load(open(os.path.join(HERE, "companies.json"), encoding="utf-8"))
keep = {c["id"]: c for c in reg["companies"] if c.get("match")}  # hand-built entries (Unitree, PI)
keep_names = {c["name"] for c in keep.values()}

out, seen, problems = list(keep.values()), set(keep), []
for name, also, en, zh in CN + INTL + OTHER:
    if name in keep_names:
        continue
    cid = slug(name)
    if cid in seen:
        problems.append(f"duplicate id {cid}")
        continue
    seen.add(cid)
    for n in [name] + also:
        if ckey(n) not in known:
            problems.append(f"{n!r} matches nothing in the data")
    e = {"id": cid, "name": name, "also": also, "blurb_en": en, "blurb_zh": zh, "lb": LB.get(name, {})}
    out.append(e)

for k in LB:
    if k not in {c["name"] for c in out}:
        problems.append(f"LB key {k!r} has no registry entry")

reg["companies"] = out
reg["note"] = ("Company registry, built by build_companies.py from blurbs_*.py. Entries with `match` list exact table names; "
               "the rest are joined on a normalized name plus `also`. `lb` maps a models.json id (or a label) to its "
               "entry name on each leaderboard snapshot.")
with open(os.path.join(HERE, "companies.json"), "w", encoding="utf-8") as f:
    json.dump(reg, f, ensure_ascii=False, indent=1)
    f.write("\n")
print(len(out), "companies")
for p in problems:
    print("WARN", p)
