#!/usr/bin/env python3
"""
HTML5 Tokenizer/DOM Builder (bulletproof comment/script/style scanner),
Broad HTML5 Element Semantics & Interactive Widgets (forms, inputs, checkboxes,
radios, range, details/summary, lists, blockquote, pre, meter, video/audio, tables),
CSS3 Cascade (var(), inline style, gradients, box-shadow, border-left/bottom,
repeat(N,1fr) Grid, Flex), and 3-Pass Box Layout & Clipped Painter.
"""
from __future__ import annotations

from sb3_builder import TargetBuilder

INLINE_TAGS = "|b|strong|i|em|u|ins|s|del|mark|code|kbd|samp|small|sub|sup|q|cite|time|abbr|span|"
VOID_TAGS = "|br|hr|img|input|meta|link|source|"
HIDDEN_TAGS = "|html|head|body|meta|link|title|style|script|noscript|template|source|"


def build_html_css_engine(sp: TargetBuilder) -> None:
    st = sp.project.stage

    # Parallel DOM & computed style / layout lists (1-based)
    for ln in (
        "DOM_TAG", "DOM_ID", "DOM_CLASS", "DOM_STYLE", "DOM_TEXT",
        "DOM_HREF", "DOM_SRC", "DOM_ONCLICK", "DOM_PARENT", "DOM_W", "DOM_H",
        "DOM_VAL", "DOM_DEPTH", "DOM_TYPE", "DOM_OPEN",
        "DOM_NAME", "DOM_MIN", "DOM_MAX", "DOM_STEP", "DOM_OPTS",
        "DOM_PLACE", "DOM_ACTION", "DOM_DEFVAL", "DOM_ONCHANGE",
        # Per-node computed styles
        "LAY_BG", "LAY_BG2", "LAY_COL", "LAY_BD", "LAY_BDL", "LAY_BDB", "LAY_BDT",
        "LAY_RAD", "LAY_PAD", "LAY_MAR", "LAY_FS", "LAY_DISP", "LAY_DIR",
        "LAY_COLS", "LAY_GAP", "LAY_ALIGN", "LAY_SHADOW", "LAY_HIDE", "LAY_W_SPEC",
        # Per-node geometry
        "LAY_X", "LAY_Y", "LAY_W", "LAY_H", "LAY_TH",
        "LAY_CHILD_CNT", "LAY_CUR_Y", "LAY_ROW_COL", "LAY_ROW_MAX",
        # Extracted blocks
        "CSS_RAW", "JS_SCRIPTS",
        # CSS rules & custom properties
        "CSS_ANC", "CSS_SEL", "CSS_PROP", "CSS_VAL", "CSS_VARS_N", "CSS_VARS_V",
        # Hitboxes for click interaction
        "HIT_X1", "HIT_Y1", "HIT_X2", "HIT_Y2", "HIT_TYPE", "HIT_DATA",
        # Parsing stack
        "DOM_STK",
    ):
        st.add_list(ln, [])

    for v in (
        "HP", "HL", "HC", "HRAW", "HTAG", "HCLOSE", "HNAME", "HATTR",
        "HID", "HCLS", "HSTY", "HHREF", "HSRC", "HONC", "HW", "HH", "HVAL",
        "HTYPE", "HPLACE", "HCHECK", "HOPEN", "HSKIP", "HSKIP_TAG",
        "HNAME_ATTR", "HMIN", "HMAX", "HSTEP", "HACT", "HONCH",
        "HOPT_OPEN", "HOPT_SEL", "HOPT_VAL", "HOPT_CUR",
        "HTXT", "HCUR", "HMODE", "HPARENT", "HDEPTH", "HBUF", "HTEMP", "HTEMP2",
        "CP", "CL", "CC", "CSEL", "CBLK", "CPROP", "CVAR", "CRULE_I",
        "EA_P", "EA_L", "EA_C", "EA_K", "EA_Q",
        "IS_P", "IS_L", "IS_K", "IS_V", "IS_STR",
        "S_BG", "S_BG2", "S_COL", "S_BD", "S_BDL", "S_BDB", "S_BDT", "S_RAD", "S_PAD",
        "S_MAR", "S_FS", "S_DISP", "S_DIR", "S_COLS", "S_GAP", "S_ALIGN", "S_SHADOW",
        "S_HIDE", "S_W_SPEC",
        "PAGE_TITLE", "BODY_BG", "DOC_SCROLL_MAX",
        "VP_TOP", "VP_BOT", "VP_LEFT", "VP_W", "SCROLL_Y",
        "NI", "NN", "NT", "NP", "NW", "NH", "NX", "NY", "NPAD", "NGAP",
        "NCOLS", "NROW", "NMAX", "NCNT", "NDRAW_X", "NDRAW_Y", "NINNER_W",
        "NTEXT", "NPAR_TAG", "NVIS", "NDET_HIDE", "NLI_IDX", "N_HIDE_CUR",
        "RNG_MIN", "RNG_MAX", "RNG_VAL", "RNG_PCT", "RNG_TX", "MSK_I", "MSK_STR",
        "F_TXT", "F_BTN_BG", "F_BTN_FG",
        "DARK_MODE", "DOM_ZOOM", "CT_P", "CT_L", "AD_P", "AD_H", "GOK", "GC1", "GC2",
        "PN_I", "PN_L", "PN_BUF", "CSS_NUM",
        "MAX_DOC_BOT", "NODE_BOT", "HIT_TOP", "HIT_BOT",
        "CC_CLEAN", "CC_I", "CC_L", "CC_C", "CC_N",
        "CS_RAW", "CS_P", "CS_L", "CS_ITEM", "CS_ANC", "CS_TGT", "CS_TOK", "CS_PREV", "CS_CH",
        "CS_SKIP", "CS_DEPTH", "CA_CUR", "CA_OK", "CA_D", "CE_C",
    ):
        st.add_var(v, 0)

    for name, params in [
        ("dom_clear", []),
        ("css_trim", ["s"]),
        ("css_parse_num", ["s"]),
        ("dom_decode_entities", ["s"]),
        ("dom_extract_attr", ["attrs", "key"]),
        ("dom_parse_html", ["html"]),
        ("css_parse_rules", []),
        ("css_extract_hex", ["s", "start_i"]),
        ("css_apply_decl", ["prop", "val"]),
        ("css_parse_inline", ["style_str"]),
        ("css_resolve_node", ["idx"]),
        ("page_render", []),
        ("dom_find_by_id", ["id"]),
    ]:
        sp.declare_proc(name, params, warp=True)

    sp.fill_proc("dom_clear", [
        sp.list_delete_all("DOM_TAG"),
        sp.list_delete_all("DOM_ID"),
        sp.list_delete_all("DOM_CLASS"),
        sp.list_delete_all("DOM_STYLE"),
        sp.list_delete_all("DOM_TEXT"),
        sp.list_delete_all("DOM_HREF"),
        sp.list_delete_all("DOM_SRC"),
        sp.list_delete_all("DOM_ONCLICK"),
        sp.list_delete_all("DOM_PARENT"),
        sp.list_delete_all("DOM_W"),
        sp.list_delete_all("DOM_H"),
        sp.list_delete_all("DOM_VAL"),
        sp.list_delete_all("DOM_DEPTH"),
        sp.list_delete_all("DOM_TYPE"),
        sp.list_delete_all("DOM_OPEN"),
        sp.list_delete_all("DOM_NAME"),
        sp.list_delete_all("DOM_MIN"),
        sp.list_delete_all("DOM_MAX"),
        sp.list_delete_all("DOM_STEP"),
        sp.list_delete_all("DOM_OPTS"),
        sp.list_delete_all("DOM_PLACE"),
        sp.list_delete_all("DOM_ACTION"),
        sp.list_delete_all("DOM_DEFVAL"),
        sp.list_delete_all("DOM_ONCHANGE"),
        sp.list_delete_all("CSS_RAW"),
        sp.list_delete_all("JS_SCRIPTS"),
        sp.list_delete_all("CSS_ANC"),
        sp.list_delete_all("CSS_SEL"),
        sp.list_delete_all("CSS_PROP"),
        sp.list_delete_all("CSS_VAL"),
        sp.list_delete_all("CSS_VARS_N"),
        sp.list_delete_all("CSS_VARS_V"),
        sp.list_delete_all("HIT_X1"),
        sp.list_delete_all("HIT_Y1"),
        sp.list_delete_all("HIT_X2"),
        sp.list_delete_all("HIT_Y2"),
        sp.list_delete_all("HIT_TYPE"),
        sp.list_delete_all("HIT_DATA"),
        sp.list_delete_all("DOM_STK"),
        sp.list_delete_all("CV_CMD"),
        sp.list_delete_all("CV_A1"),
        sp.list_delete_all("CV_A2"),
        sp.list_delete_all("CV_A3"),
        sp.list_delete_all("CV_A4"),
        sp.list_delete_all("CV_COL"),
        sp.set_var("PAGE_TITLE", "無題"),
        sp.set_var("BODY_BG", "#ffffff"),
    ])

    sp.fill_proc("css_trim", [
        sp.set_var("HTEMP", ""),
        sp.set_var("CT_P", 1),
        sp.set_var("CT_L", sp.length(sp.arg("s"))),
        sp.repeat_until(
            sp.lor(sp.gt(sp.var("CT_P"), sp.var("CT_L")), sp.lnot(sp.contains(" \t\r\n", sp.letter_of(sp.var("CT_P"), sp.arg("s"))))),
            [sp.change_var("CT_P", 1)],
        ),
        sp.repeat_until(
            sp.lor(sp.lt(sp.var("CT_L"), sp.var("CT_P")), sp.lnot(sp.contains(" \t\r\n", sp.letter_of(sp.var("CT_L"), sp.arg("s"))))),
            [sp.change_var("CT_L", -1)],
        ),
        sp.if_(sp.lnot(sp.gt(sp.var("CT_P"), sp.var("CT_L"))), [
            sp.repeat(sp.add(sp.sub(sp.var("CT_L"), sp.var("CT_P")), 1), [
                sp.set_var("HTEMP", sp.join(sp.var("HTEMP"), sp.letter_of(sp.var("CT_P"), sp.arg("s")))),
                sp.change_var("CT_P", 1),
            ]),
        ]),
    ])

    sp.fill_proc("css_parse_num", [
        sp.set_var("PN_BUF", ""),
        sp.set_var("PN_I", 1),
        sp.set_var("PN_L", sp.length(sp.arg("s"))),
        sp.repeat_until(
            sp.lor(sp.gt(sp.var("PN_I"), sp.var("PN_L")), sp.lnot(sp.contains("0123456789.-", sp.letter_of(sp.var("PN_I"), sp.arg("s"))))),
            [
                sp.set_var("PN_BUF", sp.join(sp.var("PN_BUF"), sp.letter_of(sp.var("PN_I"), sp.arg("s")))),
                sp.change_var("PN_I", 1),
            ],
        ),
        sp.set_var("CSS_NUM", sp.add(sp.var("PN_BUF"), 0)),
    ])

    sp.fill_proc("dom_decode_entities", [
        sp.set_var("HTXT", ""),
        sp.set_var("CP", 1),
        sp.set_var("CL", sp.length(sp.arg("s"))),
        sp.repeat_until(sp.gt(sp.var("CP"), sp.var("CL")), [
            sp.set_var("CC", sp.letter_of(sp.var("CP"), sp.arg("s"))),
            sp.if_else(sp.eq(sp.var("CC"), "&"), [
                sp.set_var("HTEMP2", sp.join_all(
                    sp.letter_of(sp.add(sp.var("CP"), 1), sp.arg("s")),
                    sp.letter_of(sp.add(sp.var("CP"), 2), sp.arg("s")),
                    sp.letter_of(sp.add(sp.var("CP"), 3), sp.arg("s")),
                    sp.letter_of(sp.add(sp.var("CP"), 4), sp.arg("s")),
                )),
                sp.if_else(sp.contains(sp.var("HTEMP2"), "amp;"), [
                    sp.set_var("HTXT", sp.join(sp.var("HTXT"), "&")),
                    sp.change_var("CP", 5),
                ], [
                    sp.if_else(sp.contains(sp.var("HTEMP2"), "lt;"), [
                        sp.set_var("HTXT", sp.join(sp.var("HTXT"), "<")),
                        sp.change_var("CP", 4),
                    ], [
                        sp.if_else(sp.contains(sp.var("HTEMP2"), "gt;"), [
                            sp.set_var("HTXT", sp.join(sp.var("HTXT"), ">")),
                            sp.change_var("CP", 4),
                        ], [
                            sp.if_else(sp.contains(sp.var("HTEMP2"), "nbsp"), [
                                sp.set_var("HTXT", sp.join(sp.var("HTXT"), " ")),
                                sp.change_var("CP", 6),
                            ], [
                                sp.if_else(sp.contains(sp.var("HTEMP2"), "quot"), [
                                    sp.set_var("HTXT", sp.join(sp.var("HTXT"), "\"")),
                                    sp.change_var("CP", 6),
                                ], [
                                    sp.set_var("HTXT", sp.join(sp.var("HTXT"), "&")),
                                    sp.change_var("CP", 1),
                                ]),
                            ]),
                        ]),
                    ]),
                ]),
            ], [
                sp.set_var("HTXT", sp.join(sp.var("HTXT"), sp.var("CC"))),
                sp.change_var("CP", 1),
            ]),
        ]),
    ])

    sp.fill_proc("dom_extract_attr", [
        sp.set_var("HVAL", ""),
        sp.set_var("EA_P", 1),
        sp.set_var("EA_L", sp.length(sp.arg("attrs"))),
        sp.if_(sp.lnot(sp.contains(sp.arg("attrs"), sp.join(sp.arg("key"), "="))), [sp.stop_this_script()]),
        sp.set_var("EA_K", ""),
        sp.repeat_until(sp.gt(sp.var("EA_P"), sp.var("EA_L")), [
            sp.set_var("EA_C", sp.letter_of(sp.var("EA_P"), sp.arg("attrs"))),
            sp.if_else(sp.eq(sp.var("EA_C"), "="), [
                sp.call_proc("css_trim", [sp.var("EA_K")]),
                sp.set_var("EA_K", sp.var("HTEMP")),
                sp.change_var("EA_P", 1),
                sp.repeat_until(sp.lor(sp.gt(sp.var("EA_P"), sp.var("EA_L")), sp.lnot(sp.eq(sp.letter_of(sp.var("EA_P"), sp.arg("attrs")), " "))), [
                    sp.change_var("EA_P", 1),
                ]),
                sp.if_else(sp.eq(sp.var("EA_K"), sp.arg("key")), [
                    sp.set_var("EA_C", sp.letter_of(sp.var("EA_P"), sp.arg("attrs"))),
                    sp.if_else(sp.lor(sp.eq(sp.var("EA_C"), "\""), sp.eq(sp.var("EA_C"), "'")), [
                        sp.set_var("EA_Q", sp.var("EA_C")),
                        sp.change_var("EA_P", 1),
                        sp.repeat_until(sp.lor(sp.gt(sp.var("EA_P"), sp.var("EA_L")), sp.eq(sp.letter_of(sp.var("EA_P"), sp.arg("attrs")), sp.var("EA_Q"))), [
                            sp.set_var("HVAL", sp.join(sp.var("HVAL"), sp.letter_of(sp.var("EA_P"), sp.arg("attrs")))),
                            sp.change_var("EA_P", 1),
                        ]),
                    ], [
                        sp.repeat_until(sp.lor(sp.gt(sp.var("EA_P"), sp.var("EA_L")), sp.eq(sp.letter_of(sp.var("EA_P"), sp.arg("attrs")), " ")), [
                            sp.set_var("HVAL", sp.join(sp.var("HVAL"), sp.letter_of(sp.var("EA_P"), sp.arg("attrs")))),
                            sp.change_var("EA_P", 1),
                        ]),
                    ]),
                    sp.stop_this_script(),
                ], [
                    sp.set_var("EA_K", ""),
                    sp.set_var("EA_C", sp.letter_of(sp.var("EA_P"), sp.arg("attrs"))),
                    sp.if_else(sp.lor(sp.eq(sp.var("EA_C"), "\""), sp.eq(sp.var("EA_C"), "'")), [
                        sp.set_var("EA_Q", sp.var("EA_C")),
                        sp.change_var("EA_P", 1),
                        sp.repeat_until(sp.lor(sp.gt(sp.var("EA_P"), sp.var("EA_L")), sp.eq(sp.letter_of(sp.var("EA_P"), sp.arg("attrs")), sp.var("EA_Q"))), [
                            sp.change_var("EA_P", 1),
                        ]),
                        sp.change_var("EA_P", 1),
                    ], [
                        sp.repeat_until(sp.lor(sp.gt(sp.var("EA_P"), sp.var("EA_L")), sp.eq(sp.letter_of(sp.var("EA_P"), sp.arg("attrs")), " ")), [
                            sp.change_var("EA_P", 1),
                        ]),
                    ]),
                ]),
            ], [
                sp.if_else(sp.contains(" \t\r\n", sp.var("EA_C")), [
                    sp.set_var("EA_K", ""),
                ], [
                    sp.set_var("EA_K", sp.join(sp.var("EA_K"), sp.var("EA_C"))),
                ]),
                sp.change_var("EA_P", 1),
            ]),
        ]),
    ])

    # dom_parse_html(html) - raw-text safe (<script>, <style>, <!--comment-->, <noscript>)
    sp.fill_proc("dom_parse_html", [
        sp.call_proc("dom_clear", []),
        sp.set_var("HRAW", sp.arg("html")),
        sp.set_var("HL", sp.length(sp.var("HRAW"))),
        sp.set_var("HP", 1),
        sp.set_var("HMODE", "dom"),
        sp.set_var("HBUF", ""),
        sp.set_var("HPARENT", 0),
        sp.set_var("HDEPTH", 0),
        sp.set_var("HSKIP", 0),
        sp.set_var("HOPT_OPEN", 0),
        sp.repeat_until(sp.gt(sp.var("HP"), sp.var("HL")), [
            sp.set_var("HC", sp.letter_of(sp.var("HP"), sp.var("HRAW"))),
            # Raw-text mode: <script> / <style> / <title> ignore internal '<' until matching close tag!
            sp.if_else(sp.lnot(sp.eq(sp.var("HMODE"), "dom")), [
                sp.if_else(sp.land(sp.eq(sp.var("HC"), "<"), sp.eq(sp.letter_of(sp.add(sp.var("HP"), 1), sp.var("HRAW")), "/")), [
                    sp.set_var("CP", sp.add(sp.var("HP"), 2)),
                    sp.set_var("HNAME", ""),
                    sp.repeat_until(
                        sp.lor(sp.gt(sp.var("CP"), sp.var("HL")), sp.contains(" \t\r\n>", sp.letter_of(sp.var("CP"), sp.var("HRAW")))),
                        [
                            sp.set_var("HNAME", sp.join(sp.var("HNAME"), sp.letter_of(sp.var("CP"), sp.var("HRAW")))),
                            sp.change_var("CP", 1),
                        ],
                    ),
                    sp.if_else(sp.eq(sp.var("HNAME"), sp.var("HMODE")), [
                        # Matched closing tag!
                        sp.if_(sp.eq(sp.var("HMODE"), "style"), [sp.list_add("CSS_RAW", sp.var("HBUF"))]),
                        sp.if_(sp.eq(sp.var("HMODE"), "script"), [sp.list_add("JS_SCRIPTS", sp.var("HBUF"))]),
                        sp.if_(sp.eq(sp.var("HMODE"), "title"), [
                            sp.call_proc("css_trim", [sp.var("HBUF")]),
                            sp.set_var("PAGE_TITLE", sp.var("HTEMP")),
                        ]),
                        sp.set_var("HBUF", ""),
                        sp.set_var("HMODE", "dom"),
                        # Advance past '>'
                        sp.repeat_until(sp.lor(sp.gt(sp.var("CP"), sp.var("HL")), sp.eq(sp.letter_of(sp.var("CP"), sp.var("HRAW")), ">")), [
                            sp.change_var("CP", 1),
                        ]),
                        sp.set_var("HP", sp.add(sp.var("CP"), 1)),
                    ], [
                        sp.set_var("HBUF", sp.join(sp.var("HBUF"), sp.var("HC"))),
                        sp.change_var("HP", 1),
                    ]),
                ], [
                    sp.set_var("HBUF", sp.join(sp.var("HBUF"), sp.var("HC"))),
                    sp.change_var("HP", 1),
                ]),
            ], [
                # Normal DOM mode
                sp.if_else(sp.eq(sp.var("HC"), "<"), [
                    # HTML Comment <!-- ... --> skip strictly to -->
                    sp.if_else(
                        sp.land(
                            sp.eq(sp.letter_of(sp.add(sp.var("HP"), 1), sp.var("HRAW")), "!"),
                            sp.land(
                                sp.eq(sp.letter_of(sp.add(sp.var("HP"), 2), sp.var("HRAW")), "-"),
                                sp.eq(sp.letter_of(sp.add(sp.var("HP"), 3), sp.var("HRAW")), "-"),
                            ),
                        ),
                        [
                            sp.change_var("HP", 4),
                            sp.repeat_until(
                                sp.lor(
                                    sp.gt(sp.var("HP"), sp.var("HL")),
                                    sp.land(
                                        sp.eq(sp.letter_of(sp.var("HP"), sp.var("HRAW")), "-"),
                                        sp.land(
                                            sp.eq(sp.letter_of(sp.add(sp.var("HP"), 1), sp.var("HRAW")), "-"),
                                            sp.eq(sp.letter_of(sp.add(sp.var("HP"), 2), sp.var("HRAW")), ">"),
                                        ),
                                    ),
                                ),
                                [sp.change_var("HP", 1)],
                            ),
                            sp.change_var("HP", 3),
                        ],
                        [
                            sp.set_var("CP", sp.add(sp.var("HP"), 1)),
                            sp.set_var("HTAG", ""),
                            sp.repeat_until(sp.lor(sp.gt(sp.var("CP"), sp.var("HL")), sp.eq(sp.letter_of(sp.var("CP"), sp.var("HRAW")), ">")), [
                                sp.set_var("HTAG", sp.join(sp.var("HTAG"), sp.letter_of(sp.var("CP"), sp.var("HRAW")))),
                                sp.change_var("CP", 1),
                            ]),
                            sp.set_var("HP", sp.add(sp.var("CP"), 1)),
                            sp.if_(sp.land(sp.gt(sp.length(sp.var("HTAG")), 0), sp.lnot(sp.eq(sp.letter_of(1, sp.var("HTAG")), "!"))), [
                                sp.set_var("HCLOSE", 0),
                                sp.set_var("CP", 1),
                                sp.if_(sp.eq(sp.letter_of(1, sp.var("HTAG")), "/"), [
                                    sp.set_var("HCLOSE", 1),
                                    sp.set_var("CP", 2),
                                ]),
                                sp.set_var("HNAME", ""),
                                sp.repeat_until(
                                    sp.lor(sp.gt(sp.var("CP"), sp.length(sp.var("HTAG"))), sp.contains(" \t\r\n/", sp.letter_of(sp.var("CP"), sp.var("HTAG")))),
                                    [
                                        sp.set_var("HNAME", sp.join(sp.var("HNAME"), sp.letter_of(sp.var("CP"), sp.var("HTAG")))),
                                        sp.change_var("CP", 1),
                                    ],
                                ),
                                # Skip noscript / template subtrees
                                sp.if_else(sp.eq(sp.var("HSKIP"), 1), [
                                    sp.if_(sp.land(sp.eq(sp.var("HCLOSE"), 1), sp.eq(sp.var("HNAME"), sp.var("HSKIP_TAG"))), [
                                        sp.set_var("HSKIP", 0),
                                    ]),
                                ], [
                                    sp.if_else(sp.land(sp.eq(sp.var("HCLOSE"), 0), sp.eq(sp.var("HNAME"), "br")), [
                                        sp.if_else(sp.gt(sp.length(sp.var("HBUF")), 0), [
                                            sp.set_var("HBUF", sp.join(sp.var("HBUF"), "\n")),
                                        ], [
                                            sp.if_(sp.land(sp.gt(sp.var("HPARENT"), 0), sp.gt(sp.length(sp.item_of("DOM_TEXT", sp.var("HPARENT"))), 0)), [
                                                sp.list_replace("DOM_TEXT", sp.var("HPARENT"), sp.join(sp.item_of("DOM_TEXT", sp.var("HPARENT")), "\n")),
                                            ]),
                                        ]),
                                    ], [
                                        sp.if_else(sp.contains(INLINE_TAGS, sp.join_all("|", sp.var("HNAME"), "|")), [
                                            # Coalesce inline formatting tags into enclosing text
                                        ], [
                                        # Flush buffered text
                                        sp.if_(sp.gt(sp.length(sp.var("HBUF")), 0), [
                                            sp.call_proc("css_trim", [sp.var("HBUF")]),
                                            sp.if_(sp.gt(sp.length(sp.var("HTEMP")), 0), [
                                                sp.call_proc("dom_decode_entities", [sp.var("HTEMP")]),
                                                sp.if_else(sp.eq(sp.var("HOPT_OPEN"), 1), [
                                                    # Append <option> text to enclosing <select> DOM_OPTS
                                                    sp.if_(sp.gt(sp.var("HPARENT"), 0), [
                                                        sp.set_var("HOPT_CUR", sp.var("HTXT")),
                                                        sp.if_else(sp.eq(sp.item_of("DOM_OPTS", sp.var("HPARENT")), ""), [
                                                            sp.list_replace("DOM_OPTS", sp.var("HPARENT"), sp.var("HOPT_CUR")),
                                                            sp.list_replace("DOM_VAL", sp.var("HPARENT"), sp.var("HOPT_CUR")),
                                                            sp.list_replace("DOM_DEFVAL", sp.var("HPARENT"), sp.var("HOPT_CUR")),
                                                        ], [
                                                            sp.list_replace("DOM_OPTS", sp.var("HPARENT"), sp.join_all(sp.item_of("DOM_OPTS", sp.var("HPARENT")), "|", sp.var("HOPT_CUR"))),
                                                        ]),
                                                        sp.if_(sp.eq(sp.var("HOPT_SEL"), 1), [
                                                            sp.list_replace("DOM_VAL", sp.var("HPARENT"), sp.var("HOPT_CUR")),
                                                            sp.list_replace("DOM_DEFVAL", sp.var("HPARENT"), sp.var("HOPT_CUR")),
                                                        ]),
                                                    ]),
                                                ], [
                                                    sp.if_(sp.gt(sp.list_len("DOM_TAG"), 0), [
                                                        sp.set_var("HCUR", sp.var("HPARENT")),
                                                        sp.if_(sp.lt(sp.var("HCUR"), 1), [sp.set_var("HCUR", sp.list_len("DOM_TAG"))]),
                                                        sp.if_else(sp.eq(sp.item_of("DOM_TAG", sp.var("HCUR")), "textarea"), [
                                                            sp.list_replace("DOM_VAL", sp.var("HCUR"), sp.var("HTXT")),
                                                            sp.list_replace("DOM_DEFVAL", sp.var("HCUR"), sp.var("HTXT")),
                                                        ], [
                                                            sp.if_else(sp.eq(sp.item_of("DOM_TEXT", sp.var("HCUR")), ""), [
                                                                sp.list_replace("DOM_TEXT", sp.var("HCUR"), sp.var("HTXT")),
                                                            ], [
                                                                sp.list_replace("DOM_TEXT", sp.var("HCUR"), sp.join_all(sp.item_of("DOM_TEXT", sp.var("HCUR")), " ", sp.var("HTXT"))),
                                                            ]),
                                                        ]),
                                                    ]),
                                                ]),
                                            ]),
                                            sp.set_var("HBUF", ""),
                                        ]),
                                        sp.if_else(sp.eq(sp.var("HCLOSE"), 1), [
                                            sp.if_else(sp.eq(sp.var("HNAME"), "option"), [
                                                sp.set_var("HOPT_OPEN", 0),
                                            ], [
                                                sp.if_(sp.gt(sp.list_len("DOM_STK"), 0), [
                                                    sp.list_delete("DOM_STK", sp.list_len("DOM_STK")),
                                                    sp.change_var("HDEPTH", -1),
                                                    sp.if_else(sp.gt(sp.list_len("DOM_STK"), 0), [
                                                        sp.set_var("HPARENT", sp.item_of("DOM_STK", sp.list_len("DOM_STK"))),
                                                    ], [
                                                        sp.set_var("HPARENT", 0),
                                                    ]),
                                                ]),
                                            ]),
                                        ], [
                                            sp.if_else(sp.eq(sp.var("HNAME"), "option"), [
                                                sp.set_var("HOPT_OPEN", 1),
                                                sp.set_var("HATTR", ""),
                                                sp.repeat_until(sp.gt(sp.var("CP"), sp.length(sp.var("HTAG"))), [
                                                    sp.set_var("HATTR", sp.join(sp.var("HATTR"), sp.letter_of(sp.var("CP"), sp.var("HTAG")))),
                                                    sp.change_var("CP", 1),
                                                ]),
                                                sp.set_var("HOPT_SEL", 0),
                                                sp.if_(sp.contains(sp.var("HATTR"), "selected"), [sp.set_var("HOPT_SEL", 1)]),
                                            ], [
                                            sp.if_else(sp.contains("|style|script|title|", sp.join_all("|", sp.var("HNAME"), "|")), [
                                                sp.set_var("HMODE", sp.var("HNAME")),
                                            ], [
                                                sp.if_else(sp.contains("|noscript|template|svg|", sp.join_all("|", sp.var("HNAME"), "|")), [
                                                    sp.set_var("HSKIP", 1),
                                                    sp.set_var("HSKIP_TAG", sp.var("HNAME")),
                                                ], [
                                                    sp.set_var("HATTR", ""),
                                                    sp.repeat_until(sp.gt(sp.var("CP"), sp.length(sp.var("HTAG"))), [
                                                        sp.set_var("HATTR", sp.join(sp.var("HATTR"), sp.letter_of(sp.var("CP"), sp.var("HTAG")))),
                                                        sp.change_var("CP", 1),
                                                    ]),
                                                    sp.call_proc("dom_extract_attr", [sp.var("HATTR"), "id"]),
                                                    sp.set_var("HID", sp.var("HVAL")),
                                                    sp.call_proc("dom_extract_attr", [sp.var("HATTR"), "class"]),
                                                    sp.set_var("HCLS", sp.var("HVAL")),
                                                    sp.call_proc("dom_extract_attr", [sp.var("HATTR"), "style"]),
                                                    sp.set_var("HSTY", sp.var("HVAL")),
                                                    sp.call_proc("dom_extract_attr", [sp.var("HATTR"), "href"]),
                                                    sp.set_var("HHREF", sp.var("HVAL")),
                                                    sp.call_proc("dom_extract_attr", [sp.var("HATTR"), "src"]),
                                                    sp.set_var("HSRC", sp.var("HVAL")),
                                                    sp.call_proc("dom_extract_attr", [sp.var("HATTR"), "onclick"]),
                                                    sp.set_var("HONC", sp.var("HVAL")),
                                                    sp.call_proc("dom_extract_attr", [sp.var("HATTR"), "onchange"]),
                                                    sp.set_var("HONCH", sp.var("HVAL")),
                                                    sp.if_(sp.eq(sp.var("HONCH"), ""), [
                                                        sp.call_proc("dom_extract_attr", [sp.var("HATTR"), "oninput"]),
                                                        sp.set_var("HONCH", sp.var("HVAL")),
                                                    ]),
                                                    sp.call_proc("dom_extract_attr", [sp.var("HATTR"), "width"]),
                                                    sp.set_var("HW", sp.var("HVAL")),
                                                    sp.call_proc("dom_extract_attr", [sp.var("HATTR"), "height"]),
                                                    sp.set_var("HH", sp.var("HVAL")),
                                                    sp.call_proc("dom_extract_attr", [sp.var("HATTR"), "name"]),
                                                    sp.set_var("HNAME_ATTR", sp.var("HVAL")),
                                                    sp.call_proc("dom_extract_attr", [sp.var("HATTR"), "action"]),
                                                    sp.set_var("HACT", sp.var("HVAL")),
                                                    sp.call_proc("dom_extract_attr", [sp.var("HATTR"), "type"]),
                                                    sp.set_var("HTYPE", sp.var("HVAL")),
                                                    sp.if_(sp.eq(sp.var("HNAME"), "form"), [
                                                        sp.call_proc("dom_extract_attr", [sp.var("HATTR"), "method"]),
                                                        sp.set_var("HTYPE", sp.var("HVAL")),
                                                    ]),
                                                    sp.if_(sp.land(sp.eq(sp.var("HNAME"), "input"), sp.eq(sp.var("HTYPE"), "")), [
                                                        sp.set_var("HTYPE", "text"),
                                                    ]),
                                                    sp.call_proc("dom_extract_attr", [sp.var("HATTR"), "min"]),
                                                    sp.set_var("HMIN", sp.var("HVAL")),
                                                    sp.if_(sp.eq(sp.var("HMIN"), ""), [sp.set_var("HMIN", 0)]),
                                                    sp.call_proc("dom_extract_attr", [sp.var("HATTR"), "max"]),
                                                    sp.set_var("HMAX", sp.var("HVAL")),
                                                    sp.if_(sp.eq(sp.var("HMAX"), ""), [sp.set_var("HMAX", 100)]),
                                                    sp.call_proc("dom_extract_attr", [sp.var("HATTR"), "step"]),
                                                    sp.set_var("HSTEP", sp.var("HVAL")),
                                                    sp.if_(sp.eq(sp.var("HSTEP"), ""), [sp.set_var("HSTEP", 1)]),
                                                    sp.call_proc("dom_extract_attr", [sp.var("HATTR"), "placeholder"]),
                                                    sp.set_var("HPLACE", sp.var("HVAL")),
                                                    sp.call_proc("dom_extract_attr", [sp.var("HATTR"), "value"]),
                                                    sp.set_var("HOPEN", 0),
                                                    sp.if_(sp.contains(sp.var("HATTR"), "checked"), [sp.set_var("HOPEN", 1)]),
                                                    sp.if_(sp.contains(sp.var("HATTR"), "open"), [sp.set_var("HOPEN", 1)]),
                                                    # Smart defaults per <input> type (keep DOM_PLACE strictly separate from DOM_VAL!)
                                                    sp.if_(sp.land(sp.eq(sp.var("HNAME"), "input"), sp.eq(sp.var("HVAL"), "")), [
                                                        sp.if_(sp.eq(sp.var("HTYPE"), "color"), [sp.set_var("HVAL", "#1a73e8")]),
                                                        sp.if_(sp.eq(sp.var("HTYPE"), "range"), [
                                                            sp.set_var("HVAL", sp.round(sp.div(sp.add(sp.add(sp.var("HMIN"), 0), sp.add(sp.var("HMAX"), 0)), 2))),
                                                        ]),
                                                        sp.if_(sp.lor(sp.eq(sp.var("HTYPE"), "checkbox"), sp.eq(sp.var("HTYPE"), "radio")), [
                                                            sp.set_var("HVAL", "on"),
                                                        ]),
                                                    ]),
                                                    sp.list_add("DOM_TAG", sp.var("HNAME")),
                                                    sp.list_add("DOM_ID", sp.var("HID")),
                                                    sp.list_add("DOM_CLASS", sp.var("HCLS")),
                                                    sp.list_add("DOM_STYLE", sp.var("HSTY")),
                                                    sp.list_add("DOM_TEXT", ""),
                                                    sp.list_add("DOM_HREF", sp.var("HHREF")),
                                                    sp.list_add("DOM_SRC", sp.var("HSRC")),
                                                    sp.list_add("DOM_ONCLICK", sp.var("HONC")),
                                                    sp.list_add("DOM_PARENT", sp.var("HPARENT")),
                                                    sp.list_add("DOM_W", sp.var("HW")),
                                                    sp.list_add("DOM_H", sp.var("HH")),
                                                    sp.list_add("DOM_VAL", sp.var("HVAL")),
                                                    sp.list_add("DOM_DEPTH", sp.var("HDEPTH")),
                                                    sp.list_add("DOM_TYPE", sp.var("HTYPE")),
                                                    sp.list_add("DOM_OPEN", sp.var("HOPEN")),
                                                    sp.list_add("DOM_NAME", sp.var("HNAME_ATTR")),
                                                    sp.list_add("DOM_MIN", sp.var("HMIN")),
                                                    sp.list_add("DOM_MAX", sp.var("HMAX")),
                                                    sp.list_add("DOM_STEP", sp.var("HSTEP")),
                                                    sp.list_add("DOM_OPTS", ""),
                                                    sp.list_add("DOM_PLACE", sp.var("HPLACE")),
                                                    sp.list_add("DOM_ACTION", sp.var("HACT")),
                                                    sp.list_add("DOM_DEFVAL", sp.var("HVAL")),
                                                    sp.list_add("DOM_ONCHANGE", sp.var("HONCH")),
                                                    sp.if_(sp.lnot(sp.contains(VOID_TAGS, sp.join_all("|", sp.var("HNAME"), "|"))), [
                                                        sp.list_add("DOM_STK", sp.list_len("DOM_TAG")),
                                                        sp.set_var("HPARENT", sp.list_len("DOM_TAG")),
                                                        sp.change_var("HDEPTH", 1),
                                                    ]),
                                                ]),
                                            ]),
                                            ]),
                                        ]),
                                    ]),
                                    ]),
                                ]),
                            ]),
                        ],
                    ),
                ], [
                    sp.if_(sp.eq(sp.var("HSKIP"), 0), [
                        sp.set_var("HBUF", sp.join(sp.var("HBUF"), sp.var("HC"))),
                    ]),
                    sp.change_var("HP", 1),
                ]),
            ]),
        ]),
        sp.call_proc("css_parse_rules", []),
    ])

    sp.fill_proc("css_parse_rules", [
        sp.set_var("CRULE_I", 1),
        sp.repeat(sp.list_len("CSS_RAW"), [
            # Strip /* ... */ CSS comments first
            sp.set_var("CC_CLEAN", ""),
            sp.set_var("CC_I", 1),
            sp.set_var("CC_L", sp.length(sp.item_of("CSS_RAW", sp.var("CRULE_I")))),
            sp.set_var("HRAW", sp.item_of("CSS_RAW", sp.var("CRULE_I"))),
            sp.repeat_until(sp.gt(sp.var("CC_I"), sp.var("CC_L")), [
                sp.set_var("CC_C", sp.letter_of(sp.var("CC_I"), sp.var("HRAW"))),
                sp.set_var("CC_N", sp.letter_of(sp.add(sp.var("CC_I"), 1), sp.var("HRAW"))),
                sp.if_else(sp.land(sp.eq(sp.var("CC_C"), "/"), sp.eq(sp.var("CC_N"), "*")), [
                    sp.change_var("CC_I", 2),
                    sp.repeat_until(sp.lor(
                        sp.gt(sp.var("CC_I"), sp.var("CC_L")),
                        sp.land(sp.eq(sp.letter_of(sp.var("CC_I"), sp.var("HRAW")), "*"), sp.eq(sp.letter_of(sp.add(sp.var("CC_I"), 1), sp.var("HRAW")), "/")),
                    ), [
                        sp.change_var("CC_I", 1),
                    ]),
                    sp.change_var("CC_I", 2),
                ], [
                    sp.set_var("CC_CLEAN", sp.join(sp.var("CC_CLEAN"), sp.var("CC_C"))),
                    sp.change_var("CC_I", 1),
                ]),
            ]),
            sp.set_var("HRAW", sp.var("CC_CLEAN")),
            sp.set_var("HP", 1),
            sp.set_var("HL", sp.length(sp.var("HRAW"))),
            sp.repeat_until(sp.gt(sp.var("HP"), sp.var("HL")), [
                sp.set_var("CSEL", ""),
                sp.repeat_until(sp.lor(sp.gt(sp.var("HP"), sp.var("HL")), sp.lor(sp.eq(sp.letter_of(sp.var("HP"), sp.var("HRAW")), "{"), sp.eq(sp.letter_of(sp.var("HP"), sp.var("HRAW")), "}"))), [
                    sp.set_var("CSEL", sp.join(sp.var("CSEL"), sp.letter_of(sp.var("HP"), sp.var("HRAW")))),
                    sp.change_var("HP", 1),
                ]),
                sp.if_else(sp.eq(sp.letter_of(sp.var("HP"), sp.var("HRAW")), "}"), [
                    # Closing brace of @media block - simply skip
                    sp.change_var("HP", 1),
                ], [
                    sp.call_proc("css_trim", [sp.var("CSEL")]),
                    sp.set_var("CSEL", sp.var("HTEMP")),
                    sp.change_var("HP", 1),
                    sp.if_else(sp.eq(sp.letter_of(1, sp.var("CSEL")), "@"), [
                        # Unwrap @media (non-print); skip @keyframes / @media print / @font-face
                        sp.if_(sp.lor(sp.lnot(sp.contains(sp.var("CSEL"), "@media")), sp.contains(sp.var("CSEL"), "print")), [
                            sp.set_var("CS_DEPTH", 1),
                            sp.repeat_until(sp.lor(sp.gt(sp.var("HP"), sp.var("HL")), sp.lt(sp.var("CS_DEPTH"), 1)), [
                                sp.set_var("CC_C", sp.letter_of(sp.var("HP"), sp.var("HRAW"))),
                                sp.if_(sp.eq(sp.var("CC_C"), "{"), [sp.change_var("CS_DEPTH", 1)]),
                                sp.if_(sp.eq(sp.var("CC_C"), "}"), [sp.change_var("CS_DEPTH", -1)]),
                                sp.change_var("HP", 1),
                            ]),
                        ]),
                    ], [
                        sp.set_var("CBLK", ""),
                        sp.repeat_until(sp.lor(sp.gt(sp.var("HP"), sp.var("HL")), sp.eq(sp.letter_of(sp.var("HP"), sp.var("HRAW")), "}")), [
                            sp.set_var("CBLK", sp.join(sp.var("CBLK"), sp.letter_of(sp.var("HP"), sp.var("HRAW")))),
                            sp.change_var("HP", 1),
                        ]),
                        sp.change_var("HP", 1),
                        # Split comma-separated selectors (e.g. "h1, .hero p, nav a")
                        sp.set_var("CS_RAW", sp.var("CSEL")),
                        sp.set_var("CS_P", 1),
                        sp.set_var("CS_L", sp.length(sp.var("CS_RAW"))),
                        sp.repeat_until(sp.gt(sp.var("CS_P"), sp.var("CS_L")), [
                            sp.set_var("CS_ITEM", ""),
                            sp.repeat_until(sp.lor(sp.gt(sp.var("CS_P"), sp.var("CS_L")), sp.eq(sp.letter_of(sp.var("CS_P"), sp.var("CS_RAW")), ",")), [
                                sp.set_var("CS_ITEM", sp.join(sp.var("CS_ITEM"), sp.letter_of(sp.var("CS_P"), sp.var("CS_RAW")))),
                                sp.change_var("CS_P", 1),
                            ]),
                            sp.change_var("CS_P", 1),
                            sp.call_proc("css_trim", [sp.var("CS_ITEM")]),
                            sp.set_var("CS_ITEM", sp.var("HTEMP")),
                            sp.set_var("CS_SKIP", 0),
                            sp.if_(sp.eq(sp.var("CS_ITEM"), ""), [sp.set_var("CS_SKIP", 1)]),
                            sp.if_(sp.contains(sp.var("CS_ITEM"), ":hover"), [sp.set_var("CS_SKIP", 1)]),
                            sp.if_(sp.contains(sp.var("CS_ITEM"), ":focus"), [sp.set_var("CS_SKIP", 1)]),
                            sp.if_(sp.contains(sp.var("CS_ITEM"), ":active"), [sp.set_var("CS_SKIP", 1)]),
                            sp.if_(sp.contains(sp.var("CS_ITEM"), "::"), [sp.set_var("CS_SKIP", 1)]),
                            sp.if_(sp.eq(sp.var("CS_SKIP"), 0), [
                                # Split descendant / child selector into (CS_ANC, CS_TGT)
                                sp.set_var("CS_ANC", ""),
                                sp.set_var("CS_TGT", ""),
                                sp.set_var("CS_TOK", ""),
                                sp.set_var("CC_I", 1),
                                sp.set_var("CC_L", sp.length(sp.var("CS_ITEM"))),
                                sp.repeat_until(sp.gt(sp.var("CC_I"), sp.add(sp.var("CC_L"), 1)), [
                                    sp.set_var("CS_CH", sp.letter_of(sp.var("CC_I"), sp.var("CS_ITEM"))),
                                    sp.if_else(sp.lor(sp.gt(sp.var("CC_I"), sp.var("CC_L")), sp.contains(" \t\r\n>", sp.var("CS_CH"))), [
                                        sp.if_(sp.gt(sp.length(sp.var("CS_TOK")), 0), [
                                            sp.set_var("CS_ANC", sp.var("CS_TGT")),
                                            sp.set_var("CS_TGT", sp.var("CS_TOK")),
                                            sp.set_var("CS_TOK", ""),
                                        ]),
                                    ], [
                                        sp.set_var("CS_TOK", sp.join(sp.var("CS_TOK"), sp.var("CS_CH"))),
                                    ]),
                                    sp.change_var("CC_I", 1),
                                ]),
                                # Parse declarations inside CBLK for this selector
                                sp.if_(sp.gt(sp.length(sp.var("CS_TGT")), 0), [
                                    sp.set_var("CP", 1),
                                    sp.set_var("CL", sp.length(sp.var("CBLK"))),
                                    sp.repeat_until(sp.gt(sp.var("CP"), sp.var("CL")), [
                                        sp.set_var("CPROP", ""),
                                        sp.repeat_until(sp.lor(sp.gt(sp.var("CP"), sp.var("CL")), sp.eq(sp.letter_of(sp.var("CP"), sp.var("CBLK")), ":")), [
                                            sp.set_var("CPROP", sp.join(sp.var("CPROP"), sp.letter_of(sp.var("CP"), sp.var("CBLK")))),
                                            sp.change_var("CP", 1),
                                        ]),
                                        sp.call_proc("css_trim", [sp.var("CPROP")]),
                                        sp.set_var("CPROP", sp.var("HTEMP")),
                                        sp.change_var("CP", 1),
                                        sp.set_var("CVAR", ""),
                                        sp.repeat_until(sp.lor(sp.gt(sp.var("CP"), sp.var("CL")), sp.eq(sp.letter_of(sp.var("CP"), sp.var("CBLK")), ";")), [
                                            sp.set_var("CVAR", sp.join(sp.var("CVAR"), sp.letter_of(sp.var("CP"), sp.var("CBLK")))),
                                            sp.change_var("CP", 1),
                                        ]),
                                        sp.call_proc("css_trim", [sp.var("CVAR")]),
                                        sp.set_var("CVAR", sp.var("HTEMP")),
                                        sp.change_var("CP", 1),
                                        sp.if_(sp.land(sp.gt(sp.length(sp.var("CPROP")), 0), sp.gt(sp.length(sp.var("CVAR")), 0)), [
                                            sp.if_else(sp.eq(sp.letter_of(1, sp.var("CPROP")), "-"), [
                                                sp.list_add("CSS_VARS_N", sp.var("CPROP")),
                                                sp.list_add("CSS_VARS_V", sp.var("CVAR")),
                                            ], [
                                                sp.list_add("CSS_ANC", sp.var("CS_ANC")),
                                                sp.list_add("CSS_SEL", sp.var("CS_TGT")),
                                                sp.list_add("CSS_PROP", sp.var("CPROP")),
                                                sp.list_add("CSS_VAL", sp.var("CVAR")),
                                                sp.if_(sp.land(sp.lor(sp.eq(sp.var("CS_TGT"), "body"), sp.eq(sp.var("CS_TGT"), "html")), sp.lor(sp.eq(sp.var("CPROP"), "background"), sp.eq(sp.var("CPROP"), "background-color"))), [
                                                    sp.set_var("BODY_BG", sp.var("CVAR")),
                                                ]),
                                            ]),
                                        ]),
                                    ]),
                                ]),
                            ]),
                        ]),
                    ]),
                ]),
            ]),
            sp.change_var("CRULE_I", 1),
        ]),
    ])

    # css_extract_hex(s, start_i) -> HTEMP2 (extracts #rgb/#rrggbb or rgb(...)/rgba(...))
    sp.fill_proc("css_extract_hex", [
        sp.set_var("AD_P", sp.arg("start_i")),
        sp.set_var("HTEMP2", ""),
        sp.repeat_until(sp.lor(sp.gt(sp.var("AD_P"), sp.length(sp.arg("s"))), sp.eq(sp.letter_of(sp.var("AD_P"), sp.arg("s")), "#")), [
            sp.change_var("AD_P", 1),
        ]),
        sp.if_else(sp.lnot(sp.gt(sp.var("AD_P"), sp.length(sp.arg("s")))), [
            sp.set_var("HTEMP2", "#"),
            sp.change_var("AD_P", 1),
            sp.repeat_until(
                sp.lor(
                    sp.gt(sp.var("AD_P"), sp.length(sp.arg("s"))),
                    sp.lor(sp.gt(sp.length(sp.var("HTEMP2")), 6), sp.lnot(sp.contains("0123456789abcdefABCDEF", sp.letter_of(sp.var("AD_P"), sp.arg("s"))))),
                ),
                [
                    sp.set_var("HTEMP2", sp.join(sp.var("HTEMP2"), sp.letter_of(sp.var("AD_P"), sp.arg("s")))),
                    sp.change_var("AD_P", 1),
                ],
            ),
        ], [
            sp.if_(sp.contains(sp.arg("s"), "rgb"), [
                sp.set_var("AD_P", sp.arg("start_i")),
                sp.repeat_until(sp.lor(sp.gt(sp.var("AD_P"), sp.length(sp.arg("s"))), sp.eq(sp.letter_of(sp.var("AD_P"), sp.arg("s")), "r")), [
                    sp.change_var("AD_P", 1),
                ]),
                sp.repeat_until(sp.lor(sp.gt(sp.var("AD_P"), sp.length(sp.arg("s"))), sp.eq(sp.letter_of(sp.var("AD_P"), sp.arg("s")), ")")), [
                    sp.set_var("HTEMP2", sp.join(sp.var("HTEMP2"), sp.letter_of(sp.var("AD_P"), sp.arg("s")))),
                    sp.change_var("AD_P", 1),
                ]),
                sp.set_var("HTEMP2", sp.join(sp.var("HTEMP2"), ")")),
                sp.change_var("AD_P", 1),
            ]),
        ]),
    ])

    sp.fill_proc("css_apply_decl", [
        sp.set_var("CVAR", sp.arg("val")),
        sp.if_(sp.contains(sp.var("CVAR"), "var("), [
            sp.set_var("HTEMP2", ""),
            sp.set_var("AD_P", 5),
            sp.repeat_until(sp.lor(sp.gt(sp.var("AD_P"), sp.length(sp.var("CVAR"))), sp.eq(sp.letter_of(sp.var("AD_P"), sp.var("CVAR")), ")")), [
                sp.set_var("HTEMP2", sp.join(sp.var("HTEMP2"), sp.letter_of(sp.var("AD_P"), sp.var("CVAR")))),
                sp.change_var("AD_P", 1),
            ]),
            sp.set_var("AD_H", sp.item_num_of("CSS_VARS_N", sp.var("HTEMP2"))),
            sp.if_(sp.gt(sp.var("AD_H"), 0), [
                sp.set_var("CVAR", sp.item_of("CSS_VARS_V", sp.var("AD_H"))),
            ]),
        ]),
        sp.set_var("CPROP", sp.arg("prop")),
        sp.if_(sp.lor(sp.eq(sp.var("CPROP"), "background"), sp.eq(sp.var("CPROP"), "background-color")), [
            sp.if_else(sp.contains(sp.var("CVAR"), "linear-gradient"), [
                sp.call_proc("css_extract_hex", [sp.var("CVAR"), 1]),
                sp.set_var("GC1", sp.var("HTEMP2")),
                sp.call_proc("css_extract_hex", [sp.var("CVAR"), sp.var("AD_P")]),
                sp.set_var("GC2", sp.var("HTEMP2")),
                sp.set_var("S_BG", sp.var("GC1")),
                sp.set_var("S_BG2", sp.var("GC2")),
            ], [
                sp.set_var("S_BG", sp.var("CVAR")),
                sp.set_var("S_BG2", "none"),
            ]),
        ]),
        sp.if_(sp.eq(sp.var("CPROP"), "color"), [sp.set_var("S_COL", sp.var("CVAR"))]),
        sp.if_(sp.eq(sp.var("CPROP"), "border-radius"), [sp.call_proc("css_parse_num", [sp.var("CVAR")]), sp.set_var("S_RAD", sp.var("CSS_NUM"))]),
        sp.if_(sp.eq(sp.var("CPROP"), "padding"), [sp.call_proc("css_parse_num", [sp.var("CVAR")]), sp.set_var("S_PAD", sp.var("CSS_NUM"))]),
        sp.if_(sp.contains(sp.var("CPROP"), "padding-"), [sp.call_proc("css_parse_num", [sp.var("CVAR")]), sp.set_var("S_PAD", sp.var("CSS_NUM"))]),
        sp.if_(sp.eq(sp.var("CPROP"), "margin"), [sp.call_proc("css_parse_num", [sp.var("CVAR")]), sp.set_var("S_MAR", sp.var("CSS_NUM"))]),
        sp.if_(sp.contains(sp.var("CPROP"), "margin-"), [sp.call_proc("css_parse_num", [sp.var("CVAR")]), sp.set_var("S_MAR", sp.var("CSS_NUM"))]),
        sp.if_(sp.eq(sp.var("CPROP"), "font-size"), [sp.call_proc("css_parse_num", [sp.var("CVAR")]), sp.set_var("S_FS", sp.var("CSS_NUM"))]),
        sp.if_(sp.eq(sp.var("CPROP"), "display"), [
            sp.set_var("S_DISP", sp.var("CVAR")),
            sp.if_(sp.contains(sp.var("CVAR"), "none"), [sp.set_var("S_HIDE", 1)]),
        ]),
        sp.if_(sp.eq(sp.var("CPROP"), "flex-direction"), [
            sp.if_else(sp.contains(sp.var("CVAR"), "column"), [
                sp.set_var("S_DIR", "column"),
                sp.set_var("S_DISP", "block"),
            ], [
                sp.set_var("S_DIR", "row"),
            ]),
        ]),
        sp.if_(sp.eq(sp.var("CPROP"), "width"), [
            sp.set_var("S_W_SPEC", sp.var("CVAR")),
        ]),
        sp.if_(sp.eq(sp.var("CPROP"), "border-color"), [
            sp.call_proc("css_extract_hex", [sp.var("CVAR"), 1]),
            sp.if_(sp.gt(sp.length(sp.var("HTEMP2")), 0), [sp.set_var("S_BD", sp.var("HTEMP2"))]),
        ]),
        sp.if_(sp.eq(sp.var("CPROP"), "grid-template-columns"), [
            sp.if_else(sp.contains(sp.var("CVAR"), "repeat("), [
                sp.set_var("S_COLS", sp.add(sp.letter_of(8, sp.var("CVAR")), 0)),
            ], [
                sp.call_proc("css_parse_num", [sp.var("CVAR")]),
                sp.set_var("S_COLS", sp.var("CSS_NUM")),
            ]),
        ]),
        sp.if_(sp.eq(sp.var("CPROP"), "gap"), [sp.call_proc("css_parse_num", [sp.var("CVAR")]), sp.set_var("S_GAP", sp.var("CSS_NUM"))]),
        sp.if_(sp.eq(sp.var("CPROP"), "text-align"), [sp.set_var("S_ALIGN", sp.var("CVAR"))]),
        sp.if_(sp.eq(sp.var("CPROP"), "box-shadow"), [
            sp.if_(sp.lnot(sp.eq(sp.var("CVAR"), "none")), [sp.set_var("S_SHADOW", 1)]),
        ]),
        sp.if_(sp.eq(sp.var("CPROP"), "border"), [
            sp.if_(sp.contains(sp.var("CVAR"), "#"), [
                sp.call_proc("css_extract_hex", [sp.var("CVAR"), 1]),
                sp.set_var("S_BD", sp.var("HTEMP2")),
            ]),
        ]),
        sp.if_(sp.eq(sp.var("CPROP"), "border-left"), [
            sp.if_(sp.contains(sp.var("CVAR"), "#"), [
                sp.call_proc("css_extract_hex", [sp.var("CVAR"), 1]),
                sp.set_var("S_BDL", sp.var("HTEMP2")),
            ]),
        ]),
        sp.if_(sp.eq(sp.var("CPROP"), "border-bottom"), [
            sp.if_(sp.contains(sp.var("CVAR"), "#"), [
                sp.call_proc("css_extract_hex", [sp.var("CVAR"), 1]),
                sp.set_var("S_BDB", sp.var("HTEMP2")),
            ]),
        ]),
        sp.if_(sp.eq(sp.var("CPROP"), "border-top"), [
            sp.if_(sp.contains(sp.var("CVAR"), "#"), [
                sp.call_proc("css_extract_hex", [sp.var("CVAR"), 1]),
                sp.set_var("S_BDT", sp.var("HTEMP2")),
            ]),
        ]),
    ])

    sp.fill_proc("css_parse_inline", [
        sp.set_var("IS_STR", sp.arg("style_str")),
        sp.set_var("IS_L", sp.length(sp.var("IS_STR"))),
        sp.if_(sp.lt(sp.var("IS_L"), 3), [sp.stop_this_script()]),
        sp.set_var("IS_P", 1),
        sp.repeat_until(sp.gt(sp.var("IS_P"), sp.var("IS_L")), [
            sp.set_var("IS_K", ""),
            sp.repeat_until(sp.lor(sp.gt(sp.var("IS_P"), sp.var("IS_L")), sp.eq(sp.letter_of(sp.var("IS_P"), sp.var("IS_STR")), ":")), [
                sp.set_var("IS_K", sp.join(sp.var("IS_K"), sp.letter_of(sp.var("IS_P"), sp.var("IS_STR")))),
                sp.change_var("IS_P", 1),
            ]),
            sp.call_proc("css_trim", [sp.var("IS_K")]),
            sp.set_var("IS_K", sp.var("HTEMP")),
            sp.change_var("IS_P", 1),
            sp.set_var("IS_V", ""),
            sp.repeat_until(sp.lor(sp.gt(sp.var("IS_P"), sp.var("IS_L")), sp.eq(sp.letter_of(sp.var("IS_P"), sp.var("IS_STR")), ";")), [
                sp.set_var("IS_V", sp.join(sp.var("IS_V"), sp.letter_of(sp.var("IS_P"), sp.var("IS_STR")))),
                sp.change_var("IS_P", 1),
            ]),
            sp.call_proc("css_trim", [sp.var("IS_V")]),
            sp.set_var("IS_V", sp.var("HTEMP")),
            sp.change_var("IS_P", 1),
            sp.if_(sp.land(sp.gt(sp.length(sp.var("IS_K")), 0), sp.gt(sp.length(sp.var("IS_V")), 0)), [
                sp.call_proc("css_apply_decl", [sp.var("IS_K"), sp.var("IS_V")]),
            ]),
        ]),
    ])

    sp.fill_proc("css_resolve_node", [
        sp.set_var("NT", sp.item_of("DOM_TAG", sp.arg("idx"))),
        sp.set_var("NP", sp.item_of("DOM_PARENT", sp.arg("idx"))),
        sp.set_var("S_BG", "none"),
        sp.set_var("S_BG2", "none"),
        sp.set_var("S_COL", "#1f2430"),
        sp.set_var("S_BD", "none"),
        sp.set_var("S_BDL", "none"),
        sp.set_var("S_BDB", "none"),
        sp.set_var("S_BDT", "none"),
        sp.set_var("S_RAD", 0),
        sp.set_var("S_PAD", 2),
        sp.set_var("S_MAR", 3),
        sp.set_var("S_FS", 11),
        sp.set_var("S_DISP", "block"),
        sp.set_var("S_DIR", "row"),
        sp.set_var("S_COLS", 1),
        sp.set_var("S_GAP", 6),
        sp.set_var("S_ALIGN", "left"),
        sp.set_var("S_SHADOW", 0),
        sp.set_var("S_HIDE", 0),
        sp.set_var("S_W_SPEC", ""),
        sp.if_(sp.eq(sp.var("DARK_MODE"), 1), [sp.set_var("S_COL", "#e8eaed")]),
        sp.if_(sp.gt(sp.var("NP"), 0), [
            sp.set_var("S_COL", sp.item_of("LAY_COL", sp.var("NP"))),
            sp.set_var("S_FS", sp.item_of("LAY_FS", sp.var("NP"))),
            sp.set_var("S_ALIGN", sp.item_of("LAY_ALIGN", sp.var("NP"))),
        ]),
        # Rich HTML5 tag defaults
        sp.if_(sp.eq(sp.var("NT"), "h1"), [sp.set_var("S_FS", 16), sp.set_var("S_PAD", 3)]),
        sp.if_(sp.eq(sp.var("NT"), "h2"), [sp.set_var("S_FS", 13), sp.set_var("S_PAD", 2)]),
        sp.if_(sp.eq(sp.var("NT"), "h3"), [sp.set_var("S_FS", 12), sp.set_var("S_PAD", 2)]),
        sp.if_(sp.eq(sp.var("NT"), "a"), [sp.set_var("S_COL", "#1a73e8"), sp.set_var("S_PAD", 2)]),
        sp.if_(sp.eq(sp.var("NT"), "button"), [
            sp.set_var("S_BG", "#1a73e8"),
            sp.set_var("S_COL", "#ffffff"),
            sp.set_var("S_RAD", 6),
            sp.set_var("S_PAD", 5),
            sp.set_var("S_ALIGN", "center"),
        ]),
        sp.if_(sp.eq(sp.var("NT"), "blockquote"), [
            sp.set_var("S_BG", "#f1f5fb"),
            sp.set_var("S_BDL", "#1a73e8"),
            sp.set_var("S_PAD", 6),
        ]),
        sp.if_(sp.eq(sp.var("NT"), "aside"), [
            sp.set_var("S_BG", "#fef7e0"),
            sp.set_var("S_BDL", "#fbbc04"),
            sp.set_var("S_PAD", 6),
        ]),
        sp.if_(sp.eq(sp.var("NT"), "pre"), [
            sp.set_var("S_BG", "#1f2430"),
            sp.set_var("S_COL", "#e8eaed"),
            sp.set_var("S_RAD", 5),
            sp.set_var("S_PAD", 6),
            sp.set_var("S_FS", 10),
        ]),
        sp.if_(sp.eq(sp.var("NT"), "nav"), [
            sp.set_var("S_DISP", "flex"),
            sp.set_var("S_GAP", 4),
        ]),
        sp.if_(sp.eq(sp.var("NT"), "summary"), [
            sp.set_var("S_BG", "#f1f5fb"),
            sp.set_var("S_RAD", 4),
            sp.set_var("S_PAD", 4),
            sp.set_var("S_COL", "#0b57d0"),
        ]),
        sp.if_(sp.eq(sp.var("NT"), "tr"), [
            sp.set_var("S_DISP", "flex"),
            sp.set_var("S_GAP", 0),
            sp.set_var("S_PAD", 0),
        ]),
        sp.if_(sp.eq(sp.var("NT"), "th"), [
            sp.set_var("S_BG", "#e8f0fe"),
            sp.set_var("S_COL", "#174ea6"),
            sp.set_var("S_BD", "#d8e0ed"),
            sp.set_var("S_PAD", 4),
        ]),
        sp.if_(sp.eq(sp.var("NT"), "td"), [
            sp.set_var("S_BG", "#ffffff"),
            sp.set_var("S_COL", "#1f2430"),
            sp.set_var("S_BD", "#d8e0ed"),
            sp.set_var("S_PAD", 4),
        ]),
        sp.if_(sp.eq(sp.var("NT"), "input"), [
            sp.set_var("S_BG", "#ffffff"),
            sp.set_var("S_COL", "#1f2430"),
            sp.set_var("S_BD", "#b7c6e0"),
            sp.set_var("S_RAD", 4),
            sp.set_var("S_PAD", 4),
        ]),
        sp.if_(sp.eq(sp.var("NT"), "textarea"), [
            sp.set_var("S_BG", "#ffffff"),
            sp.set_var("S_COL", "#1f2430"),
            sp.set_var("S_BD", "#b7c6e0"),
            sp.set_var("S_RAD", 4),
            sp.set_var("S_PAD", 5),
        ]),
        sp.if_(sp.eq(sp.var("NT"), "select"), [
            sp.set_var("S_BG", "#f8fbff"),
            sp.set_var("S_COL", "#1f2430"),
            sp.set_var("S_BD", "#b7c6e0"),
            sp.set_var("S_RAD", 4),
            sp.set_var("S_PAD", 4),
        ]),
        sp.if_(sp.eq(sp.var("NT"), "fieldset"), [
            sp.set_var("S_BD", "#d8e0ed"),
            sp.set_var("S_RAD", 6),
            sp.set_var("S_PAD", 6),
        ]),
        # Stylesheet rules
        sp.set_var("CRULE_I", 1),
        sp.repeat(sp.list_len("CSS_SEL"), [
            sp.set_var("CSEL", sp.item_of("CSS_SEL", sp.var("CRULE_I"))),
            sp.set_var("GOK", 0),
            sp.if_(sp.eq(sp.var("CSEL"), "*"), [sp.set_var("GOK", 1)]),
            sp.if_(sp.eq(sp.var("CSEL"), sp.var("NT")), [sp.set_var("GOK", 1)]),
            sp.if_(sp.land(sp.eq(sp.letter_of(1, sp.var("CSEL")), "."), sp.gt(sp.length(sp.item_of("DOM_CLASS", sp.arg("idx"))), 0)), [
                sp.if_(sp.eq(sp.join(".", sp.item_of("DOM_CLASS", sp.arg("idx"))), sp.var("CSEL")), [sp.set_var("GOK", 1)]),
                sp.if_(sp.contains(sp.join_all(" .", sp.item_of("DOM_CLASS", sp.arg("idx")), " "), sp.join(sp.var("CSEL"), " ")), [sp.set_var("GOK", 1)]),
            ]),
            sp.if_(sp.land(sp.eq(sp.letter_of(1, sp.var("CSEL")), "#"), sp.eq(sp.join("#", sp.item_of("DOM_ID", sp.arg("idx"))), sp.var("CSEL"))), [
                sp.set_var("GOK", 1),
            ]),
            sp.if_(sp.eq(sp.var("GOK"), 1), [
                sp.set_var("CS_ANC", sp.item_of("CSS_ANC", sp.var("CRULE_I"))),
                sp.if_(sp.gt(sp.length(sp.var("CS_ANC")), 0), [
                    sp.set_var("CA_OK", 0),
                    sp.set_var("CA_CUR", sp.item_of("DOM_PARENT", sp.arg("idx"))),
                    sp.set_var("CA_D", 0),
                    sp.repeat_until(sp.lor(sp.lt(sp.var("CA_CUR"), 1), sp.lor(sp.eq(sp.var("CA_OK"), 1), sp.gt(sp.var("CA_D"), 4))), [
                        sp.if_(sp.eq(sp.var("CS_ANC"), sp.item_of("DOM_TAG", sp.var("CA_CUR"))), [sp.set_var("CA_OK", 1)]),
                        sp.if_(sp.land(sp.eq(sp.letter_of(1, sp.var("CS_ANC")), "."), sp.gt(sp.length(sp.item_of("DOM_CLASS", sp.var("CA_CUR"))), 0)), [
                            sp.if_(sp.contains(sp.join_all(" .", sp.item_of("DOM_CLASS", sp.var("CA_CUR")), " "), sp.join(sp.var("CS_ANC"), " ")), [sp.set_var("CA_OK", 1)]),
                        ]),
                        sp.if_(sp.land(sp.eq(sp.letter_of(1, sp.var("CS_ANC")), "#"), sp.eq(sp.join("#", sp.item_of("DOM_ID", sp.var("CA_CUR"))), sp.var("CS_ANC"))), [
                            sp.set_var("CA_OK", 1),
                        ]),
                        sp.set_var("CA_CUR", sp.item_of("DOM_PARENT", sp.var("CA_CUR"))),
                        sp.change_var("CA_D", 1),
                    ]),
                    sp.if_(sp.eq(sp.var("CA_OK"), 0), [sp.set_var("GOK", 0)]),
                ]),
            ]),
            sp.if_(sp.eq(sp.var("GOK"), 1), [
                sp.call_proc("css_apply_decl", [sp.item_of("CSS_PROP", sp.var("CRULE_I")), sp.item_of("CSS_VAL", sp.var("CRULE_I"))]),
            ]),
            sp.change_var("CRULE_I", 1),
        ]),
        # Inline style="..." override
        sp.call_proc("css_parse_inline", [sp.item_of("DOM_STYLE", sp.arg("idx"))]),
    ])

    sp.fill_proc("dom_find_by_id", [
        sp.set_var("HCUR", sp.item_num_of("DOM_ID", sp.arg("id"))),
    ])

    # page_render() - 3-pass Box/Flex/Grid/Table/Widget Layout & Clipped Painter
    sp.fill_proc("page_render", [
        sp.list_delete_all("HIT_X1"),
        sp.list_delete_all("HIT_Y1"),
        sp.list_delete_all("HIT_X2"),
        sp.list_delete_all("HIT_Y2"),
        sp.list_delete_all("HIT_TYPE"),
        sp.list_delete_all("HIT_DATA"),
        sp.list_delete_all("LAY_BG"),
        sp.list_delete_all("LAY_BG2"),
        sp.list_delete_all("LAY_COL"),
        sp.list_delete_all("LAY_BD"),
        sp.list_delete_all("LAY_BDL"),
        sp.list_delete_all("LAY_BDB"),
        sp.list_delete_all("LAY_BDT"),
        sp.list_delete_all("LAY_RAD"),
        sp.list_delete_all("LAY_PAD"),
        sp.list_delete_all("LAY_MAR"),
        sp.list_delete_all("LAY_FS"),
        sp.list_delete_all("LAY_DISP"),
        sp.list_delete_all("LAY_DIR"),
        sp.list_delete_all("LAY_COLS"),
        sp.list_delete_all("LAY_GAP"),
        sp.list_delete_all("LAY_ALIGN"),
        sp.list_delete_all("LAY_SHADOW"),
        sp.list_delete_all("LAY_HIDE"),
        sp.list_delete_all("LAY_W_SPEC"),
        sp.list_delete_all("LAY_X"),
        sp.list_delete_all("LAY_Y"),
        sp.list_delete_all("LAY_W"),
        sp.list_delete_all("LAY_H"),
        sp.list_delete_all("LAY_TH"),
        sp.list_delete_all("LAY_CHILD_CNT"),
        sp.list_delete_all("LAY_CUR_Y"),
        sp.list_delete_all("LAY_ROW_COL"),
        sp.list_delete_all("LAY_ROW_MAX"),

        # Viewport background (supports solid color or linear-gradient!)
        sp.set_var("GSTR", sp.var("BODY_BG")),
        sp.if_(sp.eq(sp.var("GSTR"), ""), [sp.set_var("GSTR", "#ffffff")]),
        sp.if_else(sp.contains(sp.var("GSTR"), "linear-gradient"), [
            sp.call_proc("css_extract_hex", [sp.var("GSTR"), 1]),
            sp.set_var("GC1", sp.var("HTEMP2")),
            sp.call_proc("css_extract_hex", [sp.var("GSTR"), sp.var("AD_P")]),
            sp.set_var("GC2", sp.var("HTEMP2")),
            sp.if_(sp.eq(sp.var("GC1"), ""), [sp.set_var("GC1", "#f4f7fc")]),
            sp.if_(sp.eq(sp.var("GC2"), ""), [sp.set_var("GC2", "#e8eef9")]),
            sp.call_proc("gfx_gradient_rect", [
                sp.var("VP_LEFT"), sp.var("VP_TOP"),
                sp.var("VP_W"), sp.sub(sp.var("VP_TOP"), sp.var("VP_BOT")),
                sp.var("GC1"), sp.var("GC2"),
            ]),
        ], [
            sp.call_proc("gfx_rect", [
                sp.var("VP_LEFT"), sp.var("VP_TOP"),
                sp.var("VP_W"), sp.sub(sp.var("VP_TOP"), sp.var("VP_BOT")),
                sp.var("GSTR"),
            ]),
        ]),

        sp.set_var("NN", sp.list_len("DOM_TAG")),
        sp.if_(sp.lt(sp.var("NN"), 1), [
            sp.set_var("DOC_SCROLL_MAX", 0),
            sp.stop_this_script(),
        ]),

        # Pass 0: resolve styles + apply DOM_ZOOM + count direct visible children
        sp.if_(sp.lt(sp.var("DOM_ZOOM"), 0.5), [sp.set_var("DOM_ZOOM", 0.85)]),
        sp.set_var("NI", 1),
        sp.repeat(sp.var("NN"), [
            sp.call_proc("css_resolve_node", [sp.var("NI")]),
            sp.set_var("S_FS", sp.round(sp.mul(sp.var("S_FS"), sp.var("DOM_ZOOM")))),
            sp.if_(sp.lt(sp.var("S_FS"), 8), [sp.set_var("S_FS", 8)]),
            sp.set_var("S_PAD", sp.round(sp.mul(sp.var("S_PAD"), sp.var("DOM_ZOOM")))),
            sp.list_add("LAY_BG", sp.var("S_BG")),
            sp.list_add("LAY_BG2", sp.var("S_BG2")),
            sp.list_add("LAY_COL", sp.var("S_COL")),
            sp.list_add("LAY_BD", sp.var("S_BD")),
            sp.list_add("LAY_BDL", sp.var("S_BDL")),
            sp.list_add("LAY_BDB", sp.var("S_BDB")),
            sp.list_add("LAY_BDT", sp.var("S_BDT")),
            sp.list_add("LAY_RAD", sp.var("S_RAD")),
            sp.list_add("LAY_PAD", sp.var("S_PAD")),
            sp.list_add("LAY_MAR", sp.var("S_MAR")),
            sp.list_add("LAY_FS", sp.var("S_FS")),
            sp.list_add("LAY_DISP", sp.var("S_DISP")),
            sp.list_add("LAY_DIR", sp.var("S_DIR")),
            sp.list_add("LAY_COLS", sp.var("S_COLS")),
            sp.list_add("LAY_GAP", sp.var("S_GAP")),
            sp.list_add("LAY_ALIGN", sp.var("S_ALIGN")),
            sp.list_add("LAY_SHADOW", sp.var("S_SHADOW")),
            sp.set_var("NP", sp.item_of("DOM_PARENT", sp.var("NI"))),
            sp.set_var("NT", sp.item_of("DOM_TAG", sp.var("NI"))),
            # Propagate display:none and hide <input type="hidden">
            sp.if_(sp.land(sp.eq(sp.var("NT"), "input"), sp.eq(sp.item_of("DOM_TYPE", sp.var("NI")), "hidden")), [
                sp.set_var("S_HIDE", 1),
            ]),
            sp.if_(sp.gt(sp.var("NP"), 0), [
                sp.if_(sp.eq(sp.item_of("LAY_HIDE", sp.var("NP")), 1), [sp.set_var("S_HIDE", 1)]),
            ]),
            sp.list_add("LAY_HIDE", sp.var("S_HIDE")),
            sp.list_add("LAY_W_SPEC", sp.var("S_W_SPEC")),
            sp.list_add("LAY_X", 0),
            sp.list_add("LAY_Y", 0),
            sp.list_add("LAY_W", sp.sub(sp.var("VP_W"), 16)),
            sp.list_add("LAY_H", 0),
            sp.list_add("LAY_TH", 0),
            sp.list_add("LAY_CHILD_CNT", 0),
            sp.list_add("LAY_CUR_Y", 0),
            sp.list_add("LAY_ROW_COL", 0),
            sp.list_add("LAY_ROW_MAX", 0),
            sp.if_(sp.land(sp.gt(sp.var("NP"), 0), sp.land(sp.eq(sp.var("S_HIDE"), 0), sp.lnot(sp.contains(HIDDEN_TAGS, sp.join_all("|", sp.var("NT"), "|"))))), [
                sp.list_replace("LAY_CHILD_CNT", sp.var("NP"), sp.add(sp.item_of("LAY_CHILD_CNT", sp.var("NP")), 1)),
            ]),
            sp.change_var("NI", 1),
        ]),

        # Pass 1: Top-down widths
        sp.set_var("NI", 1),
        sp.repeat(sp.var("NN"), [
            sp.set_var("NT", sp.item_of("DOM_TAG", sp.var("NI"))),
            sp.set_var("NP", sp.item_of("DOM_PARENT", sp.var("NI"))),
            sp.if_else(sp.lor(sp.lt(sp.var("NP"), 1), sp.contains("|html|head|body|", sp.join_all("|", sp.var("NT"), "|"))), [
                sp.list_replace("LAY_W", sp.var("NI"), sp.sub(sp.var("VP_W"), 16)),
            ], [
                sp.set_var("NINNER_W", sp.sub(sp.item_of("LAY_W", sp.var("NP")), sp.mul(sp.item_of("LAY_PAD", sp.var("NP")), 2))),
                sp.if_(sp.lt(sp.var("NINNER_W"), 40), [sp.set_var("NINNER_W", 40)]),
                sp.if_else(sp.lor(sp.eq(sp.item_of("LAY_DISP", sp.var("NP")), "grid"), sp.land(sp.eq(sp.item_of("LAY_DISP", sp.var("NP")), "flex"), sp.lnot(sp.eq(sp.item_of("LAY_DIR", sp.var("NP")), "column")))), [
                    sp.set_var("NCOLS", sp.item_of("LAY_COLS", sp.var("NP"))),
                    sp.if_(sp.eq(sp.item_of("LAY_DISP", sp.var("NP")), "flex"), [
                        sp.set_var("NCOLS", sp.item_of("LAY_CHILD_CNT", sp.var("NP"))),
                        sp.if_(sp.gt(sp.var("NCOLS"), sp.floor(sp.div(sp.var("NINNER_W"), 54))), [
                            sp.set_var("NCOLS", sp.floor(sp.div(sp.var("NINNER_W"), 54))),
                        ]),
                    ]),
                    sp.if_(sp.lt(sp.var("NCOLS"), 1), [sp.set_var("NCOLS", 1)]),
                    sp.set_var("NGAP", sp.item_of("LAY_GAP", sp.var("NP"))),
                    sp.list_replace("LAY_W", sp.var("NI"), sp.div(sp.sub(sp.var("NINNER_W"), sp.mul(sp.sub(sp.var("NCOLS"), 1), sp.var("NGAP"))), sp.var("NCOLS"))),
                ], [
                    sp.list_replace("LAY_W", sp.var("NI"), sp.var("NINNER_W")),
                ]),
                # Apply explicit CSS width (% or px) clamped to inner parent width
                sp.set_var("S_W_SPEC", sp.item_of("LAY_W_SPEC", sp.var("NI"))),
                sp.if_(sp.gt(sp.length(sp.var("S_W_SPEC")), 0), [
                    sp.call_proc("css_parse_num", [sp.var("S_W_SPEC")]),
                    sp.if_(sp.gt(sp.var("CSS_NUM"), 0), [
                        sp.if_else(sp.contains(sp.var("S_W_SPEC"), "%"), [
                            sp.set_var("NW", sp.round(sp.mul(sp.var("NINNER_W"), sp.div(sp.var("CSS_NUM"), 100)))),
                        ], [
                            sp.set_var("NW", sp.round(sp.mul(sp.var("CSS_NUM"), sp.var("DOM_ZOOM")))),
                        ]),
                        sp.if_(sp.lt(sp.var("NW"), 24), [sp.set_var("NW", 24)]),
                        sp.if_(sp.gt(sp.var("NW"), sp.var("NINNER_W")), [sp.set_var("NW", sp.var("NINNER_W"))]),
                        sp.list_replace("LAY_W", sp.var("NI"), sp.var("NW")),
                    ]),
                ]),
            ]),
            sp.change_var("NI", 1),
        ]),

        # Pass 2: Bottom-up heights (respects collapsed <details>)
        sp.set_var("NI", sp.var("NN")),
        sp.repeat(sp.var("NN"), [
            sp.set_var("NT", sp.item_of("DOM_TAG", sp.var("NI"))),
            sp.set_var("NP", sp.item_of("DOM_PARENT", sp.var("NI"))),
            sp.set_var("NW", sp.item_of("LAY_W", sp.var("NI"))),
            sp.set_var("NPAD", sp.item_of("LAY_PAD", sp.var("NI"))),
            sp.set_var("NDET_HIDE", sp.item_of("LAY_HIDE", sp.var("NI"))),
            sp.if_(sp.gt(sp.var("NP"), 0), [
                sp.if_(sp.land(sp.eq(sp.item_of("DOM_TAG", sp.var("NP")), "details"), sp.land(sp.eq(sp.item_of("DOM_OPEN", sp.var("NP")), 0), sp.lnot(sp.eq(sp.var("NT"), "summary")))), [
                    sp.set_var("NDET_HIDE", 1),
                ]),
            ]),
            sp.if_(sp.land(sp.eq(sp.var("NDET_HIDE"), 0), sp.lnot(sp.contains(HIDDEN_TAGS, sp.join_all("|", sp.var("NT"), "|")))), [
                sp.set_var("NH", 0),
                sp.if_(sp.eq(sp.var("NT"), "img"), [
                    sp.set_var("HW", sp.mul(sp.add(sp.item_of("DOM_W", sp.var("NI")), 0), sp.var("DOM_ZOOM"))),
                    sp.set_var("HH", sp.mul(sp.add(sp.item_of("DOM_H", sp.var("NI")), 0), sp.var("DOM_ZOOM"))),
                    sp.if_(sp.lt(sp.var("HW"), 8), [sp.set_var("HW", sp.mul(96, sp.var("DOM_ZOOM")))]),
                    sp.if_(sp.lt(sp.var("HH"), 8), [sp.set_var("HH", sp.mul(58, sp.var("DOM_ZOOM")))]),
                    sp.if_(sp.gt(sp.var("HW"), sp.var("NW")), [
                        sp.set_var("HH", sp.mul(sp.var("HH"), sp.div(sp.var("NW"), sp.var("HW")))),
                        sp.set_var("HW", sp.var("NW")),
                    ]),
                    sp.set_var("NH", sp.add(sp.var("HH"), 2)),
                ]),
                sp.if_(sp.eq(sp.var("NT"), "canvas"), [
                    sp.set_var("HH", sp.mul(sp.add(sp.item_of("DOM_H", sp.var("NI")), 0), sp.var("DOM_ZOOM"))),
                    sp.if_(sp.lt(sp.var("HH"), 16), [sp.set_var("HH", sp.mul(60, sp.var("DOM_ZOOM")))]),
                    sp.set_var("NH", sp.add(sp.var("HH"), 2)),
                ]),
                sp.if_(sp.lor(sp.eq(sp.var("NT"), "progress"), sp.eq(sp.var("NT"), "meter")), [sp.set_var("NH", 12)]),
                sp.if_(sp.eq(sp.var("NT"), "hr"), [sp.set_var("NH", 4)]),
                sp.if_(sp.eq(sp.var("NT"), "input"), [
                    sp.set_var("HTYPE", sp.item_of("DOM_TYPE", sp.var("NI"))),
                    sp.if_else(sp.eq(sp.var("HTYPE"), "hidden"), [
                        sp.set_var("NH", 0),
                    ], [
                        sp.if_else(sp.eq(sp.var("HTYPE"), "range"), [
                            sp.set_var("NH", 20),
                        ], [
                            sp.set_var("NH", 18),
                        ]),
                    ]),
                ]),
                sp.if_(sp.eq(sp.var("NT"), "textarea"), [sp.set_var("NH", 44)]),
                sp.if_(sp.eq(sp.var("NT"), "select"), [sp.set_var("NH", 18)]),
                sp.if_(sp.lor(sp.eq(sp.var("NT"), "video"), sp.eq(sp.var("NT"), "audio")), [sp.set_var("NH", 20)]),
                sp.if_(sp.land(sp.gt(sp.length(sp.item_of("DOM_TEXT", sp.var("NI"))), 0), sp.lnot(sp.contains("|img|canvas|progress|meter|hr|input|textarea|select|video|audio|", sp.join_all("|", sp.var("NT"), "|")))), [
                    sp.call_proc("gfx_measure_text", [
                        sp.item_of("DOM_TEXT", sp.var("NI")),
                        sp.sub(sp.var("NW"), sp.mul(sp.var("NPAD"), 2)),
                        sp.item_of("LAY_FS", sp.var("NI")),
                        0,
                    ]),
                    sp.list_replace("LAY_TH", sp.var("NI"), sp.var("GFX_TEXT_H")),
                    sp.set_var("NH", sp.var("GFX_TEXT_H")),
                ]),
                sp.set_var("NH", sp.add(sp.var("NH"), sp.item_of("LAY_H", sp.var("NI")))),
                sp.if_(sp.gt(sp.var("NH"), 0), [sp.set_var("NH", sp.add(sp.var("NH"), sp.mul(sp.var("NPAD"), 2)))]),
                sp.list_replace("LAY_H", sp.var("NI"), sp.var("NH")),
                sp.if_(sp.land(sp.gt(sp.var("NP"), 0), sp.gt(sp.var("NH"), 0)), [
                    sp.if_else(sp.lor(sp.eq(sp.item_of("LAY_DISP", sp.var("NP")), "grid"), sp.land(sp.eq(sp.item_of("LAY_DISP", sp.var("NP")), "flex"), sp.lnot(sp.eq(sp.item_of("LAY_DIR", sp.var("NP")), "column")))), [
                        sp.set_var("NINNER_W", sp.sub(sp.item_of("LAY_W", sp.var("NP")), sp.mul(sp.item_of("LAY_PAD", sp.var("NP")), 2))),
                        sp.set_var("NCOLS", sp.item_of("LAY_COLS", sp.var("NP"))),
                        sp.if_(sp.eq(sp.item_of("LAY_DISP", sp.var("NP")), "flex"), [
                            sp.set_var("NCOLS", sp.item_of("LAY_CHILD_CNT", sp.var("NP"))),
                            sp.if_(sp.gt(sp.var("NCOLS"), sp.floor(sp.div(sp.var("NINNER_W"), 54))), [
                                sp.set_var("NCOLS", sp.floor(sp.div(sp.var("NINNER_W"), 54))),
                            ]),
                        ]),
                        sp.if_(sp.lt(sp.var("NCOLS"), 1), [sp.set_var("NCOLS", 1)]),
                        sp.set_var("NROW", sp.item_of("LAY_ROW_COL", sp.var("NP"))),
                        sp.set_var("NMAX", sp.item_of("LAY_ROW_MAX", sp.var("NP"))),
                        sp.if_(sp.gt(sp.var("NH"), sp.var("NMAX")), [sp.set_var("NMAX", sp.var("NH"))]),
                        sp.change_var("NROW", 1),
                        sp.if_else(sp.lt(sp.var("NROW"), sp.var("NCOLS")), [
                            sp.list_replace("LAY_ROW_COL", sp.var("NP"), sp.var("NROW")),
                            sp.list_replace("LAY_ROW_MAX", sp.var("NP"), sp.var("NMAX")),
                        ], [
                            sp.list_replace("LAY_H", sp.var("NP"), sp.add(sp.item_of("LAY_H", sp.var("NP")), sp.add(sp.var("NMAX"), sp.item_of("LAY_GAP", sp.var("NP"))))),
                            sp.list_replace("LAY_ROW_COL", sp.var("NP"), 0),
                            sp.list_replace("LAY_ROW_MAX", sp.var("NP"), 0),
                        ]),
                    ], [
                        sp.list_replace("LAY_H", sp.var("NP"), sp.add(sp.item_of("LAY_H", sp.var("NP")), sp.add(sp.var("NH"), 4))),
                    ]),
                ]),
            ]),
            sp.change_var("NI", -1),
        ]),

        # Flush trailing partial grid row
        sp.set_var("NI", 1),
        sp.repeat(sp.var("NN"), [
            sp.if_(sp.gt(sp.item_of("LAY_ROW_MAX", sp.var("NI")), 0), [
                sp.list_replace("LAY_H", sp.var("NI"), sp.add(sp.item_of("LAY_H", sp.var("NI")), sp.item_of("LAY_ROW_MAX", sp.var("NI")))),
            ]),
            sp.list_replace("LAY_ROW_COL", sp.var("NI"), 0),
            sp.list_replace("LAY_ROW_MAX", sp.var("NI"), 0),
            sp.change_var("NI", 1),
        ]),

        # Pass 3: Top-down (X, Y) positioning & pre-order painting
        sp.set_var("MAX_DOC_BOT", sp.sub(sp.var("VP_TOP"), 8)),
        sp.set_var("NI", 1),
        sp.repeat(sp.var("NN"), [
            sp.set_var("NT", sp.item_of("DOM_TAG", sp.var("NI"))),
            sp.set_var("NP", sp.item_of("DOM_PARENT", sp.var("NI"))),
            sp.set_var("NDET_HIDE", sp.item_of("LAY_HIDE", sp.var("NI"))),
            sp.if_(sp.gt(sp.var("NP"), 0), [
                sp.if_(sp.land(sp.eq(sp.item_of("DOM_TAG", sp.var("NP")), "details"), sp.land(sp.eq(sp.item_of("DOM_OPEN", sp.var("NP")), 0), sp.lnot(sp.eq(sp.var("NT"), "summary")))), [
                    sp.set_var("NDET_HIDE", 1),
                ]),
            ]),
            sp.if_else(sp.eq(sp.var("NT"), "body"), [
                sp.list_replace("LAY_X", sp.var("NI"), sp.add(sp.var("VP_LEFT"), 8)),
                sp.list_replace("LAY_Y", sp.var("NI"), sp.add(sp.sub(sp.var("VP_TOP"), 8), sp.var("SCROLL_Y"))),
                sp.list_replace("LAY_CUR_Y", sp.var("NI"), sp.add(sp.sub(sp.var("VP_TOP"), 8), sp.var("SCROLL_Y"))),
            ], [
                sp.if_(sp.land(sp.eq(sp.var("NDET_HIDE"), 0), sp.lnot(sp.contains(HIDDEN_TAGS, sp.join_all("|", sp.var("NT"), "|")))), [
                    sp.set_var("NW", sp.item_of("LAY_W", sp.var("NI"))),
                    sp.set_var("NH", sp.item_of("LAY_H", sp.var("NI"))),
                    sp.set_var("NPAD", sp.item_of("LAY_PAD", sp.var("NI"))),
                    sp.if_else(sp.lt(sp.var("NP"), 1), [
                        sp.set_var("NX", sp.add(sp.var("VP_LEFT"), 8)),
                        sp.set_var("NY", sp.add(sp.sub(sp.var("VP_TOP"), 8), sp.var("SCROLL_Y"))),
                    ], [
                        sp.if_else(sp.lor(sp.eq(sp.item_of("LAY_DISP", sp.var("NP")), "grid"), sp.land(sp.eq(sp.item_of("LAY_DISP", sp.var("NP")), "flex"), sp.lnot(sp.eq(sp.item_of("LAY_DIR", sp.var("NP")), "column")))), [
                            sp.set_var("NINNER_W", sp.sub(sp.item_of("LAY_W", sp.var("NP")), sp.mul(sp.item_of("LAY_PAD", sp.var("NP")), 2))),
                            sp.set_var("NCOLS", sp.item_of("LAY_COLS", sp.var("NP"))),
                            sp.if_(sp.eq(sp.item_of("LAY_DISP", sp.var("NP")), "flex"), [
                                sp.set_var("NCOLS", sp.item_of("LAY_CHILD_CNT", sp.var("NP"))),
                                sp.if_(sp.gt(sp.var("NCOLS"), sp.floor(sp.div(sp.var("NINNER_W"), 54))), [
                                    sp.set_var("NCOLS", sp.floor(sp.div(sp.var("NINNER_W"), 54))),
                                ]),
                            ]),
                            sp.if_(sp.lt(sp.var("NCOLS"), 1), [sp.set_var("NCOLS", 1)]),
                            sp.set_var("NGAP", sp.item_of("LAY_GAP", sp.var("NP"))),
                            sp.set_var("NROW", sp.item_of("LAY_ROW_COL", sp.var("NP"))),
                            sp.set_var("NX", sp.add(sp.add(sp.item_of("LAY_X", sp.var("NP")), sp.item_of("LAY_PAD", sp.var("NP"))), sp.mul(sp.var("NROW"), sp.add(sp.var("NW"), sp.var("NGAP"))))),
                            sp.set_var("NY", sp.item_of("LAY_CUR_Y", sp.var("NP"))),
                            sp.set_var("NMAX", sp.item_of("LAY_ROW_MAX", sp.var("NP"))),
                            sp.if_(sp.gt(sp.var("NH"), sp.var("NMAX")), [sp.set_var("NMAX", sp.var("NH"))]),
                            sp.change_var("NROW", 1),
                            sp.if_else(sp.lt(sp.var("NROW"), sp.var("NCOLS")), [
                                sp.list_replace("LAY_ROW_COL", sp.var("NP"), sp.var("NROW")),
                                sp.list_replace("LAY_ROW_MAX", sp.var("NP"), sp.var("NMAX")),
                            ], [
                                sp.list_replace("LAY_CUR_Y", sp.var("NP"), sp.sub(sp.var("NY"), sp.add(sp.var("NMAX"), sp.var("NGAP")))),
                                sp.list_replace("LAY_ROW_COL", sp.var("NP"), 0),
                                sp.list_replace("LAY_ROW_MAX", sp.var("NP"), 0),
                            ]),
                        ], [
                            sp.set_var("NX", sp.add(sp.item_of("LAY_X", sp.var("NP")), sp.item_of("LAY_PAD", sp.var("NP")))),
                            sp.set_var("NY", sp.item_of("LAY_CUR_Y", sp.var("NP"))),
                            sp.list_replace("LAY_CUR_Y", sp.var("NP"), sp.sub(sp.var("NY"), sp.add(sp.var("NH"), 4))),
                        ]),
                    ]),
                    sp.list_replace("LAY_X", sp.var("NI"), sp.var("NX")),
                    sp.list_replace("LAY_Y", sp.var("NI"), sp.var("NY")),
                    sp.list_replace("LAY_CUR_Y", sp.var("NI"), sp.sub(sp.var("NY"), sp.add(sp.var("NPAD"), sp.item_of("LAY_TH", sp.var("NI"))))),

                    sp.set_var("NODE_BOT", sp.sub(sp.var("NY"), sp.var("NH"))),
                    sp.if_(sp.lt(sp.var("NODE_BOT"), sp.var("MAX_DOC_BOT")), [sp.set_var("MAX_DOC_BOT", sp.var("NODE_BOT"))]),

                    sp.if_(sp.land(sp.gt(sp.var("NH"), 0), sp.land(sp.gt(sp.var("NY"), sp.var("VP_BOT")), sp.lt(sp.var("NODE_BOT"), sp.var("VP_TOP")))), [
                        # Drop shadow for cards / hero
                        sp.if_(sp.eq(sp.item_of("LAY_SHADOW", sp.var("NI")), 1), [
                            sp.call_proc("gfx_shadow", [sp.var("NX"), sp.var("NY"), sp.var("NW"), sp.var("NH"), sp.item_of("LAY_RAD", sp.var("NI"))]),
                        ]),
                        # Background (solid or 2-stop CSS3 linear-gradient)
                        sp.if_(sp.lnot(sp.eq(sp.item_of("LAY_BG", sp.var("NI")), "none")), [
                            sp.if_else(sp.lnot(sp.eq(sp.item_of("LAY_BG2", sp.var("NI")), "none")), [
                                sp.call_proc("gfx_gradient_rect", [sp.var("NX"), sp.var("NY"), sp.var("NW"), sp.var("NH"), sp.item_of("LAY_BG", sp.var("NI")), sp.item_of("LAY_BG2", sp.var("NI"))]),
                            ], [
                                sp.if_else(sp.gt(sp.item_of("LAY_RAD", sp.var("NI")), 0), [
                                    sp.call_proc("gfx_round_rect", [sp.var("NX"), sp.var("NY"), sp.var("NW"), sp.var("NH"), sp.item_of("LAY_RAD", sp.var("NI")), sp.item_of("LAY_BG", sp.var("NI"))]),
                                ], [
                                    sp.call_proc("gfx_rect", [sp.var("NX"), sp.var("NY"), sp.var("NW"), sp.var("NH"), sp.item_of("LAY_BG", sp.var("NI"))]),
                                ]),
                            ]),
                        ]),
                        # Full border / left accent / bottom divider
                        sp.if_(sp.lnot(sp.eq(sp.item_of("LAY_BD", sp.var("NI")), "none")), [
                            sp.call_proc("gfx_rect_border", [sp.var("NX"), sp.var("NY"), sp.var("NW"), sp.var("NH"), sp.item_of("LAY_BD", sp.var("NI")), 1]),
                        ]),
                        sp.if_(sp.lnot(sp.eq(sp.item_of("LAY_BDL", sp.var("NI")), "none")), [
                            sp.call_proc("gfx_line", [sp.add(sp.var("NX"), 2), sp.var("NY"), sp.add(sp.var("NX"), 2), sp.var("NODE_BOT"), sp.item_of("LAY_BDL", sp.var("NI")), 3]),
                        ]),
                        sp.if_(sp.lnot(sp.eq(sp.item_of("LAY_BDB", sp.var("NI")), "none")), [
                            sp.call_proc("gfx_line", [sp.var("NX"), sp.var("NODE_BOT"), sp.add(sp.var("NX"), sp.var("NW")), sp.var("NODE_BOT"), sp.item_of("LAY_BDB", sp.var("NI")), 1]),
                        ]),
                        sp.if_(sp.lnot(sp.eq(sp.item_of("LAY_BDT", sp.var("NI")), "none")), [
                            sp.call_proc("gfx_line", [sp.var("NX"), sp.var("NY"), sp.add(sp.var("NX"), sp.var("NW")), sp.var("NY"), sp.item_of("LAY_BDT", sp.var("NI")), 1]),
                        ]),
                        # Specialized element rendering
                        sp.if_(sp.eq(sp.var("NT"), "img"), [
                            sp.set_var("HW", sp.mul(sp.add(sp.item_of("DOM_W", sp.var("NI")), 0), sp.var("DOM_ZOOM"))),
                            sp.set_var("HH", sp.mul(sp.add(sp.item_of("DOM_H", sp.var("NI")), 0), sp.var("DOM_ZOOM"))),
                            sp.if_(sp.lt(sp.var("HW"), 8), [sp.set_var("HW", sp.mul(96, sp.var("DOM_ZOOM")))]),
                            sp.if_(sp.lt(sp.var("HH"), 8), [sp.set_var("HH", sp.mul(58, sp.var("DOM_ZOOM")))]),
                            sp.if_(sp.gt(sp.var("HW"), sp.var("NW")), [
                                sp.set_var("HH", sp.mul(sp.var("HH"), sp.div(sp.var("NW"), sp.var("HW")))),
                                sp.set_var("HW", sp.var("NW")),
                            ]),
                            sp.set_var("NDRAW_X", sp.add(sp.var("NX"), sp.var("NPAD"))),
                            sp.if_(sp.eq(sp.item_of("LAY_ALIGN", sp.var("NI")), "center"), [
                                sp.set_var("NDRAW_X", sp.add(sp.var("NX"), sp.div(sp.sub(sp.var("NW"), sp.var("HW")), 2))),
                            ]),
                            sp.call_proc("gfx_draw_image", [sp.item_of("DOM_SRC", sp.var("NI")), sp.var("NDRAW_X"), sp.sub(sp.var("NY"), sp.var("NPAD")), sp.var("HW"), sp.var("HH")]),
                        ]),
                        sp.if_(sp.eq(sp.var("NT"), "canvas"), [
                            sp.set_var("HW", sp.mul(sp.add(sp.item_of("DOM_W", sp.var("NI")), 0), sp.var("DOM_ZOOM"))),
                            sp.set_var("HH", sp.mul(sp.add(sp.item_of("DOM_H", sp.var("NI")), 0), sp.var("DOM_ZOOM"))),
                            sp.if_(sp.lt(sp.var("HW"), 20), [sp.set_var("HW", sp.mul(260, sp.var("DOM_ZOOM")))]),
                            sp.if_(sp.lt(sp.var("HH"), 16), [sp.set_var("HH", sp.mul(60, sp.var("DOM_ZOOM")))]),
                            sp.set_var("NDRAW_X", sp.add(sp.var("NX"), sp.var("NPAD"))),
                            sp.if_(sp.eq(sp.item_of("LAY_ALIGN", sp.var("NI")), "center"), [
                                sp.set_var("NDRAW_X", sp.add(sp.var("NX"), sp.div(sp.sub(sp.var("NW"), sp.var("HW")), 2))),
                            ]),
                            sp.call_proc("gfx_rect", [sp.var("NDRAW_X"), sp.sub(sp.var("NY"), sp.var("NPAD")), sp.var("HW"), sp.var("HH"), "#ffffff"]),
                            sp.call_proc("gfx_rect_border", [sp.var("NDRAW_X"), sp.sub(sp.var("NY"), sp.var("NPAD")), sp.var("HW"), sp.var("HH"), "#dadce0", 1]),
                            sp.call_proc("gfx_replay_canvas", [sp.var("NDRAW_X"), sp.sub(sp.var("NY"), sp.var("NPAD")), sp.var("HW"), sp.var("HH")]),
                        ]),
                        sp.if_(sp.eq(sp.var("NT"), "progress"), [
                            sp.set_var("HW", 180),
                            sp.if_(sp.gt(sp.var("HW"), sp.var("NW")), [sp.set_var("HW", sp.var("NW"))]),
                            sp.set_var("HVAL", sp.add(sp.item_of("DOM_VAL", sp.var("NI")), 0)),
                            sp.call_proc("gfx_round_rect", [sp.add(sp.var("NX"), sp.var("NPAD")), sp.sub(sp.var("NY"), sp.var("NPAD")), sp.var("HW"), 10, 5, "#e0e3eb"]),
                            sp.if_(sp.gt(sp.var("HVAL"), 0), [
                                sp.call_proc("gfx_round_rect", [sp.add(sp.var("NX"), sp.var("NPAD")), sp.sub(sp.var("NY"), sp.var("NPAD")), sp.mul(sp.var("HW"), sp.div(sp.var("HVAL"), 100)), 10, 5, "#1a73e8"]),
                            ]),
                        ]),
                        sp.if_(sp.eq(sp.var("NT"), "meter"), [
                            sp.set_var("HW", 180),
                            sp.if_(sp.gt(sp.var("HW"), sp.var("NW")), [sp.set_var("HW", sp.var("NW"))]),
                            sp.set_var("HVAL", sp.add(sp.item_of("DOM_VAL", sp.var("NI")), 0)),
                            sp.call_proc("gfx_round_rect", [sp.add(sp.var("NX"), sp.var("NPAD")), sp.sub(sp.var("NY"), sp.var("NPAD")), sp.var("HW"), 10, 5, "#e0e3eb"]),
                            sp.if_(sp.gt(sp.var("HVAL"), 0), [
                                sp.set_var("GSTR", "#34a853"),
                                sp.if_(sp.lt(sp.var("HVAL"), 60), [sp.set_var("GSTR", "#fbbc04")]),
                                sp.if_(sp.lt(sp.var("HVAL"), 30), [sp.set_var("GSTR", "#ea4335")]),
                                sp.call_proc("gfx_round_rect", [sp.add(sp.var("NX"), sp.var("NPAD")), sp.sub(sp.var("NY"), sp.var("NPAD")), sp.mul(sp.var("HW"), sp.div(sp.var("HVAL"), 100)), 10, 5, sp.var("GSTR")]),
                            ]),
                        ]),
                        sp.if_(sp.eq(sp.var("NT"), "hr"), [
                            sp.call_proc("gfx_line", [sp.var("NX"), sp.sub(sp.var("NY"), 2), sp.add(sp.var("NX"), sp.var("NW")), sp.sub(sp.var("NY"), 2), "#d8e0ed", 1]),
                        ]),
                        # Interactive <input> (ALL 18+ HTML5 types!), <textarea>, <select>, <video>/<audio>
                        sp.if_(sp.eq(sp.var("NT"), "input"), [
                            sp.set_var("HTYPE", sp.item_of("DOM_TYPE", sp.var("NI"))),
                            sp.set_var("DT_CLIP", 1),
                            sp.if_(sp.lnot(sp.eq(sp.var("HTYPE"), "hidden")), [
                                # Compute common display value vs placeholder
                                sp.set_var("F_TXT", sp.item_of("DOM_VAL", sp.var("NI"))),
                                sp.set_var("F_BTN_FG", "#1f2430"),
                                sp.if_(sp.land(sp.eq(sp.var("F_TXT"), ""), sp.gt(sp.length(sp.item_of("DOM_PLACE", sp.var("NI"))), 0)), [
                                    sp.set_var("F_TXT", sp.item_of("DOM_PLACE", sp.var("NI"))),
                                    sp.set_var("F_BTN_FG", "#70757a"),
                                ]),
                                sp.if_else(sp.eq(sp.var("HTYPE"), "checkbox"), [
                                    # Chrome rounded checkbox
                                    sp.if_else(sp.eq(sp.item_of("DOM_OPEN", sp.var("NI")), 1), [
                                        sp.call_proc("gfx_round_rect", [sp.add(sp.var("NX"), 3), sp.sub(sp.var("NY"), 2), 13, 13, 3, "#1a73e8"]),
                                        sp.call_proc("gfx_draw_text", ["✓", sp.add(sp.var("NX"), 5), sp.sub(sp.var("NY"), 2), 11, "#ffffff", 9, 1]),
                                    ], [
                                        sp.call_proc("gfx_round_rect", [sp.add(sp.var("NX"), 3), sp.sub(sp.var("NY"), 2), 13, 13, 3, "#ffffff"]),
                                        sp.call_proc("gfx_rect_border", [sp.add(sp.var("NX"), 3), sp.sub(sp.var("NY"), 2), 13, 13, "#70757a", 1]),
                                    ]),
                                    sp.call_proc("gfx_draw_text", [sp.item_of("DOM_TEXT", sp.var("NI")), sp.add(sp.var("NX"), 20), sp.sub(sp.var("NY"), 3), sp.sub(sp.var("NW"), 24), "#1f2430", 10, 1]),
                                ], [
                                    sp.if_else(sp.eq(sp.var("HTYPE"), "radio"), [
                                        # Chrome circle radio
                                        sp.if_else(sp.eq(sp.item_of("DOM_OPEN", sp.var("NI")), 1), [
                                            sp.call_proc("gfx_circle", [sp.add(sp.var("NX"), 9), sp.sub(sp.var("NY"), 8), 6, "#1a73e8"]),
                                            sp.call_proc("gfx_circle", [sp.add(sp.var("NX"), 9), sp.sub(sp.var("NY"), 8), 3, "#ffffff"]),
                                        ], [
                                            sp.call_proc("gfx_circle", [sp.add(sp.var("NX"), 9), sp.sub(sp.var("NY"), 8), 6, "#70757a"]),
                                            sp.call_proc("gfx_circle", [sp.add(sp.var("NX"), 9), sp.sub(sp.var("NY"), 8), 4.5, "#ffffff"]),
                                        ]),
                                        sp.call_proc("gfx_draw_text", [sp.item_of("DOM_TEXT", sp.var("NI")), sp.add(sp.var("NX"), 20), sp.sub(sp.var("NY"), 3), sp.sub(sp.var("NW"), 24), "#1f2430", 10, 1]),
                                    ], [
                                        sp.if_else(sp.eq(sp.var("HTYPE"), "range"), [
                                            # Interactive proportional slider
                                            sp.set_var("RNG_MIN", sp.add(sp.item_of("DOM_MIN", sp.var("NI")), 0)),
                                            sp.set_var("RNG_MAX", sp.add(sp.item_of("DOM_MAX", sp.var("NI")), 0)),
                                            sp.if_(sp.lnot(sp.gt(sp.var("RNG_MAX"), sp.var("RNG_MIN"))), [sp.set_var("RNG_MAX", sp.add(sp.var("RNG_MIN"), 100))]),
                                            sp.set_var("RNG_VAL", sp.add(sp.item_of("DOM_VAL", sp.var("NI")), 0)),
                                            sp.set_var("RNG_PCT", sp.div(sp.sub(sp.var("RNG_VAL"), sp.var("RNG_MIN")), sp.sub(sp.var("RNG_MAX"), sp.var("RNG_MIN")))),
                                            sp.if_(sp.lt(sp.var("RNG_PCT"), 0), [sp.set_var("RNG_PCT", 0)]),
                                            sp.if_(sp.gt(sp.var("RNG_PCT"), 1), [sp.set_var("RNG_PCT", 1)]),
                                            sp.set_var("HW", sp.sub(sp.var("NW"), 44)),
                                            sp.if_(sp.lt(sp.var("HW"), 40), [sp.set_var("HW", 40)]),
                                            sp.call_proc("gfx_round_rect", [sp.add(sp.var("NX"), 6), sp.sub(sp.var("NY"), 8), sp.var("HW"), 4, 2, "#dadce0"]),
                                            sp.call_proc("gfx_round_rect", [sp.add(sp.var("NX"), 6), sp.sub(sp.var("NY"), 8), sp.mul(sp.var("HW"), sp.var("RNG_PCT")), 4, 2, "#1a73e8"]),
                                            sp.set_var("RNG_TX", sp.add(sp.add(sp.var("NX"), 6), sp.mul(sp.var("HW"), sp.var("RNG_PCT")))),
                                            sp.call_proc("gfx_circle", [sp.var("RNG_TX"), sp.sub(sp.var("NY"), 10), 6, "#1a73e8"]),
                                            sp.call_proc("gfx_draw_text", [sp.item_of("DOM_VAL", sp.var("NI")), sp.add(sp.add(sp.var("NX"), 12), sp.var("HW")), sp.sub(sp.var("NY"), 4), 30, "#1f2430", 9, 1]),
                                        ], [
                                            sp.if_else(sp.eq(sp.var("HTYPE"), "color"), [
                                                # Live color swatch + hex label
                                                sp.set_var("F_BTN_BG", sp.item_of("DOM_VAL", sp.var("NI"))),
                                                sp.if_(sp.eq(sp.var("F_BTN_BG"), ""), [sp.set_var("F_BTN_BG", "#1a73e8")]),
                                                sp.call_proc("gfx_round_rect", [sp.add(sp.var("NX"), 4), sp.sub(sp.var("NY"), 2), 34, 14, 3, sp.var("F_BTN_BG")]),
                                                sp.call_proc("gfx_rect_border", [sp.add(sp.var("NX"), 4), sp.sub(sp.var("NY"), 2), 34, 14, "#5f6368", 1]),
                                                sp.call_proc("gfx_draw_text", [sp.var("F_BTN_BG"), sp.add(sp.var("NX"), 44), sp.sub(sp.var("NY"), 3), sp.sub(sp.var("NW"), 48), "#1f2430", 10, 1]),
                                            ], [
                                                sp.if_else(sp.eq(sp.var("HTYPE"), "password"), [
                                                    # Masked bullet dots
                                                    sp.if_else(sp.gt(sp.length(sp.item_of("DOM_VAL", sp.var("NI"))), 0), [
                                                        sp.set_var("MSK_STR", ""),
                                                        sp.set_var("MSK_I", 1),
                                                        sp.repeat(sp.length(sp.item_of("DOM_VAL", sp.var("NI"))), [
                                                            sp.if_(sp.lt(sp.var("MSK_I"), 24), [sp.set_var("MSK_STR", sp.join(sp.var("MSK_STR"), "●"))]),
                                                            sp.change_var("MSK_I", 1),
                                                        ]),
                                                        sp.call_proc("gfx_draw_text", [sp.var("MSK_STR"), sp.add(sp.var("NX"), sp.var("NPAD")), sp.sub(sp.var("NY"), sp.var("NPAD")), sp.sub(sp.var("NW"), 10), "#1f2430", 10, 1]),
                                                    ], [
                                                        sp.call_proc("gfx_draw_text", [sp.var("F_TXT"), sp.add(sp.var("NX"), sp.var("NPAD")), sp.sub(sp.var("NY"), sp.var("NPAD")), sp.sub(sp.var("NW"), 10), "#70757a", 10, 1]),
                                                    ]),
                                                ], [
                                                    sp.if_else(sp.contains("|submit|reset|button|image|", sp.join_all("|", sp.var("HTYPE"), "|")), [
                                                        sp.set_var("F_BTN_BG", "#f1f3f4"),
                                                        sp.set_var("F_BTN_FG", "#1f2430"),
                                                        sp.if_(sp.eq(sp.var("HTYPE"), "submit"), [
                                                            sp.set_var("F_BTN_BG", "#1a73e8"),
                                                            sp.set_var("F_BTN_FG", "#ffffff"),
                                                        ]),
                                                        sp.if_(sp.eq(sp.var("F_TXT"), ""), [
                                                            sp.set_var("F_TXT", "送信"),
                                                            sp.if_(sp.eq(sp.var("HTYPE"), "reset"), [sp.set_var("F_TXT", "リセット")]),
                                                        ]),
                                                        sp.call_proc("gfx_round_rect", [sp.var("NX"), sp.var("NY"), sp.var("NW"), sp.var("NH"), 5, sp.var("F_BTN_BG")]),
                                                        sp.call_proc("gfx_draw_text", [sp.var("F_TXT"), sp.add(sp.var("NX"), 8), sp.sub(sp.var("NY"), 3), sp.sub(sp.var("NW"), 14), sp.var("F_BTN_FG"), 10, 1]),
                                                    ], [
                                                        sp.if_else(sp.eq(sp.var("HTYPE"), "file"), [
                                                            sp.call_proc("gfx_round_rect", [sp.add(sp.var("NX"), 3), sp.sub(sp.var("NY"), 2), 76, 14, 3, "#e8eaed"]),
                                                            sp.call_proc("gfx_draw_text", ["ファイル選択", sp.add(sp.var("NX"), 8), sp.sub(sp.var("NY"), 3), 68, "#1f2430", 8, 1]),
                                                            sp.if_else(sp.gt(sp.length(sp.item_of("DOM_VAL", sp.var("NI"))), 0), [
                                                                sp.call_proc("gfx_draw_text", [sp.item_of("DOM_VAL", sp.var("NI")), sp.add(sp.var("NX"), 84), sp.sub(sp.var("NY"), 3), sp.sub(sp.var("NW"), 88), "#1f2430", 9, 1]),
                                                            ], [
                                                                sp.call_proc("gfx_draw_text", ["未選択", sp.add(sp.var("NX"), 84), sp.sub(sp.var("NY"), 3), sp.sub(sp.var("NW"), 88), "#70757a", 9, 1]),
                                                            ]),
                                                        ], [
                                                            # text, search, email, url, tel, number, date, time, datetime-local, month, week
                                                            sp.if_(sp.eq(sp.var("HTYPE"), "search"), [
                                                                sp.set_var("F_TXT", sp.join("🔍 ", sp.var("F_TXT"))),
                                                            ]),
                                                            sp.if_(sp.eq(sp.var("HTYPE"), "number"), [
                                                                sp.call_proc("gfx_draw_text", ["±", sp.sub(sp.add(sp.var("NX"), sp.var("NW")), 14), sp.sub(sp.var("NY"), 3), 12, "#5f6368", 9, 1]),
                                                            ]),
                                                            sp.if_(sp.contains("|date|datetime-local|month|week|", sp.join_all("|", sp.var("HTYPE"), "|")), [
                                                                sp.if_(sp.eq(sp.var("F_TXT"), ""), [sp.set_var("F_TXT", "YYYY-MM-DD")]),
                                                                sp.call_proc("gfx_draw_text", ["📅", sp.sub(sp.add(sp.var("NX"), sp.var("NW")), 16), sp.sub(sp.var("NY"), 3), 14, "#5f6368", 9, 1]),
                                                            ]),
                                                            sp.if_(sp.eq(sp.var("HTYPE"), "time"), [
                                                                sp.if_(sp.eq(sp.var("F_TXT"), ""), [sp.set_var("F_TXT", "HH:MM")]),
                                                                sp.call_proc("gfx_draw_text", ["🕒", sp.sub(sp.add(sp.var("NX"), sp.var("NW")), 16), sp.sub(sp.var("NY"), 3), 14, "#5f6368", 9, 1]),
                                                            ]),
                                                            sp.call_proc("gfx_draw_text", [sp.var("F_TXT"), sp.add(sp.var("NX"), sp.var("NPAD")), sp.sub(sp.var("NY"), sp.var("NPAD")), sp.sub(sp.var("NW"), 22), sp.var("F_BTN_FG"), 10, 1]),
                                                        ]),
                                                    ]),
                                                ]),
                                            ]),
                                        ]),
                                    ]),
                                ]),
                                sp.set_var("DT_CLIP", 0),
                                # Hitbox per input type
                                sp.list_add("HIT_X1", sp.var("NX")),
                                sp.list_add("HIT_Y1", sp.var("NY")),
                                sp.list_add("HIT_X2", sp.add(sp.var("NX"), sp.var("NW"))),
                                sp.list_add("HIT_Y2", sp.var("NODE_BOT")),
                                sp.if_else(sp.eq(sp.var("HTYPE"), "range"), [
                                    sp.list_add("HIT_TYPE", "range"),
                                ], [
                                    sp.if_else(sp.eq(sp.var("HTYPE"), "submit"), [
                                        sp.list_add("HIT_TYPE", "form_submit_node"),
                                    ], [
                                        sp.if_else(sp.eq(sp.var("HTYPE"), "reset"), [
                                            sp.list_add("HIT_TYPE", "form_reset_node"),
                                        ], [
                                            sp.list_add("HIT_TYPE", "input"),
                                        ]),
                                    ]),
                                ]),
                                sp.list_add("HIT_DATA", sp.var("NI")),
                            ]),
                            sp.set_var("DT_CLIP", 0),
                        ]),
                        sp.if_(sp.eq(sp.var("NT"), "textarea"), [
                            sp.set_var("F_TXT", sp.item_of("DOM_VAL", sp.var("NI"))),
                            sp.set_var("F_BTN_FG", "#1f2430"),
                            sp.if_(sp.land(sp.eq(sp.var("F_TXT"), ""), sp.gt(sp.length(sp.item_of("DOM_PLACE", sp.var("NI"))), 0)), [
                                sp.set_var("F_TXT", sp.item_of("DOM_PLACE", sp.var("NI"))),
                                sp.set_var("F_BTN_FG", "#70757a"),
                            ]),
                            sp.set_var("DT_CLIP", 1),
                            sp.call_proc("gfx_draw_text", [sp.var("F_TXT"), sp.add(sp.var("NX"), sp.var("NPAD")), sp.sub(sp.var("NY"), sp.var("NPAD")), sp.sub(sp.var("NW"), 10), sp.var("F_BTN_FG"), 10, 3]),
                            sp.set_var("DT_CLIP", 0),
                            sp.list_add("HIT_X1", sp.var("NX")),
                            sp.list_add("HIT_Y1", sp.var("NY")),
                            sp.list_add("HIT_X2", sp.add(sp.var("NX"), sp.var("NW"))),
                            sp.list_add("HIT_Y2", sp.var("NODE_BOT")),
                            sp.list_add("HIT_TYPE", "input"),
                            sp.list_add("HIT_DATA", sp.var("NI")),
                        ]),
                        sp.if_(sp.eq(sp.var("NT"), "select"), [
                            sp.set_var("DT_CLIP", 1),
                            sp.call_proc("gfx_draw_text", [sp.item_of("DOM_VAL", sp.var("NI")), sp.add(sp.var("NX"), sp.var("NPAD")), sp.sub(sp.var("NY"), sp.var("NPAD")), sp.sub(sp.var("NW"), 22), "#1f2430", 10, 1]),
                            sp.call_proc("gfx_draw_text", ["▼", sp.sub(sp.add(sp.var("NX"), sp.var("NW")), 14), sp.sub(sp.var("NY"), sp.var("NPAD")), 12, "#5f6368", 9, 1]),
                            sp.set_var("DT_CLIP", 0),
                            sp.list_add("HIT_X1", sp.var("NX")),
                            sp.list_add("HIT_Y1", sp.var("NY")),
                            sp.list_add("HIT_X2", sp.add(sp.var("NX"), sp.var("NW"))),
                            sp.list_add("HIT_Y2", sp.var("NODE_BOT")),
                            sp.list_add("HIT_TYPE", "select"),
                            sp.list_add("HIT_DATA", sp.var("NI")),
                        ]),
                        sp.if_(sp.lor(sp.eq(sp.var("NT"), "video"), sp.eq(sp.var("NT"), "audio")), [
                            sp.call_proc("gfx_round_rect", [sp.var("NX"), sp.var("NY"), sp.var("NW"), 18, 6, "#1f2430"]),
                            sp.set_var("DT_CLIP", 1),
                            sp.call_proc("gfx_draw_text", ["▶ メディアプレイヤー", sp.add(sp.var("NX"), 8), sp.sub(sp.var("NY"), 3), sp.sub(sp.var("NW"), 16), "#ffffff", 10, 1]),
                            sp.set_var("DT_CLIP", 0),
                        ]),
                        # Regular text rendering (with <li> bullets and <summary> arrows)
                        sp.if_(sp.land(sp.gt(sp.length(sp.item_of("DOM_TEXT", sp.var("NI"))), 0), sp.lnot(sp.contains("|img|canvas|progress|meter|hr|input|textarea|select|video|audio|", sp.join_all("|", sp.var("NT"), "|")))), [
                            sp.set_var("NTEXT", sp.item_of("DOM_TEXT", sp.var("NI"))),
                            sp.if_(sp.eq(sp.var("NT"), "li"), [
                                sp.set_var("NTEXT", sp.join("• ", sp.var("NTEXT"))),
                            ]),
                            sp.if_(sp.eq(sp.var("NT"), "summary"), [
                                sp.if_else(sp.eq(sp.item_of("DOM_OPEN", sp.var("NP")), 1), [
                                    sp.set_var("NTEXT", sp.join("▾ ", sp.var("NTEXT"))),
                                ], [
                                    sp.set_var("NTEXT", sp.join("▸ ", sp.var("NTEXT"))),
                                ]),
                            ]),
                            sp.set_var("NDRAW_X", sp.add(sp.var("NX"), sp.var("NPAD"))),
                            sp.if_(sp.lor(sp.eq(sp.item_of("LAY_ALIGN", sp.var("NI")), "center"), sp.eq(sp.item_of("LAY_ALIGN", sp.var("NI")), "right")), [
                                sp.call_proc("gfx_measure_text", [
                                    sp.var("NTEXT"),
                                    sp.sub(sp.var("NW"), sp.mul(sp.var("NPAD"), 2)),
                                    sp.item_of("LAY_FS", sp.var("NI")),
                                    0,
                                ]),
                                sp.if_(sp.lt(sp.var("GFX_TEXT_W"), sp.sub(sp.var("NW"), sp.mul(sp.var("NPAD"), 2))), [
                                    sp.if_else(sp.eq(sp.item_of("LAY_ALIGN", sp.var("NI")), "center"), [
                                        sp.set_var("NDRAW_X", sp.add(sp.var("NX"), sp.div(sp.sub(sp.var("NW"), sp.var("GFX_TEXT_W")), 2))),
                                    ], [
                                        sp.set_var("NDRAW_X", sp.sub(sp.add(sp.var("NX"), sp.var("NW")), sp.add(sp.var("GFX_TEXT_W"), sp.var("NPAD")))),
                                    ]),
                                ]),
                            ]),
                            sp.set_var("DT_CLIP", 1),
                            sp.call_proc("gfx_draw_text", [
                                sp.var("NTEXT"),
                                sp.var("NDRAW_X"),
                                sp.sub(sp.var("NY"), sp.var("NPAD")),
                                sp.sub(sp.var("NW"), sp.mul(sp.var("NPAD"), 2)),
                                sp.item_of("LAY_COL", sp.var("NI")),
                                sp.item_of("LAY_FS", sp.var("NI")),
                                0,
                            ]),
                            sp.set_var("DT_CLIP", 0),
                        ]),
                        # Record clipped hitboxes for links / buttons / <summary>
                        sp.set_var("HIT_TOP", sp.var("NY")),
                        sp.if_(sp.gt(sp.var("HIT_TOP"), sp.var("VP_TOP")), [sp.set_var("HIT_TOP", sp.var("VP_TOP"))]),
                        sp.set_var("HIT_BOT", sp.var("NODE_BOT")),
                        sp.if_(sp.lt(sp.var("HIT_BOT"), sp.var("VP_BOT")), [sp.set_var("HIT_BOT", sp.var("VP_BOT"))]),
                        sp.if_(sp.gt(sp.length(sp.item_of("DOM_HREF", sp.var("NI"))), 0), [
                            sp.list_add("HIT_X1", sp.var("NX")),
                            sp.list_add("HIT_Y1", sp.var("HIT_TOP")),
                            sp.list_add("HIT_X2", sp.add(sp.var("NX"), sp.var("NW"))),
                            sp.list_add("HIT_Y2", sp.var("HIT_BOT")),
                            sp.list_add("HIT_TYPE", "link"),
                            sp.list_add("HIT_DATA", sp.item_of("DOM_HREF", sp.var("NI"))),
                        ]),
                        sp.if_(sp.gt(sp.length(sp.item_of("DOM_ONCLICK", sp.var("NI"))), 0), [
                            sp.list_add("HIT_X1", sp.var("NX")),
                            sp.list_add("HIT_Y1", sp.var("HIT_TOP")),
                            sp.list_add("HIT_X2", sp.add(sp.var("NX"), sp.var("NW"))),
                            sp.list_add("HIT_Y2", sp.var("HIT_BOT")),
                            sp.list_add("HIT_TYPE", "js"),
                            sp.list_add("HIT_DATA", sp.item_of("DOM_ONCLICK", sp.var("NI"))),
                        ]),
                        sp.if_(sp.eq(sp.var("NT"), "summary"), [
                            sp.list_add("HIT_X1", sp.var("NX")),
                            sp.list_add("HIT_Y1", sp.var("HIT_TOP")),
                            sp.list_add("HIT_X2", sp.add(sp.var("NX"), sp.var("NW"))),
                            sp.list_add("HIT_Y2", sp.var("HIT_BOT")),
                            sp.list_add("HIT_TYPE", "details"),
                            sp.list_add("HIT_DATA", sp.var("NP")),
                        ]),
                    ]),
                ]),
            ]),
            sp.change_var("NI", 1),
        ]),

        # MAX_DOC_BOT already includes +SCROLL_Y, so add +SCROLL_Y back to get true scroll max!
        sp.set_var("DOC_SCROLL_MAX", sp.add(sp.sub(sp.var("VP_BOT"), sp.var("MAX_DOC_BOT")), sp.var("SCROLL_Y"))),
        sp.if_(sp.lt(sp.var("DOC_SCROLL_MAX"), 0), [sp.set_var("DOC_SCROLL_MAX", 0)]),
        sp.if_(sp.lt(sp.var("SCROLL_Y"), 0), [sp.set_var("SCROLL_Y", 0)]),
        sp.if_(sp.gt(sp.var("SCROLL_Y"), sp.var("DOC_SCROLL_MAX")), [sp.set_var("SCROLL_Y", sp.var("DOC_SCROLL_MAX"))]),
    ])
