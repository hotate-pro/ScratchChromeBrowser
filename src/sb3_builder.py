#!/usr/bin/env python3
"""
Official Scratch 3.0 project.json & .sb3 DSL builder for ScratchChrome.

Guarantees:
  - Strictly official Scratch 3.0 core opcodes + official `pen` extension.
  - Compact base-62 block IDs to keep project.json well under 5,000,000 bytes.
  - Automatic MD5 asset hashing for costumes/backdrops.
  - Validates project.json size (< 5 MB) and list lengths (<= 200,000).
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import zipfile
from typing import Any

B62 = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"


def _to_b62(n: int) -> str:
    if n == 0:
        return "0"
    out: list[str] = []
    while n > 0:
        n, r = divmod(n, 62)
        out.append(B62[r])
    return "".join(reversed(out))


# Primitive input encoders matching Scratch 3.0 SB3 spec
def num(v: int | float | str) -> list[Any]:
    return [1, [4, str(v)]]


def text(v: str) -> list[Any]:
    return [1, [10, str(v)]]


def color(hex_str: str) -> list[Any]:
    return [1, [9, hex_str]]


class BlockRef:
    """Represents a reporter/boolean block ID for expression composition."""
    __slots__ = ("bid",)

    def __init__(self, bid: str) -> None:
        self.bid = bid


class TargetBuilder:
    def __init__(self, project: "ProjectBuilder", name: str, is_stage: bool = False) -> None:
        self.project = project
        self.name = name
        self.is_stage = is_stage
        self.variables: dict[str, list[Any]] = {}
        self.var_ids: dict[str, str] = {}
        self.lists: dict[str, list[Any]] = {}
        self.list_ids: dict[str, str] = {}
        self.broadcasts: dict[str, str] = {}
        self.broadcast_ids: dict[str, str] = {}
        self.blocks: dict[str, dict[str, Any]] = {}
        self.costumes: list[dict[str, Any]] = []
        self.sounds: list[dict[str, Any]] = []
        self.proc_defs: dict[str, dict[str, Any]] = {}
        self.x = 0
        self.y = 0
        self.size = 100
        self.direction = 90
        self.visible = not is_stage
        self.draggable = False
        self.rotation_style = "all around"
        self.layer_order = 0 if is_stage else 1
        self.volume = 100
        self.current_costume = 0
        self._stack_y = 0

    def add_var(self, name: str, initial: int | float | str = 0, is_cloud: bool = False) -> str:
        if name in self.var_ids:
            return self.var_ids[name]
        vid = f"v{self.project.next_var_id()}"
        self.var_ids[name] = vid
        if is_cloud:
            self.variables[vid] = [name, initial, True]
        else:
            self.variables[vid] = [name, initial]
        return vid

    def add_cloud_var(self, name: str, initial: int | float | str = 0) -> str:
        return self.add_var(name, initial, is_cloud=True)

    def add_list(self, name: str, initial: list[Any] | None = None) -> str:
        if name in self.list_ids:
            return self.list_ids[name]
        items = list(initial) if initial is not None else []
        if len(items) > 200_000:
            raise ValueError(f"Scratch list '{name}' exceeds 200,000 items ({len(items)})")
        lid = f"l{self.project.next_list_id()}"
        self.list_ids[name] = lid
        self.lists[lid] = [name, items]
        return lid

    def add_broadcast(self, name: str) -> str:
        return self.project.ensure_broadcast(name)

    def add_costume_bytes(
        self,
        name: str,
        data: bytes,
        ext: str = "png",
        cx: int = 0,
        cy: int = 0,
        bitmap_res: int = 1,
    ) -> None:
        md5 = hashlib.md5(data).hexdigest()
        fname = f"{md5}.{ext}"
        self.project.assets[fname] = data
        self.costumes.append({
            "name": name,
            "bitmapResolution": bitmap_res,
            "dataFormat": ext,
            "assetId": md5,
            "md5ext": fname,
            "rotationCenterX": cx,
            "rotationCenterY": cy,
        })

    def _new_block(
        self,
        opcode: str,
        inputs: dict[str, Any] | None = None,
        fields: dict[str, Any] | None = None,
        shadow: bool = False,
        top_level: bool = False,
        parent: str | None = None,
        mutation: dict[str, Any] | None = None,
    ) -> str:
        bid = self.project.next_block_id()
        blk: dict[str, Any] = {
            "opcode": opcode,
            "next": None,
            "parent": parent,
            "inputs": inputs if inputs is not None else {},
            "fields": fields if fields is not None else {},
            "shadow": shadow,
            "topLevel": top_level,
        }
        if top_level:
            blk["x"] = 0
            blk["y"] = self._stack_y
            self._stack_y += 180
        if mutation is not None:
            blk["mutation"] = mutation
        self.blocks[bid] = blk
        return bid

    def _attach_child(self, child_bid: str, parent_bid: str) -> None:
        existing = self.blocks[child_bid]["parent"]
        if existing is not None:
            raise RuntimeError(
                f"BlockRef {child_bid} ({self.blocks[child_bid]['opcode']}) already has parent {existing}; "
                "create a fresh BlockRef instead of reusing one!"
            )
        self.blocks[child_bid]["parent"] = parent_bid

    def _encode_input(self, val: Any, parent: str, fallback: str = "") -> list[Any]:
        if isinstance(val, BlockRef):
            self._attach_child(val.bid, parent)
            return [3, val.bid, [10, fallback]]
        if isinstance(val, bool):
            return [1, [10, "true" if val else "false"]]
        if isinstance(val, (int, float)):
            return [1, [4, str(val)]]
        if isinstance(val, str):
            return [1, [10, val]]
        if isinstance(val, list):
            return val
        raise TypeError(f"Unsupported block input: {val!r}")

    def _encode_bool(self, val: Any, parent: str) -> list[Any]:
        if isinstance(val, BlockRef):
            self._attach_child(val.bid, parent)
            return [2, val.bid]
        return [2, None]

    # --- Variable / List Reporters ---
    def var(self, name: str) -> BlockRef:
        vid = self.project.resolve_var_id(self, name)
        bid = self._new_block("data_variable", fields={"VARIABLE": [name, vid]})
        return BlockRef(bid)

    def arg(self, name: str) -> BlockRef:
        bid = self._new_block("argument_reporter_string_number", fields={"VALUE": [name, None]})
        return BlockRef(bid)

    def arg_bool(self, name: str) -> BlockRef:
        bid = self._new_block("argument_reporter_boolean", fields={"VALUE": [name, None]})
        return BlockRef(bid)

    def item_of(self, list_name: str, idx: Any) -> BlockRef:
        lid = self.project.resolve_list_id(self, list_name)
        bid = self._new_block("data_itemoflist", fields={"LIST": [list_name, lid]})
        self.blocks[bid]["inputs"]["INDEX"] = self._encode_input(idx, bid, "1")
        return BlockRef(bid)

    def list_len(self, list_name: str) -> BlockRef:
        lid = self.project.resolve_list_id(self, list_name)
        bid = self._new_block("data_lengthoflist", fields={"LIST": [list_name, lid]})
        return BlockRef(bid)

    def item_num_of(self, list_name: str, val: Any) -> BlockRef:
        lid = self.project.resolve_list_id(self, list_name)
        bid = self._new_block("data_itemnumoflist", fields={"LIST": [list_name, lid]})
        self.blocks[bid]["inputs"]["ITEM"] = self._encode_input(val, bid, "")
        return BlockRef(bid)

    def list_contains(self, list_name: str, val: Any) -> BlockRef:
        lid = self.project.resolve_list_id(self, list_name)
        bid = self._new_block("data_listcontainsitem", fields={"LIST": [list_name, lid]})
        self.blocks[bid]["inputs"]["ITEM"] = self._encode_input(val, bid, "")
        return BlockRef(bid)

    # --- Operators ---
    def _bin_op(self, opcode: str, k1: str, a: Any, k2: str, b: Any) -> BlockRef:
        bid = self._new_block(opcode)
        self.blocks[bid]["inputs"][k1] = self._encode_input(a, bid, "0")
        self.blocks[bid]["inputs"][k2] = self._encode_input(b, bid, "0")
        return BlockRef(bid)

    def add(self, a: Any, b: Any) -> BlockRef: return self._bin_op("operator_add", "NUM1", a, "NUM2", b)
    def sub(self, a: Any, b: Any) -> BlockRef: return self._bin_op("operator_subtract", "NUM1", a, "NUM2", b)
    def mul(self, a: Any, b: Any) -> BlockRef: return self._bin_op("operator_multiply", "NUM1", a, "NUM2", b)
    def div(self, a: Any, b: Any) -> BlockRef: return self._bin_op("operator_divide", "NUM1", a, "NUM2", b)
    def mod(self, a: Any, b: Any) -> BlockRef: return self._bin_op("operator_mod", "NUM1", a, "NUM2", b)
    def eq(self, a: Any, b: Any) -> BlockRef: return self._bin_op("operator_equals", "OPERAND1", a, "OPERAND2", b)
    def lt(self, a: Any, b: Any) -> BlockRef: return self._bin_op("operator_lt", "OPERAND1", a, "OPERAND2", b)
    def gt(self, a: Any, b: Any) -> BlockRef: return self._bin_op("operator_gt", "OPERAND1", a, "OPERAND2", b)
    def join(self, a: Any, b: Any) -> BlockRef: return self._bin_op("operator_join", "STRING1", a, "STRING2", b)
    def join_all(self, *parts: Any) -> BlockRef:
        assert parts, "join_all requires at least 1 part"
        acc = parts[0] if isinstance(parts[0], BlockRef) else None
        if acc is None:
            if len(parts) == 1:
                return self.join(parts[0], "")
            acc = self.join(parts[0], parts[1])
            rest = parts[2:]
        else:
            rest = parts[1:]
        for p in rest:
            acc = self.join(acc, p)
        return acc

    def letter_of(self, idx: Any, s: Any) -> BlockRef:
        return self._bin_op("operator_letter_of", "LETTER", idx, "STRING", s)

    def contains(self, s: Any, sub: Any) -> BlockRef:
        return self._bin_op("operator_contains", "STRING1", s, "STRING2", sub)

    def rand(self, lo: Any, hi: Any) -> BlockRef:
        return self._bin_op("operator_random", "FROM", lo, "TO", hi)

    def length(self, s: Any) -> BlockRef:
        bid = self._new_block("operator_length")
        self.blocks[bid]["inputs"]["STRING"] = self._encode_input(s, bid, "")
        return BlockRef(bid)

    def round(self, a: Any) -> BlockRef:
        bid = self._new_block("operator_round")
        self.blocks[bid]["inputs"]["NUM"] = self._encode_input(a, bid, "0")
        return BlockRef(bid)

    def floor(self, a: Any) -> BlockRef:
        return self.mathop("floor", a)

    def mathop(self, op: str, a: Any) -> BlockRef:
        bid = self._new_block("operator_mathop", fields={"OPERATOR": [op, None]})
        self.blocks[bid]["inputs"]["NUM"] = self._encode_input(a, bid, "0")
        return BlockRef(bid)

    def land(self, a: BlockRef, b: BlockRef) -> BlockRef:
        bid = self._new_block("operator_and")
        self.blocks[bid]["inputs"]["OPERAND1"] = self._encode_bool(a, bid)
        self.blocks[bid]["inputs"]["OPERAND2"] = self._encode_bool(b, bid)
        return BlockRef(bid)

    def lor(self, a: BlockRef, b: BlockRef) -> BlockRef:
        bid = self._new_block("operator_or")
        self.blocks[bid]["inputs"]["OPERAND1"] = self._encode_bool(a, bid)
        self.blocks[bid]["inputs"]["OPERAND2"] = self._encode_bool(b, bid)
        return BlockRef(bid)

    def lnot(self, a: BlockRef) -> BlockRef:
        bid = self._new_block("operator_not")
        self.blocks[bid]["inputs"]["OPERAND"] = self._encode_bool(a, bid)
        return BlockRef(bid)

    # --- Sensing Reporters ---
    def days_since_2000(self) -> BlockRef:
        return BlockRef(self._new_block("sensing_dayssince2000"))

    def timer(self) -> BlockRef:
        return BlockRef(self._new_block("sensing_timer"))

    def mouse_x(self) -> BlockRef:
        return BlockRef(self._new_block("sensing_mousex"))

    def mouse_y(self) -> BlockRef:
        return BlockRef(self._new_block("sensing_mousey"))

    def mouse_down(self) -> BlockRef:
        return BlockRef(self._new_block("sensing_mousedown"))

    def answer(self) -> BlockRef:
        return BlockRef(self._new_block("sensing_answer"))

    def key_pressed(self, key: Any) -> BlockRef:
        bid = self._new_block("sensing_keypressed")
        if isinstance(key, BlockRef):
            self._attach_child(key.bid, bid)
            self.blocks[bid]["inputs"]["KEY_OPTION"] = [3, key.bid, [10, "space"]]
        else:
            opt = self._new_block(
                "sensing_keyoptions",
                fields={"KEY_OPTION": [str(key), None]},
                shadow=True,
                parent=bid,
            )
            self.blocks[bid]["inputs"]["KEY_OPTION"] = [1, opt]
        return BlockRef(bid)

    def costume_number(self) -> BlockRef:
        return BlockRef(self._new_block("looks_costumenumbername", fields={"NUMBER_NAME": ["number", None]}))

    def costume_name(self) -> BlockRef:
        return BlockRef(self._new_block("looks_costumenumbername", fields={"NUMBER_NAME": ["name", None]}))

    # --- Statement Builders (return block ID) ---
    def chain(self, stmts: list[str]) -> str | None:
        if not stmts:
            return None
        for i in range(len(stmts) - 1):
            a, b = stmts[i], stmts[i + 1]
            self.blocks[a]["next"] = b
            self.blocks[b]["parent"] = a
        return stmts[0]

    def set_var(self, name: str, val: Any) -> str:
        vid = self.project.resolve_var_id(self, name)
        bid = self._new_block("data_setvariableto", fields={"VARIABLE": [name, vid]})
        self.blocks[bid]["inputs"]["VALUE"] = self._encode_input(val, bid, "0")
        return bid

    def change_var(self, name: str, delta: Any) -> str:
        vid = self.project.resolve_var_id(self, name)
        bid = self._new_block("data_changevariableby", fields={"VARIABLE": [name, vid]})
        self.blocks[bid]["inputs"]["VALUE"] = self._encode_input(delta, bid, "1")
        return bid

    def list_add(self, list_name: str, val: Any) -> str:
        lid = self.project.resolve_list_id(self, list_name)
        bid = self._new_block("data_addtolist", fields={"LIST": [list_name, lid]})
        self.blocks[bid]["inputs"]["ITEM"] = self._encode_input(val, bid, "")
        return bid

    def list_insert(self, list_name: str, idx: Any, val: Any) -> str:
        lid = self.project.resolve_list_id(self, list_name)
        bid = self._new_block("data_insertatlist", fields={"LIST": [list_name, lid]})
        self.blocks[bid]["inputs"]["INDEX"] = self._encode_input(idx, bid, "1")
        self.blocks[bid]["inputs"]["ITEM"] = self._encode_input(val, bid, "")
        return bid

    def list_delete_all(self, list_name: str) -> str:
        lid = self.project.resolve_list_id(self, list_name)
        return self._new_block("data_deletealloflist", fields={"LIST": [list_name, lid]})

    def list_delete(self, list_name: str, idx: Any) -> str:
        lid = self.project.resolve_list_id(self, list_name)
        bid = self._new_block("data_deleteoflist", fields={"LIST": [list_name, lid]})
        self.blocks[bid]["inputs"]["INDEX"] = self._encode_input(idx, bid, "1")
        return bid

    def list_replace(self, list_name: str, idx: Any, val: Any) -> str:
        lid = self.project.resolve_list_id(self, list_name)
        bid = self._new_block("data_replaceitemoflist", fields={"LIST": [list_name, lid]})
        self.blocks[bid]["inputs"]["INDEX"] = self._encode_input(idx, bid, "1")
        self.blocks[bid]["inputs"]["ITEM"] = self._encode_input(val, bid, "")
        return bid

    def if_(self, cond: BlockRef, body: list[str]) -> str:
        bid = self._new_block("control_if")
        self.blocks[bid]["inputs"]["CONDITION"] = self._encode_bool(cond, bid)
        head = self.chain(body)
        if head:
            self.blocks[head]["parent"] = bid
            self.blocks[bid]["inputs"]["SUBSTACK"] = [2, head]
        return bid

    def if_else(self, cond: BlockRef, then_body: list[str], else_body: list[str]) -> str:
        bid = self._new_block("control_if_else")
        self.blocks[bid]["inputs"]["CONDITION"] = self._encode_bool(cond, bid)
        t_head = self.chain(then_body)
        if t_head:
            self.blocks[t_head]["parent"] = bid
            self.blocks[bid]["inputs"]["SUBSTACK"] = [2, t_head]
        e_head = self.chain(else_body)
        if e_head:
            self.blocks[e_head]["parent"] = bid
            self.blocks[bid]["inputs"]["SUBSTACK2"] = [2, e_head]
        return bid

    def repeat(self, count: Any, body: list[str]) -> str:
        bid = self._new_block("control_repeat")
        self.blocks[bid]["inputs"]["TIMES"] = self._encode_input(count, bid, "10")
        head = self.chain(body)
        if head:
            self.blocks[head]["parent"] = bid
            self.blocks[bid]["inputs"]["SUBSTACK"] = [2, head]
        return bid

    def repeat_until(self, cond: BlockRef, body: list[str]) -> str:
        bid = self._new_block("control_repeat_until")
        self.blocks[bid]["inputs"]["CONDITION"] = self._encode_bool(cond, bid)
        head = self.chain(body)
        if head:
            self.blocks[head]["parent"] = bid
            self.blocks[bid]["inputs"]["SUBSTACK"] = [2, head]
        return bid

    def forever(self, body: list[str]) -> str:
        bid = self._new_block("control_forever")
        head = self.chain(body)
        if head:
            self.blocks[head]["parent"] = bid
            self.blocks[bid]["inputs"]["SUBSTACK"] = [2, head]
        return bid

    def stop_this_script(self) -> str:
        return self._new_block("control_stop", fields={"STOP_OPTION": ["this script", None]})

    def stop_all(self) -> str:
        return self._new_block("control_stop", fields={"STOP_OPTION": ["all", None]})

    def wait_secs(self, secs: Any) -> str:
        bid = self._new_block("control_wait")
        self.blocks[bid]["inputs"]["DURATION"] = self._encode_input(secs, bid, "0")
        return bid

    def reset_timer(self) -> str:
        return self._new_block("sensing_resettimer")

    def ask_and_wait(self, prompt: Any) -> str:
        bid = self._new_block("sensing_askandwait")
        self.blocks[bid]["inputs"]["QUESTION"] = self._encode_input(prompt, bid, "")
        return bid

    def broadcast(self, msg: str) -> str:
        bc_id = self.project.ensure_broadcast(msg)
        bid = self._new_block("event_broadcast")
        self.blocks[bid]["inputs"]["BROADCAST_INPUT"] = [1, [11, msg, bc_id]]
        return bid

    def broadcast_and_wait(self, msg: str) -> str:
        bc_id = self.project.ensure_broadcast(msg)
        bid = self._new_block("event_broadcastandwait")
        self.blocks[bid]["inputs"]["BROADCAST_INPUT"] = [1, [11, msg, bc_id]]
        return bid

    # --- Motion / Looks / Pen ---
    def goto_xy(self, x: Any, y: Any) -> str:
        bid = self._new_block("motion_gotoxy")
        self.blocks[bid]["inputs"]["X"] = self._encode_input(x, bid, "0")
        self.blocks[bid]["inputs"]["Y"] = self._encode_input(y, bid, "0")
        return bid

    def switch_costume(self, name_or_idx: Any) -> str:
        bid = self._new_block("looks_switchcostumeto")
        if isinstance(name_or_idx, BlockRef):
            self._attach_child(name_or_idx.bid, bid)
            self.blocks[bid]["inputs"]["COSTUME"] = [3, name_or_idx.bid, [10, ""]]
        else:
            sh = self._new_block("looks_costume", fields={"COSTUME": [str(name_or_idx), None]}, shadow=True, parent=bid)
            self.blocks[bid]["inputs"]["COSTUME"] = [1, sh]
        return bid

    def set_size(self, pct: Any) -> str:
        bid = self._new_block("looks_setsizeto")
        self.blocks[bid]["inputs"]["SIZE"] = self._encode_input(pct, bid, "100")
        return bid

    def set_effect(self, effect: str, val: Any) -> str:
        bid = self._new_block("looks_seteffectto", fields={"EFFECT": [effect.upper(), None]})
        self.blocks[bid]["inputs"]["VALUE"] = self._encode_input(val, bid, "0")
        return bid

    def clear_effects(self) -> str:
        return self._new_block("looks_cleargraphiceffects")

    def show(self) -> str:
        return self._new_block("looks_show")

    def hide(self) -> str:
        return self._new_block("looks_hide")

    def show_list(self, list_name: str) -> str:
        lid = self.project.resolve_list_id(self, list_name)
        return self._new_block("data_showlist", fields={"LIST": [list_name, lid]})

    def hide_list(self, list_name: str) -> str:
        lid = self.project.resolve_list_id(self, list_name)
        return self._new_block("data_hidelist", fields={"LIST": [list_name, lid]})

    def pen_clear(self) -> str: return self._new_block("pen_clear")
    def pen_stamp(self) -> str: return self._new_block("pen_stamp")
    def pen_down(self) -> str: return self._new_block("pen_penDown")
    def pen_up(self) -> str: return self._new_block("pen_penUp")

    def pen_size(self, sz: Any) -> str:
        bid = self._new_block("pen_setPenSizeTo")
        self.blocks[bid]["inputs"]["SIZE"] = self._encode_input(sz, bid, "1")
        return bid

    def pen_color(self, rgb_expr: Any) -> str:
        bid = self._new_block("pen_setPenColorToColor")
        if isinstance(rgb_expr, BlockRef):
            self._attach_child(rgb_expr.bid, bid)
            self.blocks[bid]["inputs"]["COLOR"] = [3, rgb_expr.bid, [9, "#000000"]]
        else:
            self.blocks[bid]["inputs"]["COLOR"] = color(str(rgb_expr))
        return bid

    def pen_color_param(self, param: str, val: Any) -> str:
        bid = self._new_block("pen_setPenColorParamTo")
        menu = self._new_block("pen_menu_colorParam", fields={"colorParam": [param, None]}, shadow=True, parent=bid)
        self.blocks[bid]["inputs"]["COLOR_PARAM"] = [1, menu]
        self.blocks[bid]["inputs"]["VALUE"] = self._encode_input(val, bid, "50")
        return bid

    # --- Custom Blocks (Procedures) ---
    def def_proc(self, name: str, params: list[str] | None = None, warp: bool = True, body: list[str] | None = None) -> str:
        self.declare_proc(name, params, warp)
        return self.fill_proc(name, body or [])

    def declare_proc(self, name: str, params: list[str] | None = None, warp: bool = True) -> None:
        params = params or []
        proccode = name + "".join(" %s" for _ in params)
        self.proc_defs[name] = {
            "proccode": proccode,
            "arg_ids": [f"a{i}" for i in range(len(params))],
            "params": params,
            "warp": warp,
        }

    def fill_proc(self, name: str, body: list[str]) -> str:
        info = self.proc_defs[name]
        def_id = self._new_block("procedures_definition", top_level=True)
        proto_id = self._new_block(
            "procedures_prototype",
            shadow=True,
            parent=def_id,
            mutation={
                "tagName": "mutation",
                "children": [],
                "proccode": info["proccode"],
                "argumentids": json.dumps(info["arg_ids"]),
                "argumentnames": json.dumps(info["params"]),
                "argumentdefaults": json.dumps(["" for _ in info["params"]]),
                "warp": "true" if info["warp"] else "false",
            },
        )
        for aid, pname in zip(info["arg_ids"], info["params"]):
            rep_id = self._new_block(
                "argument_reporter_string_number",
                fields={"VALUE": [pname, None]},
                shadow=True,
                parent=proto_id,
            )
            self.blocks[proto_id]["inputs"][aid] = [1, rep_id]
        self.blocks[def_id]["inputs"]["custom_block"] = [1, proto_id]
        head = self.chain(body)
        if head:
            self.blocks[def_id]["next"] = head
            self.blocks[head]["parent"] = def_id
        return def_id

    def call_proc(self, name: str, args: list[Any] | None = None) -> str:
        args = args or []
        if name not in self.proc_defs:
            raise KeyError(f"Procedure '{name}' not declared yet")
        info = self.proc_defs[name]
        assert len(args) == len(info["arg_ids"]), f"Proc '{name}' expects {len(info['arg_ids'])} args, got {len(args)}"
        bid = self._new_block(
            "procedures_call",
            mutation={
                "tagName": "mutation",
                "children": [],
                "proccode": info["proccode"],
                "argumentids": json.dumps(info["arg_ids"]),
                "warp": "true" if info["warp"] else "false",
            },
        )
        for aid, val in zip(info["arg_ids"], args):
            self.blocks[bid]["inputs"][aid] = self._encode_input(val, bid, "")
        return bid

    # --- Event Hats ---
    def when_flag_clicked(self, body: list[str]) -> str:
        hat = self._new_block("event_whenflagclicked", top_level=True)
        head = self.chain(body)
        if head:
            self.blocks[hat]["next"] = head
            self.blocks[head]["parent"] = hat
        return hat

    def when_key_pressed(self, key: str, body: list[str]) -> str:
        hat = self._new_block("event_whenkeypressed", fields={"KEY_OPTION": [key, None]}, top_level=True)
        head = self.chain(body)
        if head:
            self.blocks[hat]["next"] = head
            self.blocks[head]["parent"] = hat
        return hat

    def when_broadcast(self, msg: str, body: list[str]) -> str:
        bc_id = self.project.ensure_broadcast(msg)
        hat = self._new_block("event_whenbroadcastreceived", fields={"BROADCAST_OPTION": [msg, bc_id]}, top_level=True)
        head = self.chain(body)
        if head:
            self.blocks[hat]["next"] = head
            self.blocks[head]["parent"] = hat
        return hat

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {
            "isStage": self.is_stage,
            "name": self.name,
            "variables": self.variables,
            "lists": self.lists,
            "broadcasts": self.broadcasts,
            "blocks": self.blocks,
            "comments": {},
            "currentCostume": self.current_costume,
            "costumes": self.costumes,
            "sounds": self.sounds,
            "volume": self.volume,
            "layerOrder": self.layer_order,
        }
        if self.is_stage:
            d["tempo"] = 60
            d["videoTransparency"] = 50
            d["videoState"] = "on"
            d["textToSpeechLanguage"] = None
        else:
            d["visible"] = self.visible
            d["x"] = self.x
            d["y"] = self.y
            d["size"] = self.size
            d["direction"] = self.direction
            d["draggable"] = self.draggable
            d["rotationStyle"] = self.rotation_style
        return d


class ProjectBuilder:
    def __init__(self) -> None:
        self._bid = 0
        self._vid = 0
        self._lid = 0
        self._bcid = 0
        self.assets: dict[str, bytes] = {}
        self.extensions: list[str] = ["pen"]
        self.monitors: list[dict[str, Any]] = []
        self.stage = TargetBuilder(self, "Stage", is_stage=True)
        self.targets: list[TargetBuilder] = [self.stage]

    def add_sprite(self, name: str) -> TargetBuilder:
        t = TargetBuilder(self, name, is_stage=False)
        t.layer_order = len(self.targets)
        self.targets.append(t)
        return t

    def next_block_id(self) -> str:
        s = _to_b62(self._bid)
        self._bid += 1
        return s

    def next_var_id(self) -> str:
        s = _to_b62(self._vid)
        self._vid += 1
        return s

    def next_list_id(self) -> str:
        s = _to_b62(self._lid)
        self._lid += 1
        return s

    def ensure_broadcast(self, name: str) -> str:
        if name in self.stage.broadcast_ids:
            return self.stage.broadcast_ids[name]
        bid = f"b{self._bcid}"
        self._bcid += 1
        self.stage.broadcast_ids[name] = bid
        self.stage.broadcasts[bid] = name
        return bid

    def resolve_var_id(self, target: TargetBuilder, name: str) -> str:
        if name in self.stage.var_ids:
            return self.stage.var_ids[name]
        if name in target.var_ids:
            return target.var_ids[name]
        return self.stage.add_var(name, 0)

    def resolve_list_id(self, target: TargetBuilder, name: str) -> str:
        if name in self.stage.list_ids:
            return self.stage.list_ids[name]
        if name in target.list_ids:
            return target.list_ids[name]
        return self.stage.add_list(name, [])

    def add_list_monitor(
        self,
        list_name: str,
        x: int = 24,
        y: int = 86,
        width: int = 432,
        height: int = 190,
        visible: bool = False,
    ) -> None:
        lid = self.resolve_list_id(self.stage, list_name)
        self.monitors.append({
            "id": lid,
            "mode": "list",
            "opcode": "data_listcontents",
            "params": {"LIST": list_name},
            "spriteName": None,
            "value": [],
            "width": width,
            "height": height,
            "x": x,
            "y": y,
            "visible": visible,
        })

    def build_project_json(self) -> bytes:
        doc = {
            "targets": [t.to_dict() for t in self.targets],
            "monitors": self.monitors,
            "extensions": self.extensions,
            "meta": {
                "semver": "3.0.0",
                "vm": "0.2.0",
                "agent": "ScratchChrome/1.0",
            },
        }
        return json.dumps(doc, separators=(",", ":"), ensure_ascii=True).encode("utf-8")

    def save_sb3(self, out_path: pathlib.Path) -> dict[str, int]:
        pj = self.build_project_json()
        if len(pj) >= 5_000_000:
            raise RuntimeError(f"project.json exceeds Official Scratch 5 MB limit: {len(pj):,} bytes!")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            zf.writestr("project.json", pj)
            for fname, data in self.assets.items():
                if len(data) >= 10_000_000:
                    raise RuntimeError(f"Asset '{fname}' exceeds 10 MB limit: {len(data):,} bytes!")
                zf.writestr(fname, data)
        return {
            "project_json_bytes": len(pj),
            "sb3_bytes": out_path.stat().st_size,
            "assets": len(self.assets),
            "blocks": sum(len(t.blocks) for t in self.targets),
        }
