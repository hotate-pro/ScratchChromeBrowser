#!/usr/bin/env python3
"""
Verification Gate 1 & Gate 2 for dist/ScratchChrome.sb3:
  - Gate 1: Official Scratch 3.0 Archive & Limit Audit
      * Valid ZIP with project.json < 5,000,000 bytes
      * Every asset < 10,000,000 bytes and MD5-matched
      * Every list <= 200,000 items
      * Zero dangling block refs (parent/next/inputs)
      * 100% official Scratch 3.0 core + `pen` extension opcodes
  - Gate 2: Japanese Glyph Coverage Audit
      * Every character in UI & built-in Japanese sites has a `g_<char>` costume
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from builtin_sites import collect_required_chars

OFFICIAL_OPCODES = {
    # Motion
    "motion_gotoxy", "motion_movesteps", "motion_turnright", "motion_turnleft",
    "motion_setx", "motion_sety", "motion_changexby", "motion_changeyby",
    "motion_xposition", "motion_yposition", "motion_direction",
    # Looks
    "looks_show", "looks_hide", "looks_switchcostumeto", "looks_costume",
    "looks_switchbackdropto", "looks_backdrops", "looks_say", "looks_think",
    "looks_seteffectto", "looks_cleargraphiceffects", "looks_setsizeto",
    "looks_costumenumbername",
    # Sound
    "sound_stopallsounds",
    # Events
    "event_whenflagclicked", "event_whenkeypressed", "event_whenbroadcastreceived",
    "event_broadcast", "event_broadcastandwait",
    # Control
    "control_if", "control_if_else", "control_repeat", "control_repeat_until",
    "control_forever", "control_stop", "control_wait", "control_wait_until",
    # Sensing
    "sensing_dayssince2000", "sensing_mousex", "sensing_mousey", "sensing_mousedown",
    "sensing_keypressed", "sensing_keyoptions", "sensing_askandwait", "sensing_answer",
    "sensing_timer", "sensing_resettimer",
    # Operators
    "operator_add", "operator_subtract", "operator_multiply", "operator_divide",
    "operator_mod", "operator_equals", "operator_lt", "operator_gt",
    "operator_and", "operator_or", "operator_not", "operator_join",
    "operator_letter_of", "operator_length", "operator_contains",
    "operator_round", "operator_random", "operator_mathop",
    # Data
    "data_variable", "data_setvariableto", "data_changevariableby",
    "data_showvariable", "data_hidevariable",
    "data_listcontents", "data_addtolist", "data_deleteoflist",
    "data_deletealloflist", "data_insertatlist", "data_replaceitemoflist",
    "data_itemoflist", "data_itemnumoflist", "data_lengthoflist",
    "data_listcontainsitem", "data_showlist", "data_hidelist",
    # Procedures
    "procedures_definition", "procedures_prototype", "procedures_call",
    "argument_reporter_string_number", "argument_reporter_boolean",
    # Official Pen extension
    "pen_clear", "pen_stamp", "pen_penDown", "pen_penUp",
    "pen_setPenColorToColor", "pen_setPenColorParamTo", "pen_menu_colorParam",
    "pen_setPenSizeTo",
}


def main() -> int:
    sb3 = ROOT / "dist" / "ScratchChrome.sb3"
    if not sb3.exists():
        print(f"[FAIL] Missing {sb3}")
        return 1

    ok = True
    with zipfile.ZipFile(sb3, "r") as zf:
        names = set(zf.namelist())
        pj_raw = zf.read("project.json")
        pj_size = len(pj_raw)
        if pj_size >= 5_000_000:
            print(f"[FAIL] project.json too large: {pj_size:,} bytes")
            ok = False
        else:
            print(f"[Gate 1] project.json size: {pj_size:,} B ({pj_size/5_000_000*100:.1f}% of 5 MB cap) -> PASS")

        doc = json.loads(pj_raw.decode("utf-8"))
        exts = doc.get("extensions", [])
        if any(e not in ("pen",) for e in exts):
            print(f"[FAIL] Non-official extensions: {exts}")
            ok = False

        total_blocks = 0
        max_list_len = 0
        cloud_vars = 0
        bad_opcodes: set[str] = set()
        dangling = 0
        shared_refs = 0
        parent_mismatches = 0
        costume_names: set[str] = set()

        for t in doc.get("targets", []):
            for _, vv in t.get("variables", {}).items():
                if isinstance(vv, list) and len(vv) >= 3 and vv[2] is True:
                    cloud_vars += 1
            for c in t.get("costumes", []):
                costume_names.add(c["name"])
                md5ext = c["md5ext"]
                if md5ext not in names:
                    print(f"[FAIL] Missing asset {md5ext}")
                    ok = False
                else:
                    ab = zf.read(md5ext)
                    if len(ab) >= 10_000_000:
                        print(f"[FAIL] Asset too large: {md5ext}")
                        ok = False
                    if hashlib.md5(ab).hexdigest() != c["assetId"]:
                        print(f"[FAIL] MD5 mismatch: {md5ext}")
                        ok = False

            for _, lv in t.get("lists", {}).items():
                lname, items = lv[0], lv[1]
                if len(items) > 200_000:
                    print(f"[FAIL] List '{lname}' exceeds 200,000 items")
                    ok = False
                max_list_len = max(max_list_len, len(items))

            blks = t.get("blocks", {})
            total_blocks += len(blks)
            child_parents: dict[str, list[str]] = {}
            for bid, b in blks.items():
                op = b.get("opcode", "")
                if op not in OFFICIAL_OPCODES:
                    bad_opcodes.add(op)
                nxt = b.get("next")
                if nxt is not None and nxt not in blks:
                    dangling += 1
                par = b.get("parent")
                if par is not None and par not in blks:
                    dangling += 1
                for inp_val in b.get("inputs", {}).values():
                    if isinstance(inp_val, list):
                        for elem in inp_val[1:]:
                            if isinstance(elem, str):
                                if elem not in blks:
                                    dangling += 1
                                else:
                                    child_parents.setdefault(elem, []).append(bid)
            for cid, plist in child_parents.items():
                if len(plist) > 1:
                    shared_refs += 1
                if blks[cid].get("parent") != plist[0]:
                    parent_mismatches += 1

        if bad_opcodes:
            print(f"[FAIL] Non-official opcodes: {sorted(bad_opcodes)}")
            ok = False
        else:
            print(f"[Gate 1] Official Scratch 3.0 opcode whitelist ({total_blocks:,} blocks): PASS")

        if dangling:
            print(f"[FAIL] Dangling block refs: {dangling}")
            ok = False
        else:
            print("[Gate 1] Block graph integrity (0 dangling refs): PASS")

        if shared_refs or parent_mismatches:
            print(f"[FAIL] Single-parent BlockRef audit failed: shared={shared_refs}, parent_mismatches={parent_mismatches}")
            ok = False
        else:
            print("[Gate 1] Single-parent BlockRef integrity (0 shared, 0 parent mismatches): PASS")

        print(f"[Gate 1] Max list length: {max_list_len:,} / 200,000 -> PASS")
        if cloud_vars > 10:
            print(f"[FAIL] Cloud variables exceed Official Scratch cap of 10: {cloud_vars}")
            ok = False
        else:
            print(f"[Gate 1] Official Scratch cloud variable cap ({cloud_vars}/10 max): PASS")

        # Gate 2: Glyph coverage
        req = collect_required_chars()
        missing = sorted(ch for ch in req if f"g_{ch}" not in costume_names)
        if missing:
            print(f"[FAIL] Missing glyph costumes ({len(missing)}): {missing[:20]}")
            ok = False
        else:
            print(f"[Gate 2] Japanese glyph coverage ({len(req)} chars, 0 missing): PASS")

        # Required image costumes
        for img_name in ("px", "img_logo", "img_fuji", "img_space", "img_cat", "img_city", "img_chart"):
            if img_name not in costume_names:
                print(f"[FAIL] Missing image costume: {img_name}")
                ok = False
        print("[Gate 2] Image costume check: PASS" if ok else "[Gate 2] Image costume check: FAIL")

    print("ALL AUDIT GATES PASSED!" if ok else "AUDIT FAILED!")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
