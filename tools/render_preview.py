#!/usr/bin/env python3
"""
Visual Framebuffer Renderer for dist/ScratchChrome.sb3.

Executes the ACTUAL generated Scratch 3.0 `project.json` procedures and renders
every pen stroke and costume stamp (with Scratch brightness/color/ghost tinting)
onto a 480x360 RGBA Pillow canvas, saving PNG previews for direct visual inspection.
"""
from __future__ import annotations

import colorsys
import json
import math
import pathlib
import random
import sys
import zipfile
from typing import Any

from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT_DIR = pathlib.Path(r"C:\Users\harut\.gemini\antigravity\brain\5b8cc979-f99b-49c4-8eba-bdf886c81bfc\scratch")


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
        if sa.strip() != "" and sb.strip() != "":
            return float(sa) == float(sb)
    except Exception:
        pass
    return sa.lower() == sb.lower()


def apply_scratch_effects(img: Image.Image, color_eff: float, bright_eff: float, ghost_eff: float) -> Image.Image:
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    r0, g0, b0, a0 = img.split()
    # Apply brightness & color effect uniformly (glyphs are solid #FF0000 with alpha mask)
    hue = ((color_eff / 200.0) % 1.0)
    rf, gf, bf = colorsys.hsv_to_rgb(hue, 1.0, 1.0)
    b_shift = max(-100.0, min(100.0, bright_eff)) / 100.0
    if b_shift > 0:
        rf = rf + (1.0 - rf) * b_shift
        gf = gf + (1.0 - gf) * b_shift
        bf = bf + (1.0 - bf) * b_shift
    elif b_shift < 0:
        k = 1.0 + b_shift
        rf *= k
        gf *= k
        bf *= k
    cr, cg, cb = int(round(rf * 255)), int(round(gf * 255)), int(round(bf * 255))
    if abs(color_eff) > 0.01 or abs(bright_eff) > 0.01:
        out = Image.new("RGBA", img.size, (cr, cg, cb, 255))
    else:
        out = img.copy()
    alpha = a0
    if ghost_eff > 0.01:
        gk = max(0.0, min(1.0, 1.0 - ghost_eff / 100.0))
        alpha = a0.point(lambda p: int(p * gk))
    out.putalpha(alpha)
    return out


class VisualScratchVM:
    def __init__(self, sb3_path: pathlib.Path) -> None:
        self.zf = zipfile.ZipFile(sb3_path, "r")
        self.doc = json.loads(self.zf.read("project.json").decode("utf-8"))
        self.stage = self.doc["targets"][0]
        self.sprite = self.doc["targets"][1]
        self.blocks = self.sprite["blocks"]
        self.vars: dict[str, Any] = {v[0]: v[1] for _, v in self.stage["variables"].items()}
        self.lists: dict[str, list[Any]] = {n: list(v) for _, (n, v) in self.stage["lists"].items()}
        self.procs: dict[str, tuple[str, list[str], list[str]]] = {}
        for _, b in self.blocks.items():
            if b["opcode"] == "procedures_definition":
                proto = self.blocks[b["inputs"]["custom_block"][1]]
                mut = proto["mutation"]
                self.procs[mut["proccode"]] = (
                    b["next"],
                    json.loads(mut["argumentnames"]),
                    json.loads(mut["argumentids"]),
                )

        # Load costume metadata & lazy image cache
        self.costumes: dict[str, dict[str, Any]] = {}
        self.costume_num: dict[str, int] = {}
        for idx, c in enumerate(self.sprite["costumes"], 1):
            self.costumes[c["name"]] = c
            self.costume_num[c["name"]] = idx
        self._img_cache: dict[str, Image.Image] = {}

        # Pen / sprite state
        self.costume_name = "px"
        self.x = 0.0
        self.y = 0.0
        self.size = 100.0
        self.pen_down = False
        self.pen_size = 1.0
        self.pen_rgb = (0, 0, 0)
        self.eff_color = 0.0
        self.eff_bright = 0.0
        self.eff_ghost = 0.0

        self.canvas = Image.new("RGBA", (480, 360), (255, 255, 255, 255))
        self.draw = ImageDraw.Draw(self.canvas)
        self.stamps = 0
        self.pen_lines = 0

    def _get_costume_img(self, name: str) -> Image.Image | None:
        if name not in self._img_cache:
            meta = self.costumes.get(name)
            if not meta:
                return None
            import io
            self._img_cache[name] = Image.open(io.BytesIO(self.zf.read(meta["md5ext"]))).convert("RGBA")
        return self._img_cache[name]

    def _sx(self, x: float) -> float:
        return 240.0 + x

    def _sy(self, y: float) -> float:
        return 180.0 - y

    def _draw_segment(self, x1: float, y1: float, x2: float, y2: float) -> None:
        w = max(1, int(round(self.pen_size)))
        r = self.pen_size / 2.0
        px1, py1 = self._sx(x1), self._sy(y1)
        px2, py2 = self._sx(x2), self._sy(y2)
        col = self.pen_rgb + (255,)
        self.draw.line([(px1, py1), (px2, py2)], fill=col, width=w)
        if r >= 0.75:
            self.draw.ellipse((px1 - r, py1 - r, px1 + r, py1 + r), fill=col)
            self.draw.ellipse((px2 - r, py2 - r, px2 + r, py2 + r), fill=col)
        self.pen_lines += 1

    def _stamp(self) -> None:
        meta = self.costumes.get(self.costume_name)
        img = self._get_costume_img(self.costume_name)
        if not meta or img is None:
            return
        bres = float(meta.get("bitmapResolution", 1))
        scale = (self.size / 100.0) / bres
        nw = max(1, int(round(img.width * scale)))
        nh = max(1, int(round(img.height * scale)))
        resized = img.resize((nw, nh), Image.Resampling.BILINEAR)
        tinted = apply_scratch_effects(resized, self.eff_color, self.eff_bright, self.eff_ghost)
        cx = float(meta.get("rotationCenterX", img.width / 2)) * scale
        cy = float(meta.get("rotationCenterY", img.height / 2)) * scale
        px = int(round(self._sx(self.x) - cx))
        py = int(round(self._sy(self.y) - cy))
        self.canvas.alpha_composite(tinted, (px, py))
        self.stamps += 1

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
            return random.randint(int(to_num(self.eval_inp(inp["FROM"], env))), int(to_num(self.eval_inp(inp["TO"], env))))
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
            return 9857.38
        if op == "sensing_answer":
            return ""
        if op == "looks_costumenumbername":
            if fld["NUMBER_NAME"][0] == "number":
                return self.costume_num.get(self.costume_name, 1)
            return self.costume_name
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
                sub = inp.get("SUBSTACK") if self.eval_bool(inp.get("CONDITION"), env) else inp.get("SUBSTACK2")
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
                aids = json.loads(mut["argumentids"])
                self.call(mut["proccode"], [self.eval_inp(inp[aid], env) for aid in aids])
            elif op == "looks_switchcostumeto":
                cname = to_str(self.eval_inp(inp["COSTUME"], env))
                if cname in self.costumes:
                    self.costume_name = cname
            elif op == "looks_setsizeto":
                self.size = to_num(self.eval_inp(inp["SIZE"], env))
            elif op == "looks_seteffectto":
                ef = fld["EFFECT"][0].upper()
                val = to_num(self.eval_inp(inp["VALUE"], env))
                if ef == "COLOR":
                    self.eff_color = val
                elif ef == "BRIGHTNESS":
                    self.eff_bright = val
                elif ef == "GHOST":
                    self.eff_ghost = val
            elif op == "looks_cleargraphiceffects":
                self.eff_color = 0.0
                self.eff_bright = 0.0
                self.eff_ghost = 0.0
            elif op == "pen_clear":
                self.canvas = Image.new("RGBA", (480, 360), (255, 255, 255, 255))
                self.draw = ImageDraw.Draw(self.canvas)
            elif op == "pen_penDown":
                self.pen_down = True
                self._draw_segment(self.x, self.y, self.x, self.y)
            elif op == "pen_penUp":
                self.pen_down = False
            elif op == "pen_setPenSizeTo":
                self.pen_size = max(1.0, to_num(self.eval_inp(inp["SIZE"], env)))
            elif op == "pen_setPenColorToColor":
                val = self.eval_inp(inp["COLOR"], env)
                if isinstance(val, str) and val.startswith("#") and len(val) == 7:
                    cnum = int(val[1:], 16)
                else:
                    cnum = int(to_num(val))
                self.pen_rgb = ((cnum >> 16) & 255, (cnum >> 8) & 255, cnum & 255)
            elif op == "pen_stamp":
                self._stamp()
            elif op == "motion_gotoxy":
                nx = to_num(self.eval_inp(inp["X"], env))
                ny = to_num(self.eval_inp(inp["Y"], env))
                if self.pen_down:
                    self._draw_segment(self.x, self.y, nx, ny)
                self.x, self.y = nx, ny

            bid = b["next"]

    def save_png(self, path: pathlib.Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.canvas.convert("RGB").save(path, format="PNG")


def main() -> int:
    sb3 = ROOT / "dist" / "ScratchChrome.sb3"
    vm = VisualScratchVM(sb3)
    vm.call("browser_init", [])

    # 1. New Tab (Light mode)
    p1 = OUT_DIR / "preview_newtab.png"
    vm.save_png(p1)
    print("Saved", p1, f"stamps={vm.stamps} lines={vm.pen_lines}")

    # 2. Gallery (images + Canvas2D + data:image/px)
    vm.call("browser_load_url %s %s", ["https://gallery.scratch.jp", 1])
    vm.call("browser_redraw", [])
    p2 = OUT_DIR / "preview_gallery.png"
    vm.save_png(p2)
    print("Saved", p2, f"CV_CMD={vm.lists['CV_CMD']}")

    # 3. JS Lab (Dark page + ES2024+ output)
    vm.call("browser_load_url %s %s", ["https://jslab.scratch.jp", 1])
    vm.call("browser_redraw", [])
    p3 = OUT_DIR / "preview_jslab.png"
    vm.save_png(p3)
    print("Saved", p3)

    # 4. Corporate HP demo (header nav, gradient hero, 3-col grid, table, details FAQ, form, footer)
    vm.vars["DEVTOOLS_OPEN"] = 0
    vm.call("browser_load_url %s %s", ["https://corp.scratch.jp", 1])
    vm.call("browser_redraw", [])
    p4 = OUT_DIR / "preview_corp.png"
    vm.save_png(p4)
    print("Saved", p4)

    # 5. MHTML Imported Page (Dark Chrome UI)
    vm.vars["DEVTOOLS_OPEN"] = 0
    vm.vars["DARK_MODE"] = 1
    sample_txt = ROOT / "samples" / "sample_jp_scratch.txt"
    vm.lists["MHTML_IMPORT"] = sample_txt.read_text(encoding="utf-8").splitlines()
    vm.call("browser_import_mhtml", [])
    vm.call("browser_redraw", [])
    p5 = OUT_DIR / "preview_mhtml_dark.png"
    vm.save_png(p5)
    print("Saved", p5)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
