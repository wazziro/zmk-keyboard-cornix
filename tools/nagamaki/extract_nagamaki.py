# Karabiner の長巻式の決まりを、ZMK に移しやすい形（JSON）に取り出す
import json, sys, collections
src = sys.argv[1]; out = sys.argv[2]
d = json.load(open(src))
p = [p for p in d["profiles"] if p["name"].startswith("長巻式")][0]
r = [r for r in p["complex_modifications"]["rules"] if r["description"].startswith("長巻式")][0]
rules = []
for m in r["manipulators"]:
    f = m["from"]
    keys = [x["key_code"] for x in f["simultaneous"]] if "simultaneous" in f else [f["key_code"]]
    mods = f.get("modifiers", {})
    vif = sorted(c["name"] for c in m["conditions"] if c["type"] == "variable_if")
    outk = []; setv = []
    for e in m.get("to", []):
        if "key_code" in e: outk.append([e["key_code"], e.get("modifiers", [])])
        elif "set_variable" in e: setv.append(e["set_variable"])
    rules.append(dict(
        keys=keys, planes=vif,
        shift=("mandatory" if "shift" in mods.get("mandatory", []) else ("optional" if "shift" in mods.get("optional", []) else "none")),
        out=outk, set=setv,
        order=f.get("simultaneous_options", {}).get("key_down_order", "insensitive"),
        threshold=m.get("parameters", {}).get("basic.simultaneous_threshold_milliseconds"),
        alone=m.get("to_if_alone"), after_up=m.get("to_after_key_up") or f.get("simultaneous_options", {}).get("to_after_key_up"),
    ))
json.dump(rules, open(out, "w"), ensure_ascii=False, indent=1)
c = collections.Counter()
for x in rules:
    sk = [k for k in x["keys"] if k in ("spacebar", "d", "k", "left_shift", "right_shift")]
    kind = ("shiftkey" if len(x["keys"]) == 1 and sk else
            "single" if len(x["keys"]) == 1 else
            "letter+" + "/".join(sk) if sk else "letter+letter")
    c[(kind, ",".join(x["planes"]), x["shift"], x["order"])] += 1
for k, v in sorted(c.items()): print(v, k)
