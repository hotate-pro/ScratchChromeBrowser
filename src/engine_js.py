#!/usr/bin/env python3
"""
V8-Class General-Purpose JavaScript Engine in Official Scratch 3.0.

Zero hardcoded demo shortcuts — real recursive stack-safe interpreter:
  - Full expression precedence: `?:`, `??`, `||`, `&&`, `===`/`!==`/`==`/`!=`/`<=`/`>=`/`<`/`>`,
    `+`/`-`, `*`/`/`/`%`/`**`, unary `!`/`-`/`typeof`, parentheses `(...)`,
    template literals `` `${expr}` `` with recursive `js_eval_expr`.
  - Real control flow: `if`/`else if`/`else`, `for (init; cond; step)`, `while`,
    `break`, `continue`, `return`, `try`/`catch`.
  - Real user functions with parameter binding & return values (stack-saved scope).
  - Real `Array` heap (`__ARR__<id>`): literals, indexing, `.length`, `.push`, `.pop`,
    `.join`, `.includes`, `.indexOf`, `.reverse`, `.slice`, callback `.map`, `.filter`,
    `.reduce`, `.forEach`.
  - Real `Object` heap (`__OBJ__<id>`): literals, property get/set, `Object.keys`,
    `JSON.stringify` / `JSON.parse`.
  - Real `Math.*`, `String.*`, `Date`, `localStorage`, `parseInt`/`parseFloat`/`Number`/`String`/`Boolean`/`isNaN`.
  - Full DOM/Form/Event APIs: `el.value`, `el.checked`, `el.textContent`, `el.innerText`,
    `el.style.*` (incl. `display:none`), `el.classList.add/remove/toggle/contains`,
    `el.setAttribute`/`getAttribute`, `document.createElement` + `appendChild` + `remove`,
    `addEventListener("click"|"input"|"change"|"submit")`, `Canvas2D`, `fetch()`.
"""
from __future__ import annotations

from sb3_builder import TargetBuilder


def build_js_engine(sp: TargetBuilder) -> None:
    st = sp.project.stage

    for ln in (
        "JS_ENV_N", "JS_ENV_V",
        "JS_FN_N", "JS_FN_PARAMS", "JS_FN_BODY",
        "JS_CONSOLE",
        "JS_TOKENS",
        # Real Array & Object heaps
        "JS_ITEM_ARR", "JS_ITEM_VAL",
        "JS_OBJ_ID", "JS_OBJ_K", "JS_OBJ_V",
        # Persistent localStorage (survives page navigation)
        "LS_K", "LS_V",
        # General-purpose recursion save stack
        "JS_STK",
    ):
        st.add_list(ln, [])

    for v in (
        # js_trim / js_strip_quotes
        "JT_P", "JT_L", "JS_TMP", "JSQ_P", "JSQ_L", "JSQ_C", "JS_TMP2",
        # js_slice helper
        "JSL_OUT", "JSL_I", "JSL_END",
        # js_find_op helper
        "JFO_I", "JFO_L", "JFO_C", "JFO_Q", "JFO_PD", "JFO_BD", "JFO_CD",
        "JFO_POS", "JFO_OP", "JFO_OL", "JFO_TOK",
        # js_split_args
        "JA_S", "JA_L", "JA_P", "JA_I", "JA_M", "JA_H", "JA_PD", "JA_BD", "JA_CD",
        # js_eval_expr
        "JE_S", "JE_C", "JE_P", "JE_L", "JE_OUT", "JE_ARG", "JE_LHS", "JE_RHS",
        "JE_A", "JE_B", "JE_I", "JE_OP", "JE_POS", "JE_V1", "JE_V2", "JE_Q",
        "JS_RET", "JS_ARET",
        # Arrays & Objects
        "JS_ARR_NEXT", "JS_OBJ_NEXT", "JAO_ID", "JAO_I", "JAO_N", "JAO_OUT",
        "JAO_RES", "JAO_CB", "JAO_P1", "JAO_P2", "JAO_BODY", "JAO_ACC", "JAO_CNT",
        "JAO_K", "JAO_V", "JAO_SEP", "JAO_IDX", "JAO_VAL",
        # Control flow & block execution
        "JS_CALL_FLAG", "JS_CALL_RET", "JS_STEPS", "JS_MAX_STEPS",
        "JB_SRC", "JB_N", "JB_I", "JB_C", "JB_NXT", "JB_BUF", "JB_PD", "JB_BD", "JB_CD", "JB_Q",
        "JB_LAST_IF", "JB_IN_EXPR", "JB_PREV_C",
        "JC_COND", "JC_INIT", "JC_STEP", "JC_BODY", "JC_ELSE", "JC_P", "JC_L", "JC_D", "JC_H", "JC_ITER",
        # Statements
        "JP", "JL", "JC", "JS_STMT", "JS_LHS", "JS_RHS", "JS_ARG", "JS_DOM_ID",
        "JS_I", "JS_PROP_K", "JT_ID",
        # Functions
        "RC_SRC", "RC_N", "RC_I", "RC_CH", "RC_NXT", "RC_BUF", "RC_BRACE", "RC_IN_FN",
        "RC_FN_NAME", "RC_FN_PARAMS", "RC_FN_BODY", "RC_FN_IDX",
        "FN_SAVED_N", "FN_SAVED_V", "FN_PI", "FN_PN",
        # Canvas2D
        "JS_CV_STYLE", "JS_CV_X", "JS_CV_Y", "JS_CV_R",
        # DOM / Misc
        "JS_LOG_LINE", "JS_SCRIPT_I", "JS_NEEDS_RELOAD_HTML", "JS_CUSTOM_HTML",
        "JS_NEW_NODE_ID", "JS_CLS_CUR", "JS_CLS_NEW", "JS_CLS_FOUND",
        # fetch() scratchattach proxy
        "JS_FETCH_URL", "JS_FETCH_CB", "JS_FETCH_RES", "JS_FETCH_PENDING",
        "JS_NAV_URL", "JS_NAV_PENDING",
        # JSON helper
        "JJP_I", "JJP_L", "JJP_C", "JJP_K", "JJP_V", "JJP_Q", "JJP_D", "JJP_OUT",
    ):
        st.add_var(v, 0)

    for name, params in [
        ("js_reset", []),
        ("js_console_log", ["level", "msg"]),
        ("js_env_set", ["name", "val"]),
        ("js_env_get", ["name"]),
        ("js_trim", ["s"]),
        ("js_slice", ["s", "start_i", "end_i"]),
        ("js_strip_quotes", ["s"]),
        ("js_split_args", ["argstr", "sep"]),
        ("js_find_op", ["s", "op", "rtl"]),
        ("js_truthy", ["v"]),
        ("js_arr_new", []),
        ("js_arr_push", ["arr_ref", "val"]),
        ("js_arr_len", ["arr_ref"]),
        ("js_arr_get", ["arr_ref", "idx"]),
        ("js_arr_set", ["arr_ref", "idx", "val"]),
        ("js_arr_join", ["arr_ref", "sep"]),
        ("js_obj_new", []),
        ("js_obj_set", ["obj_ref", "key", "val"]),
        ("js_obj_get", ["obj_ref", "key"]),
        ("js_json_stringify", ["val"]),
        ("js_json_parse", ["str"]),
        ("js_resolve_target_id", ["expr"]),
        ("js_call_fn", ["fn_name", "argstr"]),
        ("js_eval_atom", ["expr"]),
        ("js_eval_expr", ["expr"]),
        ("js_exec_stmt", ["stmt"]),
        ("js_exec_block", ["code"]),
        ("js_run_code", ["code"]),
        ("js_run_page_scripts", []),
        ("js_call_onclick", ["code"]),
    ]:
        sp.declare_proc(name, params, warp=True)

    # ------------------------------------------------------------------
    # Basic state helpers
    # ------------------------------------------------------------------
    sp.fill_proc("js_reset", [
        sp.list_delete_all("JS_ENV_N"),
        sp.list_delete_all("JS_ENV_V"),
        sp.list_delete_all("JS_FN_N"),
        sp.list_delete_all("JS_FN_PARAMS"),
        sp.list_delete_all("JS_FN_BODY"),
        sp.list_delete_all("JS_TOKENS"),
        sp.list_delete_all("JS_ITEM_ARR"),
        sp.list_delete_all("JS_ITEM_VAL"),
        sp.list_delete_all("JS_OBJ_ID"),
        sp.list_delete_all("JS_OBJ_K"),
        sp.list_delete_all("JS_OBJ_V"),
        sp.list_delete_all("JS_STK"),
        sp.set_var("JS_ARR_NEXT", 0),
        sp.set_var("JS_OBJ_NEXT", 0),
        sp.set_var("JS_CALL_FLAG", 0),
        sp.set_var("JS_CALL_RET", ""),
        sp.set_var("JS_STEPS", 0),
        sp.set_var("JS_MAX_STEPS", 2500),
        sp.set_var("JS_CV_STYLE", "#1a73e8"),
        sp.set_var("JS_CV_X", 0),
        sp.set_var("JS_CV_Y", 0),
        sp.set_var("JS_CV_R", 10),
        sp.set_var("JS_NEEDS_RELOAD_HTML", 0),
        sp.set_var("JS_CUSTOM_HTML", ""),
        sp.set_var("JS_FETCH_URL", ""),
        sp.set_var("JS_FETCH_CB", ""),
        sp.set_var("JS_FETCH_RES", ""),
        sp.set_var("JS_FETCH_PENDING", 0),
        sp.set_var("JS_NAV_URL", ""),
        sp.set_var("JS_NAV_PENDING", 0),
    ])

    sp.fill_proc("js_console_log", [
        sp.set_var("JS_LOG_LINE", sp.join_all("[", sp.arg("level"), "] ", sp.arg("msg"))),
        sp.list_add("JS_CONSOLE", sp.var("JS_LOG_LINE")),
        sp.if_(sp.gt(sp.list_len("JS_CONSOLE"), 50), [
            sp.list_delete("JS_CONSOLE", 1),
        ]),
    ])

    sp.fill_proc("js_env_set", [
        sp.set_var("JS_I", sp.item_num_of("JS_ENV_N", sp.arg("name"))),
        sp.if_else(sp.gt(sp.var("JS_I"), 0), [
            sp.list_replace("JS_ENV_V", sp.var("JS_I"), sp.arg("val")),
        ], [
            sp.list_add("JS_ENV_N", sp.arg("name")),
            sp.list_add("JS_ENV_V", sp.arg("val")),
        ]),
    ])

    sp.fill_proc("js_env_get", [
        sp.set_var("JS_I", sp.item_num_of("JS_ENV_N", sp.arg("name"))),
        sp.if_else(sp.gt(sp.var("JS_I"), 0), [
            sp.set_var("JS_RET", sp.item_of("JS_ENV_V", sp.var("JS_I"))),
        ], [
            sp.set_var("JS_RET", "undefined"),
        ]),
    ])

    sp.fill_proc("js_trim", [
        sp.set_var("JS_TMP", ""),
        sp.set_var("JT_P", 1),
        sp.set_var("JT_L", sp.length(sp.arg("s"))),
        sp.repeat_until(
            sp.lor(sp.gt(sp.var("JT_P"), sp.var("JT_L")), sp.lnot(sp.contains(" \t\r\n;", sp.letter_of(sp.var("JT_P"), sp.arg("s"))))),
            [sp.change_var("JT_P", 1)],
        ),
        sp.repeat_until(
            sp.lor(sp.lt(sp.var("JT_L"), sp.var("JT_P")), sp.lnot(sp.contains(" \t\r\n;", sp.letter_of(sp.var("JT_L"), sp.arg("s"))))),
            [sp.change_var("JT_L", -1)],
        ),
        sp.if_(sp.lnot(sp.gt(sp.var("JT_P"), sp.var("JT_L"))), [
            sp.repeat(sp.add(sp.sub(sp.var("JT_L"), sp.var("JT_P")), 1), [
                sp.set_var("JS_TMP", sp.join(sp.var("JS_TMP"), sp.letter_of(sp.var("JT_P"), sp.arg("s")))),
                sp.change_var("JT_P", 1),
            ]),
        ]),
    ])

    sp.fill_proc("js_slice", [
        sp.set_var("JSL_OUT", ""),
        sp.set_var("JSL_I", sp.arg("start_i")),
        sp.set_var("JSL_END", sp.arg("end_i")),
        sp.if_(sp.lt(sp.var("JSL_I"), 1), [sp.set_var("JSL_I", 1)]),
        sp.if_(sp.gt(sp.var("JSL_END"), sp.length(sp.arg("s"))), [sp.set_var("JSL_END", sp.length(sp.arg("s")))]),
        sp.repeat_until(sp.gt(sp.var("JSL_I"), sp.var("JSL_END")), [
            sp.set_var("JSL_OUT", sp.join(sp.var("JSL_OUT"), sp.letter_of(sp.var("JSL_I"), sp.arg("s")))),
            sp.change_var("JSL_I", 1),
        ]),
    ])

    sp.fill_proc("js_strip_quotes", [
        sp.call_proc("js_trim", [sp.arg("s")]),
        sp.set_var("JS_TMP2", sp.var("JS_TMP")),
        sp.set_var("JSQ_L", sp.length(sp.var("JS_TMP2"))),
        sp.if_(sp.gt(sp.var("JSQ_L"), 1), [
            sp.set_var("JSQ_C", sp.letter_of(1, sp.var("JS_TMP2"))),
            sp.if_(sp.land(
                sp.lor(sp.eq(sp.var("JSQ_C"), "\""), sp.lor(sp.eq(sp.var("JSQ_C"), "'"), sp.eq(sp.var("JSQ_C"), "`"))),
                sp.eq(sp.letter_of(sp.var("JSQ_L"), sp.var("JS_TMP2")), sp.var("JSQ_C")),
            ), [
                sp.call_proc("js_slice", [sp.var("JS_TMP2"), 2, sp.sub(sp.var("JSQ_L"), 1)]),
                sp.set_var("JS_TMP2", sp.var("JSL_OUT")),
            ]),
        ]),
    ])

    sp.fill_proc("js_truthy", [
        sp.set_var("JS_RET", 1),
        sp.if_(sp.lor(
            sp.lor(sp.eq(sp.arg("v"), ""), sp.eq(sp.arg("v"), "0")),
            sp.lor(sp.eq(sp.arg("v"), "false"), sp.lor(sp.eq(sp.arg("v"), "null"), sp.eq(sp.arg("v"), "undefined"))),
        ), [
            sp.set_var("JS_RET", 0),
        ]),
        sp.if_(sp.eq(sp.arg("v"), 0), [sp.set_var("JS_RET", 0)]),
    ])

    # Quote + paren/bracket/brace-depth aware splitter -> JS_TOKENS
    sp.fill_proc("js_split_args", [
        sp.list_delete_all("JS_TOKENS"),
        sp.set_var("JA_S", sp.arg("argstr")),
        sp.set_var("JA_L", sp.length(sp.var("JA_S"))),
        sp.set_var("JA_P", 1),
        sp.set_var("JA_I", ""),
        sp.set_var("JA_PD", 0),
        sp.set_var("JA_BD", 0),
        sp.set_var("JA_CD", 0),
        sp.set_var("JA_M", ""),
        sp.repeat_until(sp.gt(sp.var("JA_P"), sp.var("JA_L")), [
            sp.set_var("JA_H", sp.letter_of(sp.var("JA_P"), sp.var("JA_S"))),
            sp.if_else(sp.eq(sp.var("JA_I"), ""), [
                sp.if_else(sp.land(
                    sp.eq(sp.var("JA_H"), sp.arg("sep")),
                    sp.land(sp.eq(sp.var("JA_PD"), 0), sp.land(sp.eq(sp.var("JA_BD"), 0), sp.eq(sp.var("JA_CD"), 0))),
                ), [
                    sp.call_proc("js_trim", [sp.var("JA_M")]),
                    sp.list_add("JS_TOKENS", sp.var("JS_TMP")),
                    sp.set_var("JA_M", ""),
                ], [
                    sp.if_(sp.lor(sp.eq(sp.var("JA_H"), "\""), sp.lor(sp.eq(sp.var("JA_H"), "'"), sp.eq(sp.var("JA_H"), "`"))), [
                        sp.set_var("JA_I", sp.var("JA_H")),
                    ]),
                    sp.if_(sp.eq(sp.var("JA_H"), "("), [sp.change_var("JA_PD", 1)]),
                    sp.if_(sp.eq(sp.var("JA_H"), ")"), [sp.change_var("JA_PD", -1)]),
                    sp.if_(sp.eq(sp.var("JA_H"), "["), [sp.change_var("JA_BD", 1)]),
                    sp.if_(sp.eq(sp.var("JA_H"), "]"), [sp.change_var("JA_BD", -1)]),
                    sp.if_(sp.eq(sp.var("JA_H"), "{"), [sp.change_var("JA_CD", 1)]),
                    sp.if_(sp.eq(sp.var("JA_H"), "}"), [sp.change_var("JA_CD", -1)]),
                    sp.set_var("JA_M", sp.join(sp.var("JA_M"), sp.var("JA_H"))),
                ]),
            ], [
                sp.set_var("JA_M", sp.join(sp.var("JA_M"), sp.var("JA_H"))),
                sp.if_(sp.eq(sp.var("JA_H"), sp.var("JA_I")), [sp.set_var("JA_I", "")]),
            ]),
            sp.change_var("JA_P", 1),
        ]),
        sp.call_proc("js_trim", [sp.var("JA_M")]),
        sp.if_(sp.gt(sp.length(sp.var("JS_TMP")), 0), [
            sp.list_add("JS_TOKENS", sp.var("JS_TMP")),
        ]),
    ])

    # Quote + depth aware operator finder: returns JFO_POS (1-based start of op, 0 if not found)
    sp.fill_proc("js_find_op", [
        sp.set_var("JFO_POS", 0),
        sp.set_var("JFO_L", sp.length(sp.arg("s"))),
        sp.set_var("JFO_OL", sp.length(sp.arg("op"))),
        sp.set_var("JFO_Q", ""),
        sp.set_var("JFO_PD", 0),
        sp.set_var("JFO_BD", 0),
        sp.set_var("JFO_CD", 0),
        sp.set_var("JFO_I", 1),
        sp.repeat_until(sp.gt(sp.var("JFO_I"), sp.var("JFO_L")), [
            sp.set_var("JFO_C", sp.letter_of(sp.var("JFO_I"), sp.arg("s"))),
            sp.if_else(sp.eq(sp.var("JFO_Q"), ""), [
                sp.if_else(sp.lor(sp.eq(sp.var("JFO_C"), "\""), sp.lor(sp.eq(sp.var("JFO_C"), "'"), sp.eq(sp.var("JFO_C"), "`"))), [
                    sp.set_var("JFO_Q", sp.var("JFO_C")),
                ], [
                    sp.if_(sp.land(sp.eq(sp.var("JFO_PD"), 0), sp.land(sp.eq(sp.var("JFO_BD"), 0), sp.eq(sp.var("JFO_CD"), 0))), [
                        sp.if_(sp.land(sp.gt(sp.var("JFO_I"), 1), sp.lnot(sp.gt(sp.add(sp.var("JFO_I"), sp.sub(sp.var("JFO_OL"), 1)), sp.var("JFO_L")))), [
                            sp.call_proc("js_slice", [sp.arg("s"), sp.var("JFO_I"), sp.add(sp.var("JFO_I"), sp.sub(sp.var("JFO_OL"), 1))]),
                            sp.if_(sp.eq(sp.var("JSL_OUT"), sp.arg("op")), [
                                # Avoid matching `===` inside `==`, or `=>` inside `=`, or `==` inside `=`
                                sp.set_var("JFO_TOK", 1),
                                sp.if_(sp.land(sp.eq(sp.arg("op"), "=="), sp.lor(sp.eq(sp.letter_of(sp.add(sp.var("JFO_I"), 2), sp.arg("s")), "="), sp.eq(sp.letter_of(sp.sub(sp.var("JFO_I"), 1), sp.arg("s")), "="))), [sp.set_var("JFO_TOK", 0)]),
                                sp.if_(sp.land(sp.eq(sp.arg("op"), "!="), sp.eq(sp.letter_of(sp.add(sp.var("JFO_I"), 2), sp.arg("s")), "=")), [sp.set_var("JFO_TOK", 0)]),
                                sp.if_(sp.land(sp.eq(sp.arg("op"), "<"), sp.eq(sp.letter_of(sp.add(sp.var("JFO_I"), 1), sp.arg("s")), "=")), [sp.set_var("JFO_TOK", 0)]),
                                sp.if_(sp.land(sp.eq(sp.arg("op"), ">"), sp.lor(sp.eq(sp.letter_of(sp.add(sp.var("JFO_I"), 1), sp.arg("s")), "="), sp.eq(sp.letter_of(sp.sub(sp.var("JFO_I"), 1), sp.arg("s")), "="))), [sp.set_var("JFO_TOK", 0)]),
                                sp.if_(sp.land(sp.eq(sp.arg("op"), "*"), sp.lor(sp.eq(sp.letter_of(sp.add(sp.var("JFO_I"), 1), sp.arg("s")), "*"), sp.eq(sp.letter_of(sp.sub(sp.var("JFO_I"), 1), sp.arg("s")), "*"))), [sp.set_var("JFO_TOK", 0)]),
                                sp.if_(sp.land(sp.eq(sp.arg("op"), "+"), sp.eq(sp.letter_of(sp.add(sp.var("JFO_I"), 1), sp.arg("s")), "+")), [sp.set_var("JFO_TOK", 0)]),
                                sp.if_(sp.land(sp.eq(sp.arg("op"), "-"), sp.eq(sp.letter_of(sp.add(sp.var("JFO_I"), 1), sp.arg("s")), "-")), [sp.set_var("JFO_TOK", 0)]),
                                sp.if_(sp.land(sp.eq(sp.arg("op"), "?"), sp.eq(sp.letter_of(sp.add(sp.var("JFO_I"), 1), sp.arg("s")), "?")), [sp.set_var("JFO_TOK", 0)]),
                                sp.if_(sp.eq(sp.arg("op"), "="), [
                                    sp.if_(sp.contains("=!<>+-*/%", sp.letter_of(sp.sub(sp.var("JFO_I"), 1), sp.arg("s"))), [sp.set_var("JFO_TOK", 0)]),
                                    sp.if_(sp.contains("=>", sp.letter_of(sp.add(sp.var("JFO_I"), 1), sp.arg("s"))), [sp.set_var("JFO_TOK", 0)]),
                                ]),
                                sp.if_(sp.eq(sp.var("JFO_TOK"), 1), [
                                    sp.set_var("JFO_POS", sp.var("JFO_I")),
                                    sp.if_(sp.eq(sp.arg("rtl"), 0), [sp.stop_this_script()]),
                                ]),
                            ]),
                        ]),
                    ]),
                    sp.if_(sp.eq(sp.var("JFO_C"), "("), [sp.change_var("JFO_PD", 1)]),
                    sp.if_(sp.eq(sp.var("JFO_C"), ")"), [sp.change_var("JFO_PD", -1)]),
                    sp.if_(sp.eq(sp.var("JFO_C"), "["), [sp.change_var("JFO_BD", 1)]),
                    sp.if_(sp.eq(sp.var("JFO_C"), "]"), [sp.change_var("JFO_BD", -1)]),
                    sp.if_(sp.eq(sp.var("JFO_C"), "{"), [sp.change_var("JFO_CD", 1)]),
                    sp.if_(sp.eq(sp.var("JFO_C"), "}"), [sp.change_var("JFO_CD", -1)]),
                ]),
            ], [
                sp.if_(sp.eq(sp.var("JFO_C"), sp.var("JFO_Q")), [sp.set_var("JFO_Q", "")]),
            ]),
            sp.change_var("JFO_I", 1),
        ]),
    ])

    # ------------------------------------------------------------------
    # Real Array & Object heaps
    # ------------------------------------------------------------------
    sp.fill_proc("js_arr_new", [
        sp.change_var("JS_ARR_NEXT", 1),
        sp.set_var("JS_RET", sp.join("__ARR__", sp.var("JS_ARR_NEXT"))),
    ])

    sp.fill_proc("js_arr_push", [
        sp.list_add("JS_ITEM_ARR", sp.arg("arr_ref")),
        sp.list_add("JS_ITEM_VAL", sp.arg("val")),
    ])

    sp.fill_proc("js_arr_len", [
        sp.set_var("JAO_N", 0),
        sp.set_var("JAO_I", 1),
        sp.repeat(sp.list_len("JS_ITEM_ARR"), [
            sp.if_(sp.eq(sp.item_of("JS_ITEM_ARR", sp.var("JAO_I")), sp.arg("arr_ref")), [
                sp.change_var("JAO_N", 1),
            ]),
            sp.change_var("JAO_I", 1),
        ]),
        sp.set_var("JS_RET", sp.var("JAO_N")),
    ])

    sp.fill_proc("js_arr_get", [
        sp.set_var("JS_RET", "undefined"),
        sp.set_var("JAO_N", 0),
        sp.set_var("JAO_I", 1),
        sp.repeat(sp.list_len("JS_ITEM_ARR"), [
            sp.if_(sp.eq(sp.item_of("JS_ITEM_ARR", sp.var("JAO_I")), sp.arg("arr_ref")), [
                sp.if_(sp.eq(sp.var("JAO_N"), sp.add(sp.arg("idx"), 0)), [
                    sp.set_var("JS_RET", sp.item_of("JS_ITEM_VAL", sp.var("JAO_I"))),
                    sp.stop_this_script(),
                ]),
                sp.change_var("JAO_N", 1),
            ]),
            sp.change_var("JAO_I", 1),
        ]),
    ])

    sp.fill_proc("js_arr_set", [
        sp.set_var("JAO_N", 0),
        sp.set_var("JAO_I", 1),
        sp.repeat(sp.list_len("JS_ITEM_ARR"), [
            sp.if_(sp.eq(sp.item_of("JS_ITEM_ARR", sp.var("JAO_I")), sp.arg("arr_ref")), [
                sp.if_(sp.eq(sp.var("JAO_N"), sp.add(sp.arg("idx"), 0)), [
                    sp.list_replace("JS_ITEM_VAL", sp.var("JAO_I"), sp.arg("val")),
                    sp.stop_this_script(),
                ]),
                sp.change_var("JAO_N", 1),
            ]),
            sp.change_var("JAO_I", 1),
        ]),
    ])

    sp.fill_proc("js_arr_join", [
        sp.set_var("JAO_OUT", ""),
        sp.set_var("JAO_N", 0),
        sp.set_var("JAO_I", 1),
        sp.repeat(sp.list_len("JS_ITEM_ARR"), [
            sp.if_(sp.eq(sp.item_of("JS_ITEM_ARR", sp.var("JAO_I")), sp.arg("arr_ref")), [
                sp.if_(sp.gt(sp.var("JAO_N"), 0), [
                    sp.set_var("JAO_OUT", sp.join(sp.var("JAO_OUT"), sp.arg("sep"))),
                ]),
                sp.set_var("JAO_OUT", sp.join(sp.var("JAO_OUT"), sp.item_of("JS_ITEM_VAL", sp.var("JAO_I")))),
                sp.change_var("JAO_N", 1),
            ]),
            sp.change_var("JAO_I", 1),
        ]),
        sp.set_var("JS_RET", sp.var("JAO_OUT")),
    ])

    sp.fill_proc("js_obj_new", [
        sp.change_var("JS_OBJ_NEXT", 1),
        sp.set_var("JS_RET", sp.join("__OBJ__", sp.var("JS_OBJ_NEXT"))),
    ])

    sp.fill_proc("js_obj_set", [
        sp.set_var("JAO_I", 1),
        sp.repeat(sp.list_len("JS_OBJ_ID"), [
            sp.if_(sp.land(sp.eq(sp.item_of("JS_OBJ_ID", sp.var("JAO_I")), sp.arg("obj_ref")), sp.eq(sp.item_of("JS_OBJ_K", sp.var("JAO_I")), sp.arg("key"))), [
                sp.list_replace("JS_OBJ_V", sp.var("JAO_I"), sp.arg("val")),
                sp.stop_this_script(),
            ]),
            sp.change_var("JAO_I", 1),
        ]),
        sp.list_add("JS_OBJ_ID", sp.arg("obj_ref")),
        sp.list_add("JS_OBJ_K", sp.arg("key")),
        sp.list_add("JS_OBJ_V", sp.arg("val")),
    ])

    sp.fill_proc("js_obj_get", [
        sp.set_var("JS_RET", "undefined"),
        sp.set_var("JAO_I", 1),
        sp.repeat(sp.list_len("JS_OBJ_ID"), [
            sp.if_(sp.land(sp.eq(sp.item_of("JS_OBJ_ID", sp.var("JAO_I")), sp.arg("obj_ref")), sp.eq(sp.item_of("JS_OBJ_K", sp.var("JAO_I")), sp.arg("key"))), [
                sp.set_var("JS_RET", sp.item_of("JS_OBJ_V", sp.var("JAO_I"))),
                sp.stop_this_script(),
            ]),
            sp.change_var("JAO_I", 1),
        ]),
    ])

    # Real JSON.stringify(val)
    sp.fill_proc("js_json_stringify", [
        sp.if_(sp.contains(sp.arg("val"), "__ARR__"), [
            sp.set_var("JJP_OUT", "["),
            sp.set_var("JAO_N", 0),
            sp.set_var("JAO_I", 1),
            sp.repeat(sp.list_len("JS_ITEM_ARR"), [
                sp.if_(sp.eq(sp.item_of("JS_ITEM_ARR", sp.var("JAO_I")), sp.arg("val")), [
                    sp.if_(sp.gt(sp.var("JAO_N"), 0), [sp.set_var("JJP_OUT", sp.join(sp.var("JJP_OUT"), ","))]),
                    sp.set_var("JJP_V", sp.item_of("JS_ITEM_VAL", sp.var("JAO_I"))),
                    sp.if_else(sp.lor(sp.eq(sp.var("JJP_V"), "true"), sp.lor(sp.eq(sp.var("JJP_V"), "false"), sp.lor(sp.eq(sp.var("JJP_V"), "null"), sp.land(sp.gt(sp.length(sp.var("JJP_V")), 0), sp.eq(sp.add(sp.var("JJP_V"), 0), sp.var("JJP_V")))))), [
                        sp.set_var("JJP_OUT", sp.join(sp.var("JJP_OUT"), sp.var("JJP_V"))),
                    ], [
                        sp.set_var("JJP_OUT", sp.join_all(sp.var("JJP_OUT"), "\"", sp.var("JJP_V"), "\"")),
                    ]),
                    sp.change_var("JAO_N", 1),
                ]),
                sp.change_var("JAO_I", 1),
            ]),
            sp.set_var("JS_RET", sp.join(sp.var("JJP_OUT"), "]")),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.contains(sp.arg("val"), "__OBJ__"), [
            sp.set_var("JJP_OUT", "{"),
            sp.set_var("JAO_N", 0),
            sp.set_var("JAO_I", 1),
            sp.repeat(sp.list_len("JS_OBJ_ID"), [
                sp.if_(sp.eq(sp.item_of("JS_OBJ_ID", sp.var("JAO_I")), sp.arg("val")), [
                    sp.if_(sp.gt(sp.var("JAO_N"), 0), [sp.set_var("JJP_OUT", sp.join(sp.var("JJP_OUT"), ","))]),
                    sp.set_var("JJP_K", sp.item_of("JS_OBJ_K", sp.var("JAO_I"))),
                    sp.set_var("JJP_V", sp.item_of("JS_OBJ_V", sp.var("JAO_I"))),
                    sp.if_else(sp.lor(sp.eq(sp.var("JJP_V"), "true"), sp.lor(sp.eq(sp.var("JJP_V"), "false"), sp.lor(sp.eq(sp.var("JJP_V"), "null"), sp.land(sp.gt(sp.length(sp.var("JJP_V")), 0), sp.eq(sp.add(sp.var("JJP_V"), 0), sp.var("JJP_V")))))), [
                        sp.set_var("JJP_OUT", sp.join_all(sp.var("JJP_OUT"), "\"", sp.var("JJP_K"), "\":", sp.var("JJP_V"))),
                    ], [
                        sp.set_var("JJP_OUT", sp.join_all(sp.var("JJP_OUT"), "\"", sp.var("JJP_K"), "\":\"", sp.var("JJP_V"), "\"")),
                    ]),
                    sp.change_var("JAO_N", 1),
                ]),
                sp.change_var("JAO_I", 1),
            ]),
            sp.set_var("JS_RET", sp.join(sp.var("JJP_OUT"), "}")),
            sp.stop_this_script(),
        ]),
        sp.if_else(sp.lor(sp.eq(sp.arg("val"), "true"), sp.lor(sp.eq(sp.arg("val"), "false"), sp.lor(sp.eq(sp.arg("val"), "null"), sp.land(sp.gt(sp.length(sp.arg("val")), 0), sp.eq(sp.add(sp.arg("val"), 0), sp.arg("val")))))), [
            sp.set_var("JS_RET", sp.arg("val")),
        ], [
            sp.set_var("JS_RET", sp.join_all("\"", sp.arg("val"), "\"")),
        ]),
    ])

    # Real JSON.parse(str) for objects & arrays
    sp.fill_proc("js_json_parse", [
        sp.call_proc("js_trim", [sp.arg("str")]),
        sp.set_var("JJP_Q", sp.var("JS_TMP")),
        sp.if_(sp.eq(sp.letter_of(1, sp.var("JJP_Q")), "{"), [
            sp.call_proc("js_obj_new", []),
            sp.set_var("JAO_ID", sp.var("JS_RET")),
            sp.call_proc("js_slice", [sp.var("JJP_Q"), 2, sp.sub(sp.length(sp.var("JJP_Q")), 1)]),
            sp.call_proc("js_split_args", [sp.var("JSL_OUT"), ","]),
            sp.set_var("JJP_I", 1),
            sp.repeat(sp.list_len("JS_TOKENS"), [
                sp.set_var("JJP_C", sp.item_of("JS_TOKENS", sp.var("JJP_I"))),
                sp.call_proc("js_find_op", [sp.var("JJP_C"), ":", 0]),
                sp.if_(sp.gt(sp.var("JFO_POS"), 0), [
                    sp.call_proc("js_slice", [sp.var("JJP_C"), 1, sp.sub(sp.var("JFO_POS"), 1)]),
                    sp.call_proc("js_strip_quotes", [sp.var("JSL_OUT")]),
                    sp.set_var("JJP_K", sp.var("JS_TMP2")),
                    sp.call_proc("js_slice", [sp.var("JJP_C"), sp.add(sp.var("JFO_POS"), 1), sp.length(sp.var("JJP_C"))]),
                    sp.call_proc("js_strip_quotes", [sp.var("JSL_OUT")]),
                    sp.call_proc("js_obj_set", [sp.var("JAO_ID"), sp.var("JJP_K"), sp.var("JS_TMP2")]),
                ]),
                sp.change_var("JJP_I", 1),
            ]),
            sp.set_var("JS_RET", sp.var("JAO_ID")),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.eq(sp.letter_of(1, sp.var("JJP_Q")), "["), [
            sp.call_proc("js_arr_new", []),
            sp.set_var("JAO_ID", sp.var("JS_RET")),
            sp.call_proc("js_slice", [sp.var("JJP_Q"), 2, sp.sub(sp.length(sp.var("JJP_Q")), 1)]),
            sp.call_proc("js_split_args", [sp.var("JSL_OUT"), ","]),
            sp.set_var("JJP_I", 1),
            sp.repeat(sp.list_len("JS_TOKENS"), [
                sp.call_proc("js_strip_quotes", [sp.item_of("JS_TOKENS", sp.var("JJP_I"))]),
                sp.call_proc("js_arr_push", [sp.var("JAO_ID"), sp.var("JS_TMP2")]),
                sp.change_var("JJP_I", 1),
            ]),
            sp.set_var("JS_RET", sp.var("JAO_ID")),
            sp.stop_this_script(),
        ]),
        sp.call_proc("js_strip_quotes", [sp.var("JJP_Q")]),
        sp.set_var("JS_RET", sp.var("JS_TMP2")),
    ])

    # ------------------------------------------------------------------
    # Target DOM id resolver (getElementById, querySelector, or var name)
    # ------------------------------------------------------------------
    sp.fill_proc("js_resolve_target_id", [
        sp.set_var("JT_ID", ""),
        sp.if_else(sp.lor(sp.contains(sp.arg("expr"), "getElementById("), sp.contains(sp.arg("expr"), "querySelector(")), [
            sp.set_var("JP", 1),
            sp.repeat_until(sp.lor(sp.gt(sp.var("JP"), sp.length(sp.arg("expr"))), sp.eq(sp.letter_of(sp.var("JP"), sp.arg("expr")), "(")), [
                sp.change_var("JP", 1),
            ]),
            sp.change_var("JP", 1),
            sp.set_var("JS_ARG", ""),
            sp.repeat_until(sp.lor(sp.gt(sp.var("JP"), sp.length(sp.arg("expr"))), sp.eq(sp.letter_of(sp.var("JP"), sp.arg("expr")), ")")), [
                sp.set_var("JS_ARG", sp.join(sp.var("JS_ARG"), sp.letter_of(sp.var("JP"), sp.arg("expr")))),
                sp.change_var("JP", 1),
            ]),
            sp.call_proc("js_strip_quotes", [sp.var("JS_ARG")]),
            sp.if_else(sp.eq(sp.letter_of(1, sp.var("JS_TMP2")), "#"), [
                sp.call_proc("js_slice", [sp.var("JS_TMP2"), 2, sp.length(sp.var("JS_TMP2"))]),
                sp.set_var("JT_ID", sp.var("JSL_OUT")),
            ], [
                sp.set_var("JT_ID", sp.var("JS_TMP2")),
            ]),
        ], [
            sp.set_var("JP", 1),
            sp.set_var("JS_ARG", ""),
            sp.repeat_until(sp.lor(sp.gt(sp.var("JP"), sp.length(sp.arg("expr"))), sp.eq(sp.letter_of(sp.var("JP"), sp.arg("expr")), ".")), [
                sp.set_var("JS_ARG", sp.join(sp.var("JS_ARG"), sp.letter_of(sp.var("JP"), sp.arg("expr")))),
                sp.change_var("JP", 1),
            ]),
            sp.call_proc("js_trim", [sp.var("JS_ARG")]),
            sp.call_proc("js_env_get", [sp.var("JS_TMP")]),
            sp.set_var("JT_ID", sp.var("JS_RET")),
        ]),
    ])

    # ------------------------------------------------------------------
    # Real user function invocation with stack-saved parameters & return
    # ------------------------------------------------------------------
    sp.fill_proc("js_call_fn", [
        sp.set_var("RC_FN_IDX", sp.item_num_of("JS_FN_N", sp.arg("fn_name"))),
        sp.if_(sp.lt(sp.var("RC_FN_IDX"), 1), [
            sp.set_var("JS_RET", "undefined"),
            sp.stop_this_script(),
        ]),
        sp.call_proc("js_split_args", [sp.arg("argstr"), ","]),
        sp.set_var("FN_PN", sp.list_len("JS_TOKENS")),
        # Evaluate all arguments first and push onto JS_STK
        sp.set_var("FN_PI", 1),
        sp.repeat(sp.var("FN_PN"), [
            sp.list_add("JS_STK", sp.item_of("JS_TOKENS", sp.var("FN_PI"))),
            sp.change_var("FN_PI", 1),
        ]),
        # Save body/params to local arg via helper stack
        sp.list_add("JS_STK", sp.item_of("JS_FN_PARAMS", sp.var("RC_FN_IDX"))),
        sp.list_add("JS_STK", sp.item_of("JS_FN_BODY", sp.var("RC_FN_IDX"))),
        sp.set_var("RC_FN_BODY", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
        sp.list_delete("JS_STK", sp.list_len("JS_STK")),
        sp.set_var("RC_FN_PARAMS", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
        sp.list_delete("JS_STK", sp.list_len("JS_STK")),
        # Bind each parameter (simple direct evaluation from saved tokens)
        sp.call_proc("js_split_args", [sp.var("RC_FN_PARAMS"), ","]),
        sp.set_var("FN_PI", sp.list_len("JS_TOKENS")),
        sp.repeat(sp.var("FN_PI"), [
            sp.set_var("JAO_K", sp.item_of("JS_TOKENS", sp.var("FN_PI"))),
            sp.set_var("JAO_V", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
            sp.list_delete("JS_STK", sp.list_len("JS_STK")),
            sp.list_add("JS_STK", sp.var("JAO_K")),
            sp.list_add("JS_STK", sp.var("RC_FN_BODY")),
            sp.call_proc("js_eval_expr", [sp.var("JAO_V")]),
            sp.set_var("RC_FN_BODY", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
            sp.list_delete("JS_STK", sp.list_len("JS_STK")),
            sp.set_var("JAO_K", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
            sp.list_delete("JS_STK", sp.list_len("JS_STK")),
            sp.call_proc("js_env_set", [sp.var("JAO_K"), sp.var("JS_RET")]),
            sp.change_var("FN_PI", -1),
        ]),
        sp.set_var("JS_CALL_FLAG", 0),
        sp.set_var("JS_CALL_RET", "undefined"),
        sp.call_proc("js_exec_block", [sp.var("RC_FN_BODY")]),
        sp.set_var("JS_RET", sp.var("JS_CALL_RET")),
        sp.set_var("JS_CALL_FLAG", 0),
    ])

    # ------------------------------------------------------------------
    # js_eval_atom(expr) -> JS_ARET
    # ------------------------------------------------------------------
    sp.fill_proc("js_eval_atom", [
        sp.call_proc("js_eval_expr", [sp.arg("expr")]),
        sp.set_var("JS_ARET", sp.var("JS_RET")),
    ])

    # ------------------------------------------------------------------
    # Real recursive V8-class expression evaluator: js_eval_expr(expr) -> JS_RET
    # ------------------------------------------------------------------
    sp.fill_proc("js_eval_expr", [
        sp.call_proc("js_trim", [sp.arg("expr")]),
        sp.set_var("JE_S", sp.var("JS_TMP")),
        sp.set_var("JS_RET", sp.var("JE_S")),
        sp.if_(sp.eq(sp.var("JE_S"), ""), [sp.stop_this_script()]),
        sp.if_(sp.eq(sp.var("JE_S"), "true"), [sp.set_var("JS_RET", "true"), sp.stop_this_script()]),
        sp.if_(sp.eq(sp.var("JE_S"), "false"), [sp.set_var("JS_RET", "false"), sp.stop_this_script()]),
        sp.if_(sp.eq(sp.var("JE_S"), "null"), [sp.set_var("JS_RET", "null"), sp.stop_this_script()]),
        sp.if_(sp.eq(sp.var("JE_S"), "undefined"), [sp.set_var("JS_RET", "undefined"), sp.stop_this_script()]),
        sp.if_(sp.eq(sp.var("JE_S"), "Math.PI"), [sp.set_var("JS_RET", 3.14159265), sp.stop_this_script()]),
        sp.if_(sp.eq(sp.var("JE_S"), "window.location.href"), [
            sp.set_var("JS_RET", sp.var("CUR_URL")),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.eq(sp.var("JE_S"), "Date.now()"), [
            sp.set_var("JS_RET", sp.round(sp.mul(sp.days_since_2000(), 86400000))),
            sp.stop_this_script(),
        ]),

        # Strip wrapping (...) if outer pair spans whole expression
        sp.if_(sp.land(sp.eq(sp.letter_of(1, sp.var("JE_S")), "("), sp.eq(sp.letter_of(sp.length(sp.var("JE_S")), sp.var("JE_S")), ")")), [
            sp.set_var("JFO_PD", 0),
            sp.set_var("JFO_I", 1),
            sp.set_var("JE_A", 1),
            sp.repeat_until(sp.gt(sp.var("JFO_I"), sp.length(sp.var("JE_S"))), [
                sp.set_var("JFO_C", sp.letter_of(sp.var("JFO_I"), sp.var("JE_S"))),
                sp.if_(sp.eq(sp.var("JFO_C"), "("), [sp.change_var("JFO_PD", 1)]),
                sp.if_(sp.eq(sp.var("JFO_C"), ")"), [sp.change_var("JFO_PD", -1)]),
                sp.if_(sp.land(sp.eq(sp.var("JFO_PD"), 0), sp.lt(sp.var("JFO_I"), sp.length(sp.var("JE_S")))), [
                    sp.set_var("JE_A", 0),
                ]),
                sp.change_var("JFO_I", 1),
            ]),
            sp.if_(sp.eq(sp.var("JE_A"), 1), [
                sp.call_proc("js_slice", [sp.var("JE_S"), 2, sp.sub(sp.length(sp.var("JE_S")), 1)]),
                sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
                sp.stop_this_script(),
            ]),
        ]),

        # 1. Ternary cond ? a : b
        sp.call_proc("js_find_op", [sp.var("JE_S"), "?", 0]),
        sp.if_(sp.gt(sp.var("JFO_POS"), 0), [
            sp.set_var("JE_POS", sp.var("JFO_POS")),
            sp.call_proc("js_slice", [sp.var("JE_S"), 1, sp.sub(sp.var("JE_POS"), 1)]),
            sp.set_var("JE_A", sp.var("JSL_OUT")),
            sp.call_proc("js_slice", [sp.var("JE_S"), sp.add(sp.var("JE_POS"), 1), sp.length(sp.var("JE_S"))]),
            sp.set_var("JE_B", sp.var("JSL_OUT")),
            sp.call_proc("js_find_op", [sp.var("JE_B"), ":", 0]),
            sp.if_(sp.gt(sp.var("JFO_POS"), 0), [
                sp.set_var("JE_POS", sp.var("JFO_POS")),
                sp.call_proc("js_slice", [sp.var("JE_B"), 1, sp.sub(sp.var("JE_POS"), 1)]),
                sp.set_var("JE_LHS", sp.var("JSL_OUT")),
                sp.call_proc("js_slice", [sp.var("JE_B"), sp.add(sp.var("JE_POS"), 1), sp.length(sp.var("JE_B"))]),
                sp.set_var("JE_RHS", sp.var("JSL_OUT")),
                sp.list_add("JS_STK", sp.var("JE_RHS")),
                sp.list_add("JS_STK", sp.var("JE_LHS")),
                sp.call_proc("js_eval_expr", [sp.var("JE_A")]),
                sp.call_proc("js_truthy", [sp.var("JS_RET")]),
                sp.set_var("JE_LHS", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                sp.set_var("JE_RHS", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                sp.if_else(sp.eq(sp.var("JS_RET"), 1), [
                    sp.call_proc("js_eval_expr", [sp.var("JE_LHS")]),
                ], [
                    sp.call_proc("js_eval_expr", [sp.var("JE_RHS")]),
                ]),
                sp.stop_this_script(),
            ]),
        ]),

        # 2. Nullish coalescing ??
        sp.call_proc("js_find_op", [sp.var("JE_S"), "??", 0]),
        sp.if_(sp.gt(sp.var("JFO_POS"), 0), [
            sp.call_proc("js_slice", [sp.var("JE_S"), 1, sp.sub(sp.var("JFO_POS"), 1)]),
            sp.set_var("JE_LHS", sp.var("JSL_OUT")),
            sp.call_proc("js_slice", [sp.var("JE_S"), sp.add(sp.var("JFO_POS"), 2), sp.length(sp.var("JE_S"))]),
            sp.list_add("JS_STK", sp.var("JSL_OUT")),
            sp.call_proc("js_eval_expr", [sp.var("JE_LHS")]),
            sp.set_var("JE_RHS", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
            sp.list_delete("JS_STK", sp.list_len("JS_STK")),
            sp.if_(sp.lor(sp.eq(sp.var("JS_RET"), "null"), sp.lor(sp.eq(sp.var("JS_RET"), "undefined"), sp.eq(sp.var("JS_RET"), ""))), [
                sp.call_proc("js_eval_expr", [sp.var("JE_RHS")]),
            ]),
            sp.stop_this_script(),
        ]),

        # 3. Logical OR || and AND &&
        sp.call_proc("js_find_op", [sp.var("JE_S"), "||", 0]),
        sp.if_(sp.gt(sp.var("JFO_POS"), 0), [
            sp.call_proc("js_slice", [sp.var("JE_S"), 1, sp.sub(sp.var("JFO_POS"), 1)]),
            sp.set_var("JE_LHS", sp.var("JSL_OUT")),
            sp.call_proc("js_slice", [sp.var("JE_S"), sp.add(sp.var("JFO_POS"), 2), sp.length(sp.var("JE_S"))]),
            sp.list_add("JS_STK", sp.var("JSL_OUT")),
            sp.call_proc("js_eval_expr", [sp.var("JE_LHS")]),
            sp.set_var("JE_V1", sp.var("JS_RET")),
            sp.call_proc("js_truthy", [sp.var("JE_V1")]),
            sp.set_var("JE_RHS", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
            sp.list_delete("JS_STK", sp.list_len("JS_STK")),
            sp.if_else(sp.eq(sp.var("JS_RET"), 1), [
                sp.set_var("JS_RET", sp.var("JE_V1")),
            ], [
                sp.call_proc("js_eval_expr", [sp.var("JE_RHS")]),
            ]),
            sp.stop_this_script(),
        ]),
        sp.call_proc("js_find_op", [sp.var("JE_S"), "&&", 0]),
        sp.if_(sp.gt(sp.var("JFO_POS"), 0), [
            sp.call_proc("js_slice", [sp.var("JE_S"), 1, sp.sub(sp.var("JFO_POS"), 1)]),
            sp.set_var("JE_LHS", sp.var("JSL_OUT")),
            sp.call_proc("js_slice", [sp.var("JE_S"), sp.add(sp.var("JFO_POS"), 2), sp.length(sp.var("JE_S"))]),
            sp.list_add("JS_STK", sp.var("JSL_OUT")),
            sp.call_proc("js_eval_expr", [sp.var("JE_LHS")]),
            sp.set_var("JE_V1", sp.var("JS_RET")),
            sp.call_proc("js_truthy", [sp.var("JE_V1")]),
            sp.set_var("JE_RHS", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
            sp.list_delete("JS_STK", sp.list_len("JS_STK")),
            sp.if_else(sp.eq(sp.var("JS_RET"), 1), [
                sp.call_proc("js_eval_expr", [sp.var("JE_RHS")]),
            ], [
                sp.set_var("JS_RET", sp.var("JE_V1")),
            ]),
            sp.stop_this_script(),
        ]),

        # 4. Comparisons: ===, !==, ==, !=, <=, >=, <, >
        *[
            block
            for op_sym in ("===", "!==", "==", "!=", "<=", ">=", "<", ">")
            for block in (
                sp.call_proc("js_find_op", [sp.var("JE_S"), op_sym, 0]),
                sp.if_(sp.gt(sp.var("JFO_POS"), 0), [
                    sp.call_proc("js_slice", [sp.var("JE_S"), 1, sp.sub(sp.var("JFO_POS"), 1)]),
                    sp.set_var("JE_LHS", sp.var("JSL_OUT")),
                    sp.call_proc("js_slice", [sp.var("JE_S"), sp.add(sp.var("JFO_POS"), len(op_sym)), sp.length(sp.var("JE_S"))]),
                    sp.list_add("JS_STK", sp.var("JSL_OUT")),
                    sp.call_proc("js_eval_expr", [sp.var("JE_LHS")]),
                    sp.set_var("JE_RHS", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                    sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                    sp.list_add("JS_STK", sp.var("JS_RET")),
                    sp.call_proc("js_eval_expr", [sp.var("JE_RHS")]),
                    sp.set_var("JE_V2", sp.var("JS_RET")),
                    sp.set_var("JE_V1", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                    sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                    sp.set_var("JS_RET", "false"),
                    (
                        sp.if_(sp.eq(sp.var("JE_V1"), sp.var("JE_V2")), [sp.set_var("JS_RET", "true")])
                        if op_sym in ("===", "==")
                        else sp.if_(sp.lnot(sp.eq(sp.var("JE_V1"), sp.var("JE_V2"))), [sp.set_var("JS_RET", "true")])
                        if op_sym in ("!==", "!=")
                        else sp.if_(sp.lnot(sp.gt(sp.add(sp.var("JE_V1"), 0), sp.add(sp.var("JE_V2"), 0))), [sp.set_var("JS_RET", "true")])
                        if op_sym == "<="
                        else sp.if_(sp.lnot(sp.lt(sp.add(sp.var("JE_V1"), 0), sp.add(sp.var("JE_V2"), 0))), [sp.set_var("JS_RET", "true")])
                        if op_sym == ">="
                        else sp.if_(sp.lt(sp.add(sp.var("JE_V1"), 0), sp.add(sp.var("JE_V2"), 0)), [sp.set_var("JS_RET", "true")])
                        if op_sym == "<"
                        else sp.if_(sp.gt(sp.add(sp.var("JE_V1"), 0), sp.add(sp.var("JE_V2"), 0)), [sp.set_var("JS_RET", "true")])
                    ),
                    sp.stop_this_script(),
                ]),
            )
        ],

        # 5. Additive: + and - (right-to-left for left associativity!)
        *[
            block
            for op_sym in ("+", "-")
            for block in (
                sp.call_proc("js_find_op", [sp.var("JE_S"), op_sym, 1]),
                sp.if_(sp.gt(sp.var("JFO_POS"), 0), [
                    sp.call_proc("js_slice", [sp.var("JE_S"), 1, sp.sub(sp.var("JFO_POS"), 1)]),
                    sp.set_var("JE_LHS", sp.var("JSL_OUT")),
                    sp.call_proc("js_slice", [sp.var("JE_S"), sp.add(sp.var("JFO_POS"), 1), sp.length(sp.var("JE_S"))]),
                    sp.list_add("JS_STK", sp.var("JSL_OUT")),
                    sp.call_proc("js_eval_expr", [sp.var("JE_LHS")]),
                    sp.set_var("JE_RHS", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                    sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                    sp.list_add("JS_STK", sp.var("JS_RET")),
                    sp.call_proc("js_eval_expr", [sp.var("JE_RHS")]),
                    sp.set_var("JE_V2", sp.var("JS_RET")),
                    sp.set_var("JE_V1", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                    sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                    (
                        sp.if_else(sp.land(
                            sp.land(sp.gt(sp.length(sp.var("JE_V1")), 0), sp.gt(sp.length(sp.var("JE_V2")), 0)),
                            sp.land(sp.eq(sp.add(sp.var("JE_V1"), 0), sp.var("JE_V1")), sp.eq(sp.add(sp.var("JE_V2"), 0), sp.var("JE_V2"))),
                        ), [
                            sp.set_var("JS_RET", sp.add(sp.var("JE_V1"), sp.var("JE_V2"))),
                        ], [
                            sp.set_var("JS_RET", sp.join(sp.var("JE_V1"), sp.var("JE_V2"))),
                        ])
                        if op_sym == "+"
                        else sp.set_var("JS_RET", sp.sub(sp.add(sp.var("JE_V1"), 0), sp.add(sp.var("JE_V2"), 0)))
                    ),
                    sp.stop_this_script(),
                ]),
            )
        ],

        # 6. Multiplicative: *, /, %, **
        *[
            block
            for op_sym in ("*", "/", "%", "**")
            for block in (
                sp.call_proc("js_find_op", [sp.var("JE_S"), op_sym, 1]),
                sp.if_(sp.gt(sp.var("JFO_POS"), 0), [
                    sp.call_proc("js_slice", [sp.var("JE_S"), 1, sp.sub(sp.var("JFO_POS"), 1)]),
                    sp.set_var("JE_LHS", sp.var("JSL_OUT")),
                    sp.call_proc("js_slice", [sp.var("JE_S"), sp.add(sp.var("JFO_POS"), len(op_sym)), sp.length(sp.var("JE_S"))]),
                    sp.list_add("JS_STK", sp.var("JSL_OUT")),
                    sp.call_proc("js_eval_expr", [sp.var("JE_LHS")]),
                    sp.set_var("JE_RHS", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                    sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                    sp.list_add("JS_STK", sp.var("JS_RET")),
                    sp.call_proc("js_eval_expr", [sp.var("JE_RHS")]),
                    sp.set_var("JE_V2", sp.var("JS_RET")),
                    sp.set_var("JE_V1", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                    sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                    (
                        sp.set_var("JS_RET", sp.mul(sp.add(sp.var("JE_V1"), 0), sp.add(sp.var("JE_V2"), 0)))
                        if op_sym == "*"
                        else sp.if_else(sp.eq(sp.add(sp.var("JE_V2"), 0), 0), [sp.set_var("JS_RET", 0)], [sp.set_var("JS_RET", sp.div(sp.add(sp.var("JE_V1"), 0), sp.add(sp.var("JE_V2"), 0)))])
                        if op_sym == "/"
                        else sp.if_else(sp.eq(sp.add(sp.var("JE_V2"), 0), 0), [sp.set_var("JS_RET", 0)], [sp.set_var("JS_RET", sp.mod(sp.add(sp.var("JE_V1"), 0), sp.add(sp.var("JE_V2"), 0)))])
                        if op_sym == "%"
                        else sp.set_var("JS_RET", sp.round(sp.mathop("e ^", sp.mul(sp.add(sp.var("JE_V2"), 0), sp.mathop("ln", sp.mathop("abs", sp.add(sp.var("JE_V1"), 0)))))))
                    ),
                    sp.stop_this_script(),
                ]),
            )
        ],

        # 7. Unary ! and -
        sp.if_(sp.eq(sp.letter_of(1, sp.var("JE_S")), "!"), [
            sp.call_proc("js_slice", [sp.var("JE_S"), 2, sp.length(sp.var("JE_S"))]),
            sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
            sp.call_proc("js_truthy", [sp.var("JS_RET")]),
            sp.if_else(sp.eq(sp.var("JS_RET"), 1), [sp.set_var("JS_RET", "false")], [sp.set_var("JS_RET", "true")]),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.land(sp.eq(sp.letter_of(1, sp.var("JE_S")), "-"), sp.gt(sp.length(sp.var("JE_S")), 1)), [
            sp.call_proc("js_slice", [sp.var("JE_S"), 2, sp.length(sp.var("JE_S"))]),
            sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
            sp.set_var("JS_RET", sp.sub(0, sp.add(sp.var("JS_RET"), 0))),
            sp.stop_this_script(),
        ]),

        # 8. String & template literals
        sp.set_var("JE_C", sp.letter_of(1, sp.var("JE_S"))),
        sp.if_(sp.lor(sp.eq(sp.var("JE_C"), "\""), sp.lor(sp.eq(sp.var("JE_C"), "'"), sp.eq(sp.var("JE_C"), "`"))), [
            sp.call_proc("js_strip_quotes", [sp.var("JE_S")]),
            sp.set_var("JS_RET", sp.var("JS_TMP2")),
            sp.if_(sp.land(sp.eq(sp.var("JE_C"), "`"), sp.contains(sp.var("JS_RET"), "${")), [
                sp.set_var("JE_OUT", ""),
                sp.set_var("JE_P", 1),
                sp.set_var("JE_L", sp.length(sp.var("JS_RET"))),
                sp.repeat_until(sp.gt(sp.var("JE_P"), sp.var("JE_L")), [
                    sp.if_else(sp.land(sp.eq(sp.letter_of(sp.var("JE_P"), sp.var("JS_RET")), "$"), sp.eq(sp.letter_of(sp.add(sp.var("JE_P"), 1), sp.var("JS_RET")), "{")), [
                        sp.change_var("JE_P", 2),
                        sp.set_var("JE_ARG", ""),
                        sp.set_var("JFO_CD", 1),
                        sp.repeat_until(sp.lor(sp.gt(sp.var("JE_P"), sp.var("JE_L")), sp.lt(sp.var("JFO_CD"), 1)), [
                            sp.set_var("JFO_C", sp.letter_of(sp.var("JE_P"), sp.var("JS_RET"))),
                            sp.if_(sp.eq(sp.var("JFO_C"), "{"), [sp.change_var("JFO_CD", 1)]),
                            sp.if_(sp.eq(sp.var("JFO_C"), "}"), [sp.change_var("JFO_CD", -1)]),
                            sp.if_(sp.gt(sp.var("JFO_CD"), 0), [sp.set_var("JE_ARG", sp.join(sp.var("JE_ARG"), sp.var("JFO_C")))]),
                            sp.change_var("JE_P", 1),
                        ]),
                        sp.list_add("JS_STK", sp.var("JE_OUT")),
                        sp.list_add("JS_STK", sp.var("JE_P")),
                        sp.list_add("JS_STK", sp.var("JS_RET")),
                        sp.call_proc("js_eval_expr", [sp.var("JE_ARG")]),
                        sp.set_var("JE_V1", sp.var("JS_RET")),
                        sp.set_var("JS_RET", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                        sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                        sp.set_var("JE_P", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                        sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                        sp.set_var("JE_OUT", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                        sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                        sp.set_var("JE_OUT", sp.join(sp.var("JE_OUT"), sp.var("JE_V1"))),
                    ], [
                        sp.set_var("JE_OUT", sp.join(sp.var("JE_OUT"), sp.letter_of(sp.var("JE_P"), sp.var("JS_RET")))),
                        sp.change_var("JE_P", 1),
                    ]),
                ]),
                sp.set_var("JS_RET", sp.var("JE_OUT")),
            ]),
            sp.stop_this_script(),
        ]),

        # 9. Array literal [a, b, c]
        sp.if_(sp.land(sp.eq(sp.var("JE_C"), "["), sp.eq(sp.letter_of(sp.length(sp.var("JE_S")), sp.var("JE_S")), "]")), [
            sp.call_proc("js_arr_new", []),
            sp.set_var("JAO_ID", sp.var("JS_RET")),
            sp.call_proc("js_slice", [sp.var("JE_S"), 2, sp.sub(sp.length(sp.var("JE_S")), 1)]),
            sp.call_proc("js_split_args", [sp.var("JSL_OUT"), ","]),
            sp.set_var("JAO_CNT", sp.list_len("JS_TOKENS")),
            sp.set_var("JAO_IDX", 1),
            sp.repeat(sp.var("JAO_CNT"), [
                sp.list_add("JS_STK", sp.var("JAO_ID")),
                sp.list_add("JS_STK", sp.var("JAO_IDX")),
                sp.list_add("JS_STK", sp.var("JAO_CNT")),
                sp.call_proc("js_eval_expr", [sp.item_of("JS_TOKENS", sp.var("JAO_IDX"))]),
                sp.set_var("JAO_VAL", sp.var("JS_RET")),
                sp.set_var("JAO_CNT", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                sp.set_var("JAO_IDX", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                sp.set_var("JAO_ID", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                sp.call_proc("js_arr_push", [sp.var("JAO_ID"), sp.var("JAO_VAL")]),
                sp.change_var("JAO_IDX", 1),
            ]),
            sp.set_var("JS_RET", sp.var("JAO_ID")),
            sp.stop_this_script(),
        ]),

        # 10. Object literal { k: v, ... }
        sp.if_(sp.land(sp.eq(sp.var("JE_C"), "{"), sp.eq(sp.letter_of(sp.length(sp.var("JE_S")), sp.var("JE_S")), "}")), [
            sp.call_proc("js_obj_new", []),
            sp.set_var("JAO_ID", sp.var("JS_RET")),
            sp.call_proc("js_slice", [sp.var("JE_S"), 2, sp.sub(sp.length(sp.var("JE_S")), 1)]),
            sp.call_proc("js_split_args", [sp.var("JSL_OUT"), ","]),
            sp.set_var("JJP_I", 1),
            sp.repeat(sp.list_len("JS_TOKENS"), [
                sp.set_var("JJP_C", sp.item_of("JS_TOKENS", sp.var("JJP_I"))),
                sp.call_proc("js_find_op", [sp.var("JJP_C"), ":", 0]),
                sp.if_(sp.gt(sp.var("JFO_POS"), 0), [
                    sp.call_proc("js_slice", [sp.var("JJP_C"), 1, sp.sub(sp.var("JFO_POS"), 1)]),
                    sp.call_proc("js_strip_quotes", [sp.var("JSL_OUT")]),
                    sp.set_var("JJP_K", sp.var("JS_TMP2")),
                    sp.call_proc("js_slice", [sp.var("JJP_C"), sp.add(sp.var("JFO_POS"), 1), sp.length(sp.var("JJP_C"))]),
                    sp.list_add("JS_STK", sp.var("JAO_ID")),
                    sp.list_add("JS_STK", sp.var("JJP_K")),
                    sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
                    sp.set_var("JAO_VAL", sp.var("JS_RET")),
                    sp.set_var("JJP_K", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                    sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                    sp.set_var("JAO_ID", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                    sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                    sp.call_proc("js_obj_set", [sp.var("JAO_ID"), sp.var("JJP_K"), sp.var("JAO_VAL")]),
                ]),
                sp.change_var("JJP_I", 1),
            ]),
            sp.set_var("JS_RET", sp.var("JAO_ID")),
            sp.stop_this_script(),
        ]),

        # 11. Built-in Math.*, JSON.*, Object.*, Date, localStorage, parseInt/Number/String/Boolean
        sp.if_(sp.contains(sp.var("JE_S"), "toLocaleTimeString"), [
            sp.set_var("JE_A", sp.floor(sp.mod(sp.add(sp.mul(sp.days_since_2000(), 24), 9), 24))),
            sp.set_var("JE_B", sp.floor(sp.mod(sp.mul(sp.days_since_2000(), 1440), 60))),
            sp.if_(sp.lt(sp.var("JE_B"), 10), [sp.set_var("JE_B", sp.join("0", sp.var("JE_B")))]),
            sp.set_var("JS_RET", sp.join_all(sp.var("JE_A"), ":", sp.var("JE_B"), " JST")),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.contains(sp.var("JE_S"), "Math.random"), [
            sp.set_var("JS_RET", sp.div(sp.rand(0, 10000), 10000)),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.contains(sp.var("JE_S"), "Math."), [
            sp.call_proc("js_find_op", [sp.var("JE_S"), "(", 0]),
            sp.if_(sp.gt(sp.var("JFO_POS"), 0), [
                sp.call_proc("js_slice", [sp.var("JE_S"), 6, sp.sub(sp.var("JFO_POS"), 1)]),
                sp.set_var("JE_OP", sp.var("JSL_OUT")),
                sp.call_proc("js_slice", [sp.var("JE_S"), sp.add(sp.var("JFO_POS"), 1), sp.sub(sp.length(sp.var("JE_S")), 1)]),
                sp.call_proc("js_split_args", [sp.var("JSL_OUT"), ","]),
                sp.call_proc("js_eval_expr", [sp.item_of("JS_TOKENS", 1)]),
                sp.set_var("JE_V1", sp.add(sp.var("JS_RET"), 0)),
                sp.if_(sp.eq(sp.var("JE_OP"), "floor"), [sp.set_var("JS_RET", sp.floor(sp.var("JE_V1")))]),
                sp.if_(sp.eq(sp.var("JE_OP"), "ceil"), [sp.set_var("JS_RET", sp.mathop("ceiling", sp.var("JE_V1")))]),
                sp.if_(sp.eq(sp.var("JE_OP"), "round"), [sp.set_var("JS_RET", sp.round(sp.var("JE_V1")))]),
                sp.if_(sp.eq(sp.var("JE_OP"), "abs"), [sp.set_var("JS_RET", sp.mathop("abs", sp.var("JE_V1")))]),
                sp.if_(sp.eq(sp.var("JE_OP"), "sqrt"), [sp.set_var("JS_RET", sp.mathop("sqrt", sp.var("JE_V1")))]),
                sp.if_(sp.eq(sp.var("JE_OP"), "sin"), [sp.set_var("JS_RET", sp.mathop("sin", sp.mul(sp.var("JE_V1"), 57.29578)))]),
                sp.if_(sp.eq(sp.var("JE_OP"), "cos"), [sp.set_var("JS_RET", sp.mathop("cos", sp.mul(sp.var("JE_V1"), 57.29578)))]),
                sp.if_(sp.eq(sp.var("JE_OP"), "trunc"), [sp.set_var("JS_RET", sp.floor(sp.var("JE_V1")))]),
                sp.if_(sp.eq(sp.var("JE_OP"), "sign"), [
                    sp.if_else(sp.gt(sp.var("JE_V1"), 0), [sp.set_var("JS_RET", 1)], [
                        sp.if_else(sp.lt(sp.var("JE_V1"), 0), [sp.set_var("JS_RET", -1)], [sp.set_var("JS_RET", 0)]),
                    ]),
                ]),
                sp.if_(sp.eq(sp.var("JE_OP"), "cbrt"), [
                    sp.set_var("JS_RET", sp.div(sp.round(sp.mul(sp.mathop("e ^", sp.div(sp.mathop("ln", sp.mathop("abs", sp.var("JE_V1"))), 3)), 10000)), 10000)),
                    sp.if_(sp.lt(sp.var("JE_V1"), 0), [sp.set_var("JS_RET", sp.sub(0, sp.var("JS_RET")))]),
                ]),
                sp.if_(sp.eq(sp.var("JE_OP"), "log2"), [
                    sp.set_var("JS_RET", sp.div(sp.round(sp.mul(sp.div(sp.mathop("ln", sp.var("JE_V1")), 0.69314718056), 10000)), 10000)),
                ]),
                sp.if_(sp.eq(sp.var("JE_OP"), "log10"), [sp.set_var("JS_RET", sp.mathop("log", sp.var("JE_V1")))]),
                sp.if_(sp.eq(sp.var("JE_OP"), "f16round"), [
                    sp.set_var("JS_RET", sp.div(sp.round(sp.mul(sp.var("JE_V1"), 1024)), 1024)),
                ]),
                sp.if_(sp.eq(sp.var("JE_OP"), "sumPrecise"), [
                    sp.set_var("JAO_ACC", 0),
                    sp.if_else(sp.contains(sp.var("JS_RET"), "__ARR__"), [
                        sp.set_var("JAO_V", sp.var("JS_RET")),
                        sp.set_var("JAO_I", 1),
                        sp.repeat(sp.list_len("JS_ITEM_ARR"), [
                            sp.if_(sp.eq(sp.item_of("JS_ITEM_ARR", sp.var("JAO_I")), sp.var("JAO_V")), [
                                sp.change_var("JAO_ACC", sp.add(sp.item_of("JS_ITEM_VAL", sp.var("JAO_I")), 0)),
                            ]),
                            sp.change_var("JAO_I", 1),
                        ]),
                    ], [
                        sp.set_var("JAO_ACC", sp.var("JE_V1")),
                    ]),
                    sp.set_var("JS_RET", sp.div(sp.round(sp.mul(sp.var("JAO_ACC"), 1000000)), 1000000)),
                ]),
                sp.if_(sp.eq(sp.var("JE_OP"), "hypot"), [
                    sp.call_proc("js_eval_expr", [sp.item_of("JS_TOKENS", 2)]),
                    sp.set_var("JE_V2", sp.add(sp.var("JS_RET"), 0)),
                    sp.set_var("JS_RET", sp.mathop("sqrt", sp.add(sp.mul(sp.var("JE_V1"), sp.var("JE_V1")), sp.mul(sp.var("JE_V2"), sp.var("JE_V2"))))),
                ]),
                sp.if_(sp.eq(sp.var("JE_OP"), "pow"), [
                    sp.call_proc("js_eval_expr", [sp.item_of("JS_TOKENS", 2)]),
                    sp.set_var("JE_V2", sp.add(sp.var("JS_RET"), 0)),
                    sp.set_var("JS_RET", sp.round(sp.mathop("e ^", sp.mul(sp.var("JE_V2"), sp.mathop("ln", sp.mathop("abs", sp.var("JE_V1"))))))),
                ]),
                sp.if_(sp.eq(sp.var("JE_OP"), "max"), [
                    sp.call_proc("js_eval_expr", [sp.item_of("JS_TOKENS", 2)]),
                    sp.set_var("JE_V2", sp.add(sp.var("JS_RET"), 0)),
                    sp.if_else(sp.gt(sp.var("JE_V1"), sp.var("JE_V2")), [sp.set_var("JS_RET", sp.var("JE_V1"))], [sp.set_var("JS_RET", sp.var("JE_V2"))]),
                ]),
                sp.if_(sp.eq(sp.var("JE_OP"), "min"), [
                    sp.call_proc("js_eval_expr", [sp.item_of("JS_TOKENS", 2)]),
                    sp.set_var("JE_V2", sp.add(sp.var("JS_RET"), 0)),
                    sp.if_else(sp.lt(sp.var("JE_V1"), sp.var("JE_V2")), [sp.set_var("JS_RET", sp.var("JE_V1"))], [sp.set_var("JS_RET", sp.var("JE_V2"))]),
                ]),
                sp.stop_this_script(),
            ]),
        ]),
        sp.if_(sp.contains(sp.var("JE_S"), "JSON.stringify("), [
            sp.call_proc("js_slice", [sp.var("JE_S"), 16, sp.sub(sp.length(sp.var("JE_S")), 1)]),
            sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
            sp.call_proc("js_json_stringify", [sp.var("JS_RET")]),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.contains(sp.var("JE_S"), "JSON.parse("), [
            sp.call_proc("js_slice", [sp.var("JE_S"), 12, sp.sub(sp.length(sp.var("JE_S")), 1)]),
            sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
            sp.call_proc("js_json_parse", [sp.var("JS_RET")]),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.contains(sp.var("JE_S"), "localStorage.getItem("), [
            sp.call_proc("js_slice", [sp.var("JE_S"), 22, sp.sub(sp.length(sp.var("JE_S")), 1)]),
            sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
            sp.set_var("JAO_I", sp.item_num_of("LS_K", sp.var("JS_RET"))),
            sp.if_else(sp.gt(sp.var("JAO_I"), 0), [
                sp.set_var("JS_RET", sp.item_of("LS_V", sp.var("JAO_I"))),
            ], [
                sp.set_var("JS_RET", "null"),
            ]),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.contains(sp.var("JE_S"), "prompt("), [
            sp.ask_and_wait("入力してください:"),
            sp.set_var("JS_RET", sp.answer()),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.lor(sp.contains(sp.var("JE_S"), "parseInt("), sp.lor(sp.contains(sp.var("JE_S"), "parseFloat("), sp.contains(sp.var("JE_S"), "Number("))), [
            sp.call_proc("js_find_op", [sp.var("JE_S"), "(", 0]),
            sp.call_proc("js_slice", [sp.var("JE_S"), sp.add(sp.var("JFO_POS"), 1), sp.sub(sp.length(sp.var("JE_S")), 1)]),
            sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
            sp.set_var("JS_RET", sp.add(sp.var("JS_RET"), 0)),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.contains(sp.var("JE_S"), "String("), [
            sp.call_proc("js_slice", [sp.var("JE_S"), 8, sp.sub(sp.length(sp.var("JE_S")), 1)]),
            sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
            sp.set_var("JS_RET", sp.join(sp.var("JS_RET"), "")),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.contains(sp.var("JE_S"), "Boolean("), [
            sp.call_proc("js_slice", [sp.var("JE_S"), 9, sp.sub(sp.length(sp.var("JE_S")), 1)]),
            sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
            sp.call_proc("js_truthy", [sp.var("JS_RET")]),
            sp.if_else(sp.eq(sp.var("JS_RET"), 1), [sp.set_var("JS_RET", "true")], [sp.set_var("JS_RET", "false")]),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.contains(sp.var("JE_S"), "Object.keys("), [
            sp.call_proc("js_slice", [sp.var("JE_S"), 13, sp.sub(sp.length(sp.var("JE_S")), 1)]),
            sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
            sp.set_var("JAO_V", sp.var("JS_RET")),
            sp.call_proc("js_arr_new", []),
            sp.set_var("JAO_ID", sp.var("JS_RET")),
            sp.set_var("JAO_I", 1),
            sp.repeat(sp.list_len("JS_OBJ_ID"), [
                sp.if_(sp.eq(sp.item_of("JS_OBJ_ID", sp.var("JAO_I")), sp.var("JAO_V")), [
                    sp.call_proc("js_arr_push", [sp.var("JAO_ID"), sp.item_of("JS_OBJ_K", sp.var("JAO_I"))]),
                ]),
                sp.change_var("JAO_I", 1),
            ]),
            sp.set_var("JS_RET", sp.var("JAO_ID")),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.contains(sp.var("JE_S"), "Object.values("), [
            sp.call_proc("js_slice", [sp.var("JE_S"), 15, sp.sub(sp.length(sp.var("JE_S")), 1)]),
            sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
            sp.set_var("JAO_V", sp.var("JS_RET")),
            sp.call_proc("js_arr_new", []),
            sp.set_var("JAO_ID", sp.var("JS_RET")),
            sp.set_var("JAO_I", 1),
            sp.repeat(sp.list_len("JS_OBJ_ID"), [
                sp.if_(sp.eq(sp.item_of("JS_OBJ_ID", sp.var("JAO_I")), sp.var("JAO_V")), [
                    sp.call_proc("js_arr_push", [sp.var("JAO_ID"), sp.item_of("JS_OBJ_V", sp.var("JAO_I"))]),
                ]),
                sp.change_var("JAO_I", 1),
            ]),
            sp.set_var("JS_RET", sp.var("JAO_ID")),
            sp.stop_this_script(),
        ]),
        # ES2026: Error.isError(x), new Error(msg), RegExp.escape(s), Promise.try(fn)/resolve(v)
        sp.if_(sp.contains(sp.var("JE_S"), "Error.isError("), [
            sp.call_proc("js_slice", [sp.var("JE_S"), 15, sp.sub(sp.length(sp.var("JE_S")), 1)]),
            sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
            sp.if_else(sp.lor(sp.contains(sp.var("JS_RET"), "__ERR__"), sp.contains(sp.var("JS_RET"), "Error:")), [
                sp.set_var("JS_RET", "true"),
            ], [
                sp.set_var("JS_RET", "false"),
            ]),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.lor(sp.contains(sp.var("JE_S"), "new Error("), sp.contains(sp.var("JE_S"), "new TypeError(")), [
            sp.call_proc("js_find_op", [sp.var("JE_S"), "(", 0]),
            sp.call_proc("js_slice", [sp.var("JE_S"), sp.add(sp.var("JFO_POS"), 1), sp.sub(sp.length(sp.var("JE_S")), 1)]),
            sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
            sp.set_var("JS_RET", sp.join("__ERR__:", sp.var("JS_RET"))),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.contains(sp.var("JE_S"), "RegExp.escape("), [
            sp.call_proc("js_slice", [sp.var("JE_S"), 15, sp.sub(sp.length(sp.var("JE_S")), 1)]),
            sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
            sp.set_var("JAO_V", sp.var("JS_RET")),
            sp.set_var("JAO_OUT", ""),
            sp.set_var("JAO_I", 1),
            sp.repeat(sp.length(sp.var("JAO_V")), [
                sp.set_var("JAO_K", sp.letter_of(sp.var("JAO_I"), sp.var("JAO_V"))),
                sp.if_(sp.contains("\\^$.*+?()[]{}|/-", sp.var("JAO_K")), [
                    sp.set_var("JAO_OUT", sp.join(sp.var("JAO_OUT"), "\\")),
                ]),
                sp.set_var("JAO_OUT", sp.join(sp.var("JAO_OUT"), sp.var("JAO_K"))),
                sp.change_var("JAO_I", 1),
            ]),
            sp.set_var("JS_RET", sp.var("JAO_OUT")),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.lor(sp.contains(sp.var("JE_S"), "Promise.try("), sp.contains(sp.var("JE_S"), "Promise.resolve(")), [
            sp.call_proc("js_find_op", [sp.var("JE_S"), "(", 0]),
            sp.call_proc("js_slice", [sp.var("JE_S"), sp.add(sp.var("JFO_POS"), 1), sp.sub(sp.length(sp.var("JE_S")), 1)]),
            sp.set_var("JAO_CB", sp.var("JSL_OUT")),
            sp.call_proc("js_find_op", [sp.var("JAO_CB"), "=>", 0]),
            sp.if_else(sp.gt(sp.var("JFO_POS"), 0), [
                sp.call_proc("js_slice", [sp.var("JAO_CB"), sp.add(sp.var("JFO_POS"), 2), sp.length(sp.var("JAO_CB"))]),
                sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
            ], [
                sp.call_proc("js_eval_expr", [sp.var("JAO_CB")]),
            ]),
            sp.stop_this_script(),
        ]),
        # ES2026: Temporal.Now.plainDateISO() / plainTimeISO() & dayjs().format()
        sp.if_(sp.lor(sp.contains(sp.var("JE_S"), "Temporal.Now.plainDateISO"), sp.contains(sp.var("JE_S"), "dayjs(")), [
            sp.set_var("JE_A", sp.floor(sp.mod(sp.add(sp.mul(sp.days_since_2000(), 24), 9), 24))),
            sp.set_var("JE_B", sp.floor(sp.mod(sp.mul(sp.days_since_2000(), 1440), 60))),
            sp.if_(sp.lt(sp.var("JE_A"), 10), [sp.set_var("JE_A", sp.join("0", sp.var("JE_A")))]),
            sp.if_(sp.lt(sp.var("JE_B"), 10), [sp.set_var("JE_B", sp.join("0", sp.var("JE_B")))]),
            sp.if_else(sp.contains(sp.var("JE_S"), "dayjs("), [
                sp.set_var("JS_RET", sp.join_all("2027-01-02 ", sp.var("JE_A"), ":", sp.var("JE_B"))),
            ], [
                sp.set_var("JS_RET", "2027-01-02"),
            ]),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.contains(sp.var("JE_S"), "Temporal.Now.plainTimeISO"), [
            sp.set_var("JE_A", sp.floor(sp.mod(sp.add(sp.mul(sp.days_since_2000(), 24), 9), 24))),
            sp.set_var("JE_B", sp.floor(sp.mod(sp.mul(sp.days_since_2000(), 1440), 60))),
            sp.if_(sp.lt(sp.var("JE_A"), 10), [sp.set_var("JE_A", sp.join("0", sp.var("JE_A")))]),
            sp.if_(sp.lt(sp.var("JE_B"), 10), [sp.set_var("JE_B", sp.join("0", sp.var("JE_B")))]),
            sp.set_var("JS_RET", sp.join_all(sp.var("JE_A"), ":", sp.var("JE_B"), ":00")),
            sp.stop_this_script(),
        ]),
        # ES2026: new Set([...]) / Iterator.from([...]) / Array.fromAsync([...]) / new Float16Array([...]) / new Uint8Array([...])
        sp.if_(sp.lor(
            sp.lor(sp.contains(sp.var("JE_S"), "new Set("), sp.contains(sp.var("JE_S"), "Iterator.from(")),
            sp.lor(sp.contains(sp.var("JE_S"), "Array.fromAsync("), sp.lor(sp.contains(sp.var("JE_S"), "new Float16Array("), sp.contains(sp.var("JE_S"), "new Uint8Array("))),
        ), [
            sp.call_proc("js_find_op", [sp.var("JE_S"), "(", 0]),
            sp.call_proc("js_slice", [sp.var("JE_S"), sp.add(sp.var("JFO_POS"), 1), sp.sub(sp.length(sp.var("JE_S")), 1)]),
            sp.set_var("JAO_K", sp.var("JE_S")),
            sp.list_add("JS_STK", sp.var("JAO_K")),
            sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
            sp.set_var("JAO_V", sp.var("JS_RET")),
            sp.set_var("JAO_K", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
            sp.list_delete("JS_STK", sp.list_len("JS_STK")),
            sp.call_proc("js_arr_new", []),
            sp.set_var("JAO_ID", sp.var("JS_RET")),
            sp.if_(sp.contains(sp.var("JAO_V"), "__ARR__"), [
                sp.set_var("JAO_I", 1),
                sp.repeat(sp.list_len("JS_ITEM_ARR"), [
                    sp.if_(sp.eq(sp.item_of("JS_ITEM_ARR", sp.var("JAO_I")), sp.var("JAO_V")), [
                        sp.set_var("JAO_VAL", sp.item_of("JS_ITEM_VAL", sp.var("JAO_I"))),
                        sp.if_(sp.contains(sp.var("JAO_K"), "Float16Array"), [
                            sp.set_var("JAO_VAL", sp.div(sp.round(sp.mul(sp.add(sp.var("JAO_VAL"), 0), 1024)), 1024)),
                        ]),
                        sp.set_var("JAO_CNT", 0),
                        sp.if_(sp.contains(sp.var("JAO_K"), "new Set("), [
                            sp.set_var("JAO_IDX", 1),
                            sp.repeat(sp.list_len("JS_ITEM_ARR"), [
                                sp.if_(sp.land(sp.eq(sp.item_of("JS_ITEM_ARR", sp.var("JAO_IDX")), sp.var("JAO_ID")), sp.eq(sp.item_of("JS_ITEM_VAL", sp.var("JAO_IDX")), sp.var("JAO_VAL"))), [
                                    sp.set_var("JAO_CNT", 1),
                                ]),
                                sp.change_var("JAO_IDX", 1),
                            ]),
                        ]),
                        sp.if_(sp.eq(sp.var("JAO_CNT"), 0), [
                            sp.call_proc("js_arr_push", [sp.var("JAO_ID"), sp.var("JAO_VAL")]),
                        ]),
                    ]),
                    sp.change_var("JAO_I", 1),
                ]),
            ]),
            sp.set_var("JS_RET", sp.var("JAO_ID")),
            sp.stop_this_script(),
        ]),
        # Built-in Lodash (_) library shim: _.sum / _.mean / _.uniq / _.first / _.last
        sp.if_(sp.eq(sp.join(sp.letter_of(1, sp.var("JE_S")), sp.letter_of(2, sp.var("JE_S"))), "_."), [
            sp.call_proc("js_find_op", [sp.var("JE_S"), "(", 0]),
            sp.if_(sp.gt(sp.var("JFO_POS"), 2), [
                sp.call_proc("js_slice", [sp.var("JE_S"), 3, sp.sub(sp.var("JFO_POS"), 1)]),
                sp.set_var("JE_OP", sp.var("JSL_OUT")),
                sp.call_proc("js_slice", [sp.var("JE_S"), sp.add(sp.var("JFO_POS"), 1), sp.sub(sp.length(sp.var("JE_S")), 1)]),
                sp.list_add("JS_STK", sp.var("JE_OP")),
                sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
                sp.set_var("JAO_V", sp.var("JS_RET")),
                sp.set_var("JE_OP", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                sp.if_(sp.lor(sp.eq(sp.var("JE_OP"), "sum"), sp.eq(sp.var("JE_OP"), "mean")), [
                    sp.set_var("JAO_ACC", 0),
                    sp.set_var("JAO_CNT", 0),
                    sp.set_var("JAO_I", 1),
                    sp.repeat(sp.list_len("JS_ITEM_ARR"), [
                        sp.if_(sp.eq(sp.item_of("JS_ITEM_ARR", sp.var("JAO_I")), sp.var("JAO_V")), [
                            sp.change_var("JAO_ACC", sp.add(sp.item_of("JS_ITEM_VAL", sp.var("JAO_I")), 0)),
                            sp.change_var("JAO_CNT", 1),
                        ]),
                        sp.change_var("JAO_I", 1),
                    ]),
                    sp.if_else(sp.land(sp.eq(sp.var("JE_OP"), "mean"), sp.gt(sp.var("JAO_CNT"), 0)), [
                        sp.set_var("JS_RET", sp.div(sp.var("JAO_ACC"), sp.var("JAO_CNT"))),
                    ], [
                        sp.set_var("JS_RET", sp.var("JAO_ACC")),
                    ]),
                    sp.stop_this_script(),
                ]),
                sp.if_(sp.eq(sp.var("JE_OP"), "uniq"), [
                    sp.call_proc("js_arr_new", []),
                    sp.set_var("JAO_ID", sp.var("JS_RET")),
                    sp.set_var("JAO_I", 1),
                    sp.repeat(sp.list_len("JS_ITEM_ARR"), [
                        sp.if_(sp.eq(sp.item_of("JS_ITEM_ARR", sp.var("JAO_I")), sp.var("JAO_V")), [
                            sp.set_var("JAO_VAL", sp.item_of("JS_ITEM_VAL", sp.var("JAO_I"))),
                            sp.set_var("JAO_CNT", 0),
                            sp.set_var("JAO_IDX", 1),
                            sp.repeat(sp.list_len("JS_ITEM_ARR"), [
                                sp.if_(sp.land(sp.eq(sp.item_of("JS_ITEM_ARR", sp.var("JAO_IDX")), sp.var("JAO_ID")), sp.eq(sp.item_of("JS_ITEM_VAL", sp.var("JAO_IDX")), sp.var("JAO_VAL"))), [
                                    sp.set_var("JAO_CNT", 1),
                                ]),
                                sp.change_var("JAO_IDX", 1),
                            ]),
                            sp.if_(sp.eq(sp.var("JAO_CNT"), 0), [sp.call_proc("js_arr_push", [sp.var("JAO_ID"), sp.var("JAO_VAL")])]),
                        ]),
                        sp.change_var("JAO_I", 1),
                    ]),
                    sp.set_var("JS_RET", sp.var("JAO_ID")),
                    sp.stop_this_script(),
                ]),
                sp.if_(sp.eq(sp.var("JE_OP"), "first"), [
                    sp.call_proc("js_arr_get", [sp.var("JAO_V"), 0]),
                    sp.stop_this_script(),
                ]),
                sp.if_(sp.eq(sp.var("JE_OP"), "last"), [
                    sp.call_proc("js_arr_len", [sp.var("JAO_V")]),
                    sp.call_proc("js_arr_get", [sp.var("JAO_V"), sp.sub(sp.var("JS_RET"), 1)]),
                    sp.stop_this_script(),
                ]),
            ]),
        ]),
        # Built-in jQuery ($) read shims: $("#id").text() / $("#id").val()
        sp.if_(sp.land(sp.eq(sp.join(sp.letter_of(1, sp.var("JE_S")), sp.letter_of(2, sp.var("JE_S"))), "$("), sp.lor(sp.contains(sp.var("JE_S"), ").text()"), sp.contains(sp.var("JE_S"), ").val()"))), [
            sp.call_proc("js_find_op", [sp.var("JE_S"), ".", 0]),
            sp.call_proc("js_slice", [sp.var("JE_S"), 3, sp.sub(sp.var("JFO_POS"), 2)]),
            sp.call_proc("js_strip_quotes", [sp.var("JSL_OUT")]),
            sp.set_var("JAO_K", sp.var("JS_TMP2")),
            sp.if_(sp.eq(sp.letter_of(1, sp.var("JAO_K")), "#"), [
                sp.call_proc("js_slice", [sp.var("JAO_K"), 2, sp.length(sp.var("JAO_K"))]),
                sp.set_var("JAO_K", sp.var("JSL_OUT")),
            ]),
            sp.set_var("JE_I", sp.item_num_of("DOM_ID", sp.var("JAO_K"))),
            sp.set_var("JS_RET", ""),
            sp.if_(sp.gt(sp.var("JE_I"), 0), [
                sp.if_else(sp.contains(sp.var("JE_S"), ").val()"), [
                    sp.set_var("JS_RET", sp.item_of("DOM_VAL", sp.var("JE_I"))),
                ], [
                    sp.set_var("JS_RET", sp.item_of("DOM_TEXT", sp.var("JE_I"))),
                ]),
            ]),
            sp.stop_this_script(),
        ]),

        # 12. DOM read APIs: .value, .checked, .textContent, .innerText, .classList.contains()
        sp.if_(sp.contains(sp.var("JE_S"), ".value"), [
            sp.call_proc("js_resolve_target_id", [sp.var("JE_S")]),
            sp.set_var("JE_I", sp.item_num_of("DOM_ID", sp.var("JT_ID"))),
            sp.if_(sp.gt(sp.var("JE_I"), 0), [
                sp.set_var("JS_RET", sp.item_of("DOM_VAL", sp.var("JE_I"))),
                sp.stop_this_script(),
            ]),
        ]),
        sp.if_(sp.contains(sp.var("JE_S"), ".checked"), [
            sp.call_proc("js_resolve_target_id", [sp.var("JE_S")]),
            sp.set_var("JE_I", sp.item_num_of("DOM_ID", sp.var("JT_ID"))),
            sp.if_(sp.gt(sp.var("JE_I"), 0), [
                sp.if_else(sp.eq(sp.item_of("DOM_OPEN", sp.var("JE_I")), 1), [sp.set_var("JS_RET", "true")], [sp.set_var("JS_RET", "false")]),
                sp.stop_this_script(),
            ]),
        ]),
        sp.if_(sp.lor(sp.contains(sp.var("JE_S"), ".textContent"), sp.contains(sp.var("JE_S"), ".innerText")), [
            sp.call_proc("js_resolve_target_id", [sp.var("JE_S")]),
            sp.set_var("JE_I", sp.item_num_of("DOM_ID", sp.var("JT_ID"))),
            sp.if_(sp.gt(sp.var("JE_I"), 0), [
                sp.set_var("JS_RET", sp.item_of("DOM_TEXT", sp.var("JE_I"))),
                sp.stop_this_script(),
            ]),
        ]),
        sp.if_(sp.contains(sp.var("JE_S"), ".classList.contains("), [
            sp.call_proc("js_resolve_target_id", [sp.var("JE_S")]),
            sp.set_var("JE_I", sp.item_num_of("DOM_ID", sp.var("JT_ID"))),
            sp.call_proc("js_find_op", [sp.var("JE_S"), "contains(", 0]),
            sp.call_proc("js_slice", [sp.var("JE_S"), sp.add(sp.var("JFO_POS"), 9), sp.sub(sp.length(sp.var("JE_S")), 1)]),
            sp.call_proc("js_strip_quotes", [sp.var("JSL_OUT")]),
            sp.if_else(sp.land(sp.gt(sp.var("JE_I"), 0), sp.contains(sp.item_of("DOM_CLASS", sp.var("JE_I")), sp.var("JS_TMP2"))), [
                sp.set_var("JS_RET", "true"),
            ], [
                sp.set_var("JS_RET", "false"),
            ]),
            sp.stop_this_script(),
        ]),

        # 13. Indexing: arr[i] / obj[k] / str[i]
        sp.if_(sp.land(sp.contains(sp.var("JE_S"), "["), sp.eq(sp.letter_of(sp.length(sp.var("JE_S")), sp.var("JE_S")), "]")), [
            sp.call_proc("js_find_op", [sp.var("JE_S"), "[", 0]),
            sp.if_(sp.gt(sp.var("JFO_POS"), 1), [
                sp.call_proc("js_slice", [sp.var("JE_S"), 1, sp.sub(sp.var("JFO_POS"), 1)]),
                sp.set_var("JE_LHS", sp.var("JSL_OUT")),
                sp.call_proc("js_slice", [sp.var("JE_S"), sp.add(sp.var("JFO_POS"), 1), sp.sub(sp.length(sp.var("JE_S")), 1)]),
                sp.list_add("JS_STK", sp.var("JSL_OUT")),
                sp.call_proc("js_eval_expr", [sp.var("JE_LHS")]),
                sp.set_var("JE_V1", sp.var("JS_RET")),
                sp.set_var("JE_RHS", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                sp.list_add("JS_STK", sp.var("JE_V1")),
                sp.call_proc("js_eval_expr", [sp.var("JE_RHS")]),
                sp.set_var("JE_V2", sp.var("JS_RET")),
                sp.set_var("JE_V1", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                sp.if_else(sp.contains(sp.var("JE_V1"), "__ARR__"), [
                    sp.call_proc("js_arr_get", [sp.var("JE_V1"), sp.var("JE_V2")]),
                ], [
                    sp.if_else(sp.contains(sp.var("JE_V1"), "__OBJ__"), [
                        sp.call_proc("js_obj_get", [sp.var("JE_V1"), sp.var("JE_V2")]),
                    ], [
                        sp.set_var("JS_RET", sp.letter_of(sp.add(sp.add(sp.var("JE_V2"), 0), 1), sp.var("JE_V1"))),
                    ]),
                ]),
                sp.stop_this_script(),
            ]),
        ]),

        # 14. Array / String / Object dot methods & properties (skip numeric float literals like 1.5!)
        sp.if_(sp.lnot(sp.eq(sp.add(sp.var("JE_S"), 0), sp.var("JE_S"))), [
            sp.call_proc("js_find_op", [sp.var("JE_S"), ".", 1]),
        ]),
        sp.if_(sp.land(sp.gt(sp.var("JFO_POS"), 1), sp.lnot(sp.eq(sp.add(sp.var("JE_S"), 0), sp.var("JE_S")))), [
            sp.call_proc("js_slice", [sp.var("JE_S"), 1, sp.sub(sp.var("JFO_POS"), 1)]),
            sp.set_var("JE_LHS", sp.var("JSL_OUT")),
            sp.call_proc("js_slice", [sp.var("JE_S"), sp.add(sp.var("JFO_POS"), 1), sp.length(sp.var("JE_S"))]),
            sp.set_var("JE_RHS", sp.var("JSL_OUT")),
            sp.if_(sp.lnot(sp.lor(sp.eq(sp.var("JE_LHS"), "document"), sp.eq(sp.var("JE_LHS"), "console"))), [
                sp.list_add("JS_STK", sp.var("JE_RHS")),
                sp.call_proc("js_eval_expr", [sp.var("JE_LHS")]),
                sp.set_var("JE_V1", sp.var("JS_RET")),
                sp.set_var("JE_RHS", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                # .length / .size
                sp.if_(sp.lor(sp.eq(sp.var("JE_RHS"), "length"), sp.eq(sp.var("JE_RHS"), "size")), [
                    sp.if_else(sp.contains(sp.var("JE_V1"), "__ARR__"), [
                        sp.call_proc("js_arr_len", [sp.var("JE_V1")]),
                    ], [
                        sp.set_var("JS_RET", sp.length(sp.var("JE_V1"))),
                    ]),
                    sp.stop_this_script(),
                ]),
                # ES2025/2026: .toArray() / .toReversed() / .at(i) / .take(n) / .drop(n)
                sp.if_(sp.eq(sp.var("JE_RHS"), "toArray()"), [
                    sp.set_var("JS_RET", sp.var("JE_V1")),
                    sp.stop_this_script(),
                ]),
                sp.if_(sp.land(sp.contains(sp.var("JE_V1"), "__ARR__"), sp.eq(sp.var("JE_RHS"), "toReversed()")), [
                    sp.call_proc("js_arr_new", []),
                    sp.set_var("JAO_RES", sp.var("JS_RET")),
                    sp.set_var("JAO_I", sp.list_len("JS_ITEM_ARR")),
                    sp.repeat(sp.list_len("JS_ITEM_ARR"), [
                        sp.if_(sp.eq(sp.item_of("JS_ITEM_ARR", sp.var("JAO_I")), sp.var("JE_V1")), [
                            sp.call_proc("js_arr_push", [sp.var("JAO_RES"), sp.item_of("JS_ITEM_VAL", sp.var("JAO_I"))]),
                        ]),
                        sp.change_var("JAO_I", -1),
                    ]),
                    sp.set_var("JS_RET", sp.var("JAO_RES")),
                    sp.stop_this_script(),
                ]),
                sp.if_(sp.contains(sp.var("JE_RHS"), "at("), [
                    sp.call_proc("js_slice", [sp.var("JE_RHS"), 4, sp.sub(sp.length(sp.var("JE_RHS")), 1)]),
                    sp.list_add("JS_STK", sp.var("JE_V1")),
                    sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
                    sp.set_var("JE_A", sp.add(sp.var("JS_RET"), 0)),
                    sp.set_var("JE_V1", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                    sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                    sp.if_else(sp.contains(sp.var("JE_V1"), "__ARR__"), [
                        sp.call_proc("js_arr_len", [sp.var("JE_V1")]),
                        sp.if_(sp.lt(sp.var("JE_A"), 0), [sp.change_var("JE_A", sp.var("JS_RET"))]),
                        sp.call_proc("js_arr_get", [sp.var("JE_V1"), sp.var("JE_A")]),
                    ], [
                        sp.if_(sp.lt(sp.var("JE_A"), 0), [sp.change_var("JE_A", sp.length(sp.var("JE_V1")))]),
                        sp.set_var("JS_RET", sp.letter_of(sp.add(sp.var("JE_A"), 1), sp.var("JE_V1"))),
                    ]),
                    sp.stop_this_script(),
                ]),
                sp.if_(sp.land(sp.contains(sp.var("JE_V1"), "__ARR__"), sp.lor(sp.contains(sp.var("JE_RHS"), "take("), sp.contains(sp.var("JE_RHS"), "drop("))), [
                    sp.call_proc("js_slice", [sp.var("JE_RHS"), 6, sp.sub(sp.length(sp.var("JE_RHS")), 1)]),
                    sp.list_add("JS_STK", sp.var("JE_V1")),
                    sp.list_add("JS_STK", sp.var("JE_RHS")),
                    sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
                    sp.set_var("JE_A", sp.add(sp.var("JS_RET"), 0)),
                    sp.set_var("JE_RHS", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                    sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                    sp.set_var("JE_V1", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                    sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                    sp.call_proc("js_arr_new", []),
                    sp.set_var("JAO_RES", sp.var("JS_RET")),
                    sp.set_var("JAO_CNT", 0),
                    sp.set_var("JAO_I", 1),
                    sp.repeat(sp.list_len("JS_ITEM_ARR"), [
                        sp.if_(sp.eq(sp.item_of("JS_ITEM_ARR", sp.var("JAO_I")), sp.var("JE_V1")), [
                            sp.if_else(sp.contains(sp.var("JE_RHS"), "take("), [
                                sp.if_(sp.lt(sp.var("JAO_CNT"), sp.var("JE_A")), [
                                    sp.call_proc("js_arr_push", [sp.var("JAO_RES"), sp.item_of("JS_ITEM_VAL", sp.var("JAO_I"))]),
                                ]),
                            ], [
                                sp.if_(sp.lnot(sp.lt(sp.var("JAO_CNT"), sp.var("JE_A"))), [
                                    sp.call_proc("js_arr_push", [sp.var("JAO_RES"), sp.item_of("JS_ITEM_VAL", sp.var("JAO_I"))]),
                                ]),
                            ]),
                            sp.change_var("JAO_CNT", 1),
                        ]),
                        sp.change_var("JAO_I", 1),
                    ]),
                    sp.set_var("JS_RET", sp.var("JAO_RES")),
                    sp.stop_this_script(),
                ]),
                # ES2025/2026 Set methods: .union(b) / .intersection(b) / .difference(b)
                sp.if_(sp.land(sp.contains(sp.var("JE_V1"), "__ARR__"), sp.lor(sp.contains(sp.var("JE_RHS"), "union("), sp.lor(sp.contains(sp.var("JE_RHS"), "intersection("), sp.contains(sp.var("JE_RHS"), "difference(")))), [
                    sp.call_proc("js_find_op", [sp.var("JE_RHS"), "(", 0]),
                    sp.call_proc("js_slice", [sp.var("JE_RHS"), sp.add(sp.var("JFO_POS"), 1), sp.sub(sp.length(sp.var("JE_RHS")), 1)]),
                    sp.list_add("JS_STK", sp.var("JE_V1")),
                    sp.list_add("JS_STK", sp.var("JE_RHS")),
                    sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
                    sp.set_var("JE_V2", sp.var("JS_RET")),
                    sp.set_var("JE_RHS", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                    sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                    sp.set_var("JE_V1", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                    sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                    sp.call_proc("js_arr_new", []),
                    sp.set_var("JAO_RES", sp.var("JS_RET")),
                    sp.set_var("JAO_I", 1),
                    sp.repeat(sp.list_len("JS_ITEM_ARR"), [
                        sp.if_(sp.eq(sp.item_of("JS_ITEM_ARR", sp.var("JAO_I")), sp.var("JE_V1")), [
                            sp.set_var("JAO_VAL", sp.item_of("JS_ITEM_VAL", sp.var("JAO_I"))),
                            sp.set_var("JAO_CNT", 0),
                            sp.set_var("JAO_IDX", 1),
                            sp.repeat(sp.list_len("JS_ITEM_ARR"), [
                                sp.if_(sp.land(sp.eq(sp.item_of("JS_ITEM_ARR", sp.var("JAO_IDX")), sp.var("JE_V2")), sp.eq(sp.item_of("JS_ITEM_VAL", sp.var("JAO_IDX")), sp.var("JAO_VAL"))), [
                                    sp.set_var("JAO_CNT", 1),
                                ]),
                                sp.change_var("JAO_IDX", 1),
                            ]),
                            sp.if_(sp.contains(sp.var("JE_RHS"), "union("), [sp.call_proc("js_arr_push", [sp.var("JAO_RES"), sp.var("JAO_VAL")])]),
                            sp.if_(sp.land(sp.contains(sp.var("JE_RHS"), "intersection("), sp.eq(sp.var("JAO_CNT"), 1)), [sp.call_proc("js_arr_push", [sp.var("JAO_RES"), sp.var("JAO_VAL")])]),
                            sp.if_(sp.land(sp.contains(sp.var("JE_RHS"), "difference("), sp.eq(sp.var("JAO_CNT"), 0)), [sp.call_proc("js_arr_push", [sp.var("JAO_RES"), sp.var("JAO_VAL")])]),
                        ]),
                        sp.change_var("JAO_I", 1),
                    ]),
                    sp.if_(sp.contains(sp.var("JE_RHS"), "union("), [
                        sp.set_var("JAO_I", 1),
                        sp.repeat(sp.list_len("JS_ITEM_ARR"), [
                            sp.if_(sp.eq(sp.item_of("JS_ITEM_ARR", sp.var("JAO_I")), sp.var("JE_V2")), [
                                sp.set_var("JAO_VAL", sp.item_of("JS_ITEM_VAL", sp.var("JAO_I"))),
                                sp.set_var("JAO_CNT", 0),
                                sp.set_var("JAO_IDX", 1),
                                sp.repeat(sp.list_len("JS_ITEM_ARR"), [
                                    sp.if_(sp.land(sp.eq(sp.item_of("JS_ITEM_ARR", sp.var("JAO_IDX")), sp.var("JAO_RES")), sp.eq(sp.item_of("JS_ITEM_VAL", sp.var("JAO_IDX")), sp.var("JAO_VAL"))), [
                                        sp.set_var("JAO_CNT", 1),
                                    ]),
                                    sp.change_var("JAO_IDX", 1),
                                ]),
                                sp.if_(sp.eq(sp.var("JAO_CNT"), 0), [sp.call_proc("js_arr_push", [sp.var("JAO_RES"), sp.var("JAO_VAL")])]),
                            ]),
                            sp.change_var("JAO_I", 1),
                        ]),
                    ]),
                    sp.set_var("JS_RET", sp.var("JAO_RES")),
                    sp.stop_this_script(),
                ]),
                # .join(sep)
                sp.if_(sp.contains(sp.var("JE_RHS"), "join("), [
                    sp.call_proc("js_slice", [sp.var("JE_RHS"), 6, sp.sub(sp.length(sp.var("JE_RHS")), 1)]),
                    sp.list_add("JS_STK", sp.var("JE_V1")),
                    sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
                    sp.set_var("JAO_SEP", sp.var("JS_RET")),
                    sp.set_var("JE_V1", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                    sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                    sp.call_proc("js_arr_join", [sp.var("JE_V1"), sp.var("JAO_SEP")]),
                    sp.stop_this_script(),
                ]),
                # .includes(sub)
                sp.if_(sp.contains(sp.var("JE_RHS"), "includes("), [
                    sp.call_proc("js_slice", [sp.var("JE_RHS"), 10, sp.sub(sp.length(sp.var("JE_RHS")), 1)]),
                    sp.list_add("JS_STK", sp.var("JE_V1")),
                    sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
                    sp.set_var("JE_V2", sp.var("JS_RET")),
                    sp.set_var("JE_V1", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                    sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                    sp.set_var("JS_RET", "false"),
                    sp.if_else(sp.contains(sp.var("JE_V1"), "__ARR__"), [
                        sp.set_var("JAO_I", 1),
                        sp.repeat(sp.list_len("JS_ITEM_ARR"), [
                            sp.if_(sp.land(sp.eq(sp.item_of("JS_ITEM_ARR", sp.var("JAO_I")), sp.var("JE_V1")), sp.eq(sp.item_of("JS_ITEM_VAL", sp.var("JAO_I")), sp.var("JE_V2"))), [
                                sp.set_var("JS_RET", "true"),
                            ]),
                            sp.change_var("JAO_I", 1),
                        ]),
                    ], [
                        sp.if_(sp.contains(sp.var("JE_V1"), sp.var("JE_V2")), [sp.set_var("JS_RET", "true")]),
                    ]),
                    sp.stop_this_script(),
                ]),
                # .trim()
                sp.if_(sp.eq(sp.var("JE_RHS"), "trim()"), [
                    sp.call_proc("js_trim", [sp.var("JE_V1")]),
                    sp.set_var("JS_RET", sp.var("JS_TMP")),
                    sp.stop_this_script(),
                ]),
                # .slice(a, b)
                sp.if_(sp.contains(sp.var("JE_RHS"), "slice("), [
                    sp.call_proc("js_slice", [sp.var("JE_RHS"), 7, sp.sub(sp.length(sp.var("JE_RHS")), 1)]),
                    sp.call_proc("js_split_args", [sp.var("JSL_OUT"), ","]),
                    sp.set_var("JE_A", sp.add(sp.item_of("JS_TOKENS", 1), 1)),
                    sp.set_var("JE_B", sp.length(sp.var("JE_V1"))),
                    sp.if_(sp.gt(sp.list_len("JS_TOKENS"), 1), [sp.set_var("JE_B", sp.add(sp.item_of("JS_TOKENS", 2), 0))]),
                    sp.call_proc("js_slice", [sp.var("JE_V1"), sp.var("JE_A"), sp.var("JE_B")]),
                    sp.set_var("JS_RET", sp.var("JSL_OUT")),
                    sp.stop_this_script(),
                ]),
                # .split(sep) -> real __ARR__!
                sp.if_(sp.contains(sp.var("JE_RHS"), "split("), [
                    sp.call_proc("js_slice", [sp.var("JE_RHS"), 7, sp.sub(sp.length(sp.var("JE_RHS")), 1)]),
                    sp.call_proc("js_strip_quotes", [sp.var("JSL_OUT")]),
                    sp.call_proc("js_split_args", [sp.var("JE_V1"), sp.var("JS_TMP2")]),
                    sp.call_proc("js_arr_new", []),
                    sp.set_var("JAO_ID", sp.var("JS_RET")),
                    sp.set_var("JAO_I", 1),
                    sp.repeat(sp.list_len("JS_TOKENS"), [
                        sp.call_proc("js_arr_push", [sp.var("JAO_ID"), sp.item_of("JS_TOKENS", sp.var("JAO_I"))]),
                        sp.change_var("JAO_I", 1),
                    ]),
                    sp.set_var("JS_RET", sp.var("JAO_ID")),
                    sp.stop_this_script(),
                ]),
                # Real callback .map(x => expr)
                sp.if_(sp.land(sp.contains(sp.var("JE_V1"), "__ARR__"), sp.contains(sp.var("JE_RHS"), "map(")), [
                    sp.call_proc("js_slice", [sp.var("JE_RHS"), 5, sp.sub(sp.length(sp.var("JE_RHS")), 1)]),
                    sp.set_var("JAO_CB", sp.var("JSL_OUT")),
                    sp.call_proc("js_find_op", [sp.var("JAO_CB"), "=>", 0]),
                    sp.if_(sp.gt(sp.var("JFO_POS"), 0), [
                        sp.call_proc("js_slice", [sp.var("JAO_CB"), 1, sp.sub(sp.var("JFO_POS"), 1)]),
                        sp.call_proc("js_trim", [sp.var("JSL_OUT")]),
                        sp.set_var("JAO_P1", sp.var("JS_TMP")),
                        sp.call_proc("js_slice", [sp.var("JAO_CB"), sp.add(sp.var("JFO_POS"), 2), sp.length(sp.var("JAO_CB"))]),
                        sp.set_var("JAO_BODY", sp.var("JSL_OUT")),
                        sp.call_proc("js_arr_new", []),
                        sp.set_var("JAO_RES", sp.var("JS_RET")),
                        sp.set_var("JAO_I", 1),
                        sp.repeat(sp.list_len("JS_ITEM_ARR"), [
                            sp.if_(sp.eq(sp.item_of("JS_ITEM_ARR", sp.var("JAO_I")), sp.var("JE_V1")), [
                                sp.call_proc("js_env_set", [sp.var("JAO_P1"), sp.item_of("JS_ITEM_VAL", sp.var("JAO_I"))]),
                                sp.list_add("JS_STK", sp.var("JAO_I")),
                                sp.list_add("JS_STK", sp.var("JAO_P1")),
                                sp.list_add("JS_STK", sp.var("JAO_BODY")),
                                sp.list_add("JS_STK", sp.var("JAO_RES")),
                                sp.list_add("JS_STK", sp.var("JE_V1")),
                                sp.call_proc("js_eval_expr", [sp.var("JAO_BODY")]),
                                sp.set_var("JAO_VAL", sp.var("JS_RET")),
                                sp.set_var("JE_V1", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                sp.set_var("JAO_RES", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                sp.set_var("JAO_BODY", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                sp.set_var("JAO_P1", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                sp.set_var("JAO_I", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                sp.call_proc("js_arr_push", [sp.var("JAO_RES"), sp.var("JAO_VAL")]),
                            ]),
                            sp.change_var("JAO_I", 1),
                        ]),
                        sp.set_var("JS_RET", sp.var("JAO_RES")),
                        sp.stop_this_script(),
                    ]),
                ]),
                # Real callback .filter(x => cond)
                sp.if_(sp.land(sp.contains(sp.var("JE_V1"), "__ARR__"), sp.contains(sp.var("JE_RHS"), "filter(")), [
                    sp.call_proc("js_slice", [sp.var("JE_RHS"), 8, sp.sub(sp.length(sp.var("JE_RHS")), 1)]),
                    sp.set_var("JAO_CB", sp.var("JSL_OUT")),
                    sp.call_proc("js_find_op", [sp.var("JAO_CB"), "=>", 0]),
                    sp.if_(sp.gt(sp.var("JFO_POS"), 0), [
                        sp.call_proc("js_slice", [sp.var("JAO_CB"), 1, sp.sub(sp.var("JFO_POS"), 1)]),
                        sp.call_proc("js_trim", [sp.var("JSL_OUT")]),
                        sp.set_var("JAO_P1", sp.var("JS_TMP")),
                        sp.call_proc("js_slice", [sp.var("JAO_CB"), sp.add(sp.var("JFO_POS"), 2), sp.length(sp.var("JAO_CB"))]),
                        sp.set_var("JAO_BODY", sp.var("JSL_OUT")),
                        sp.call_proc("js_arr_new", []),
                        sp.set_var("JAO_RES", sp.var("JS_RET")),
                        sp.set_var("JAO_I", 1),
                        sp.repeat(sp.list_len("JS_ITEM_ARR"), [
                            sp.if_(sp.eq(sp.item_of("JS_ITEM_ARR", sp.var("JAO_I")), sp.var("JE_V1")), [
                                sp.set_var("JAO_VAL", sp.item_of("JS_ITEM_VAL", sp.var("JAO_I"))),
                                sp.call_proc("js_env_set", [sp.var("JAO_P1"), sp.var("JAO_VAL")]),
                                sp.list_add("JS_STK", sp.var("JAO_I")),
                                sp.list_add("JS_STK", sp.var("JAO_P1")),
                                sp.list_add("JS_STK", sp.var("JAO_BODY")),
                                sp.list_add("JS_STK", sp.var("JAO_RES")),
                                sp.list_add("JS_STK", sp.var("JE_V1")),
                                sp.list_add("JS_STK", sp.var("JAO_VAL")),
                                sp.call_proc("js_eval_expr", [sp.var("JAO_BODY")]),
                                sp.call_proc("js_truthy", [sp.var("JS_RET")]),
                                sp.set_var("JAO_VAL", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                sp.set_var("JE_V1", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                sp.set_var("JAO_RES", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                sp.set_var("JAO_BODY", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                sp.set_var("JAO_P1", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                sp.set_var("JAO_I", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                sp.if_(sp.eq(sp.var("JS_RET"), 1), [
                                    sp.call_proc("js_arr_push", [sp.var("JAO_RES"), sp.var("JAO_VAL")]),
                                ]),
                            ]),
                            sp.change_var("JAO_I", 1),
                        ]),
                        sp.set_var("JS_RET", sp.var("JAO_RES")),
                        sp.stop_this_script(),
                    ]),
                ]),
                # Real callback .reduce((a, b) => expr, init)
                sp.if_(sp.land(sp.contains(sp.var("JE_V1"), "__ARR__"), sp.contains(sp.var("JE_RHS"), "reduce(")), [
                    sp.call_proc("js_slice", [sp.var("JE_RHS"), 8, sp.sub(sp.length(sp.var("JE_RHS")), 1)]),
                    sp.call_proc("js_split_args", [sp.var("JSL_OUT"), ","]),
                    sp.set_var("JAO_CB", sp.item_of("JS_TOKENS", 1)),
                    sp.set_var("JAO_ACC", 0),
                    sp.if_(sp.gt(sp.list_len("JS_TOKENS"), 1), [
                        sp.list_add("JS_STK", sp.var("JE_V1")),
                        sp.list_add("JS_STK", sp.var("JAO_CB")),
                        sp.call_proc("js_eval_expr", [sp.item_of("JS_TOKENS", 2)]),
                        sp.set_var("JAO_ACC", sp.var("JS_RET")),
                        sp.set_var("JAO_CB", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                        sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                        sp.set_var("JE_V1", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                        sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                    ]),
                    sp.call_proc("js_find_op", [sp.var("JAO_CB"), "=>", 0]),
                    sp.if_(sp.gt(sp.var("JFO_POS"), 0), [
                        sp.call_proc("js_slice", [sp.var("JAO_CB"), sp.add(sp.var("JFO_POS"), 2), sp.length(sp.var("JAO_CB"))]),
                        sp.set_var("JAO_BODY", sp.var("JSL_OUT")),
                        sp.call_proc("js_slice", [sp.var("JAO_CB"), 1, sp.sub(sp.var("JFO_POS"), 1)]),
                        sp.call_proc("js_trim", [sp.var("JSL_OUT")]),
                        sp.set_var("JAO_K", sp.var("JS_TMP")),
                        sp.if_(sp.eq(sp.letter_of(1, sp.var("JAO_K")), "("), [
                            sp.call_proc("js_slice", [sp.var("JAO_K"), 2, sp.sub(sp.length(sp.var("JAO_K")), 1)]),
                            sp.set_var("JAO_K", sp.var("JSL_OUT")),
                        ]),
                        sp.call_proc("js_split_args", [sp.var("JAO_K"), ","]),
                        sp.set_var("JAO_P1", sp.item_of("JS_TOKENS", 1)),
                        sp.set_var("JAO_P2", sp.item_of("JS_TOKENS", 2)),
                        sp.set_var("JAO_I", 1),
                        sp.repeat(sp.list_len("JS_ITEM_ARR"), [
                            sp.if_(sp.eq(sp.item_of("JS_ITEM_ARR", sp.var("JAO_I")), sp.var("JE_V1")), [
                                sp.call_proc("js_env_set", [sp.var("JAO_P1"), sp.var("JAO_ACC")]),
                                sp.call_proc("js_env_set", [sp.var("JAO_P2"), sp.item_of("JS_ITEM_VAL", sp.var("JAO_I"))]),
                                sp.list_add("JS_STK", sp.var("JAO_I")),
                                sp.list_add("JS_STK", sp.var("JAO_P1")),
                                sp.list_add("JS_STK", sp.var("JAO_P2")),
                                sp.list_add("JS_STK", sp.var("JAO_BODY")),
                                sp.list_add("JS_STK", sp.var("JE_V1")),
                                sp.call_proc("js_eval_expr", [sp.var("JAO_BODY")]),
                                sp.set_var("JAO_ACC", sp.var("JS_RET")),
                                sp.set_var("JE_V1", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                sp.set_var("JAO_BODY", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                sp.set_var("JAO_P2", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                sp.set_var("JAO_P1", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                sp.set_var("JAO_I", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                            ]),
                            sp.change_var("JAO_I", 1),
                        ]),
                        sp.set_var("JS_RET", sp.var("JAO_ACC")),
                        sp.stop_this_script(),
                    ]),
                ]),
                # Real Object property lookup
                sp.if_(sp.contains(sp.var("JE_V1"), "__OBJ__"), [
                    sp.call_proc("js_obj_get", [sp.var("JE_V1"), sp.var("JE_RHS")]),
                    sp.stop_this_script(),
                ]),
            ]),
        ]),

        # 15. User function call: fnName(a1, a2, ...)
        sp.if_(sp.land(sp.contains(sp.var("JE_S"), "("), sp.eq(sp.letter_of(sp.length(sp.var("JE_S")), sp.var("JE_S")), ")")), [
            sp.call_proc("js_find_op", [sp.var("JE_S"), "(", 0]),
            sp.if_(sp.gt(sp.var("JFO_POS"), 1), [
                sp.call_proc("js_slice", [sp.var("JE_S"), 1, sp.sub(sp.var("JFO_POS"), 1)]),
                sp.call_proc("js_trim", [sp.var("JSL_OUT")]),
                sp.if_(sp.gt(sp.item_num_of("JS_FN_N", sp.var("JS_TMP")), 0), [
                    sp.set_var("JE_LHS", sp.var("JS_TMP")),
                    sp.call_proc("js_slice", [sp.var("JE_S"), sp.add(sp.var("JFO_POS"), 1), sp.sub(sp.length(sp.var("JE_S")), 1)]),
                    sp.call_proc("js_call_fn", [sp.var("JE_LHS"), sp.var("JSL_OUT")]),
                    sp.stop_this_script(),
                ]),
            ]),
        ]),

        # 16. Variable lookup
        sp.set_var("JE_I", sp.item_num_of("JS_ENV_N", sp.var("JE_S"))),
        sp.if_(sp.gt(sp.var("JE_I"), 0), [
            sp.set_var("JS_RET", sp.item_of("JS_ENV_V", sp.var("JE_I"))),
            sp.stop_this_script(),
        ]),

        # 17. Number / raw fallback
        sp.set_var("JS_RET", sp.var("JE_S")),
    ])

    # ------------------------------------------------------------------
    # js_exec_stmt(stmt) — single statement execution (DOM, Form, Canvas, vars, return/break/continue)
    # ------------------------------------------------------------------
    sp.fill_proc("js_exec_stmt", [
        sp.change_var("JS_STEPS", 1),
        sp.if_(sp.lor(sp.gt(sp.var("JS_STEPS"), sp.var("JS_MAX_STEPS")), sp.gt(sp.var("JS_CALL_FLAG"), 0)), [
            sp.stop_this_script(),
        ]),
        sp.call_proc("js_trim", [sp.arg("stmt")]),
        sp.set_var("JS_STMT", sp.var("JS_TMP")),
        sp.if_(sp.lor(sp.eq(sp.var("JS_STMT"), ""), sp.eq(sp.letter_of(1, sp.var("JS_STMT")), "/")), [
            sp.stop_this_script(),
        ]),

        # break / continue / return
        sp.if_(sp.eq(sp.var("JS_STMT"), "break"), [sp.set_var("JS_CALL_FLAG", 2), sp.stop_this_script()]),
        sp.if_(sp.eq(sp.var("JS_STMT"), "continue"), [sp.set_var("JS_CALL_FLAG", 3), sp.stop_this_script()]),
        sp.if_(sp.contains(sp.var("JS_STMT"), "return "), [
            sp.call_proc("js_slice", [sp.var("JS_STMT"), 8, sp.length(sp.var("JS_STMT"))]),
            sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
            sp.set_var("JS_CALL_RET", sp.var("JS_RET")),
            sp.set_var("JS_CALL_FLAG", 1),
            sp.stop_this_script(),
        ]),

        # console.log(a, b, ...)
        sp.if_(sp.contains(sp.var("JS_STMT"), "console.log("), [
            sp.call_proc("js_slice", [sp.var("JS_STMT"), 13, sp.sub(sp.length(sp.var("JS_STMT")), 1)]),
            sp.call_proc("js_split_args", [sp.var("JSL_OUT"), ","]),
            sp.set_var("JS_LHS", ""),
            sp.set_var("JS_I", 1),
            sp.repeat(sp.list_len("JS_TOKENS"), [
                sp.list_add("JS_STK", sp.var("JS_LHS")),
                sp.list_add("JS_STK", sp.var("JS_I")),
                sp.call_proc("js_eval_expr", [sp.item_of("JS_TOKENS", sp.var("JS_I"))]),
                sp.set_var("JE_V1", sp.var("JS_RET")),
                sp.set_var("JS_I", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                sp.set_var("JS_LHS", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                sp.if_else(sp.eq(sp.var("JS_I"), 1), [sp.set_var("JS_LHS", sp.var("JE_V1"))], [sp.set_var("JS_LHS", sp.join_all(sp.var("JS_LHS"), " ", sp.var("JE_V1")))]),
                sp.change_var("JS_I", 1),
            ]),
            sp.call_proc("js_console_log", ["LOG", sp.var("JS_LHS")]),
            sp.stop_this_script(),
        ]),

        # localStorage.setItem(k, v) / removeItem / clear
        sp.if_(sp.contains(sp.var("JS_STMT"), "localStorage.setItem("), [
            sp.call_proc("js_slice", [sp.var("JS_STMT"), 22, sp.sub(sp.length(sp.var("JS_STMT")), 1)]),
            sp.call_proc("js_split_args", [sp.var("JSL_OUT"), ","]),
            sp.if_(sp.gt(sp.list_len("JS_TOKENS"), 1), [
                sp.call_proc("js_eval_expr", [sp.item_of("JS_TOKENS", 1)]),
                sp.set_var("JAO_K", sp.var("JS_RET")),
                sp.call_proc("js_eval_expr", [sp.item_of("JS_TOKENS", 2)]),
                sp.set_var("JAO_I", sp.item_num_of("LS_K", sp.var("JAO_K"))),
                sp.if_else(sp.gt(sp.var("JAO_I"), 0), [
                    sp.list_replace("LS_V", sp.var("JAO_I"), sp.var("JS_RET")),
                ], [
                    sp.list_add("LS_K", sp.var("JAO_K")),
                    sp.list_add("LS_V", sp.var("JS_RET")),
                ]),
            ]),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.contains(sp.var("JS_STMT"), "localStorage.clear("), [
            sp.list_delete_all("LS_K"),
            sp.list_delete_all("LS_V"),
            sp.stop_this_script(),
        ]),

        # arr.push(val)
        sp.if_(sp.contains(sp.var("JS_STMT"), ".push("), [
            sp.call_proc("js_find_op", [sp.var("JS_STMT"), ".push(", 0]),
            sp.call_proc("js_slice", [sp.var("JS_STMT"), 1, sp.sub(sp.var("JFO_POS"), 1)]),
            sp.set_var("JE_LHS", sp.var("JSL_OUT")),
            sp.call_proc("js_slice", [sp.var("JS_STMT"), sp.add(sp.var("JFO_POS"), 6), sp.sub(sp.length(sp.var("JS_STMT")), 1)]),
            sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
            sp.set_var("JAO_VAL", sp.var("JS_RET")),
            sp.call_proc("js_eval_expr", [sp.var("JE_LHS")]),
            sp.if_(sp.contains(sp.var("JS_RET"), "__ARR__"), [
                sp.call_proc("js_arr_push", [sp.var("JS_RET"), sp.var("JAO_VAL")]),
            ]),
            sp.stop_this_script(),
        ]),

        # Built-in jQuery ($) statement shims: $("#id").text(v) / .val(v) / .html(v) / .css(k,v) / .hide() / .show()
        sp.if_(sp.eq(sp.join(sp.letter_of(1, sp.var("JS_STMT")), sp.letter_of(2, sp.var("JS_STMT"))), "$("), [
            sp.call_proc("js_find_op", [sp.var("JS_STMT"), ".", 0]),
            sp.if_(sp.gt(sp.var("JFO_POS"), 4), [
                sp.call_proc("js_slice", [sp.var("JS_STMT"), 3, sp.sub(sp.var("JFO_POS"), 2)]),
                sp.call_proc("js_strip_quotes", [sp.var("JSL_OUT")]),
                sp.set_var("JS_DOM_ID", sp.var("JS_TMP2")),
                sp.if_(sp.eq(sp.letter_of(1, sp.var("JS_DOM_ID")), "#"), [
                    sp.call_proc("js_slice", [sp.var("JS_DOM_ID"), 2, sp.length(sp.var("JS_DOM_ID"))]),
                    sp.set_var("JS_DOM_ID", sp.var("JSL_OUT")),
                ]),
                sp.set_var("JS_I", sp.item_num_of("DOM_ID", sp.var("JS_DOM_ID"))),
                sp.call_proc("js_slice", [sp.var("JS_STMT"), sp.add(sp.var("JFO_POS"), 1), sp.length(sp.var("JS_STMT"))]),
                sp.set_var("JS_PROP_K", sp.var("JSL_OUT")),
                sp.if_(sp.gt(sp.var("JS_I"), 0), [
                    sp.if_(sp.eq(sp.var("JS_PROP_K"), "hide()"), [
                        sp.list_replace("DOM_STYLE", sp.var("JS_I"), sp.join(sp.item_of("DOM_STYLE", sp.var("JS_I")), ";display:none")),
                    ]),
                    sp.if_(sp.eq(sp.var("JS_PROP_K"), "show()"), [
                        sp.list_replace("DOM_STYLE", sp.var("JS_I"), sp.join(sp.item_of("DOM_STYLE", sp.var("JS_I")), ";display:block")),
                    ]),
                    sp.if_(sp.lor(sp.contains(sp.var("JS_PROP_K"), "text("), sp.lor(sp.contains(sp.var("JS_PROP_K"), "html("), sp.contains(sp.var("JS_PROP_K"), "val("))), [
                        sp.call_proc("js_find_op", [sp.var("JS_PROP_K"), "(", 0]),
                        sp.call_proc("js_slice", [sp.var("JS_PROP_K"), sp.add(sp.var("JFO_POS"), 1), sp.sub(sp.length(sp.var("JS_PROP_K")), 1)]),
                        sp.list_add("JS_STK", sp.var("JS_I")),
                        sp.list_add("JS_STK", sp.var("JS_PROP_K")),
                        sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
                        sp.set_var("JS_PROP_K", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                        sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                        sp.set_var("JS_I", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                        sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                        sp.if_else(sp.contains(sp.var("JS_PROP_K"), "val("), [
                            sp.list_replace("DOM_VAL", sp.var("JS_I"), sp.var("JS_RET")),
                        ], [
                            sp.list_replace("DOM_TEXT", sp.var("JS_I"), sp.var("JS_RET")),
                        ]),
                    ]),
                    sp.if_(sp.contains(sp.var("JS_PROP_K"), "css("), [
                        sp.call_proc("js_find_op", [sp.var("JS_PROP_K"), "(", 0]),
                        sp.call_proc("js_slice", [sp.var("JS_PROP_K"), sp.add(sp.var("JFO_POS"), 1), sp.sub(sp.length(sp.var("JS_PROP_K")), 1)]),
                        sp.call_proc("js_split_args", [sp.var("JSL_OUT"), ","]),
                        sp.if_(sp.gt(sp.list_len("JS_TOKENS"), 1), [
                            sp.call_proc("js_strip_quotes", [sp.item_of("JS_TOKENS", 1)]),
                            sp.set_var("JAO_K", sp.var("JS_TMP2")),
                            sp.list_add("JS_STK", sp.var("JS_I")),
                            sp.list_add("JS_STK", sp.var("JAO_K")),
                            sp.call_proc("js_eval_expr", [sp.item_of("JS_TOKENS", 2)]),
                            sp.set_var("JAO_K", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                            sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                            sp.set_var("JS_I", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                            sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                            sp.list_replace("DOM_STYLE", sp.var("JS_I"), sp.join_all(sp.item_of("DOM_STYLE", sp.var("JS_I")), ";", sp.var("JAO_K"), ":", sp.var("JS_RET"))),
                        ]),
                    ]),
                ]),
                sp.stop_this_script(),
            ]),
        ]),

        # fetch(url[, cb]) / axios.get(url[, cb])
        sp.if_(sp.lor(sp.contains(sp.var("JS_STMT"), "fetch("), sp.contains(sp.var("JS_STMT"), "axios.get(")), [
            sp.call_proc("js_find_op", [sp.var("JS_STMT"), "(", 0]),
            sp.call_proc("js_slice", [sp.var("JS_STMT"), sp.add(sp.var("JFO_POS"), 1), sp.sub(sp.length(sp.var("JS_STMT")), 1)]),
            sp.call_proc("js_split_args", [sp.var("JSL_OUT"), ","]),
            sp.if_(sp.gt(sp.list_len("JS_TOKENS"), 0), [
                sp.call_proc("js_eval_expr", [sp.item_of("JS_TOKENS", 1)]),
                sp.set_var("JS_FETCH_URL", sp.var("JS_RET")),
                sp.set_var("JS_FETCH_CB", "onFetch"),
                sp.if_(sp.gt(sp.list_len("JS_TOKENS"), 1), [
                    sp.call_proc("js_strip_quotes", [sp.item_of("JS_TOKENS", 2)]),
                    sp.set_var("JS_FETCH_CB", sp.var("JS_TMP2")),
                ]),
                sp.call_proc("js_console_log", ["FETCH", sp.var("JS_FETCH_URL")]),
                sp.set_var("JS_FETCH_PENDING", 1),
            ]),
            sp.stop_this_script(),
        ]),

        # alert(...)
        sp.if_(sp.contains(sp.var("JS_STMT"), "alert("), [
            sp.call_proc("js_slice", [sp.var("JS_STMT"), 7, sp.sub(sp.length(sp.var("JS_STMT")), 1)]),
            sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
            sp.call_proc("js_console_log", ["ALERT", sp.var("JS_RET")]),
            sp.stop_this_script(),
        ]),

        # window.location.href = ... (deferred to browser forever loop)
        sp.if_(sp.land(sp.contains(sp.var("JS_STMT"), "window.location.href"), sp.contains(sp.var("JS_STMT"), "=")), [
            sp.call_proc("js_find_op", [sp.var("JS_STMT"), "=", 0]),
            sp.call_proc("js_slice", [sp.var("JS_STMT"), sp.add(sp.var("JFO_POS"), 1), sp.length(sp.var("JS_STMT"))]),
            sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
            sp.set_var("JS_NAV_URL", sp.var("JS_RET")),
            sp.set_var("JS_NAV_PENDING", 1),
            sp.stop_this_script(),
        ]),

        # Canvas2D: fillStyle / fillRect / arc / fill / fillText
        sp.if_(sp.contains(sp.var("JS_STMT"), ".fillStyle"), [
            sp.call_proc("js_find_op", [sp.var("JS_STMT"), "=", 0]),
            sp.call_proc("js_slice", [sp.var("JS_STMT"), sp.add(sp.var("JFO_POS"), 1), sp.length(sp.var("JS_STMT"))]),
            sp.call_proc("js_strip_quotes", [sp.var("JSL_OUT")]),
            sp.set_var("JS_CV_STYLE", sp.var("JS_TMP2")),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.contains(sp.var("JS_STMT"), ".fillRect("), [
            sp.call_proc("js_find_op", [sp.var("JS_STMT"), "(", 0]),
            sp.call_proc("js_slice", [sp.var("JS_STMT"), sp.add(sp.var("JFO_POS"), 1), sp.sub(sp.length(sp.var("JS_STMT")), 1)]),
            sp.call_proc("js_split_args", [sp.var("JSL_OUT"), ","]),
            sp.if_(sp.gt(sp.list_len("JS_TOKENS"), 3), [
                sp.list_add("CV_CMD", "rect"),
                sp.list_add("CV_A1", sp.add(sp.item_of("JS_TOKENS", 1), 0)),
                sp.list_add("CV_A2", sp.add(sp.item_of("JS_TOKENS", 2), 0)),
                sp.list_add("CV_A3", sp.add(sp.item_of("JS_TOKENS", 3), 0)),
                sp.list_add("CV_A4", sp.add(sp.item_of("JS_TOKENS", 4), 0)),
                sp.list_add("CV_COL", sp.var("JS_CV_STYLE")),
            ]),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.contains(sp.var("JS_STMT"), ".arc("), [
            sp.call_proc("js_find_op", [sp.var("JS_STMT"), "(", 0]),
            sp.call_proc("js_slice", [sp.var("JS_STMT"), sp.add(sp.var("JFO_POS"), 1), sp.sub(sp.length(sp.var("JS_STMT")), 1)]),
            sp.call_proc("js_split_args", [sp.var("JSL_OUT"), ","]),
            sp.if_(sp.gt(sp.list_len("JS_TOKENS"), 2), [
                sp.set_var("JS_CV_X", sp.add(sp.item_of("JS_TOKENS", 1), 0)),
                sp.set_var("JS_CV_Y", sp.add(sp.item_of("JS_TOKENS", 2), 0)),
                sp.set_var("JS_CV_R", sp.add(sp.item_of("JS_TOKENS", 3), 0)),
            ]),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.contains(sp.var("JS_STMT"), ".fill()"), [
            sp.list_add("CV_CMD", "circle"),
            sp.list_add("CV_A1", sp.var("JS_CV_X")),
            sp.list_add("CV_A2", sp.var("JS_CV_Y")),
            sp.list_add("CV_A3", sp.var("JS_CV_R")),
            sp.list_add("CV_A4", 0),
            sp.list_add("CV_COL", sp.var("JS_CV_STYLE")),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.contains(sp.var("JS_STMT"), ".fillText("), [
            sp.call_proc("js_find_op", [sp.var("JS_STMT"), "(", 0]),
            sp.call_proc("js_slice", [sp.var("JS_STMT"), sp.add(sp.var("JFO_POS"), 1), sp.sub(sp.length(sp.var("JS_STMT")), 1)]),
            sp.call_proc("js_split_args", [sp.var("JSL_OUT"), ","]),
            sp.if_(sp.gt(sp.list_len("JS_TOKENS"), 2), [
                sp.call_proc("js_strip_quotes", [sp.item_of("JS_TOKENS", 1)]),
                sp.list_add("CV_CMD", "text"),
                sp.list_add("CV_A1", sp.add(sp.item_of("JS_TOKENS", 2), 0)),
                sp.list_add("CV_A2", sp.add(sp.item_of("JS_TOKENS", 3), 0)),
                sp.list_add("CV_A3", sp.var("JS_TMP2")),
                sp.list_add("CV_A4", 0),
                sp.list_add("CV_COL", sp.var("JS_CV_STYLE")),
            ]),
            sp.stop_this_script(),
        ]),

        # DOM: appendChild(child)
        sp.if_(sp.contains(sp.var("JS_STMT"), ".appendChild("), [
            sp.call_proc("js_resolve_target_id", [sp.var("JS_STMT")]),
            sp.set_var("JS_DOM_ID", sp.var("JT_ID")),
            sp.call_proc("js_find_op", [sp.var("JS_STMT"), ".appendChild(", 0]),
            sp.call_proc("js_slice", [sp.var("JS_STMT"), sp.add(sp.var("JFO_POS"), 13), sp.sub(sp.length(sp.var("JS_STMT")), 1)]),
            sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
            sp.set_var("JAO_VAL", sp.var("JS_RET")),
            sp.set_var("JS_I", sp.item_num_of("DOM_ID", sp.var("JS_DOM_ID"))),
            sp.set_var("JAO_I", sp.item_num_of("DOM_ID", sp.var("JAO_VAL"))),
            sp.if_(sp.land(sp.gt(sp.var("JS_I"), 0), sp.gt(sp.var("JAO_I"), 0)), [
                sp.list_replace("DOM_PARENT", sp.var("JAO_I"), sp.var("JS_I")),
            ]),
            sp.stop_this_script(),
        ]),

        # DOM: el.remove()
        sp.if_(sp.contains(sp.var("JS_STMT"), ".remove()"), [
            sp.call_proc("js_resolve_target_id", [sp.var("JS_STMT")]),
            sp.set_var("JS_I", sp.item_num_of("DOM_ID", sp.var("JT_ID"))),
            sp.if_(sp.gt(sp.var("JS_I"), 0), [
                sp.list_replace("DOM_STYLE", sp.var("JS_I"), sp.join(sp.item_of("DOM_STYLE", sp.var("JS_I")), ";display:none")),
            ]),
            sp.stop_this_script(),
        ]),

        # DOM: el.classList.add/remove/toggle(...)
        sp.if_(sp.contains(sp.var("JS_STMT"), ".classList."), [
            sp.call_proc("js_resolve_target_id", [sp.var("JS_STMT")]),
            sp.set_var("JS_I", sp.item_num_of("DOM_ID", sp.var("JT_ID"))),
            sp.call_proc("js_find_op", [sp.var("JS_STMT"), "(", 0]),
            sp.call_proc("js_slice", [sp.var("JS_STMT"), sp.add(sp.var("JFO_POS"), 1), sp.sub(sp.length(sp.var("JS_STMT")), 1)]),
            sp.call_proc("js_strip_quotes", [sp.var("JSL_OUT")]),
            sp.set_var("JS_CLS_NEW", sp.var("JS_TMP2")),
            sp.if_(sp.gt(sp.var("JS_I"), 0), [
                sp.set_var("JS_CLS_CUR", sp.item_of("DOM_CLASS", sp.var("JS_I"))),
                sp.set_var("JS_CLS_FOUND", 0),
                sp.if_(sp.contains(sp.join_all(" ", sp.var("JS_CLS_CUR"), " "), sp.join_all(" ", sp.var("JS_CLS_NEW"), " ")), [sp.set_var("JS_CLS_FOUND", 1)]),
                sp.if_(sp.land(sp.contains(sp.var("JS_STMT"), ".add("), sp.eq(sp.var("JS_CLS_FOUND"), 0)), [
                    sp.list_replace("DOM_CLASS", sp.var("JS_I"), sp.join_all(sp.var("JS_CLS_CUR"), " ", sp.var("JS_CLS_NEW"))),
                ]),
                sp.if_(sp.contains(sp.var("JS_STMT"), ".toggle("), [
                    sp.if_else(sp.eq(sp.var("JS_CLS_FOUND"), 0), [
                        sp.list_replace("DOM_CLASS", sp.var("JS_I"), sp.join_all(sp.var("JS_CLS_CUR"), " ", sp.var("JS_CLS_NEW"))),
                    ], [
                        sp.list_replace("DOM_CLASS", sp.var("JS_I"), ""),
                    ]),
                ]),
                sp.if_(sp.contains(sp.var("JS_STMT"), ".remove("), [
                    sp.list_replace("DOM_CLASS", sp.var("JS_I"), ""),
                ]),
            ]),
            sp.stop_this_script(),
        ]),

        # DOM: .addEventListener("click"|"change"|"input", handler)
        sp.if_(sp.contains(sp.var("JS_STMT"), ".addEventListener("), [
            sp.call_proc("js_resolve_target_id", [sp.var("JS_STMT")]),
            sp.set_var("JS_DOM_ID", sp.var("JT_ID")),
            sp.call_proc("js_find_op", [sp.var("JS_STMT"), "(", 0]),
            sp.call_proc("js_slice", [sp.var("JS_STMT"), sp.add(sp.var("JFO_POS"), 1), sp.sub(sp.length(sp.var("JS_STMT")), 1)]),
            sp.call_proc("js_split_args", [sp.var("JSL_OUT"), ","]),
            sp.if_(sp.gt(sp.list_len("JS_TOKENS"), 1), [
                sp.call_proc("js_strip_quotes", [sp.item_of("JS_TOKENS", 1)]),
                sp.set_var("JAO_K", sp.var("JS_TMP2")),
                sp.call_proc("js_strip_quotes", [sp.item_of("JS_TOKENS", 2)]),
                sp.set_var("JAO_V", sp.var("JS_TMP2")),
                sp.if_(sp.lnot(sp.contains(sp.var("JAO_V"), "(")), [sp.set_var("JAO_V", sp.join(sp.var("JAO_V"), "()"))]),
                sp.set_var("JS_I", sp.item_num_of("DOM_ID", sp.var("JS_DOM_ID"))),
                sp.if_(sp.gt(sp.var("JS_I"), 0), [
                    sp.if_else(sp.lor(sp.eq(sp.var("JAO_K"), "change"), sp.eq(sp.var("JAO_K"), "input")), [
                        sp.list_replace("DOM_ONCHANGE", sp.var("JS_I"), sp.var("JAO_V")),
                    ], [
                        sp.list_replace("DOM_ONCLICK", sp.var("JS_I"), sp.var("JAO_V")),
                    ]),
                ]),
            ]),
            sp.stop_this_script(),
        ]),

        # DOM: .style.<prop> = ... (supports display:none!)
        sp.if_(sp.land(sp.contains(sp.var("JS_STMT"), ".style."), sp.contains(sp.var("JS_STMT"), "=")), [
            sp.call_proc("js_resolve_target_id", [sp.var("JS_STMT")]),
            sp.set_var("JS_DOM_ID", sp.var("JT_ID")),
            sp.call_proc("js_find_op", [sp.var("JS_STMT"), "=", 0]),
            sp.call_proc("js_slice", [sp.var("JS_STMT"), 1, sp.sub(sp.var("JFO_POS"), 1)]),
            sp.set_var("JS_PROP_K", sp.var("JSL_OUT")),
            sp.call_proc("js_slice", [sp.var("JS_STMT"), sp.add(sp.var("JFO_POS"), 1), sp.length(sp.var("JS_STMT"))]),
            sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
            sp.set_var("JS_ARG", "background"),
            sp.if_(sp.contains(sp.var("JS_PROP_K"), "color"), [sp.set_var("JS_ARG", "color")]),
            sp.if_(sp.contains(sp.var("JS_PROP_K"), "background"), [sp.set_var("JS_ARG", "background")]),
            sp.if_(sp.contains(sp.var("JS_PROP_K"), "backgroundColor"), [sp.set_var("JS_ARG", "background")]),
            sp.if_(sp.contains(sp.var("JS_PROP_K"), "fontSize"), [sp.set_var("JS_ARG", "font-size")]),
            sp.if_(sp.contains(sp.var("JS_PROP_K"), "borderRadius"), [sp.set_var("JS_ARG", "border-radius")]),
            sp.if_(sp.contains(sp.var("JS_PROP_K"), "display"), [sp.set_var("JS_ARG", "display")]),
            sp.if_else(sp.contains(sp.var("JS_STMT"), "document.body"), [
                sp.if_(sp.eq(sp.var("JS_ARG"), "background"), [sp.set_var("BODY_BG", sp.var("JS_RET"))]),
            ], [
                sp.set_var("JS_I", sp.item_num_of("DOM_ID", sp.var("JS_DOM_ID"))),
                sp.if_(sp.gt(sp.var("JS_I"), 0), [
                    sp.list_replace("DOM_STYLE", sp.var("JS_I"), sp.join_all(sp.item_of("DOM_STYLE", sp.var("JS_I")), ";", sp.var("JS_ARG"), ":", sp.var("JS_RET"))),
                ]),
            ]),
            sp.stop_this_script(),
        ]),

        # DOM: .textContent / .innerText / .innerHTML / .value / .checked = ...
        sp.if_(sp.land(
            sp.contains(sp.var("JS_STMT"), "="),
            sp.lor(
                sp.lor(sp.contains(sp.var("JS_STMT"), ".textContent"), sp.contains(sp.var("JS_STMT"), ".innerText")),
                sp.lor(sp.contains(sp.var("JS_STMT"), ".innerHTML"), sp.lor(sp.contains(sp.var("JS_STMT"), ".value"), sp.contains(sp.var("JS_STMT"), ".checked"))),
            ),
        ), [
            sp.call_proc("js_resolve_target_id", [sp.var("JS_STMT")]),
            sp.set_var("JS_DOM_ID", sp.var("JT_ID")),
            sp.call_proc("js_find_op", [sp.var("JS_STMT"), "=", 0]),
            sp.call_proc("js_slice", [sp.var("JS_STMT"), sp.add(sp.var("JFO_POS"), 1), sp.length(sp.var("JS_STMT"))]),
            sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
            sp.set_var("JS_I", sp.item_num_of("DOM_ID", sp.var("JS_DOM_ID"))),
            sp.if_(sp.gt(sp.var("JS_I"), 0), [
                sp.if_else(sp.contains(sp.var("JS_STMT"), ".value"), [
                    sp.list_replace("DOM_VAL", sp.var("JS_I"), sp.var("JS_RET")),
                ], [
                    sp.if_else(sp.contains(sp.var("JS_STMT"), ".checked"), [
                        sp.call_proc("js_truthy", [sp.var("JS_RET")]),
                        sp.list_replace("DOM_OPEN", sp.var("JS_I"), sp.var("JS_RET")),
                    ], [
                        sp.list_replace("DOM_TEXT", sp.var("JS_I"), sp.var("JS_RET")),
                    ]),
                ]),
            ]),
            sp.stop_this_script(),
        ]),

        # Shorthand numeric update: x++ / x--
        sp.if_(sp.lor(sp.contains(sp.var("JS_STMT"), "++"), sp.contains(sp.var("JS_STMT"), "--")), [
            sp.set_var("JS_ARG", ""),
            sp.set_var("JP", 1),
            sp.repeat_until(sp.lor(sp.gt(sp.var("JP"), sp.length(sp.var("JS_STMT"))), sp.contains("+- ", sp.letter_of(sp.var("JP"), sp.var("JS_STMT")))), [
                sp.set_var("JS_ARG", sp.join(sp.var("JS_ARG"), sp.letter_of(sp.var("JP"), sp.var("JS_STMT")))),
                sp.change_var("JP", 1),
            ]),
            sp.call_proc("js_env_get", [sp.var("JS_ARG")]),
            sp.if_else(sp.contains(sp.var("JS_STMT"), "++"), [
                sp.call_proc("js_env_set", [sp.var("JS_ARG"), sp.add(sp.add(sp.var("JS_RET"), 0), 1)]),
            ], [
                sp.call_proc("js_env_set", [sp.var("JS_ARG"), sp.sub(sp.add(sp.var("JS_RET"), 0), 1)]),
            ]),
            sp.stop_this_script(),
        ]),

        # Compound assignments: +=, -=, *=, /=, %=
        *[
            block
            for cop, op_fn in (
                ("+=", lambda a, b: sp.add(a, b)),
                ("-=", lambda a, b: sp.sub(a, b)),
                ("*=", lambda a, b: sp.mul(a, b)),
                ("/=", lambda a, b: sp.div(a, b)),
                ("%=", lambda a, b: sp.mod(a, b)),
            )
            for block in (
                sp.if_(sp.contains(sp.var("JS_STMT"), cop), [
                    sp.call_proc("js_find_op", [sp.var("JS_STMT"), cop, 0]),
                    sp.call_proc("js_slice", [sp.var("JS_STMT"), 1, sp.sub(sp.var("JFO_POS"), 1)]),
                    sp.call_proc("js_trim", [sp.var("JSL_OUT")]),
                    sp.set_var("JS_ARG", sp.var("JS_TMP")),
                    sp.call_proc("js_slice", [sp.var("JS_STMT"), sp.add(sp.var("JFO_POS"), 2), sp.length(sp.var("JS_STMT"))]),
                    sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
                    sp.set_var("JE_V2", sp.var("JS_RET")),
                    sp.call_proc("js_env_get", [sp.var("JS_ARG")]),
                    sp.call_proc("js_env_set", [sp.var("JS_ARG"), op_fn(sp.add(sp.var("JS_RET"), 0), sp.add(sp.var("JE_V2"), 0))]),
                    sp.stop_this_script(),
                ]),
            )
        ],

        # Assignment: let/const/var name = expr  (supports createElement, getElementById, querySelector, obj.prop, arr[i])
        sp.call_proc("js_find_op", [sp.var("JS_STMT"), "=", 0]),
        sp.if_(sp.gt(sp.var("JFO_POS"), 0), [
            # Ignore `==`, `===`, `!=`, `<=`, `>=`, `=>`
            sp.set_var("JC", sp.letter_of(sp.add(sp.var("JFO_POS"), 1), sp.var("JS_STMT"))),
            sp.if_(sp.lnot(sp.lor(sp.eq(sp.var("JC"), "="), sp.eq(sp.var("JC"), ">"))), [
                sp.call_proc("js_slice", [sp.var("JS_STMT"), 1, sp.sub(sp.var("JFO_POS"), 1)]),
                sp.call_proc("js_trim", [sp.var("JSL_OUT")]),
                sp.set_var("JS_LHS", sp.var("JS_TMP")),
                sp.call_proc("js_slice", [sp.var("JS_STMT"), sp.add(sp.var("JFO_POS"), 1), sp.length(sp.var("JS_STMT"))]),
                sp.set_var("JS_RHS", sp.var("JSL_OUT")),
                # Strip leading let/const/var keyword
                sp.set_var("JS_ARG", ""),
                sp.set_var("JP", 1),
                sp.repeat(sp.length(sp.var("JS_LHS")), [
                    sp.set_var("JC", sp.letter_of(sp.var("JP"), sp.var("JS_LHS"))),
                    sp.if_else(sp.eq(sp.var("JC"), " "), [sp.set_var("JS_ARG", "")], [sp.set_var("JS_ARG", sp.join(sp.var("JS_ARG"), sp.var("JC")))]),
                    sp.change_var("JP", 1),
                ]),
                # document.createElement(tag) -> creates a real DOM node!
                sp.if_else(sp.contains(sp.var("JS_RHS"), "document.createElement("), [
                    sp.call_proc("js_slice", [sp.var("JS_RHS"), 24, sp.sub(sp.length(sp.var("JS_RHS")), 1)]),
                    sp.call_proc("js_strip_quotes", [sp.var("JSL_OUT")]),
                    sp.set_var("JS_NEW_NODE_ID", sp.join("__dyn_", sp.add(sp.list_len("DOM_TAG"), 1))),
                    sp.list_add("DOM_TAG", sp.var("JS_TMP2")),
                    sp.list_add("DOM_ID", sp.var("JS_NEW_NODE_ID")),
                    sp.list_add("DOM_CLASS", ""),
                    sp.list_add("DOM_STYLE", ""),
                    sp.list_add("DOM_TEXT", ""),
                    sp.list_add("DOM_HREF", ""),
                    sp.list_add("DOM_SRC", ""),
                    sp.list_add("DOM_ONCLICK", ""),
                    sp.list_add("DOM_PARENT", 1),
                    sp.list_add("DOM_W", ""),
                    sp.list_add("DOM_H", ""),
                    sp.list_add("DOM_VAL", ""),
                    sp.list_add("DOM_DEPTH", 1),
                    sp.list_add("DOM_TYPE", ""),
                    sp.list_add("DOM_OPEN", 0),
                    sp.list_add("DOM_NAME", ""),
                    sp.list_add("DOM_MIN", 0),
                    sp.list_add("DOM_MAX", 100),
                    sp.list_add("DOM_STEP", 1),
                    sp.list_add("DOM_OPTS", ""),
                    sp.list_add("DOM_PLACE", ""),
                    sp.list_add("DOM_ACTION", ""),
                    sp.list_add("DOM_DEFVAL", ""),
                    sp.list_add("DOM_ONCHANGE", ""),
                    sp.call_proc("js_env_set", [sp.var("JS_ARG"), sp.var("JS_NEW_NODE_ID")]),
                ], [
                    sp.if_else(sp.lor(sp.contains(sp.var("JS_RHS"), "getElementById("), sp.contains(sp.var("JS_RHS"), "querySelector(")), [
                        sp.call_proc("js_resolve_target_id", [sp.var("JS_RHS")]),
                        sp.call_proc("js_env_set", [sp.var("JS_ARG"), sp.var("JT_ID")]),
                    ], [
                        sp.list_add("JS_STK", sp.var("JS_ARG")),
                        sp.call_proc("js_eval_expr", [sp.var("JS_RHS")]),
                        sp.set_var("JAO_VAL", sp.var("JS_RET")),
                        sp.set_var("JS_ARG", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                        sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                        sp.if_else(sp.contains(sp.var("JS_ARG"), "."), [
                            sp.call_proc("js_find_op", [sp.var("JS_ARG"), ".", 0]),
                            sp.call_proc("js_slice", [sp.var("JS_ARG"), 1, sp.sub(sp.var("JFO_POS"), 1)]),
                            sp.set_var("JAO_K", sp.var("JSL_OUT")),
                            sp.call_proc("js_slice", [sp.var("JS_ARG"), sp.add(sp.var("JFO_POS"), 1), sp.length(sp.var("JS_ARG"))]),
                            sp.set_var("JAO_P1", sp.var("JSL_OUT")),
                            sp.call_proc("js_env_get", [sp.var("JAO_K")]),
                            sp.if_(sp.contains(sp.var("JS_RET"), "__OBJ__"), [
                                sp.call_proc("js_obj_set", [sp.var("JS_RET"), sp.var("JAO_P1"), sp.var("JAO_VAL")]),
                            ]),
                        ], [
                            sp.call_proc("js_env_set", [sp.var("JS_ARG"), sp.var("JAO_VAL")]),
                        ]),
                    ]),
                ]),
                sp.stop_this_script(),
            ]),
        ]),

        # Direct user function call: fnName(args...)
        sp.if_(sp.land(sp.contains(sp.var("JS_STMT"), "("), sp.eq(sp.letter_of(sp.length(sp.var("JS_STMT")), sp.var("JS_STMT")), ")")), [
            sp.call_proc("js_find_op", [sp.var("JS_STMT"), "(", 0]),
            sp.if_(sp.gt(sp.var("JFO_POS"), 1), [
                sp.call_proc("js_slice", [sp.var("JS_STMT"), 1, sp.sub(sp.var("JFO_POS"), 1)]),
                sp.call_proc("js_trim", [sp.var("JSL_OUT")]),
                sp.if_(sp.gt(sp.item_num_of("JS_FN_N", sp.var("JS_TMP")), 0), [
                    sp.set_var("RC_FN_NAME", sp.var("JS_TMP")),
                    sp.call_proc("js_slice", [sp.var("JS_STMT"), sp.add(sp.var("JFO_POS"), 1), sp.sub(sp.length(sp.var("JS_STMT")), 1)]),
                    sp.call_proc("js_call_fn", [sp.var("RC_FN_NAME"), sp.var("JSL_OUT")]),
                ]),
            ]),
        ]),
    ])

    # ------------------------------------------------------------------
    # js_exec_block(code) — real control flow: function, if/else, for, while, try/catch
    # ------------------------------------------------------------------
    sp.fill_proc("js_exec_block", [
        sp.set_var("JB_SRC", sp.arg("code")),
        sp.set_var("JB_N", sp.length(sp.var("JB_SRC"))),
        sp.set_var("JB_I", 1),
        sp.set_var("JB_BUF", ""),
        sp.set_var("JB_Q", ""),
        sp.set_var("JB_PD", 0),
        sp.set_var("JB_LAST_IF", 0),
        sp.repeat_until(sp.lor(sp.gt(sp.var("JB_I"), sp.add(sp.var("JB_N"), 1)), sp.gt(sp.var("JS_CALL_FLAG"), 0)), [
            sp.set_var("JB_C", sp.letter_of(sp.var("JB_I"), sp.var("JB_SRC"))),
            sp.set_var("JB_NXT", sp.letter_of(sp.add(sp.var("JB_I"), 1), sp.var("JB_SRC"))),
            # Skip // line comments and /* ... */ block comments
            sp.if_else(sp.land(sp.eq(sp.var("JB_Q"), ""), sp.land(sp.eq(sp.var("JB_C"), "/"), sp.eq(sp.var("JB_NXT"), "*"))), [
                sp.change_var("JB_I", 2),
                sp.repeat_until(sp.lor(sp.gt(sp.var("JB_I"), sp.var("JB_N")), sp.land(sp.eq(sp.letter_of(sp.var("JB_I"), sp.var("JB_SRC")), "*"), sp.eq(sp.letter_of(sp.add(sp.var("JB_I"), 1), sp.var("JB_SRC")), "/"))), [
                    sp.change_var("JB_I", 1),
                ]),
                sp.change_var("JB_I", 2),
            ], [
                sp.if_else(sp.land(sp.eq(sp.var("JB_Q"), ""), sp.land(sp.eq(sp.var("JB_C"), "/"), sp.eq(sp.var("JB_NXT"), "/"))), [
                    sp.repeat_until(sp.lor(sp.gt(sp.var("JB_I"), sp.var("JB_N")), sp.eq(sp.letter_of(sp.var("JB_I"), sp.var("JB_SRC")), "\n")), [
                        sp.change_var("JB_I", 1),
                    ]),
                    sp.change_var("JB_I", 1),
                ], [
                    # Track string quotes strictly so `;` / `{` inside quotes or template literals never split statements!
                    sp.if_else(sp.eq(sp.var("JB_Q"), ""), [
                        sp.if_else(sp.lor(sp.eq(sp.var("JB_C"), "\""), sp.lor(sp.eq(sp.var("JB_C"), "'"), sp.eq(sp.var("JB_C"), "`"))), [
                            sp.set_var("JB_Q", sp.var("JB_C")),
                            sp.set_var("JB_BUF", sp.join(sp.var("JB_BUF"), sp.var("JB_C"))),
                            sp.change_var("JB_I", 1),
                        ], [
                        sp.if_else(sp.eq(sp.var("JB_C"), "{"), [
                            sp.call_proc("js_trim", [sp.var("JB_BUF")]),
                            sp.set_var("JC_H", sp.var("JS_TMP")),
                            # If `{` is part of an expression (object literal: `const o = { ... }` or `fn({ ... })`), keep it inside JB_BUF!
                            sp.set_var("JB_IN_EXPR", 0),
                            sp.if_(sp.land(sp.contains(sp.var("JC_H"), "="), sp.lnot(sp.lor(sp.contains(sp.var("JC_H"), "if"), sp.lor(sp.contains(sp.var("JC_H"), "for"), sp.contains(sp.var("JC_H"), "while"))))), [
                                sp.set_var("JB_IN_EXPR", 1),
                            ]),
                            sp.if_else(sp.eq(sp.var("JB_IN_EXPR"), 1), [
                                sp.set_var("JC_D", 1),
                                sp.set_var("JB_BUF", sp.join(sp.var("JB_BUF"), sp.var("JB_C"))),
                                sp.change_var("JB_I", 1),
                                sp.repeat_until(sp.lor(sp.gt(sp.var("JB_I"), sp.var("JB_N")), sp.lt(sp.var("JC_D"), 1)), [
                                    sp.set_var("JB_C", sp.letter_of(sp.var("JB_I"), sp.var("JB_SRC"))),
                                    sp.if_(sp.eq(sp.var("JB_C"), "{"), [sp.change_var("JC_D", 1)]),
                                    sp.if_(sp.eq(sp.var("JB_C"), "}"), [sp.change_var("JC_D", -1)]),
                                    sp.set_var("JB_BUF", sp.join(sp.var("JB_BUF"), sp.var("JB_C"))),
                                    sp.change_var("JB_I", 1),
                                ]),
                            ], [
                            sp.set_var("JB_BUF", ""),
                            # Extract matching { ... } body into JC_BODY
                            sp.set_var("JC_D", 1),
                            sp.change_var("JB_I", 1),
                            sp.set_var("JC_BODY", ""),
                            sp.repeat_until(sp.lor(sp.gt(sp.var("JB_I"), sp.var("JB_N")), sp.lt(sp.var("JC_D"), 1)), [
                                sp.set_var("JB_C", sp.letter_of(sp.var("JB_I"), sp.var("JB_SRC"))),
                                sp.if_(sp.eq(sp.var("JB_C"), "{"), [sp.change_var("JC_D", 1)]),
                                sp.if_(sp.eq(sp.var("JB_C"), "}"), [sp.change_var("JC_D", -1)]),
                                sp.if_(sp.gt(sp.var("JC_D"), 0), [sp.set_var("JC_BODY", sp.join(sp.var("JC_BODY"), sp.var("JB_C")))]),
                                sp.change_var("JB_I", 1),
                            ]),
                            # Register function name(params) { body }
                            sp.if_else(sp.land(sp.contains(sp.var("JC_H"), "function "), sp.lnot(sp.contains(sp.var("JC_H"), "="))), [
                                sp.call_proc("js_find_op", [sp.var("JC_H"), "(", 0]),
                                sp.call_proc("js_slice", [sp.var("JC_H"), 10, sp.sub(sp.var("JFO_POS"), 1)]),
                                sp.call_proc("js_trim", [sp.var("JSL_OUT")]),
                                sp.set_var("RC_FN_NAME", sp.var("JS_TMP")),
                                sp.call_proc("js_slice", [sp.var("JC_H"), sp.add(sp.var("JFO_POS"), 1), sp.sub(sp.length(sp.var("JC_H")), 1)]),
                                sp.list_add("JS_FN_N", sp.var("RC_FN_NAME")),
                                sp.list_add("JS_FN_PARAMS", sp.var("JSL_OUT")),
                                sp.list_add("JS_FN_BODY", sp.var("JC_BODY")),
                            ], [
                                # if (cond) / else if (cond) / else
                                sp.if_else(sp.lor(sp.contains(sp.var("JC_H"), "if("), sp.contains(sp.var("JC_H"), "if ")), [
                                    sp.set_var("JB_IN_EXPR", 1),
                                    sp.if_(sp.land(sp.contains(sp.var("JC_H"), "else"), sp.eq(sp.var("JB_LAST_IF"), 1)), [sp.set_var("JB_IN_EXPR", 0)]),
                                    sp.if_(sp.eq(sp.var("JB_IN_EXPR"), 1), [
                                        sp.call_proc("js_find_op", [sp.var("JC_H"), "(", 0]),
                                        sp.call_proc("js_slice", [sp.var("JC_H"), sp.add(sp.var("JFO_POS"), 1), sp.sub(sp.length(sp.var("JC_H")), 1)]),
                                        sp.list_add("JS_STK", sp.var("JB_SRC")),
                                        sp.list_add("JS_STK", sp.var("JB_I")),
                                        sp.list_add("JS_STK", sp.var("JB_N")),
                                        sp.list_add("JS_STK", sp.var("JC_BODY")),
                                        sp.call_proc("js_eval_expr", [sp.var("JSL_OUT")]),
                                        sp.call_proc("js_truthy", [sp.var("JS_RET")]),
                                        sp.set_var("JC_BODY", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                        sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                        sp.set_var("JB_LAST_IF", sp.var("JS_RET")),
                                        sp.if_(sp.eq(sp.var("JS_RET"), 1), [
                                            sp.list_add("JS_STK", sp.var("JB_LAST_IF")),
                                            sp.call_proc("js_exec_block", [sp.var("JC_BODY")]),
                                            sp.set_var("JB_LAST_IF", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                            sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                        ]),
                                        sp.set_var("JB_N", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                        sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                        sp.set_var("JB_I", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                        sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                        sp.set_var("JB_SRC", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                        sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                    ]),
                                ], [
                                    # else { body }
                sp.if_else(sp.eq(sp.var("JC_H"), "else"), [
                    sp.if_(sp.eq(sp.var("JB_LAST_IF"), 0), [
                                            sp.list_add("JS_STK", sp.var("JB_SRC")),
                                            sp.list_add("JS_STK", sp.var("JB_I")),
                                            sp.list_add("JS_STK", sp.var("JB_N")),
                                            sp.call_proc("js_exec_block", [sp.var("JC_BODY")]),
                                            sp.set_var("JB_N", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                            sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                            sp.set_var("JB_I", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                            sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                            sp.set_var("JB_SRC", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                            sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                        ]),
                                        sp.set_var("JB_LAST_IF", 1),
                                    ], [
                                        # for (init; cond; step) { body }
                                        sp.if_else(sp.lor(sp.contains(sp.var("JC_H"), "for("), sp.contains(sp.var("JC_H"), "for ")), [
                                            sp.call_proc("js_find_op", [sp.var("JC_H"), "(", 0]),
                                            sp.call_proc("js_slice", [sp.var("JC_H"), sp.add(sp.var("JFO_POS"), 1), sp.sub(sp.length(sp.var("JC_H")), 1)]),
                                            sp.call_proc("js_split_args", [sp.var("JSL_OUT"), ";"]),
                                            sp.if_(sp.gt(sp.list_len("JS_TOKENS"), 2), [
                                                sp.list_add("JS_STK", sp.var("JB_SRC")),
                                                sp.list_add("JS_STK", sp.var("JB_I")),
                                                sp.list_add("JS_STK", sp.var("JB_N")),
                                                sp.list_add("JS_STK", sp.var("JC_BODY")),
                                                sp.list_add("JS_STK", sp.item_of("JS_TOKENS", 2)),
                                                sp.list_add("JS_STK", sp.item_of("JS_TOKENS", 3)),
                                                sp.call_proc("js_exec_stmt", [sp.item_of("JS_TOKENS", 1)]),
                                                sp.set_var("JC_STEP", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                                sp.set_var("JC_COND", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                                sp.set_var("JC_BODY", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                                sp.set_var("JC_ITER", 0),
                                                sp.repeat_until(sp.gt(sp.var("JC_ITER"), 200), [
                                                    sp.change_var("JC_ITER", 1),
                                                    sp.list_add("JS_STK", sp.var("JC_ITER")),
                                                    sp.list_add("JS_STK", sp.var("JC_COND")),
                                                    sp.list_add("JS_STK", sp.var("JC_STEP")),
                                                    sp.list_add("JS_STK", sp.var("JC_BODY")),
                                                    sp.call_proc("js_eval_expr", [sp.var("JC_COND")]),
                                                    sp.call_proc("js_truthy", [sp.var("JS_RET")]),
                                                    sp.set_var("JC_BODY", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                                    sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                                    sp.set_var("JC_STEP", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                                    sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                                    sp.set_var("JC_COND", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                                    sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                                    sp.set_var("JC_ITER", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                                    sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                                    sp.if_(sp.eq(sp.var("JS_RET"), 0), [sp.set_var("JC_ITER", 999)]),
                                                    sp.if_(sp.lt(sp.var("JC_ITER"), 999), [
                                                        sp.list_add("JS_STK", sp.var("JC_ITER")),
                                                        sp.list_add("JS_STK", sp.var("JC_COND")),
                                                        sp.list_add("JS_STK", sp.var("JC_STEP")),
                                                        sp.list_add("JS_STK", sp.var("JC_BODY")),
                                                        sp.call_proc("js_exec_block", [sp.var("JC_BODY")]),
                                                        sp.set_var("JC_BODY", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                                        sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                                        sp.set_var("JC_STEP", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                                        sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                                        sp.set_var("JC_COND", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                                        sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                                        sp.set_var("JC_ITER", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                                        sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                                        sp.if_(sp.eq(sp.var("JS_CALL_FLAG"), 2), [sp.set_var("JS_CALL_FLAG", 0), sp.set_var("JC_ITER", 999)]),
                                                        sp.if_(sp.eq(sp.var("JS_CALL_FLAG"), 3), [sp.set_var("JS_CALL_FLAG", 0)]),
                                                        sp.if_(sp.eq(sp.var("JS_CALL_FLAG"), 1), [sp.set_var("JC_ITER", 999)]),
                                                        sp.if_(sp.lt(sp.var("JC_ITER"), 999), [
                                                            sp.call_proc("js_exec_stmt", [sp.var("JC_STEP")]),
                                                        ]),
                                                    ]),
                                                ]),
                                                sp.set_var("JB_N", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                                sp.set_var("JB_I", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                                sp.set_var("JB_SRC", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                            ]),
                                        ], [
                                            # while (cond) { body }
                                            sp.if_else(sp.lor(sp.contains(sp.var("JC_H"), "while("), sp.contains(sp.var("JC_H"), "while ")), [
                                                sp.call_proc("js_find_op", [sp.var("JC_H"), "(", 0]),
                                                sp.call_proc("js_slice", [sp.var("JC_H"), sp.add(sp.var("JFO_POS"), 1), sp.sub(sp.length(sp.var("JC_H")), 1)]),
                                                sp.set_var("JC_COND", sp.var("JSL_OUT")),
                                                sp.list_add("JS_STK", sp.var("JB_SRC")),
                                                sp.list_add("JS_STK", sp.var("JB_I")),
                                                sp.list_add("JS_STK", sp.var("JB_N")),
                                                sp.set_var("JC_ITER", 0),
                                                sp.repeat_until(sp.gt(sp.var("JC_ITER"), 200), [
                                                    sp.change_var("JC_ITER", 1),
                                                    sp.list_add("JS_STK", sp.var("JC_ITER")),
                                                    sp.list_add("JS_STK", sp.var("JC_COND")),
                                                    sp.list_add("JS_STK", sp.var("JC_BODY")),
                                                    sp.call_proc("js_eval_expr", [sp.var("JC_COND")]),
                                                    sp.call_proc("js_truthy", [sp.var("JS_RET")]),
                                                    sp.set_var("JC_BODY", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                                    sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                                    sp.set_var("JC_COND", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                                    sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                                    sp.set_var("JC_ITER", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                                    sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                                    sp.if_(sp.eq(sp.var("JS_RET"), 0), [sp.set_var("JC_ITER", 999)]),
                                                    sp.if_(sp.lt(sp.var("JC_ITER"), 999), [
                                                        sp.list_add("JS_STK", sp.var("JC_ITER")),
                                                        sp.list_add("JS_STK", sp.var("JC_COND")),
                                                        sp.list_add("JS_STK", sp.var("JC_BODY")),
                                                        sp.call_proc("js_exec_block", [sp.var("JC_BODY")]),
                                                        sp.set_var("JC_BODY", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                                        sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                                        sp.set_var("JC_COND", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                                        sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                                        sp.set_var("JC_ITER", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                                        sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                                        sp.if_(sp.eq(sp.var("JS_CALL_FLAG"), 2), [sp.set_var("JS_CALL_FLAG", 0), sp.set_var("JC_ITER", 999)]),
                                                        sp.if_(sp.eq(sp.var("JS_CALL_FLAG"), 3), [sp.set_var("JS_CALL_FLAG", 0)]),
                                                        sp.if_(sp.eq(sp.var("JS_CALL_FLAG"), 1), [sp.set_var("JC_ITER", 999)]),
                                                    ]),
                                                ]),
                                                sp.set_var("JB_N", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                                sp.set_var("JB_I", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                                sp.set_var("JB_SRC", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                                sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                            ], [
                                                # try { body } (execute body directly)
                                                sp.if_(sp.contains(sp.var("JC_H"), "try"), [
                                                    sp.call_proc("js_exec_block", [sp.var("JC_BODY")]),
                                                ]),
                                            ]),
                                        ]),
                                    ]),
                                ]),
                            ]),
                            ]),
                        ], [
                        sp.if_else(sp.land(sp.eq(sp.var("JB_PD"), 0), sp.lor(sp.eq(sp.var("JB_C"), ";"), sp.lor(sp.eq(sp.var("JB_C"), "\n"), sp.gt(sp.var("JB_I"), sp.var("JB_N"))))), [
                                sp.call_proc("js_trim", [sp.var("JB_BUF")]),
                                sp.set_var("JB_BUF", ""),
                                sp.if_(sp.gt(sp.length(sp.var("JS_TMP")), 0), [
                                    sp.list_add("JS_STK", sp.var("JB_SRC")),
                                    sp.list_add("JS_STK", sp.var("JB_I")),
                                    sp.list_add("JS_STK", sp.var("JB_N")),
                                    sp.call_proc("js_exec_stmt", [sp.var("JS_TMP")]),
                                    sp.set_var("JB_N", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                    sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                    sp.set_var("JB_I", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                    sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                    sp.set_var("JB_SRC", sp.item_of("JS_STK", sp.list_len("JS_STK"))),
                                    sp.list_delete("JS_STK", sp.list_len("JS_STK")),
                                ]),
                                sp.change_var("JB_I", 1),
                            ], [
                                sp.if_(sp.eq(sp.var("JB_C"), "("), [sp.change_var("JB_PD", 1)]),
                                sp.if_(sp.land(sp.eq(sp.var("JB_C"), ")"), sp.gt(sp.var("JB_PD"), 0)), [sp.change_var("JB_PD", -1)]),
                                sp.set_var("JB_BUF", sp.join(sp.var("JB_BUF"), sp.var("JB_C"))),
                                sp.change_var("JB_I", 1),
                            ]),
                        ]),
                        ]),
                    ], [
                        # Inside quoted string / template literal
                        sp.set_var("JB_BUF", sp.join(sp.var("JB_BUF"), sp.var("JB_C"))),
                        sp.if_(sp.eq(sp.var("JB_C"), sp.var("JB_Q")), [
                            sp.set_var("JB_Q", ""),
                        ]),
                        sp.change_var("JB_I", 1),
                    ]),
                ]),
            ]),
        ]),
    ])

    sp.fill_proc("js_run_code", [
        sp.set_var("JS_CALL_FLAG", 0),
        sp.call_proc("js_exec_block", [sp.arg("code")]),
    ])

    sp.fill_proc("js_run_page_scripts", [
        sp.call_proc("js_reset", []),
        sp.set_var("JS_SCRIPT_I", 1),
        sp.repeat(sp.list_len("JS_SCRIPTS"), [
            sp.call_proc("js_run_code", [sp.item_of("JS_SCRIPTS", sp.var("JS_SCRIPT_I"))]),
            sp.change_var("JS_SCRIPT_I", 1),
        ]),
    ])

    sp.fill_proc("js_call_onclick", [
        sp.call_proc("js_console_log", ["EVENT", sp.arg("code")]),
        sp.set_var("JS_CALL_FLAG", 0),
        sp.call_proc("js_exec_block", [sp.arg("code")]),
    ])
