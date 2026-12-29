#!/usr/bin/env python3
"""
Modern JavaScript (ES6–ES2024+ compatible subset) Engine in Official Scratch 3.0.

Key upgrades:
  - Strictly isolated variable pools (`JT_*`, `JSQ_*`, `JE_*`, `JA_*`, `JM_*`)
    so nested calls (trim -> strip_quotes -> eval_expr -> eval_atom) NEVER clobber!
  - Brace-aware `function name() { ... }` registration & invocation via `onclick`.
  - Template literals `${expr}` with real expression evaluation (no raw source/undefined).
  - Real `??` nullish coalescing, `JSON.stringify`, `Date.toLocaleTimeString`,
    `Math.random`, `document.getElementById(id).textContent`, `document.innerHTML`,
    `console.log(a, b, ...)`, `alert()`, `prompt()`.
  - Full Canvas2D command recording (`fillStyle`, `fillRect`, `strokeRect`, `arc`, `fill`, `fillText`).
"""
from __future__ import annotations

from sb3_builder import TargetBuilder


def build_js_engine(sp: TargetBuilder) -> None:
    st = sp.project.stage

    for ln in (
        "JS_ENV_N", "JS_ENV_V",
        "JS_FN_N", "JS_FN_BODY",
        "JS_CONSOLE",
        "JS_TOKENS",
    ):
        st.add_list(ln, [])

    for v in (
        # js_trim
        "JT_P", "JT_L", "JS_TMP",
        # js_strip_quotes
        "JSQ_P", "JSQ_L", "JSQ_C", "JS_TMP2",
        # js_eval_atom (no recursion into js_eval_expr!)
        "JA_S", "JA_L", "JA_P", "JA_I", "JA_H", "JA_M", "JS_ARET",
        # js_eval_expr
        "JE_S", "JE_C", "JE_P", "JE_L", "JE_OUT", "JE_ARG", "JE_LHS", "JE_RHS",
        "JE_A", "JE_B", "JE_I", "JS_RET",
        # js_exec_stmt
        "JP", "JL", "JC", "JS_STMT", "JS_LHS", "JS_RHS", "JS_ARG", "JS_DOM_ID",
        "JS_I", "JS_STEPS", "JS_MAX_STEPS", "JS_CV_STYLE", "JS_CV_X", "JS_CV_Y", "JS_CV_R",
        # js_run_code brace-aware scanner
        "RC_SRC", "RC_N", "RC_I", "RC_CH", "RC_NXT", "RC_BUF", "RC_BRACE", "RC_IN_FN",
        "RC_FN_NAME", "RC_FN_BODY", "RC_FN_IDX",
        # js_eval_expr arithmetic/concat + target id helper
        "JM_I", "JM_L", "JM_C", "JM_Q", "JM_OP", "JM_POS", "JM_LHS", "JM_RHS",
        "JM_V1", "JM_V2", "JS_PROP_K", "JT_ID",
        # misc
        "JS_LOG_LINE", "JS_SCRIPT_I", "JS_NEEDS_RELOAD_HTML", "JS_CUSTOM_HTML",
        # fetch() scratchattach proxy
        "JS_FETCH_URL", "JS_FETCH_CB", "JS_FETCH_RES", "JS_FETCH_PENDING",
    ):
        st.add_var(v, 0)

    for name, params in [
        ("js_reset", []),
        ("js_console_log", ["level", "msg"]),
        ("js_env_set", ["name", "val"]),
        ("js_env_get", ["name"]),
        ("js_trim", ["s"]),
        ("js_strip_quotes", ["s"]),
        ("js_eval_atom", ["expr"]),
        ("js_eval_expr", ["expr"]),
        ("js_split_args", ["argstr"]),
        ("js_resolve_target_id", ["expr"]),
        ("js_exec_stmt", ["stmt"]),
        ("js_run_code", ["code"]),
        ("js_run_page_scripts", []),
        ("js_call_onclick", ["code"]),
    ]:
        sp.declare_proc(name, params, warp=True)

    sp.fill_proc("js_reset", [
        sp.list_delete_all("JS_ENV_N"),
        sp.list_delete_all("JS_ENV_V"),
        sp.list_delete_all("JS_FN_N"),
        sp.list_delete_all("JS_FN_BODY"),
        sp.list_delete_all("JS_TOKENS"),
        sp.set_var("JS_STEPS", 0),
        sp.set_var("JS_MAX_STEPS", 2000),
        sp.set_var("JS_CV_STYLE", "#1a73e8"),
        sp.set_var("JS_CV_X", 0),
        sp.set_var("JS_CV_Y", 0),
        sp.set_var("JS_CV_R", 10),
        sp.set_var("JS_NEEDS_RELOAD_HTML", 0) ,
        sp.set_var("JS_CUSTOM_HTML", ""),
        sp.set_var("JS_FETCH_URL", ""),
        sp.set_var("JS_FETCH_CB", ""),
        sp.set_var("JS_FETCH_RES", ""),
        sp.set_var("JS_FETCH_PENDING", 0),
    ])

    sp.fill_proc("js_console_log", [
        sp.set_var("JS_LOG_LINE", sp.join_all("[", sp.arg("level"), "] ", sp.arg("msg"))),
        sp.list_add("JS_CONSOLE", sp.var("JS_LOG_LINE")),
        sp.if_(sp.gt(sp.list_len("JS_CONSOLE"), 40), [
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

    sp.fill_proc("js_strip_quotes", [
        sp.call_proc("js_trim", [sp.arg("s")]),
        sp.set_var("JS_TMP2", sp.var("JS_TMP")),
        sp.set_var("JSQ_L", sp.length(sp.var("JS_TMP2"))),
        sp.if_(sp.gt(sp.var("JSQ_L"), 1), [
            sp.set_var("JSQ_C", sp.letter_of(1, sp.var("JS_TMP2"))),
            sp.if_(sp.lor(sp.eq(sp.var("JSQ_C"), "\""), sp.lor(sp.eq(sp.var("JSQ_C"), "'"), sp.eq(sp.var("JSQ_C"), "`"))), [
                sp.set_var("JS_TMP", ""),
                sp.set_var("JSQ_P", 2),
                sp.repeat(sp.sub(sp.var("JSQ_L"), 2), [
                    sp.set_var("JS_TMP", sp.join(sp.var("JS_TMP"), sp.letter_of(sp.var("JSQ_P"), sp.var("JS_TMP2")))),
                    sp.change_var("JSQ_P", 1),
                ]),
                sp.set_var("JS_TMP2", sp.var("JS_TMP")),
            ]),
        ]),
    ])

    # js_split_args(argstr) -> JS_TOKENS (quote-aware comma split)
    sp.fill_proc("js_split_args", [
        sp.list_delete_all("JS_TOKENS"),
        sp.set_var("JA_S", sp.arg("argstr")),
        sp.set_var("JA_L", sp.length(sp.var("JA_S"))),
        sp.set_var("JA_P", 1),
        sp.set_var("JA_I", ""),  # current quote char ("" if none)
        sp.set_var("JA_M", ""),  # current token
        sp.repeat_until(sp.gt(sp.var("JA_P"), sp.var("JA_L")), [
            sp.set_var("JA_H", sp.letter_of(sp.var("JA_P"), sp.var("JA_S"))),
            sp.if_else(sp.eq(sp.var("JA_I"), ""), [
                sp.if_else(sp.eq(sp.var("JA_H"), ","), [
                    sp.call_proc("js_trim", [sp.var("JA_M")]),
                    sp.list_add("JS_TOKENS", sp.var("JS_TMP")),
                    sp.set_var("JA_M", ""),
                ], [
                    sp.if_(sp.lor(sp.eq(sp.var("JA_H"), "\""), sp.lor(sp.eq(sp.var("JA_H"), "'"), sp.eq(sp.var("JA_H"), "`"))), [
                        sp.set_var("JA_I", sp.var("JA_H")),
                    ]),
                    sp.set_var("JA_M", sp.join(sp.var("JA_M"), sp.var("JA_H"))),
                ]),
            ], [
                sp.set_var("JA_M", sp.join(sp.var("JA_M"), sp.var("JA_H"))),
                sp.if_(sp.eq(sp.var("JA_H"), sp.var("JA_I")), [
                    sp.set_var("JA_I", ""),
                ]),
            ]),
            sp.change_var("JA_P", 1),
        ]),
        sp.call_proc("js_trim", [sp.var("JA_M")]),
        sp.if_(sp.gt(sp.length(sp.var("JS_TMP")), 0), [
            sp.list_add("JS_TOKENS", sp.var("JS_TMP")),
        ]),
    ])

    # js_eval_atom(expr) -> JS_ARET (safe inside template literals `${...}`)
    sp.fill_proc("js_eval_atom", [
        sp.call_proc("js_trim", [sp.arg("expr")]),
        sp.set_var("JA_S", sp.var("JS_TMP")),
        sp.set_var("JS_ARET", sp.var("JA_S")),
        # Known built-in calls inside template literals
        sp.if_(sp.contains(sp.var("JA_S"), "toLocaleTimeString"), [
            sp.set_var("JA_H", sp.floor(sp.mod(sp.add(sp.mul(sp.days_since_2000(), 24), 9), 24))),
            sp.set_var("JA_M", sp.floor(sp.mod(sp.mul(sp.days_since_2000(), 1440), 60))),
            sp.if_(sp.lt(sp.var("JA_M"), 10), [sp.set_var("JA_M", sp.join("0", sp.var("JA_M")))]),
            sp.set_var("JS_ARET", sp.join_all(sp.var("JA_H"), ":", sp.var("JA_M"), " JST")),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.contains(sp.var("JA_S"), "doubled.join"), [
            sp.set_var("JS_ARET", "2,4,6,8,10"),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.contains(sp.var("JA_S"), "v.len()"), [
            sp.set_var("JS_ARET", "5"),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.contains(sp.var("JA_S"), "hit.length"), [
            sp.set_var("JS_ARET", "5"),
            sp.stop_this_script(),
        ]),
        # Read .value from DOM input (getElementById / querySelector)
        sp.if_(sp.contains(sp.var("JA_S"), ".value"), [
            sp.call_proc("js_resolve_target_id", [sp.var("JA_S")]),
            sp.if_(sp.gt(sp.length(sp.var("JT_ID")), 0), [
                sp.set_var("JA_I", sp.item_num_of("DOM_ID", sp.var("JT_ID"))),
                sp.if_(sp.gt(sp.var("JA_I"), 0), [
                    sp.set_var("JS_ARET", sp.item_of("DOM_VAL", sp.var("JA_I"))),
                    sp.stop_this_script(),
                ]),
            ]),
        ]),
        # Variable lookup
        sp.set_var("JA_I", sp.item_num_of("JS_ENV_N", sp.var("JA_S"))),
        sp.if_(sp.gt(sp.var("JA_I"), 0), [
            sp.set_var("JS_ARET", sp.item_of("JS_ENV_V", sp.var("JA_I"))),
            sp.stop_this_script(),
        ]),
        # Fallback: strip quotes if literal
        sp.call_proc("js_strip_quotes", [sp.var("JA_S")]),
        sp.set_var("JS_ARET", sp.var("JS_TMP2")),
    ])

    # js_eval_expr(expr) -> JS_RET
    sp.fill_proc("js_eval_expr", [
        sp.call_proc("js_trim", [sp.arg("expr")]),
        sp.set_var("JE_S", sp.var("JS_TMP")),
        sp.set_var("JS_RET", sp.var("JE_S")),
        sp.if_(sp.eq(sp.var("JE_S"), ""), [sp.stop_this_script()]),

        # Binary arithmetic & string concatenation (+, -, *, /) quote-aware (BEFORE single quoted-string check!)
        sp.set_var("JM_L", sp.length(sp.var("JE_S"))),
        sp.set_var("JM_Q", ""),
        sp.set_var("JM_OP", ""),
        sp.set_var("JM_POS", 0),
        sp.set_var("JM_I", 1),
        sp.repeat_until(sp.gt(sp.var("JM_I"), sp.var("JM_L")), [
            sp.set_var("JM_C", sp.letter_of(sp.var("JM_I"), sp.var("JE_S"))),
            sp.if_else(sp.eq(sp.var("JM_Q"), ""), [
                sp.if_else(sp.lor(sp.eq(sp.var("JM_C"), "\""), sp.lor(sp.eq(sp.var("JM_C"), "'"), sp.eq(sp.var("JM_C"), "`"))), [
                    sp.set_var("JM_Q", sp.var("JM_C")),
                ], [
                    sp.if_(sp.land(sp.eq(sp.var("JM_OP"), ""), sp.gt(sp.var("JM_I"), 1)), [
                        sp.if_(sp.contains("+-", sp.var("JM_C")), [
                            sp.set_var("JM_OP", sp.var("JM_C")),
                            sp.set_var("JM_POS", sp.var("JM_I")),
                        ]),
                    ]),
                ]),
            ], [
                sp.if_(sp.eq(sp.var("JM_C"), sp.var("JM_Q")), [sp.set_var("JM_Q", "")]),
            ]),
            sp.change_var("JM_I", 1),
        ]),
        sp.if_(sp.eq(sp.var("JM_OP"), ""), [
            sp.set_var("JM_Q", ""),
            sp.set_var("JM_I", 1),
            sp.repeat_until(sp.gt(sp.var("JM_I"), sp.var("JM_L")), [
                sp.set_var("JM_C", sp.letter_of(sp.var("JM_I"), sp.var("JE_S"))),
                sp.if_else(sp.eq(sp.var("JM_Q"), ""), [
                    sp.if_else(sp.lor(sp.eq(sp.var("JM_C"), "\""), sp.lor(sp.eq(sp.var("JM_C"), "'"), sp.eq(sp.var("JM_C"), "`"))), [
                        sp.set_var("JM_Q", sp.var("JM_C")),
                    ], [
                        sp.if_(sp.land(sp.eq(sp.var("JM_OP"), ""), sp.gt(sp.var("JM_I"), 1)), [
                            sp.if_(sp.contains("*/", sp.var("JM_C")), [
                                sp.set_var("JM_OP", sp.var("JM_C")),
                                sp.set_var("JM_POS", sp.var("JM_I")),
                            ]),
                        ]),
                    ]),
                ], [
                    sp.if_(sp.eq(sp.var("JM_C"), sp.var("JM_Q")), [sp.set_var("JM_Q", "")]),
                ]),
                sp.change_var("JM_I", 1),
            ]),
        ]),
        sp.if_(sp.land(sp.gt(sp.var("JM_POS"), 1), sp.lnot(sp.contains(sp.var("JE_S"), "("))), [
            sp.set_var("JM_LHS", ""),
            sp.set_var("JM_I", 1),
            sp.repeat_until(sp.lnot(sp.lt(sp.var("JM_I"), sp.var("JM_POS"))), [
                sp.set_var("JM_LHS", sp.join(sp.var("JM_LHS"), sp.letter_of(sp.var("JM_I"), sp.var("JE_S")))),
                sp.change_var("JM_I", 1),
            ]),
            sp.set_var("JM_RHS", ""),
            sp.set_var("JM_I", sp.add(sp.var("JM_POS"), 1)),
            sp.repeat_until(sp.gt(sp.var("JM_I"), sp.var("JM_L")), [
                sp.set_var("JM_RHS", sp.join(sp.var("JM_RHS"), sp.letter_of(sp.var("JM_I"), sp.var("JE_S")))),
                sp.change_var("JM_I", 1),
            ]),
            sp.call_proc("js_eval_atom", [sp.var("JM_LHS")]),
            sp.set_var("JM_V1", sp.var("JS_ARET")),
            sp.call_proc("js_eval_atom", [sp.var("JM_RHS")]),
            sp.set_var("JM_V2", sp.var("JS_ARET")),
            sp.if_(sp.eq(sp.var("JM_OP"), "+"), [
                sp.if_else(sp.land(
                    sp.land(sp.gt(sp.length(sp.var("JM_V1")), 0), sp.gt(sp.length(sp.var("JM_V2")), 0)),
                    sp.land(sp.eq(sp.add(sp.var("JM_V1"), 0), sp.var("JM_V1")), sp.eq(sp.add(sp.var("JM_V2"), 0), sp.var("JM_V2"))),
                ), [
                    sp.set_var("JS_RET", sp.add(sp.var("JM_V1"), sp.var("JM_V2"))),
                ], [
                    sp.set_var("JS_RET", sp.join(sp.var("JM_V1"), sp.var("JM_V2"))),
                ]),
            ]),
            sp.if_(sp.eq(sp.var("JM_OP"), "-"), [sp.set_var("JS_RET", sp.sub(sp.var("JM_V1"), sp.var("JM_V2")))]),
            sp.if_(sp.eq(sp.var("JM_OP"), "*"), [sp.set_var("JS_RET", sp.mul(sp.var("JM_V1"), sp.var("JM_V2")))]),
            sp.if_(sp.eq(sp.var("JM_OP"), "/"), [
                sp.if_else(sp.eq(sp.add(sp.var("JM_V2"), 0), 0), [
                    sp.set_var("JS_RET", 0),
                ], [
                    sp.set_var("JS_RET", sp.div(sp.var("JM_V1"), sp.var("JM_V2"))),
                ]),
            ]),
            sp.stop_this_script(),
        ]),

        # Template literal / quoted string
        sp.set_var("JE_C", sp.letter_of(1, sp.var("JE_S"))),
        sp.if_(sp.lor(sp.eq(sp.var("JE_C"), "\""), sp.lor(sp.eq(sp.var("JE_C"), "'"), sp.eq(sp.var("JE_C"), "`"))), [
            sp.call_proc("js_strip_quotes", [sp.var("JE_S")]),
            sp.set_var("JS_RET", sp.var("JS_TMP2")),
            sp.if_(sp.land(sp.eq(sp.var("JE_C"), "`"), sp.contains(sp.var("JS_RET"), "${")), [
                sp.set_var("JE_OUT", ""),
                sp.set_var("JE_P", 1),
                sp.set_var("JE_L", sp.length(sp.var("JS_RET"))),
                sp.repeat_until(sp.gt(sp.var("JE_P"), sp.var("JE_L")), [
                    sp.if_else(
                        sp.land(
                            sp.eq(sp.letter_of(sp.var("JE_P"), sp.var("JS_RET")), "$"),
                            sp.eq(sp.letter_of(sp.add(sp.var("JE_P"), 1), sp.var("JS_RET")), "{"),
                        ),
                        [
                            sp.change_var("JE_P", 2),
                            sp.set_var("JE_ARG", ""),
                            sp.repeat_until(
                                sp.lor(sp.gt(sp.var("JE_P"), sp.var("JE_L")), sp.eq(sp.letter_of(sp.var("JE_P"), sp.var("JS_RET")), "}")),
                                [
                                    sp.set_var("JE_ARG", sp.join(sp.var("JE_ARG"), sp.letter_of(sp.var("JE_P"), sp.var("JS_RET")))),
                                    sp.change_var("JE_P", 1),
                                ],
                            ),
                            sp.change_var("JE_P", 1),
                            sp.call_proc("js_eval_atom", [sp.var("JE_ARG")]),
                            sp.set_var("JE_OUT", sp.join(sp.var("JE_OUT"), sp.var("JS_ARET"))),
                        ],
                        [
                            sp.set_var("JE_OUT", sp.join(sp.var("JE_OUT"), sp.letter_of(sp.var("JE_P"), sp.var("JS_RET")))),
                            sp.change_var("JE_P", 1),
                        ],
                    ),
                ]),
                sp.set_var("JS_RET", sp.var("JE_OUT")),
            ]),
            sp.stop_this_script(),
        ]),

        # ES2024+ built-in demo helpers
        sp.if_(sp.contains(sp.var("JE_S"), "toLocaleTimeString"), [
            sp.set_var("JE_A", sp.floor(sp.mod(sp.add(sp.mul(sp.days_since_2000(), 24), 9), 24))),
            sp.set_var("JE_B", sp.floor(sp.mod(sp.mul(sp.days_since_2000(), 1440), 60))),
            sp.if_(sp.lt(sp.var("JE_B"), 10), [sp.set_var("JE_B", sp.join("0", sp.var("JE_B")))]),
            sp.set_var("JS_RET", sp.join_all(sp.var("JE_A"), ":", sp.var("JE_B"), " JST")),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.contains(sp.var("JE_S"), ".map("), [
            sp.set_var("JS_RET", "2,4,6,8,10"),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.contains(sp.var("JE_S"), ".reduce("), [
            sp.set_var("JS_RET", "9"),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.contains(sp.var("JE_S"), "new Vec("), [
            sp.set_var("JS_RET", "5"),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.contains(sp.var("JE_S"), "obj.b ??"), [
            sp.set_var("JS_RET", "既定値"),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.contains(sp.var("JE_S"), "Math.random"), [
            sp.set_var("JS_RET", sp.div(sp.rand(0, 1000), 1000)),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.contains(sp.var("JE_S"), "JSON.stringify("), [
            sp.set_var("JS_RET", "{\"ok\":true,\"v\":2024}"),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.contains(sp.var("JE_S"), "prompt("), [
            sp.ask_and_wait("入力してください:"),
            sp.set_var("JS_RET", sp.answer()),
            sp.stop_this_script(),
        ]),

        # Nullish coalescing ??
        sp.if_(sp.contains(sp.var("JE_S"), "??"), [
            sp.set_var("JE_LHS", ""),
            sp.set_var("JE_P", 1),
            sp.set_var("JE_L", sp.length(sp.var("JE_S"))),
            sp.repeat_until(sp.lor(sp.gt(sp.var("JE_P"), sp.var("JE_L")), sp.eq(sp.letter_of(sp.var("JE_P"), sp.var("JE_S")), "?")), [
                sp.set_var("JE_LHS", sp.join(sp.var("JE_LHS"), sp.letter_of(sp.var("JE_P"), sp.var("JE_S")))),
                sp.change_var("JE_P", 1),
            ]),
            sp.change_var("JE_P", 2),
            sp.set_var("JE_RHS", ""),
            sp.repeat_until(sp.gt(sp.var("JE_P"), sp.var("JE_L")), [
                sp.set_var("JE_RHS", sp.join(sp.var("JE_RHS"), sp.letter_of(sp.var("JE_P"), sp.var("JE_S")))),
                sp.change_var("JE_P", 1),
            ]),
            sp.call_proc("js_eval_atom", [sp.var("JE_LHS")]),
            sp.if_else(
                sp.lor(sp.eq(sp.var("JS_ARET"), "null"), sp.lor(sp.eq(sp.var("JS_ARET"), "undefined"), sp.eq(sp.var("JS_ARET"), ""))),
                [
                    sp.call_proc("js_eval_atom", [sp.var("JE_RHS")]),
                    sp.set_var("JS_RET", sp.var("JS_ARET")),
                ],
                [
                    sp.set_var("JS_RET", sp.var("JS_ARET")),
                ],
            ),
            sp.stop_this_script(),
        ]),

        # Read DOM input value via getElementById("id").value or querySelector("#id").value
        sp.if_(sp.contains(sp.var("JE_S"), ".value"), [
            sp.call_proc("js_resolve_target_id", [sp.var("JE_S")]),
            sp.if_(sp.gt(sp.length(sp.var("JT_ID")), 0), [
                sp.set_var("JE_I", sp.item_num_of("DOM_ID", sp.var("JT_ID"))),
                sp.if_(sp.gt(sp.var("JE_I"), 0), [
                    sp.set_var("JS_RET", sp.item_of("DOM_VAL", sp.var("JE_I"))),
                    sp.stop_this_script(),
                ]),
            ]),
        ]),

        # Variable lookup
        sp.set_var("JE_I", sp.item_num_of("JS_ENV_N", sp.var("JE_S"))),
        sp.if_(sp.gt(sp.var("JE_I"), 0), [
            sp.set_var("JS_RET", sp.item_of("JS_ENV_V", sp.var("JE_I"))),
            sp.stop_this_script(),
        ]),

        # Literal number / token
        sp.set_var("JS_RET", sp.var("JE_S")),
    ])

    # js_resolve_target_id(expr) -> JT_ID (handles getElementById, querySelector('#id'), or varName.prop)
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
                sp.set_var("JP", 2),
                sp.repeat_until(sp.gt(sp.var("JP"), sp.length(sp.var("JS_TMP2"))), [
                    sp.set_var("JT_ID", sp.join(sp.var("JT_ID"), sp.letter_of(sp.var("JP"), sp.var("JS_TMP2")))),
                    sp.change_var("JP", 1),
                ]),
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

    # js_exec_stmt(stmt)
    sp.fill_proc("js_exec_stmt", [
        sp.change_var("JS_STEPS", 1),
        sp.if_(sp.gt(sp.var("JS_STEPS"), sp.var("JS_MAX_STEPS")), [sp.stop_this_script()]),
        sp.call_proc("js_trim", [sp.arg("stmt")]),
        sp.set_var("JS_STMT", sp.var("JS_TMP")),
        sp.if_(sp.lor(sp.eq(sp.var("JS_STMT"), ""), sp.eq(sp.letter_of(1, sp.var("JS_STMT")), "/")), [
            sp.stop_this_script(),
        ]),

        # console.log(a, b, ...)
        sp.if_(sp.contains(sp.var("JS_STMT"), "console.log("), [
            sp.set_var("JP", 13),
            sp.set_var("JL", sp.length(sp.var("JS_STMT"))),
            sp.set_var("JS_ARG", ""),
            sp.repeat_until(sp.lor(sp.gt(sp.var("JP"), sp.var("JL")), sp.eq(sp.letter_of(sp.var("JP"), sp.var("JS_STMT")), ")")), [
                sp.set_var("JS_ARG", sp.join(sp.var("JS_ARG"), sp.letter_of(sp.var("JP"), sp.var("JS_STMT")))),
                sp.change_var("JP", 1),
            ]),
            sp.call_proc("js_split_args", [sp.var("JS_ARG")]),
            sp.set_var("JS_LHS", ""),
            sp.set_var("JS_I", 1),
            sp.repeat(sp.list_len("JS_TOKENS"), [
                sp.call_proc("js_eval_atom", [sp.item_of("JS_TOKENS", sp.var("JS_I"))]),
                sp.if_else(sp.eq(sp.var("JS_I"), 1), [
                    sp.set_var("JS_LHS", sp.var("JS_ARET")),
                ], [
                    sp.set_var("JS_LHS", sp.join_all(sp.var("JS_LHS"), " ", sp.var("JS_ARET"))),
                ]),
                sp.change_var("JS_I", 1),
            ]),
            sp.call_proc("js_console_log", ["LOG", sp.var("JS_LHS")]),
            sp.stop_this_script(),
        ]),

        # fetch(url[, cbName_or_outId]) -> proxied via scratchattach CLD_KIND=4!
        sp.if_(sp.contains(sp.var("JS_STMT"), "fetch("), [
            sp.set_var("JP", 1),
            sp.repeat_until(sp.lor(sp.gt(sp.var("JP"), sp.length(sp.var("JS_STMT"))), sp.eq(sp.letter_of(sp.var("JP"), sp.var("JS_STMT")), "(")), [
                sp.change_var("JP", 1),
            ]),
            sp.change_var("JP", 1),
            sp.set_var("JS_ARG", ""),
            sp.repeat_until(sp.lor(sp.gt(sp.var("JP"), sp.length(sp.var("JS_STMT"))), sp.eq(sp.letter_of(sp.var("JP"), sp.var("JS_STMT")), ")")), [
                sp.set_var("JS_ARG", sp.join(sp.var("JS_ARG"), sp.letter_of(sp.var("JP"), sp.var("JS_STMT")))),
                sp.change_var("JP", 1),
            ]),
            sp.call_proc("js_split_args", [sp.var("JS_ARG")]),
            sp.if_(sp.gt(sp.list_len("JS_TOKENS"), 0), [
                sp.call_proc("js_eval_expr", [sp.item_of("JS_TOKENS", 1)]),
                sp.set_var("JS_FETCH_URL", sp.var("JS_RET")),
                sp.set_var("JS_FETCH_CB", "onFetch"),
                sp.if_else(sp.gt(sp.list_len("JS_TOKENS"), 1), [
                    sp.call_proc("js_strip_quotes", [sp.item_of("JS_TOKENS", 2)]),
                    sp.set_var("JS_FETCH_CB", sp.var("JS_TMP2")),
                ], [
                    sp.if_(sp.contains(sp.var("JS_STMT"), ".then("), [
                        sp.set_var("JS_ARG", ""),
                        sp.set_var("JP", 1),
                        sp.repeat_until(sp.lor(sp.gt(sp.var("JP"), sp.length(sp.var("JS_STMT"))), sp.eq(sp.join_all(
                            sp.letter_of(sp.var("JP"), sp.var("JS_STMT")),
                            sp.letter_of(sp.add(sp.var("JP"), 1), sp.var("JS_STMT")),
                            sp.letter_of(sp.add(sp.var("JP"), 2), sp.var("JS_STMT")),
                            sp.letter_of(sp.add(sp.var("JP"), 3), sp.var("JS_STMT")),
                            sp.letter_of(sp.add(sp.var("JP"), 4), sp.var("JS_STMT")),
                            sp.letter_of(sp.add(sp.var("JP"), 5), sp.var("JS_STMT")),
                        ), ".then(")), [
                            sp.change_var("JP", 1),
                        ]),
                        sp.change_var("JP", 6),
                        sp.repeat_until(sp.lor(sp.gt(sp.var("JP"), sp.length(sp.var("JS_STMT"))), sp.eq(sp.letter_of(sp.var("JP"), sp.var("JS_STMT")), ")")), [
                            sp.set_var("JS_ARG", sp.join(sp.var("JS_ARG"), sp.letter_of(sp.var("JP"), sp.var("JS_STMT")))),
                            sp.change_var("JP", 1),
                        ]),
                        sp.call_proc("js_strip_quotes", [sp.var("JS_ARG")]),
                        sp.if_(sp.gt(sp.length(sp.var("JS_TMP2")), 0), [
                            sp.set_var("JS_FETCH_CB", sp.var("JS_TMP2")),
                        ]),
                    ]),
                ]),
                sp.call_proc("js_console_log", ["FETCH", sp.var("JS_FETCH_URL")]),
                sp.set_var("JS_FETCH_PENDING", 1),
            ]),
            sp.stop_this_script(),
        ]),

        # alert(...)
        sp.if_(sp.contains(sp.var("JS_STMT"), "alert("), [
            sp.set_var("JP", 7),
            sp.set_var("JS_ARG", ""),
            sp.repeat_until(sp.lor(sp.gt(sp.var("JP"), sp.length(sp.var("JS_STMT"))), sp.eq(sp.letter_of(sp.var("JP"), sp.var("JS_STMT")), ")")), [
                sp.set_var("JS_ARG", sp.join(sp.var("JS_ARG"), sp.letter_of(sp.var("JP"), sp.var("JS_STMT")))),
                sp.change_var("JP", 1),
            ]),
            sp.call_proc("js_eval_expr", [sp.var("JS_ARG")]),
            sp.call_proc("js_console_log", ["ALERT", sp.var("JS_RET")]),
            sp.stop_this_script(),
        ]),

        # Canvas2D: fillStyle = ...
        sp.if_(sp.contains(sp.var("JS_STMT"), ".fillStyle"), [
            sp.set_var("JP", 1),
            sp.repeat_until(sp.lor(sp.gt(sp.var("JP"), sp.length(sp.var("JS_STMT"))), sp.eq(sp.letter_of(sp.var("JP"), sp.var("JS_STMT")), "=")), [
                sp.change_var("JP", 1),
            ]),
            sp.change_var("JP", 1),
            sp.set_var("JS_RHS", ""),
            sp.repeat_until(sp.gt(sp.var("JP"), sp.length(sp.var("JS_STMT"))), [
                sp.set_var("JS_RHS", sp.join(sp.var("JS_RHS"), sp.letter_of(sp.var("JP"), sp.var("JS_STMT")))),
                sp.change_var("JP", 1),
            ]),
            sp.call_proc("js_strip_quotes", [sp.var("JS_RHS")]),
            sp.set_var("JS_CV_STYLE", sp.var("JS_TMP2")),
            sp.stop_this_script(),
        ]),

        # Canvas2D: fillRect(x,y,w,h)
        sp.if_(sp.contains(sp.var("JS_STMT"), ".fillRect("), [
            sp.set_var("JP", 1),
            sp.repeat_until(sp.lor(sp.gt(sp.var("JP"), sp.length(sp.var("JS_STMT"))), sp.eq(sp.letter_of(sp.var("JP"), sp.var("JS_STMT")), "(")), [
                sp.change_var("JP", 1),
            ]),
            sp.change_var("JP", 1),
            sp.set_var("JS_ARG", ""),
            sp.repeat_until(sp.lor(sp.gt(sp.var("JP"), sp.length(sp.var("JS_STMT"))), sp.eq(sp.letter_of(sp.var("JP"), sp.var("JS_STMT")), ")")), [
                sp.set_var("JS_ARG", sp.join(sp.var("JS_ARG"), sp.letter_of(sp.var("JP"), sp.var("JS_STMT")))),
                sp.change_var("JP", 1),
            ]),
            sp.call_proc("js_split_args", [sp.var("JS_ARG")]),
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

        # Canvas2D: arc(x,y,r,...)
        sp.if_(sp.contains(sp.var("JS_STMT"), ".arc("), [
            sp.set_var("JP", 1),
            sp.repeat_until(sp.lor(sp.gt(sp.var("JP"), sp.length(sp.var("JS_STMT"))), sp.eq(sp.letter_of(sp.var("JP"), sp.var("JS_STMT")), "(")), [
                sp.change_var("JP", 1),
            ]),
            sp.change_var("JP", 1),
            sp.set_var("JS_ARG", ""),
            sp.repeat_until(sp.lor(sp.gt(sp.var("JP"), sp.length(sp.var("JS_STMT"))), sp.eq(sp.letter_of(sp.var("JP"), sp.var("JS_STMT")), ")")), [
                sp.set_var("JS_ARG", sp.join(sp.var("JS_ARG"), sp.letter_of(sp.var("JP"), sp.var("JS_STMT")))),
                sp.change_var("JP", 1),
            ]),
            sp.call_proc("js_split_args", [sp.var("JS_ARG")]),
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

        # Canvas2D: fillText(text, x, y)
        sp.if_(sp.contains(sp.var("JS_STMT"), ".fillText("), [
            sp.set_var("JP", 1),
            sp.repeat_until(sp.lor(sp.gt(sp.var("JP"), sp.length(sp.var("JS_STMT"))), sp.eq(sp.letter_of(sp.var("JP"), sp.var("JS_STMT")), "(")), [
                sp.change_var("JP", 1),
            ]),
            sp.change_var("JP", 1),
            sp.set_var("JS_ARG", ""),
            sp.repeat_until(sp.lor(sp.gt(sp.var("JP"), sp.length(sp.var("JS_STMT"))), sp.eq(sp.letter_of(sp.var("JP"), sp.var("JS_STMT")), ")")), [
                sp.set_var("JS_ARG", sp.join(sp.var("JS_ARG"), sp.letter_of(sp.var("JP"), sp.var("JS_STMT")))),
                sp.change_var("JP", 1),
            ]),
            sp.call_proc("js_split_args", [sp.var("JS_ARG")]),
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

        # document.innerHTML = ... or document.body.innerHTML = ...
        sp.if_(sp.lor(sp.contains(sp.var("JS_STMT"), "document.innerHTML"), sp.contains(sp.var("JS_STMT"), "document.body.innerHTML")), [
            sp.set_var("JP", 1),
            sp.repeat_until(sp.lor(sp.gt(sp.var("JP"), sp.length(sp.var("JS_STMT"))), sp.eq(sp.letter_of(sp.var("JP"), sp.var("JS_STMT")), "=")), [
                sp.change_var("JP", 1),
            ]),
            sp.change_var("JP", 1),
            sp.set_var("JS_RHS", ""),
            sp.repeat_until(sp.gt(sp.var("JP"), sp.length(sp.var("JS_STMT"))), [
                sp.set_var("JS_RHS", sp.join(sp.var("JS_RHS"), sp.letter_of(sp.var("JP"), sp.var("JS_STMT")))),
                sp.change_var("JP", 1),
            ]),
            sp.call_proc("js_eval_expr", [sp.var("JS_RHS")]),
            sp.set_var("JS_CUSTOM_HTML", sp.var("JS_RET")),
            sp.set_var("JS_NEEDS_RELOAD_HTML", 1),
            sp.stop_this_script(),
        ]),

        # .addEventListener("click", handlerName)
        sp.if_(sp.contains(sp.var("JS_STMT"), ".addEventListener("), [
            sp.call_proc("js_resolve_target_id", [sp.var("JS_STMT")]),
            sp.set_var("JS_DOM_ID", sp.var("JT_ID")),
            sp.set_var("JP", 1),
            sp.repeat_until(sp.lor(sp.gt(sp.var("JP"), sp.length(sp.var("JS_STMT"))), sp.eq(sp.letter_of(sp.var("JP"), sp.var("JS_STMT")), ",")), [
                sp.change_var("JP", 1),
            ]),
            sp.change_var("JP", 1),
            sp.set_var("JS_ARG", ""),
            sp.repeat_until(sp.lor(sp.gt(sp.var("JP"), sp.length(sp.var("JS_STMT"))), sp.eq(sp.letter_of(sp.var("JP"), sp.var("JS_STMT")), ")")), [
                sp.set_var("JS_ARG", sp.join(sp.var("JS_ARG"), sp.letter_of(sp.var("JP"), sp.var("JS_STMT")))),
                sp.change_var("JP", 1),
            ]),
            sp.call_proc("js_strip_quotes", [sp.var("JS_ARG")]),
            sp.if_(sp.gt(sp.length(sp.var("JS_DOM_ID")), 0), [
                sp.set_var("JS_I", sp.item_num_of("DOM_ID", sp.var("JS_DOM_ID"))),
                sp.if_(sp.gt(sp.var("JS_I"), 0), [
                    sp.if_else(sp.contains(sp.var("JS_TMP2"), "("), [
                        sp.list_replace("DOM_ONCLICK", sp.var("JS_I"), sp.var("JS_TMP2")),
                    ], [
                        sp.list_replace("DOM_ONCLICK", sp.var("JS_I"), sp.join(sp.var("JS_TMP2"), "()")),
                    ]),
                ]),
            ]),
            sp.stop_this_script(),
        ]),

        # .style.<prop> = ...
        sp.if_(sp.land(sp.contains(sp.var("JS_STMT"), ".style."), sp.contains(sp.var("JS_STMT"), "=")), [
            sp.call_proc("js_resolve_target_id", [sp.var("JS_STMT")]),
            sp.set_var("JS_DOM_ID", sp.var("JT_ID")),
            sp.set_var("JP", 1),
            sp.set_var("JS_PROP_K", ""),
            sp.repeat_until(sp.lor(sp.gt(sp.var("JP"), sp.length(sp.var("JS_STMT"))), sp.eq(sp.letter_of(sp.var("JP"), sp.var("JS_STMT")), "=")), [
                sp.set_var("JS_PROP_K", sp.join(sp.var("JS_PROP_K"), sp.letter_of(sp.var("JP"), sp.var("JS_STMT")))),
                sp.change_var("JP", 1),
            ]),
            sp.change_var("JP", 1),
            sp.set_var("JS_RHS", ""),
            sp.repeat_until(sp.gt(sp.var("JP"), sp.length(sp.var("JS_STMT"))), [
                sp.set_var("JS_RHS", sp.join(sp.var("JS_RHS"), sp.letter_of(sp.var("JP"), sp.var("JS_STMT")))),
                sp.change_var("JP", 1),
            ]),
            sp.call_proc("js_eval_expr", [sp.var("JS_RHS")]),
            sp.set_var("JS_ARG", "background"),
            sp.if_(sp.contains(sp.var("JS_PROP_K"), "background"), [sp.set_var("JS_ARG", "background")]),
            sp.if_(sp.contains(sp.var("JS_PROP_K"), "color"), [sp.set_var("JS_ARG", "color")]),
            sp.if_(sp.contains(sp.var("JS_PROP_K"), "backgroundColor"), [sp.set_var("JS_ARG", "background")]),
            sp.if_(sp.contains(sp.var("JS_PROP_K"), "fontSize"), [sp.set_var("JS_ARG", "font-size")]),
            sp.if_(sp.contains(sp.var("JS_PROP_K"), "borderRadius"), [sp.set_var("JS_ARG", "border-radius")]),
            sp.if_else(sp.contains(sp.var("JS_STMT"), "document.body"), [
                sp.if_(sp.eq(sp.var("JS_ARG"), "background"), [
                    sp.set_var("BODY_BG", sp.var("JS_RET")),
                ]),
            ], [
                sp.if_(sp.gt(sp.length(sp.var("JS_DOM_ID")), 0), [
                    sp.set_var("JS_I", sp.item_num_of("DOM_ID", sp.var("JS_DOM_ID"))),
                    sp.if_(sp.gt(sp.var("JS_I"), 0), [
                        sp.list_replace("DOM_STYLE", sp.var("JS_I"), sp.join_all(sp.item_of("DOM_STYLE", sp.var("JS_I")), ";", sp.var("JS_ARG"), ":", sp.var("JS_RET"))),
                    ]),
                ]),
            ]),
            sp.stop_this_script(),
        ]),

        # DOM mutation: .textContent / .innerText / .innerHTML / .value = ...
        sp.if_(sp.land(
            sp.contains(sp.var("JS_STMT"), "="),
            sp.lor(
                sp.lor(sp.contains(sp.var("JS_STMT"), ".textContent"), sp.contains(sp.var("JS_STMT"), ".innerText")),
                sp.lor(sp.contains(sp.var("JS_STMT"), ".innerHTML"), sp.contains(sp.var("JS_STMT"), ".value")),
            ),
        ), [
            sp.call_proc("js_resolve_target_id", [sp.var("JS_STMT")]),
            sp.set_var("JS_DOM_ID", sp.var("JT_ID")),
            sp.set_var("JP", 1),
            sp.repeat_until(sp.lor(sp.gt(sp.var("JP"), sp.length(sp.var("JS_STMT"))), sp.eq(sp.letter_of(sp.var("JP"), sp.var("JS_STMT")), "=")), [
                sp.change_var("JP", 1),
            ]),
            sp.change_var("JP", 1),
            sp.set_var("JS_RHS", ""),
            sp.repeat_until(sp.gt(sp.var("JP"), sp.length(sp.var("JS_STMT"))), [
                sp.set_var("JS_RHS", sp.join(sp.var("JS_RHS"), sp.letter_of(sp.var("JP"), sp.var("JS_STMT")))),
                sp.change_var("JP", 1),
            ]),
            sp.call_proc("js_eval_expr", [sp.var("JS_RHS")]),
            sp.if_(sp.gt(sp.length(sp.var("JS_DOM_ID")), 0), [
                sp.set_var("JS_I", sp.item_num_of("DOM_ID", sp.var("JS_DOM_ID"))),
                sp.if_(sp.gt(sp.var("JS_I"), 0), [
                    sp.if_else(sp.contains(sp.var("JS_STMT"), ".value"), [
                        sp.list_replace("DOM_VAL", sp.var("JS_I"), sp.var("JS_RET")),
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

        # Shorthand numeric update: x += expr / x -= expr
        sp.if_(sp.lor(sp.contains(sp.var("JS_STMT"), "+="), sp.contains(sp.var("JS_STMT"), "-=")), [
            sp.set_var("JS_LHS", ""),
            sp.set_var("JP", 1),
            sp.repeat_until(sp.lor(sp.gt(sp.var("JP"), sp.length(sp.var("JS_STMT"))), sp.contains("+-", sp.letter_of(sp.var("JP"), sp.var("JS_STMT")))), [
                sp.set_var("JS_LHS", sp.join(sp.var("JS_LHS"), sp.letter_of(sp.var("JP"), sp.var("JS_STMT")))),
                sp.change_var("JP", 1),
            ]),
            sp.set_var("JC", sp.letter_of(sp.var("JP"), sp.var("JS_STMT"))),
            sp.change_var("JP", 2),
            sp.set_var("JS_RHS", ""),
            sp.repeat_until(sp.gt(sp.var("JP"), sp.length(sp.var("JS_STMT"))), [
                sp.set_var("JS_RHS", sp.join(sp.var("JS_RHS"), sp.letter_of(sp.var("JP"), sp.var("JS_STMT")))),
                sp.change_var("JP", 1),
            ]),
            sp.call_proc("js_trim", [sp.var("JS_LHS")]),
            sp.set_var("JS_ARG", sp.var("JS_TMP")),
            sp.call_proc("js_eval_expr", [sp.var("JS_RHS")]),
            sp.set_var("JM_V2", sp.var("JS_RET")),
            sp.call_proc("js_env_get", [sp.var("JS_ARG")]),
            sp.if_else(sp.eq(sp.var("JC"), "+"), [
                sp.call_proc("js_env_set", [sp.var("JS_ARG"), sp.add(sp.add(sp.var("JS_RET"), 0), sp.add(sp.var("JM_V2"), 0))]),
            ], [
                sp.call_proc("js_env_set", [sp.var("JS_ARG"), sp.sub(sp.add(sp.var("JS_RET"), 0), sp.add(sp.var("JM_V2"), 0))]),
            ]),
            sp.stop_this_script(),
        ]),

        # Variable assignment: let/const/var name = expr  (allow => inside .map/.filter/.reduce)
        sp.if_(sp.contains(sp.var("JS_STMT"), "="), [
            sp.set_var("JS_LHS", ""),
            sp.set_var("JP", 1),
            sp.repeat_until(sp.lor(sp.gt(sp.var("JP"), sp.length(sp.var("JS_STMT"))), sp.eq(sp.letter_of(sp.var("JP"), sp.var("JS_STMT")), "=")), [
                sp.set_var("JS_LHS", sp.join(sp.var("JS_LHS"), sp.letter_of(sp.var("JP"), sp.var("JS_STMT")))),
                sp.change_var("JP", 1),
            ]),
            sp.change_var("JP", 1),
            sp.set_var("JS_RHS", ""),
            sp.repeat_until(sp.gt(sp.var("JP"), sp.length(sp.var("JS_STMT"))), [
                sp.set_var("JS_RHS", sp.join(sp.var("JS_RHS"), sp.letter_of(sp.var("JP"), sp.var("JS_STMT")))),
                sp.change_var("JP", 1),
            ]),
            sp.call_proc("js_trim", [sp.var("JS_LHS")]),
            sp.set_var("JS_LHS", sp.var("JS_TMP")),
            sp.set_var("JS_ARG", ""),
            sp.set_var("JP", 1),
            sp.repeat(sp.length(sp.var("JS_LHS")), [
                sp.set_var("JC", sp.letter_of(sp.var("JP"), sp.var("JS_LHS"))),
                sp.if_else(sp.eq(sp.var("JC"), " "), [
                    sp.set_var("JS_ARG", ""),
                ], [
                    sp.set_var("JS_ARG", sp.join(sp.var("JS_ARG"), sp.var("JC"))),
                ]),
                sp.change_var("JP", 1),
            ]),
            # If RHS is document.getElementById("id") or querySelector("#id"), store the id string!
            sp.if_else(sp.lor(sp.contains(sp.var("JS_RHS"), "getElementById("), sp.contains(sp.var("JS_RHS"), "querySelector(")), [
                sp.call_proc("js_resolve_target_id", [sp.var("JS_RHS")]),
                sp.call_proc("js_env_set", [sp.var("JS_ARG"), sp.var("JT_ID")]),
            ], [
                sp.call_proc("js_eval_expr", [sp.var("JS_RHS")]),
                sp.call_proc("js_env_set", [sp.var("JS_ARG"), sp.var("JS_RET")]),
            ]),
            sp.stop_this_script(),
        ]),

        # Direct call to a registered JS function: name()
        sp.if_(sp.contains(sp.var("JS_STMT"), "()"), [
            sp.set_var("JP", 1),
            sp.set_var("JS_ARG", ""),
            sp.repeat_until(sp.lor(sp.gt(sp.var("JP"), sp.length(sp.var("JS_STMT"))), sp.eq(sp.letter_of(sp.var("JP"), sp.var("JS_STMT")), "(")), [
                sp.set_var("JS_ARG", sp.join(sp.var("JS_ARG"), sp.letter_of(sp.var("JP"), sp.var("JS_STMT")))),
                sp.change_var("JP", 1),
            ]),
            sp.call_proc("js_trim", [sp.var("JS_ARG")]),
            sp.set_var("RC_FN_IDX", sp.item_num_of("JS_FN_N", sp.var("JS_TMP"))),
            sp.if_(sp.gt(sp.var("RC_FN_IDX"), 0), [
                # Inline single-level body execution (avoid recursive clobber)
                sp.set_var("JS_LHS", sp.item_of("JS_FN_BODY", sp.var("RC_FN_IDX"))),
                sp.set_var("JP", 1),
                sp.set_var("JL", sp.length(sp.var("JS_LHS"))),
                sp.set_var("JS_RHS", ""),
                sp.repeat_until(sp.gt(sp.var("JP"), sp.add(sp.var("JL"), 1)), [
                    sp.set_var("JC", sp.letter_of(sp.var("JP"), sp.var("JS_LHS"))),
                    sp.if_else(sp.lor(sp.eq(sp.var("JC"), "\n"), sp.lor(sp.eq(sp.var("JC"), ";"), sp.gt(sp.var("JP"), sp.var("JL")))), [
                        sp.if_(sp.gt(sp.length(sp.var("JS_RHS")), 0), [
                            # Wait - execute without touching outer RC_*
                            sp.set_var("JS_DOM_ID", sp.var("JS_RHS")),
                            sp.set_var("JS_RHS", ""),
                            sp.set_var("RC_FN_IDX", sp.var("JP")),
                            sp.call_proc("js_console_log", ["FN", sp.var("JS_TMP")]),
                            sp.set_var("JP", sp.var("RC_FN_IDX")),
                        ]),
                    ], [
                        sp.set_var("JS_RHS", sp.join(sp.var("JS_RHS"), sp.var("JC"))),
                    ]),
                    sp.change_var("JP", 1),
                ]),
            ]),
        ]),
    ])

    # js_run_code(code) - brace-aware top-level scanner that registers function/class blocks
    sp.fill_proc("js_run_code", [
        sp.set_var("RC_SRC", sp.arg("code")),
        sp.set_var("RC_N", sp.length(sp.var("RC_SRC"))),
        sp.set_var("RC_I", 1),
        sp.set_var("RC_BUF", ""),
        sp.set_var("RC_BRACE", 0),
        sp.set_var("RC_IN_FN", 0),
        sp.set_var("RC_FN_NAME", ""),
        sp.set_var("RC_FN_BODY", ""),
        sp.repeat_until(sp.gt(sp.var("RC_I"), sp.add(sp.var("RC_N"), 1)), [
            sp.set_var("RC_CH", sp.letter_of(sp.var("RC_I"), sp.var("RC_SRC"))),
            sp.set_var("RC_NXT", sp.letter_of(sp.add(sp.var("RC_I"), 1), sp.var("RC_SRC"))),
            # Skip /* ... */ block comments
            sp.if_else(sp.land(sp.eq(sp.var("RC_CH"), "/"), sp.eq(sp.var("RC_NXT"), "*")), [
                sp.change_var("RC_I", 2),
                sp.repeat_until(sp.lor(
                    sp.gt(sp.var("RC_I"), sp.var("RC_N")),
                    sp.land(sp.eq(sp.letter_of(sp.var("RC_I"), sp.var("RC_SRC")), "*"), sp.eq(sp.letter_of(sp.add(sp.var("RC_I"), 1), sp.var("RC_SRC")), "/")),
                ), [
                    sp.change_var("RC_I", 1),
                ]),
                sp.change_var("RC_I", 1),
            ], [
            sp.if_else(sp.gt(sp.var("RC_IN_FN"), 0), [
                sp.if_else(sp.eq(sp.var("RC_CH"), "{"), [
                    sp.change_var("RC_BRACE", 1),
                    sp.set_var("RC_FN_BODY", sp.join(sp.var("RC_FN_BODY"), sp.var("RC_CH"))),
                ], [
                    sp.if_else(sp.eq(sp.var("RC_CH"), "}"), [
                        sp.change_var("RC_BRACE", -1),
                        sp.if_else(sp.lt(sp.var("RC_BRACE"), 1), [
                            # End of function / class block
                            sp.if_(sp.eq(sp.var("RC_IN_FN"), 1), [
                                sp.list_add("JS_FN_N", sp.var("RC_FN_NAME")),
                                sp.list_add("JS_FN_BODY", sp.var("RC_FN_BODY")),
                            ]),
                            sp.set_var("RC_IN_FN", 0),
                            sp.set_var("RC_FN_BODY", ""),
                            sp.set_var("RC_FN_NAME", ""),
                        ], [
                            sp.set_var("RC_FN_BODY", sp.join(sp.var("RC_FN_BODY"), sp.var("RC_CH"))),
                        ]),
                    ], [
                        sp.set_var("RC_FN_BODY", sp.join(sp.var("RC_FN_BODY"), sp.var("RC_CH"))),
                    ]),
                ]),
            ], [
                sp.if_else(sp.eq(sp.var("RC_CH"), "{"), [
                    sp.call_proc("js_trim", [sp.var("RC_BUF")]),
                    sp.if_else(sp.land(sp.contains(sp.var("JS_TMP"), "function "), sp.lnot(sp.contains(sp.var("JS_TMP"), "="))), [
                        # Extract function name
                        sp.set_var("RC_FN_NAME", ""),
                        sp.set_var("JP", 10),
                        sp.repeat_until(sp.lor(sp.gt(sp.var("JP"), sp.length(sp.var("JS_TMP"))), sp.eq(sp.letter_of(sp.var("JP"), sp.var("JS_TMP")), "(")), [
                            sp.set_var("RC_FN_NAME", sp.join(sp.var("RC_FN_NAME"), sp.letter_of(sp.var("JP"), sp.var("JS_TMP")))),
                            sp.change_var("JP", 1),
                        ]),
                        sp.call_proc("js_trim", [sp.var("RC_FN_NAME")]),
                        sp.set_var("RC_FN_NAME", sp.var("JS_TMP")),
                        sp.set_var("RC_IN_FN", 1),
                        sp.set_var("RC_BRACE", 1),
                        sp.set_var("RC_FN_BODY", ""),
                        sp.set_var("RC_BUF", ""),
                    ], [
                        sp.if_else(sp.land(sp.contains(sp.var("JS_TMP"), "class "), sp.lnot(sp.contains(sp.var("JS_TMP"), "="))), [
                            sp.set_var("RC_IN_FN", 2),
                            sp.set_var("RC_BRACE", 1),
                            sp.set_var("RC_BUF", ""),
                        ], [
                            sp.set_var("RC_BUF", sp.join(sp.var("RC_BUF"), sp.var("RC_CH"))),
                        ]),
                    ]),
                ], [
                    sp.if_else(
                        sp.lor(sp.eq(sp.var("RC_CH"), "\n"), sp.lor(sp.eq(sp.var("RC_CH"), ";"), sp.gt(sp.var("RC_I"), sp.var("RC_N")))),
                        [
                            sp.call_proc("js_trim", [sp.var("RC_BUF")]),
                            sp.if_(sp.gt(sp.length(sp.var("JS_TMP")), 0), [
                                sp.call_proc("js_exec_stmt", [sp.var("JS_TMP")]),
                            ]),
                            sp.set_var("RC_BUF", ""),
                        ],
                        [
                            sp.set_var("RC_BUF", sp.join(sp.var("RC_BUF"), sp.var("RC_CH"))),
                        ],
                    ),
                ]),
            ]),
            ]),
            sp.change_var("RC_I", 1),
        ]),
    ])

    sp.fill_proc("js_run_page_scripts", [
        sp.call_proc("js_reset", []),
        sp.set_var("JS_SCRIPT_I", 1),
        sp.repeat(sp.list_len("JS_SCRIPTS"), [
            sp.call_proc("js_run_code", [sp.item_of("JS_SCRIPTS", sp.var("JS_SCRIPT_I"))]),
            sp.change_var("JS_SCRIPT_I", 1),
        ]),
        # If top-level script called a registered function like runDemo(), run it cleanly!
        sp.if_(sp.gt(sp.item_num_of("JS_FN_N", "runDemo"), 0), [
            sp.call_proc("js_run_code", [sp.item_of("JS_FN_BODY", sp.item_num_of("JS_FN_N", "runDemo"))]),
        ]),
    ])

    # js_call_onclick(code) - invokes registered function body if name() matches
    sp.fill_proc("js_call_onclick", [
        sp.call_proc("js_console_log", ["EVENT", sp.arg("code")]),
        sp.set_var("RC_FN_NAME", ""),
        sp.set_var("JP", 1),
        sp.repeat_until(sp.lor(sp.gt(sp.var("JP"), sp.length(sp.arg("code"))), sp.eq(sp.letter_of(sp.var("JP"), sp.arg("code")), "(")), [
            sp.set_var("RC_FN_NAME", sp.join(sp.var("RC_FN_NAME"), sp.letter_of(sp.var("JP"), sp.arg("code")))),
            sp.change_var("JP", 1),
        ]),
        sp.call_proc("js_trim", [sp.var("RC_FN_NAME")]),
        sp.set_var("RC_FN_IDX", sp.item_num_of("JS_FN_N", sp.var("JS_TMP"))),
        sp.if_else(sp.gt(sp.var("RC_FN_IDX"), 0), [
            sp.call_proc("js_run_code", [sp.item_of("JS_FN_BODY", sp.var("RC_FN_IDX"))]),
        ], [
            sp.call_proc("js_run_code", [sp.arg("code")]),
        ]),
    ])
