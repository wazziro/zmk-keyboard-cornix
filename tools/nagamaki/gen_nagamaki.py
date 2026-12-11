# 長巻式（Karabiner）の決まりから、Cornix（ZMK）の keymap 用のコードを作る
# 使い方: python3 gen_nagamaki.py nagamaki_rules.json <keymap>
#   keymap の「NAGAMAKI-...」の印の間を、作ったコードで置き換える
import json, re, sys

rules = json.load(open(sys.argv[1]))
keymap_path = sys.argv[2]

# レイヤー番号（keymap の並びと合わせる）
L_BASE, L_NG, L_SP, L_D, L_K, L_DSP, L_KSP, L_PLAIN, L_LOWER, L_RAISE, L_ADJUST = range(11)

# Karabiner のキー名 → Cornix のキー番号
POS = dict(q=1, w=2, e=3, r=4, t=5, y=6, u=7, i=8, o=9, p=10,
           a=13, s=14, d=15, f=16, g=17, h=18, j=19, k=20, l=21, semicolon=22,
           z=25, x=26, c=27, v=28, b=29, n=32, m=33, comma=34, period=35, slash=36,
           spacebar=43, left_shift=24, right_shift=37)
# Karabiner のキー名 → ZMK のキーコード
KC = {c: c.upper() for c in "abcdefghijklmnopqrstuvwxyz"}
KC.update(comma="COMMA", period="DOT", slash="FSLH", semicolon="SEMI")
LETTERS = [k for k in POS if k not in ("spacebar", "left_shift", "right_shift")]

def kc(code, mods):
    s = KC[code]
    if "left_shift" in mods or "shift" in mods:
        s = f"LS({s})"
    return s

def out_str(out):
    return "".join(KC[c].lower() if len(KC[c]) == 1 else {"COMMA": ",", "DOT": ".", "FSLH": "/"}[KC[c]] for c, m in out) + ("?" if any(m for _, m in out) else "")

# かなを送るマクロ（同じ出力は1つにまとめる）
macros = {}
def macro_for(out):
    key = tuple((c, tuple(m)) for c, m in out)
    if key not in macros:
        name = "ng_" + "".join((KC[c].lower() if len(KC[c]) == 1 else {"COMMA": "cm", "DOT": "dt", "FSLH": "sl", "SEMI": "sc"}[KC[c]]) + ("S" if m else "") for c, m in out)
        macros[key] = (name, " ".join(f"&kp {kc(c, m)}" for c, m in out))
    return "&" + macros[key][0]

def find(keys, planes=(), shift="none", order=None):
    res = []
    for r in rules:
        if sorted(r["keys"]) == sorted(keys) and r["planes"] == sorted(planes) and r["shift"] == shift and r["set"] == [] or \
           (sorted(r["keys"]) == sorted(keys) and r["planes"] == sorted(planes) and r["shift"] == shift):
            res.append(r)
    return res

def single(key, planes=(), shift="none"):
    xs = [r for r in rules if r["keys"] == [key] and r["planes"] == sorted(planes) and r["shift"] == shift and r["out"]]
    assert len(xs) <= 1, (key, planes, shift, xs)
    return xs[0] if xs else None

# Shift で切り替えるキー：Shift が押されていれば Shift 面（Shift は外して送る）、なければ普通の面
morphs = {}
def shift_morph(normal, shifted, tag):
    name = f"ngm_{tag}"
    morphs[name] = (normal, shifted)
    return "&" + name

# ---------- レイヤーの中身 ----------
def layer_bindings(fill, extra=None):
    b = ["&trans"] * 50
    for k, v in fill.items():
        b[POS[k]] = v
    for p, v in (extra or {}).items():
        b[p] = v
    return b

# 長巻の普通の面だけに置く、文字以外のキー（キー番号 → 割り当て）
NG_EXTRA = {
    12: "&ng_ctrl_tap 0 TAB",              # Tab：長押しで Ctrl（普通の文字のレイヤーに切り替えて送る）
    38: "&ng_alt", 39: "&ng_alt", 48: "&ng_alt",  # ⌥：普通の文字のレイヤーに切り替えて送る
    40: "&ng_off",                         # 長巻モードを抜ける
    41: "&ng_gui",                         # ⌘：普通の文字のレイヤーに切り替えて送る
    42: f"&ng_off_lt {L_LOWER} 0",         # 英数：短く押すと長巻モードを抜ける、長押しで Lower
    49: "&ng_hyper",                       # Hyper：長巻モードを抜けてから ⌃⌥⌘
}

# 長巻（普通の面）：1キーのかな。Shift を押していれば Shift 面
ng = {}
for k in LETTERS:
    if k in ("d", "k"):
        continue
    n = single(k); s = single(k, shift="mandatory")
    assert n, k
    ng[k] = shift_morph(macro_for(n["out"]), macro_for(s["out"]), k) if s else macro_for(n["out"])
ng["d"] = f"&mo {L_D}"
ng["k"] = f"&mo {L_K}"
ng["spacebar"] = f"&ng_space {L_SP} SPACE"

def plane(planes, shift_planes=None):
    f = {}
    for k in LETTERS:
        if k in ("d", "k"):
            continue
        n = single(k, planes)
        s = single(k, planes, "mandatory") if shift_planes else None
        if n and s:
            f[k] = shift_morph(macro_for(n["out"]), macro_for(s["out"]), "_".join(p[3:] for p in planes) + "_" + k)
        elif n:
            f[k] = macro_for(n["out"])
        else:
            f[k] = "&none"
    return f

sp = plane(["n2_sp"])
dd = plane(["n2_d"], True)
kk = plane(["n2_k"], True)
dsp = plane(["n2_d", "n2_sp"])
ksp = plane(["n2_k", "n2_sp"])
for f in (dd, dsp):
    f["k"] = "&none"
for f in (kk, ksp):
    f["d"] = "&none"

# ⌘・⌃・⌥ を押している間に使う、普通の文字のレイヤー
plain = {k: f"&kp {KC[k]}" for k in LETTERS}

# ---------- 同時押し ----------
combos = []
def add_combo(name, keys, binding, layer, timeout, slow=False):
    combos.append((name, [POS[k] for k in keys], binding, layer, timeout or 60, slow))

# 文字＋文字（拗音など）。Shift 版があれば Shift で切り替え
pairs = {}
for r in rules:
    if len(r["keys"]) == 2 and not any(k in ("spacebar", "d", "k", "left_shift", "right_shift") for k in r["keys"]):
        key = (tuple(sorted(r["keys"])), tuple(r["planes"]))
        pairs.setdefault(key, {})[r["shift"]] = r
for (keys, planes), v in sorted(pairs.items()):
    layer = L_SP if planes == ("n2_sp",) else L_NG
    assert planes in ((), ("n2_sp",)), planes
    n = v.get("none"); s = v.get("mandatory")
    if n and s:
        b = shift_morph(macro_for(n["out"]), macro_for(s["out"]), "c_" + "_".join(keys))
    else:
        b = macro_for((n or s)["out"])
    th = max(x["threshold"] or 60 for x in v.values())
    add_combo("ngc_" + ("sp_" if layer == L_SP else "") + "_".join(keys), keys, b, layer, th)

# 文字を先に押してからシフト（Space・D・K・Shift）を押す同時押し
# 出したあとも、シフトを押さえている間はその面のまま（slow-release でシフトを離すまで続く）
hold_macros = {}
def hold_macro(out, hold, tag):
    name = f"ngh_{tag}"
    macro_for(out)  # 同じ出力の単独マクロも作っておく（名前をそろえるため）
    seq = " ".join(f"&kp {kc(c, m)}" for c, m in out)  # マクロの中から別のマクロは呼ばず、キーを直接並べる
    hold_macros[name] = (seq, hold)
    return "&" + name

for r in rules:
    ks = r["keys"]
    if len(ks) != 2:
        continue
    sk = [k for k in ks if k in ("spacebar", "d", "k", "left_shift", "right_shift")]
    if not sk:
        continue
    letter = [k for k in ks if k not in sk][0]
    s = sk[0]
    hold = {"spacebar": f"&mo {L_SP}", "d": f"&mo {L_D}", "k": f"&mo {L_K}",
            "left_shift": "&kp LSHFT", "right_shift": "&kp RSHFT"}[s]
    b = hold_macro(r["out"], hold, f"{s}_{letter}")
    add_combo(f"ngs_{s}_{letter}", [letter, s], b, L_NG, r["threshold"], slow=True)

# ---------- 書き出し ----------
def fmt_layer(name, disp, b):
    rows = [b[0:12], b[12:24], b[24:38], b[38:50]]
    body = "\n".join(" ".join(f"{x:<16}" for x in row).rstrip() for row in rows)
    return f"""        {name} {{
            display-name = "{disp}";
            bindings = <
{body}
            >;
        }};
"""

beh = []
for key, (name, seq) in sorted(macros.items(), key=lambda x: x[1][0]):
    beh.append(f'        {name}: {name} {{ compatible = "zmk,behavior-macro"; #binding-cells = <0>; wait-ms = <0>; tap-ms = <NG_TAP_MS>; bindings = <&macro_tap {seq}>; }};')
for name, (normal, shifted) in sorted(morphs.items()):
    beh.append(f'        {name}: {name} {{ compatible = "zmk,behavior-mod-morph"; #binding-cells = <0>; bindings = <{normal}>, <{shifted}>; mods = <(MOD_LSFT|MOD_RSFT)>; }};')
for name, (m, hold) in sorted(hold_macros.items()):
    beh.append(f'        {name}: {name} {{ compatible = "zmk,behavior-macro"; #binding-cells = <0>; wait-ms = <0>; tap-ms = <NG_TAP_MS>; bindings = <&macro_tap {m}>, <&macro_press {hold}>, <&macro_pause_for_release>, <&macro_release {hold}>; }};')

cmb = []
for name, pos, b, layer, to, slow in combos:
    cmb.append(f"        {name} {{ bindings = <{b}>; key-positions = <{' '.join(map(str, pos))}>; timeout-ms = <{to}>; layers = <{layer}>;{' slow-release;' if slow else ''} }};")

layers = "".join([
    fmt_layer("ng_layer", "Naga", layer_bindings(ng, NG_EXTRA)),
    fmt_layer("ng_sp_layer", "NagaSp", layer_bindings(sp)),
    fmt_layer("ng_d_layer", "NagaD", layer_bindings(dd)),
    fmt_layer("ng_k_layer", "NagaK", layer_bindings(kk)),
    fmt_layer("ng_dsp_layer", "NagaDSp", layer_bindings(dsp)),
    fmt_layer("ng_ksp_layer", "NagaKSp", layer_bindings(ksp)),
    fmt_layer("ng_plain_layer", "NagaPlain", layer_bindings(plain)),
])

src = open(keymap_path).read()
def put(marker, text):
    global src
    pat = re.compile(rf"(// >>> {marker}\n).*?(\s*// <<< {marker})", re.S)
    assert pat.search(src), marker
    src = pat.sub(lambda m: m.group(1) + text.rstrip("\n") + m.group(2), src)
put("NAGAMAKI-BEHAVIORS", "\n".join(beh))
put("NAGAMAKI-COMBOS", "\n".join(cmb))
put("NAGAMAKI-LAYERS", layers)
open(keymap_path, "w").write(src)
print(f"macros={len(macros)} morphs={len(morphs)} hold_macros={len(hold_macros)} combos={len(combos)}")
per_key = {}
for _, pos, *_ in combos:
    for p in pos: per_key[p] = per_key.get(p, 0) + 1
print("max combos per key:", max(per_key.values()), "at", max(per_key, key=per_key.get))
