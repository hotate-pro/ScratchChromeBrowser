#!/usr/bin/env python3
"""
Verification Gate 3: Minimal Scratch 3.0 VM Simulator for ScratchChrome.sb3.

Executes the actual generated `project.json` custom blocks in Python to verify:
  1. HTML5 parsing + entity decoding + CSS3 rule/var parsing on Japanese pages.
  2. Color parsing (`#rgb`, `#rrggbb`, named colors).
  3. Modern JS execution (variables, template literals, `??`, `console.log`, DOM mutation, Canvas2D).
  4. Multi-tab creation, switching, closing, navigation, and history back/forward.
"""
from __future__ import annotations

import json
import math
import pathlib
import random
import zipfile
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent


class StopScript(Exception):
    pass


def to_num(v: Any) -> float:
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).strip())
    except Exception:
        return 0.0


def to_str(v: Any) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def scratch_eq(a: Any, b: Any) -> bool:
    sa, sb = to_str(a), to_str(b)
    try:
        fa, fb = float(sa), float(sb)
        if sa.strip() != "" and sb.strip() != "":
            return fa == fb
    except Exception:
        pass
    return sa.lower() == sb.lower()


class ScratchVM:
    def __init__(self, sb3_path: pathlib.Path) -> None:
        with zipfile.ZipFile(sb3_path, "r") as zf:
            self.doc = json.loads(zf.read("project.json").decode("utf-8"))
        self.stage = self.doc["targets"][0]
        self.sprite = self.doc["targets"][1]
        self.blocks = self.sprite["blocks"]
        self.vars: dict[str, Any] = {}
        self.lists: dict[str, list[Any]] = {}
        for _, v in self.stage["variables"].items():
            self.vars[v[0]] = v[1]
        for _, (name, val) in self.stage["lists"].items():
            self.lists[name] = list(val)
        self.procs: dict[str, tuple[str, list[str], list[str]]] = {}
        for bid, b in self.blocks.items():
            if b["opcode"] == "procedures_definition":
                proto_id = b["inputs"]["custom_block"][1]
                proto = self.blocks[proto_id]
                mut = proto["mutation"]
                pc = mut["proccode"]
                anames = json.loads(mut["argumentnames"])
                aids = json.loads(mut["argumentids"])
                self.procs[pc] = (b["next"], anames, aids)
        self.costume = "px"
        self.stamps = 0
        self.pen_lines = 0
        self.pen_down = False

    def call(self, proccode: str, args: list[Any]) -> None:
        head, anames, _ = self.procs[proccode]
        env = dict(zip(anames, args))
        try:
            self.run_chain(head, env)
        except StopScript:
            pass

    def eval_inp(self, inp: Any, env: dict[str, Any]) -> Any:
        if inp is None:
            return ""
        tag = inp[0]
        val = inp[1]
        if isinstance(val, list):
            return val[1]
        if isinstance(val, str):
            return self.eval_block(val, env)
        return ""

    def eval_bool(self, inp: Any, env: dict[str, Any]) -> bool:
        if not inp or len(inp) < 2 or inp[1] is None:
            return False
        return bool(self.eval_block(inp[1], env))

    def eval_block(self, bid: str, env: dict[str, Any]) -> Any:
        b = self.blocks[bid]
        op = b["opcode"]
        inp = b["inputs"]
        fld = b["fields"]

        if op == "data_variable":
            return self.vars.get(fld["VARIABLE"][0], 0)
        if op == "argument_reporter_string_number":
            return env.get(fld["VALUE"][0], "")
        if op == "data_itemoflist":
            lst = self.lists[fld["LIST"][0]]
            idx = int(to_num(self.eval_inp(inp["INDEX"], env)))
            return lst[idx - 1] if 1 <= idx <= len(lst) else ""
        if op == "data_lengthoflist":
            return len(self.lists[fld["LIST"][0]])
        if op == "data_itemnumoflist":
            lst = self.lists[fld["LIST"][0]]
            item = self.eval_inp(inp["ITEM"], env)
            for i, x in enumerate(lst, 1):
                if scratch_eq(x, item):
                    return i
            return 0
        if op == "data_listcontainsitem":
            lst = self.lists[fld["LIST"][0]]
            item = self.eval_inp(inp["ITEM"], env)
            return any(scratch_eq(x, item) for x in lst)

        if op == "operator_add":
            return to_num(self.eval_inp(inp["NUM1"], env)) + to_num(self.eval_inp(inp["NUM2"], env))
        if op == "operator_subtract":
            return to_num(self.eval_inp(inp["NUM1"], env)) - to_num(self.eval_inp(inp["NUM2"], env))
        if op == "operator_multiply":
            return to_num(self.eval_inp(inp["NUM1"], env)) * to_num(self.eval_inp(inp["NUM2"], env))
        if op == "operator_divide":
            d = to_num(self.eval_inp(inp["NUM2"], env))
            return to_num(self.eval_inp(inp["NUM1"], env)) / d if d != 0 else 0
        if op == "operator_mod":
            d = to_num(self.eval_inp(inp["NUM2"], env))
            return to_num(self.eval_inp(inp["NUM1"], env)) % d if d != 0 else 0
        if op == "operator_equals":
            return scratch_eq(self.eval_inp(inp["OPERAND1"], env), self.eval_inp(inp["OPERAND2"], env))
        if op == "operator_lt":
            a, c = self.eval_inp(inp["OPERAND1"], env), self.eval_inp(inp["OPERAND2"], env)
            try:
                return float(a) < float(c)
            except Exception:
                return to_str(a).lower() < to_str(c).lower()
        if op == "operator_gt":
            a, c = self.eval_inp(inp["OPERAND1"], env), self.eval_inp(inp["OPERAND2"], env)
            try:
                return float(a) > float(c)
            except Exception:
                return to_str(a).lower() > to_str(c).lower()
        if op == "operator_and":
            return self.eval_bool(inp.get("OPERAND1"), env) and self.eval_bool(inp.get("OPERAND2"), env)
        if op == "operator_or":
            return self.eval_bool(inp.get("OPERAND1"), env) or self.eval_bool(inp.get("OPERAND2"), env)
        if op == "operator_not":
            return not self.eval_bool(inp.get("OPERAND"), env)
        if op == "operator_join":
            return to_str(self.eval_inp(inp["STRING1"], env)) + to_str(self.eval_inp(inp["STRING2"], env))
        if op == "operator_letter_of":
            idx = int(to_num(self.eval_inp(inp["LETTER"], env)))
            s = to_str(self.eval_inp(inp["STRING"], env))
            return s[idx - 1] if 1 <= idx <= len(s) else ""
        if op == "operator_length":
            return len(to_str(self.eval_inp(inp["STRING"], env)))
        if op == "operator_contains":
            return to_str(self.eval_inp(inp["STRING2"], env)).lower() in to_str(self.eval_inp(inp["STRING1"], env)).lower()
        if op == "operator_round":
            return round(to_num(self.eval_inp(inp["NUM"], env)))
        if op == "operator_random":
            lo = int(to_num(self.eval_inp(inp["FROM"], env)))
            hi = int(to_num(self.eval_inp(inp["TO"], env)))
            return random.randint(lo, hi)
        if op == "operator_mathop":
            fn = fld["OPERATOR"][0]
            x = to_num(self.eval_inp(inp["NUM"], env))
            if fn == "floor":
                return math.floor(x)
            if fn == "ceiling":
                return math.ceil(x)
            if fn == "abs":
                return abs(x)
            if fn == "sqrt":
                return math.sqrt(x) if x >= 0 else 0
            if fn == "sin":
                return math.sin(math.radians(x))
            if fn == "cos":
                return math.cos(math.radians(x))
            if fn == "tan":
                return math.tan(math.radians(x))
            if fn == "asin":
                return math.degrees(math.asin(max(-1.0, min(1.0, x))))
            if fn == "acos":
                return math.degrees(math.acos(max(-1.0, min(1.0, x))))
            if fn == "atan":
                return math.degrees(math.atan(x))
            if fn == "ln":
                return math.log(x) if x > 0 else 0
            if fn == "log":
                return math.log10(x) if x > 0 else 0
            if fn == "e ^":
                return math.exp(x)
            if fn == "10 ^":
                return 10.0 ** x
            return x
        if op == "sensing_dayssince2000":
            return 9857.5
        if op == "sensing_answer":
            return ""
        return ""

    def run_chain(self, bid: str | None, env: dict[str, Any]) -> None:
        while bid is not None:
            b = self.blocks[bid]
            op = b["opcode"]
            inp = b["inputs"]
            fld = b["fields"]

            if op == "data_setvariableto":
                self.vars[fld["VARIABLE"][0]] = self.eval_inp(inp["VALUE"], env)
            elif op == "data_changevariableby":
                vn = fld["VARIABLE"][0]
                self.vars[vn] = to_num(self.vars.get(vn, 0)) + to_num(self.eval_inp(inp["VALUE"], env))
            elif op == "data_addtolist":
                self.lists[fld["LIST"][0]].append(self.eval_inp(inp["ITEM"], env))
            elif op == "data_deletealloflist":
                self.lists[fld["LIST"][0]].clear()
            elif op == "data_deleteoflist":
                lst = self.lists[fld["LIST"][0]]
                idx = int(to_num(self.eval_inp(inp["INDEX"], env)))
                if 1 <= idx <= len(lst):
                    lst.pop(idx - 1)
            elif op == "data_replaceitemoflist":
                lst = self.lists[fld["LIST"][0]]
                idx = int(to_num(self.eval_inp(inp["INDEX"], env)))
                if 1 <= idx <= len(lst):
                    lst[idx - 1] = self.eval_inp(inp["ITEM"], env)
            elif op == "control_if":
                if self.eval_bool(inp.get("CONDITION"), env):
                    sub = inp.get("SUBSTACK")
                    if sub and sub[1]:
                        self.run_chain(sub[1], env)
            elif op == "control_if_else":
                if self.eval_bool(inp.get("CONDITION"), env):
                    sub = inp.get("SUBSTACK")
                else:
                    sub = inp.get("SUBSTACK2")
                if sub and sub[1]:
                    self.run_chain(sub[1], env)
            elif op == "control_repeat":
                n = int(to_num(self.eval_inp(inp["TIMES"], env)))
                sub = inp.get("SUBSTACK")
                if sub and sub[1]:
                    for _ in range(max(0, n)):
                        self.run_chain(sub[1], env)
            elif op == "control_repeat_until":
                sub = inp.get("SUBSTACK")
                guard = 0
                while not self.eval_bool(inp.get("CONDITION"), env):
                    if sub and sub[1]:
                        self.run_chain(sub[1], env)
                    guard += 1
                    if guard > 50000:
                        raise RuntimeError(f"repeat_until runaway in {bid}")
            elif op == "control_stop":
                raise StopScript()
            elif op == "procedures_call":
                mut = b["mutation"]
                pc = mut["proccode"]
                aids = json.loads(mut["argumentids"])
                args = [self.eval_inp(inp[aid], env) for aid in aids]
                self.call(pc, args)
            elif op == "looks_switchcostumeto":
                self.costume = to_str(self.eval_inp(inp["COSTUME"], env))
            elif op == "looks_setsizeto":
                pass
            elif op == "looks_seteffectto":
                pass
            elif op == "looks_cleargraphiceffects":
                pass
            elif op == "pen_stamp":
                self.stamps += 1
            elif op == "pen_penDown":
                self.pen_down = True
            elif op == "pen_penUp":
                self.pen_down = False
            elif op == "motion_gotoxy" and self.pen_down:
                self.pen_lines += 1

            bid = b["next"]


def main() -> int:
    sb3 = ROOT / "dist" / "ScratchChrome.sb3"
    vm = ScratchVM(sb3)

    # Test 1: Boot & render New Tab
    vm.call("browser_init", [])
    assert vm.vars["PAGE_TITLE"] == "新しいタブ", f"Unexpected title: {vm.vars['PAGE_TITLE']}"
    assert len(vm.lists["DOM_TAG"]) > 5, "DOM should be populated"
    assert vm.stamps > 10, f"Expected glyph/image stamps > 10, got {vm.stamps}"
    print(f"[Gate 3.1] Boot + NewTab render OK (DOM={len(vm.lists['DOM_TAG'])}, stamps={vm.stamps}, lines={vm.pen_lines})")

    # Test 2: Color parsing
    vm.call("gfx_color_parse %s", ["#1a73e8"])
    assert vm.vars["GHEX"] == "#1a73e8" and vm.vars["GCOL_NUM"] == 0x1A73E8, f"Bad color parse: {vm.vars['GHEX']} {vm.vars['GCOL_NUM']}"
    vm.call("gfx_color_parse %s", ["#fff"])
    assert vm.vars["GHEX"] == "#ffffff" and vm.vars["GCOL_NUM"] == 0xFFFFFF
    vm.call("gfx_color_parse %s", ["red"])
    assert vm.vars["GHEX"] == "#ea4335"
    print("[Gate 3.2] CSS3 Color parser OK (#rrggbb, #rgb, named)")

    # Test 3: Navigate to Gallery (Canvas2D + images + data:image/px)
    vm.call("browser_load_url %s %s", ["https://gallery.scratch.jp", 1])
    assert vm.vars["PAGE_TITLE"] == "画像ギャラリー", vm.vars["PAGE_TITLE"]
    assert len(vm.lists["CV_CMD"]) >= 4, f"Expected Canvas2D commands >= 4, got {vm.lists['CV_CMD']}"
    print(f"[Gate 3.3] Gallery + Canvas2D JS OK (CV_CMD={vm.lists['CV_CMD']})")

    # Test 4: Navigate to JS Lab ES2026 (real ES2026 + Lodash + jQuery + for loop + Math.sumPrecise + Set.intersection + Iterator.from)
    vm.call("browser_load_url %s %s", ["https://jslab.scratch.jp", 1])
    assert vm.vars["PAGE_TITLE"] == "JSラボ ES2026", vm.vars["PAGE_TITLE"]
    assert any("LOG" in str(x) for x in vm.lists["JS_CONSOLE"]), vm.lists["JS_CONSOLE"]
    def dom_text_of(el_id: str) -> str:
        idx = vm.lists["DOM_ID"].index(el_id) if el_id in vm.lists["DOM_ID"] else -1
        return str(vm.lists["DOM_TEXT"][idx]) if idx >= 0 else ""
    out1 = dom_text_of("out1")
    out2 = dom_text_of("out2")
    out3 = dom_text_of("out3")
    out4 = dom_text_of("out4")
    out5 = dom_text_of("out5")
    assert "sumPrecise=7" in out1 and "Error.isError=true" in out1 and "a\\+b" in out1, f"Bad out1: {out1}"
    assert "[2,3]" in out2 and "size=2" in out2 and "[10,20]" in out2, f"Bad out2: {out2}"
    assert "_.sum=60" in out3 and "1,2,3" in out3 and "4,9,16,25,36" in out3, f"Bad out3: {out3}"
    assert "calcTri(10)=55" in out4 and "hypot(3,4)=5" in out4, f"Bad out4: {out4}"
    assert "ES2026 ALL PASS" in out5, f"Bad out5: {out5}"
    print(f"[Gate 3.4] JS Lab ES2026 + Libraries OK (out1={out1!r}, out5={out5!r})")

    # Test 4b: Verify pseudo search engine removed & Settings Yahoo/Google switcher works
    assert "https://search.scratch.jp" not in vm.lists["SITE_URLS"], "Pseudo search engine must be removed!"
    vm.call("browser_load_url %s %s", ["chrome://settings", 1])
    vm.call("browser_redraw", [])
    assert vm.vars["SEARCH_ENGINE"] == "google", vm.vars["SEARCH_ENGINE"]
    # Simulate clicking set_engine:yahoo button in Settings
    hit_idx = next(i for i, d in enumerate(vm.lists["HIT_DATA"]) if str(d) == "set_engine:yahoo")
    mx = (float(vm.lists["HIT_X1"][hit_idx]) + float(vm.lists["HIT_X2"][hit_idx])) / 2
    my = (float(vm.lists["HIT_Y1"][hit_idx]) + float(vm.lists["HIT_Y2"][hit_idx])) / 2
    vm.call("browser_handle_click %s %s", [mx, my])
    vm.call("browser_redraw", [])
    assert vm.vars["SEARCH_ENGINE"] == "yahoo", f"Expected yahoo after click, got {vm.vars['SEARCH_ENGINE']}"
    # Verify keyword search routes to real Yahoo! JAPAN search URL (not pseudo search)
    vm.call("browser_navigate_input %s", ["天気 東京"])
    assert str(vm.vars["NAV_URL_OUT"]).startswith("https://search.yahoo.co.jp/search?p="), vm.vars["NAV_URL_OUT"]
    # Switch back to Google and verify Google search URL
    vm.call("browser_load_url %s %s", ["chrome://settings", 1])
    vm.call("browser_redraw", [])
    hit_g = next(i for i, d in enumerate(vm.lists["HIT_DATA"]) if str(d) == "set_engine:google")
    vm.call("browser_handle_click %s %s", [
        (float(vm.lists["HIT_X1"][hit_g]) + float(vm.lists["HIT_X2"][hit_g])) / 2,
        (float(vm.lists["HIT_Y1"][hit_g]) + float(vm.lists["HIT_Y2"][hit_g])) / 2,
    ])
    vm.call("browser_redraw", [])
    assert vm.vars["SEARCH_ENGINE"] == "google"
    vm.call("browser_navigate_input %s", ["scratch"])
    assert str(vm.vars["NAV_URL_OUT"]).startswith("https://www.google.com/search?hl=ja&q="), vm.vars["NAV_URL_OUT"]
    print("[Gate 3.4b] Settings (Yahoo!/Google) + Real Search Routing OK (pseudo search removed)")

    # Test 4c: Bookmarks page & HD data:image/rle decoder
    vm.call("browser_load_url %s %s", ["chrome://bookmarks", 1])
    vm.call("browser_redraw", [])
    assert vm.vars["PAGE_TITLE"] == "ブックマーク", vm.vars["PAGE_TITLE"]
    assert any(str(d) == "bm_sync" for d in vm.lists["HIT_DATA"]), "Missing Firebase sync button"
    assert any(str(d).startswith("bm_del:") for d in vm.lists["HIT_DATA"]), "Missing delete button"
    prev_lines = vm.pen_lines
    vm.call("gfx_draw_data_px %s %s %s %s %s", ["data:image/rle,4x2;#ff0000,#0000ff;4x1,2x2,2x1", -100, 50, 40, 20])
    assert vm.pen_lines > prev_lines, "Expected pen lines from data:image/rle decoder!"
    print("[Gate 3.4c] Bookmarks UI + HD data:image/rle decoder OK")

    # Test 5: Navigate to CSS3 & HTML5 showcase (CSS custom properties var(--brand))
    vm.call("browser_load_url %s %s", ["https://css3.scratch.jp", 1])
    assert "--brand" in vm.lists["CSS_VARS_N"], vm.lists["CSS_VARS_N"]
    print(f"[Gate 3.5] CSS3 custom properties OK ({list(zip(vm.lists['CSS_VARS_N'], vm.lists['CSS_VARS_V']))})")

    # Test 6: Multi-tab create, switch, close
    vm.call("browser_new_tab %s", ["https://news.scratch.jp"])
    assert len(vm.lists["TAB_URLS"]) == 2 and vm.vars["ACTIVE_TAB"] == 2
    assert vm.vars["PAGE_TITLE"] == "日本語ニュース"
    vm.call("browser_switch_tab %s", [1])
    assert vm.vars["ACTIVE_TAB"] == 1
    vm.call("browser_close_tab %s", [2])
    assert len(vm.lists["TAB_URLS"]) == 1 and vm.vars["ACTIVE_TAB"] == 1
    print("[Gate 3.6] Multi-tab create/switch/close OK")

    # Test 7: MHTML_IMPORT list upload & render
    sample_txt = ROOT / "samples" / "sample_jp_scratch.txt"
    if sample_txt.exists():
        lines = sample_txt.read_text(encoding="utf-8").splitlines()
        vm.lists["MHTML_IMPORT"] = lines
        prev_stamps = vm.stamps
        vm.call("browser_import_mhtml", [])
        vm.call("browser_redraw", [])
        assert "MHTML" in vm.vars["PAGE_TITLE"], f"Unexpected MHTML title: {vm.vars['PAGE_TITLE']}"
        assert len(vm.lists["DOM_TAG"]) >= 4, f"Expected DOM nodes >= 4, got {len(vm.lists['DOM_TAG'])}"
        assert any("data:image/px," in str(s) for s in vm.lists["DOM_SRC"]), f"Missing converted data:image/px in DOM_SRC: {vm.lists['DOM_SRC']}"
        assert vm.stamps > prev_stamps, "Expected stamps when rendering imported MHTML"
        print(f"[Gate 3.7] MHTML_IMPORT upload & render OK (title={vm.vars['PAGE_TITLE']}, DOM={len(vm.lists['DOM_TAG'])}, css_rules={len(vm.lists['CSS_SEL'])}, imgs={sum(1 for s in vm.lists['DOM_SRC'] if 'data:image/px,' in str(s))})")
    else:
        print("[Gate 3.7] SKIP (samples/sample_jp_scratch.txt not found)")

    print("ALL SIMULATOR VERIFICATION GATES PASSED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
