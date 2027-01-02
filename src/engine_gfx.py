#!/usr/bin/env python3
"""
Graphics, Color (named / #rgb / #rrggbb / #rrggbbaa / rgb() / rgba()),
Text (crisp pixel-snapped Japanese bold UD Gothic bitmap stamp), Gradient,
Shadow, Image, and Canvas2D rendering primitives in Official Scratch 3.0 blocks.

Design rule: STRICT per-procedure variable isolation so helper calls
NEVER clobber loop state of callers.
"""
from __future__ import annotations

from sb3_builder import TargetBuilder

# 45+ named CSS colors stored in Stage lists
CSS_COLOR_NAMES = [
    "black", "white", "red", "green", "blue", "yellow", "orange", "purple",
    "pink", "gray", "grey", "cyan", "magenta", "lime", "navy", "teal",
    "silver", "maroon", "olive", "aqua", "gold", "coral", "indigo", "violet",
    "transparent", "darkgray", "darkgrey", "lightgray", "lightgrey", "dimgray",
    "dimgrey", "whitesmoke", "aliceblue", "azure", "beige", "brown", "crimson",
    "darkblue", "darkgreen", "darkred", "deeppink", "dodgerblue", "forestgreen",
    "lightblue", "lightgreen", "mediumblue", "midnightblue", "orangered",
    "royalblue", "skyblue", "slategray", "slategrey", "steelblue", "tomato",
    "turquoise", "wheat", "yellowgreen",
]
CSS_COLOR_VALUES = [
    "#000000", "#ffffff", "#ea4335", "#34a853", "#1a73e8", "#fbbc04", "#fb8c00", "#8e24aa",
    "#ec407a", "#808080", "#808080", "#00acc1", "#d81b60", "#43a047", "#1a237e", "#00897b",
    "#c0c0c0", "#880e4f", "#827717", "#00e5ff", "#ffd600", "#ff7043", "#3949ab", "#ab47bc",
    "none", "#a9a9a9", "#a9a9a9", "#d3d3d3", "#d3d3d3", "#696969",
    "#696969", "#f5f5f5", "#f0f8ff", "#f0ffff", "#f5f5dc", "#a52a2a", "#dc143c",
    "#00008b", "#006400", "#8b0000", "#ff1493", "#1e90ff", "#228b22",
    "#add8e6", "#90ee90", "#0000cd", "#191970", "#ff4500",
    "#4169e1", "#87ceeb", "#708090", "#708090", "#4682b4", "#ff6347",
    "#40e0d0", "#f5deb3", "#9acd32",
]

HEX_DIGITS = "0123456789abcdef"
ASCII_CHARS = " !\"#$%&'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~"


def build_gfx_engine(sp: TargetBuilder) -> None:
    """Emit all graphics helper procedures on sprite `sp`."""
    st = sp.project.stage

    st.add_list("CSS_COL_N", CSS_COLOR_NAMES)
    st.add_list("CSS_COL_V", CSS_COLOR_VALUES)
    st.add_list("CV_CMD", [])
    st.add_list("CV_A1", [])
    st.add_list("CV_A2", [])
    st.add_list("CV_A3", [])
    st.add_list("CV_A4", [])
    st.add_list("CV_COL", [])
    # Real Chromium / MHTML_FB1 RLE Framebuffer lists
    st.add_list("FB_PAL", [])
    st.add_list("FB_ROWS", [])
    st.add_list("FB_LX1", [])
    st.add_list("FB_LY1", [])
    st.add_list("FB_LX2", [])
    st.add_list("FB_LY2", [])
    st.add_list("FB_LHREF", [])
    st.add_list("DP_PAL", [])

    for v in (
        # gfx_hex_val / gfx_hex2
        "HV_I", "GVAL", "HX_ACC",
        # gfx_color_parse outputs & locals
        "CP_STR", "CP_I", "CP_LEN", "CP_CH", "CP_TOK", "CP_PART",
        "GHEX", "GCOL_NUM", "GR", "GG", "GB",
        # gfx_set_tint locals
        "TT_MAX", "TT_MIN", "TT_DL", "TT_HUE",
        # gfx_rect locals
        "RC_P", "RC_R", "RC_X1", "RC_X2", "RC_Y", "RC_YEND",
        # gfx_gradient_rect locals
        "GR_R1", "GR_G1", "GR_B1", "GR_R2", "GR_G2", "GR_B2",
        "GR_I", "GR_N", "GR_T", "GR_H", "GR_R", "GR_G", "GR_B",
        # gfx_rect_border locals
        "RB_R",
        # gfx_round_rect locals
        "RR_R",
        # gfx_char_w output
        "GFX_CW",
        # gfx_measure_text locals & outputs
        "MT_STR", "MT_LEN", "MT_I", "MT_CH", "MT_X", "MT_LINES", "MT_LH",
        "MT_MAXW", "MT_MAX_X", "GFX_TEXT_H", "GFX_TEXT_W",
        # gfx_draw_text locals & outputs
        "DT_STR", "DT_LEN", "DT_I", "DT_CH", "DT_X", "DT_Y", "DT_SZ", "DT_LH",
        "DT_MAXW", "DT_LINES", "DT_CLIP", "GFX_LAST_Y",
        # gfx_draw_data_px / data:image/rle locals
        "DP_STR", "DP_LEN", "DP_I", "DP_CH", "DP_TOK", "DP_CW", "DP_CHH",
        "DP_PW", "DP_PH", "DP_PX", "DP_PY", "DP_Y", "DP_RUN", "DP_PREV",
        "DP_RCNT", "DP_RIDX", "DP_PAL_N",
        # gfx_draw_image locals
        "DI_STR", "DI_CY",
        # gfx_replay_canvas locals
        "CV_I", "CV_N", "CV_OP", "CV_C",
        # RLE framebuffer locals (gfx_load_pal, gfx_draw_cloud_frame, gfx_draw_local_fb)
        "FB_W", "FB_H", "FB_STEP", "FB_HALF", "FB_POS", "FB_LEN", "FB_X", "FB_Y",
        "FB_RUN", "FB_CIDX", "FB_PCNT", "FB_PI", "FB_RI", "FB_ROW_STR",
        "FB_ROW_P", "FB_ROW_L", "FB_DRAW_Y", "FB_LI", "FB_LY1V", "FB_LY2V",
        "FB_SRC", "FB_START_Y", "FB_END_Y",
        # Display-List stream locals (scratchattach 256-digit Blink DL mode)
        "DL_SRC", "DL_LEN", "DL_P", "DL_OP", "DL_X", "DL_Y", "DL_W", "DL_H",
        "DL_R", "DL_SZ", "DL_ROWS", "DL_C1", "DL_C2", "DL_COL", "DL_COL2",
        "DL_N", "DL_I", "DL_TXT", "DL_CH_IDX", "DL_HEX", "DL_TMP", "DL_STEP",
        "DL_RUNS", "DL_RI", "DL_RLEN", "DL_RX", "DL_RY", "DL_DY",
        "DL_GR_I", "DL_GR_T", "DL_GR_H", "DL_R1", "DL_G1", "DL_B1",
        "DL_R2", "DL_G2", "DL_B2", "DL_LW",
        # Shared convenience scratch (used only inside leaf UI handlers)
        "GSTR", "GSTR2",
    ):
        st.add_var(v, 0)

    for name, params in [
        ("gfx_hex_val", ["ch"]),
        ("gfx_hex2", ["s", "idx"]),
        ("gfx_color_parse", ["raw"]),
        ("gfx_set_pen_hex", ["hex"]),
        ("gfx_set_tint", ["hex"]),
        ("gfx_rect", ["x", "y", "w", "h", "col"]),
        ("gfx_gradient_rect", ["x", "y", "w", "h", "col1", "col2"]),
        ("gfx_shadow", ["x", "y", "w", "h", "r"]),
        ("gfx_rect_border", ["x", "y", "w", "h", "col", "lw"]),
        ("gfx_round_rect", ["x", "y", "w", "h", "r", "col"]),
        ("gfx_circle", ["cx", "cy", "r", "col"]),
        ("gfx_line", ["x1", "y1", "x2", "y2", "col", "lw"]),
        ("gfx_char_w", ["ch", "sz"]),
        ("gfx_measure_text", ["txt", "maxw", "sz", "max_lines"]),
        ("gfx_draw_text", ["txt", "x", "y", "maxw", "col", "sz", "max_lines"]),
        ("gfx_draw_image", ["src", "x", "y", "w", "h"]),
        ("gfx_draw_data_px", ["src", "x", "y", "w", "h"]),
        ("gfx_replay_canvas", ["ox", "oy", "cw", "ch"]),
        ("gfx_load_pal", ["digits", "start_pos", "count"]),
        ("gfx_int_to_hex", ["col_int"]),
        ("gfx_dl_rect", ["x", "y", "w", "h", "r", "col_int"]),
        ("gfx_draw_dl_stream", ["dl_str"]),
        ("gfx_draw_cloud_frame", ["frame_str"]),
        ("gfx_draw_local_fb", []),
    ]:
        sp.declare_proc(name, params, warp=True)

    # gfx_hex_val(ch) -> GVAL (0..15)
    sp.fill_proc("gfx_hex_val", [
        sp.set_var("GVAL", 0),
        sp.set_var("HV_I", 1),
        sp.repeat(16, [
            sp.if_(sp.eq(sp.letter_of(sp.var("HV_I"), HEX_DIGITS), sp.arg("ch")), [
                sp.set_var("GVAL", sp.sub(sp.var("HV_I"), 1)),
            ]),
            sp.change_var("HV_I", 1),
        ]),
    ])

    # gfx_hex2(s, idx) -> GVAL (0..255)
    sp.fill_proc("gfx_hex2", [
        sp.call_proc("gfx_hex_val", [sp.letter_of(sp.arg("idx"), sp.arg("s"))]),
        sp.set_var("HX_ACC", sp.mul(sp.var("GVAL"), 16)),
        sp.call_proc("gfx_hex_val", [sp.letter_of(sp.add(sp.arg("idx"), 1), sp.arg("s"))]),
        sp.set_var("GVAL", sp.add(sp.var("HX_ACC"), sp.var("GVAL"))),
    ])

    # gfx_color_parse(raw) -> GHEX ("#rrggbb" or "none"), GCOL_NUM (24-bit int), GR, GG, GB
    # Supports: named colors, #rgb, #rrggbb, #rrggbbaa, rgb(r,g,b), rgba(r,g,b,a)
    sp.fill_proc("gfx_color_parse", [
        sp.set_var("CP_STR", sp.arg("raw")),
        sp.set_var("GHEX", "#000000"),
        sp.if_(sp.lor(sp.eq(sp.var("CP_STR"), ""), sp.lor(sp.eq(sp.var("CP_STR"), "none"), sp.eq(sp.var("CP_STR"), "transparent"))), [
            sp.set_var("GHEX", "none"),
            sp.stop_this_script(),
        ]),
        # Named CSS color lookup
        sp.set_var("CP_I", sp.item_num_of("CSS_COL_N", sp.var("CP_STR"))),
        sp.if_(sp.gt(sp.var("CP_I"), 0), [
            sp.set_var("CP_STR", sp.item_of("CSS_COL_V", sp.var("CP_I"))),
            sp.if_(sp.eq(sp.var("CP_STR"), "none"), [
                sp.set_var("GHEX", "none"),
                sp.stop_this_script(),
            ]),
        ]),
        # Check rgb(...) / rgba(...)
        sp.if_(sp.contains(sp.var("CP_STR"), "rgb("), [
            sp.set_var("CP_I", 5),
            sp.set_var("CP_LEN", sp.length(sp.var("CP_STR"))),
            sp.set_var("CP_TOK", ""),
            sp.set_var("CP_PART", 0),
            sp.set_var("GR", 0),
            sp.set_var("GG", 0),
            sp.set_var("GB", 0),
            sp.repeat_until(sp.gt(sp.var("CP_I"), sp.var("CP_LEN")), [
                sp.set_var("CP_CH", sp.letter_of(sp.var("CP_I"), sp.var("CP_STR"))),
                sp.if_else(sp.contains("0123456789.", sp.var("CP_CH")), [
                    sp.set_var("CP_TOK", sp.join(sp.var("CP_TOK"), sp.var("CP_CH"))),
                ], [
                    sp.if_(sp.gt(sp.length(sp.var("CP_TOK")), 0), [
                        sp.if_(sp.eq(sp.var("CP_PART"), 0), [sp.set_var("GR", sp.round(sp.add(sp.var("CP_TOK"), 0)))]),
                        sp.if_(sp.eq(sp.var("CP_PART"), 1), [sp.set_var("GG", sp.round(sp.add(sp.var("CP_TOK"), 0)))]),
                        sp.if_(sp.eq(sp.var("CP_PART"), 2), [sp.set_var("GB", sp.round(sp.add(sp.var("CP_TOK"), 0)))]),
                        sp.change_var("CP_PART", 1),
                        sp.set_var("CP_TOK", ""),
                    ]),
                ]),
                sp.change_var("CP_I", 1),
            ]),
            sp.set_var("GHEX", "rgb"),
            sp.set_var("GCOL_NUM", sp.add(
                sp.mul(sp.var("GR"), 65536),
                sp.add(sp.mul(sp.var("GG"), 256), sp.var("GB")),
            )),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.contains(sp.var("CP_STR"), "rgba("), [
            sp.set_var("CP_I", 6),
            sp.set_var("CP_LEN", sp.length(sp.var("CP_STR"))),
            sp.set_var("CP_TOK", ""),
            sp.set_var("CP_PART", 0),
            sp.set_var("GR", 0),
            sp.set_var("GG", 0),
            sp.set_var("GB", 0),
            sp.repeat_until(sp.gt(sp.var("CP_I"), sp.var("CP_LEN")), [
                sp.set_var("CP_CH", sp.letter_of(sp.var("CP_I"), sp.var("CP_STR"))),
                sp.if_else(sp.contains("0123456789.", sp.var("CP_CH")), [
                    sp.set_var("CP_TOK", sp.join(sp.var("CP_TOK"), sp.var("CP_CH"))),
                ], [
                    sp.if_(sp.gt(sp.length(sp.var("CP_TOK")), 0), [
                        sp.if_(sp.eq(sp.var("CP_PART"), 0), [sp.set_var("GR", sp.round(sp.add(sp.var("CP_TOK"), 0)))]),
                        sp.if_(sp.eq(sp.var("CP_PART"), 1), [sp.set_var("GG", sp.round(sp.add(sp.var("CP_TOK"), 0)))]),
                        sp.if_(sp.eq(sp.var("CP_PART"), 2), [sp.set_var("GB", sp.round(sp.add(sp.var("CP_TOK"), 0)))]),
                        sp.if_(sp.land(sp.eq(sp.var("CP_PART"), 3), sp.lt(sp.add(sp.var("CP_TOK"), 0), 0.15)), [
                            sp.set_var("GHEX", "none"),
                            sp.stop_this_script(),
                        ]),
                        sp.change_var("CP_PART", 1),
                        sp.set_var("CP_TOK", ""),
                    ]),
                ]),
                sp.change_var("CP_I", 1),
            ]),
            sp.set_var("GHEX", "rgb"),
            sp.set_var("GCOL_NUM", sp.add(
                sp.mul(sp.var("GR"), 65536),
                sp.add(sp.mul(sp.var("GG"), 256), sp.var("GB")),
            )),
            sp.stop_this_script(),
        ]),
        # Check #rgb / #rrggbb / #rrggbbaa
        sp.if_(sp.eq(sp.letter_of(1, sp.var("CP_STR")), "#"), [
            sp.set_var("CP_LEN", sp.length(sp.var("CP_STR"))),
            sp.if_(sp.eq(sp.var("CP_LEN"), 4), [
                sp.set_var("GHEX", sp.join_all(
                    "#",
                    sp.letter_of(2, sp.var("CP_STR")), sp.letter_of(2, sp.var("CP_STR")),
                    sp.letter_of(3, sp.var("CP_STR")), sp.letter_of(3, sp.var("CP_STR")),
                    sp.letter_of(4, sp.var("CP_STR")), sp.letter_of(4, sp.var("CP_STR")),
                )),
            ]),
            sp.if_(sp.gt(sp.var("CP_LEN"), 6), [
                sp.set_var("GHEX", sp.join_all(
                    "#",
                    sp.letter_of(2, sp.var("CP_STR")), sp.letter_of(3, sp.var("CP_STR")),
                    sp.letter_of(4, sp.var("CP_STR")), sp.letter_of(5, sp.var("CP_STR")),
                    sp.letter_of(6, sp.var("CP_STR")), sp.letter_of(7, sp.var("CP_STR")),
                )),
            ]),
        ]),
        sp.call_proc("gfx_hex2", [sp.var("GHEX"), 2]),
        sp.set_var("GR", sp.var("GVAL")),
        sp.call_proc("gfx_hex2", [sp.var("GHEX"), 4]),
        sp.set_var("GG", sp.var("GVAL")),
        sp.call_proc("gfx_hex2", [sp.var("GHEX"), 6]),
        sp.set_var("GB", sp.var("GVAL")),
        sp.set_var("GCOL_NUM", sp.add(
            sp.mul(sp.var("GR"), 65536),
            sp.add(sp.mul(sp.var("GG"), 256), sp.var("GB")),
        )),
    ])

    sp.fill_proc("gfx_set_pen_hex", [
        sp.call_proc("gfx_color_parse", [sp.arg("hex")]),
        sp.if_(sp.lnot(sp.eq(sp.var("GHEX"), "none")), [
            sp.pen_color(sp.var("GCOL_NUM")),
        ]),
    ])

    # gfx_set_tint(hex) - crisp opaque dark text (ghost=0) & crisp white (ghost=0)
    sp.fill_proc("gfx_set_tint", [
        sp.call_proc("gfx_color_parse", [sp.arg("hex")]),
        sp.clear_effects(),
        sp.set_var("TT_MAX", sp.var("GR")),
        sp.if_(sp.gt(sp.var("GG"), sp.var("TT_MAX")), [sp.set_var("TT_MAX", sp.var("GG"))]),
        sp.if_(sp.gt(sp.var("GB"), sp.var("TT_MAX")), [sp.set_var("TT_MAX", sp.var("GB"))]),
        sp.set_var("TT_MIN", sp.var("GR")),
        sp.if_(sp.lt(sp.var("GG"), sp.var("TT_MIN")), [sp.set_var("TT_MIN", sp.var("GG"))]),
        sp.if_(sp.lt(sp.var("GB"), sp.var("TT_MIN")), [sp.set_var("TT_MIN", sp.var("GB"))]),
        sp.set_var("TT_DL", sp.sub(sp.var("TT_MAX"), sp.var("TT_MIN"))),
        sp.if_else(sp.lt(sp.var("TT_DL"), 20), [
            sp.if_else(sp.gt(sp.var("TT_MAX"), 150), [
                sp.set_effect("brightness", 100),
                # Only slightly fade mid-light grays; keep white/near-white 100% opaque
                sp.if_(sp.lt(sp.var("TT_MAX"), 196), [
                    sp.set_effect("ghost", sp.mul(sp.sub(220, sp.var("TT_MAX")), 0.35)),
                ]),
            ], [
                sp.set_effect("brightness", -100),
                # Keep dark body text (#202124, #1f2430, #333) 100% solid opaque!
                sp.if_(sp.gt(sp.var("TT_MAX"), 75), [
                    sp.set_effect("ghost", sp.mul(sp.sub(sp.var("TT_MAX"), 65), 0.38)),
                ]),
            ]),
        ], [
            sp.set_var("TT_HUE", 0),
            sp.if_(sp.eq(sp.var("TT_MAX"), sp.var("GR")), [
                sp.set_var("TT_HUE", sp.mod(sp.div(sp.sub(sp.var("GG"), sp.var("GB")), sp.var("TT_DL")), 6)),
            ]),
            sp.if_(sp.eq(sp.var("TT_MAX"), sp.var("GG")), [
                sp.set_var("TT_HUE", sp.add(sp.div(sp.sub(sp.var("GB"), sp.var("GR")), sp.var("TT_DL")), 2)),
            ]),
            sp.if_(sp.eq(sp.var("TT_MAX"), sp.var("GB")), [
                sp.set_var("TT_HUE", sp.add(sp.div(sp.sub(sp.var("GR"), sp.var("GG")), sp.var("TT_DL")), 4)),
            ]),
            sp.set_effect("color", sp.mul(sp.var("TT_HUE"), 33.333)),
            sp.if_else(sp.gt(sp.var("TT_MIN"), 45), [
                sp.set_effect("brightness", sp.mul(sp.div(sp.var("TT_MIN"), 255), 85)),
            ], [
                sp.set_effect("brightness", sp.mul(sp.div(sp.sub(sp.var("TT_MAX"), 255), 255), 90)),
            ]),
        ]),
    ])

    # gfx_rect(x, y, w, h, col)
    sp.fill_proc("gfx_rect", [
        sp.call_proc("gfx_color_parse", [sp.arg("col")]),
        sp.if_(sp.lor(sp.eq(sp.var("GHEX"), "none"), sp.lor(sp.lt(sp.arg("w"), 1), sp.lt(sp.arg("h"), 1))), [
            sp.stop_this_script(),
        ]),
        sp.pen_color(sp.var("GCOL_NUM")),
        sp.pen_up(),
        sp.if_(sp.lt(sp.arg("h"), 3), [
            sp.pen_size(sp.arg("h")),
            sp.goto_xy(sp.arg("x"), sp.sub(sp.arg("y"), sp.div(sp.arg("h"), 2))),
            sp.pen_down(),
            sp.goto_xy(sp.add(sp.arg("x"), sp.arg("w")), sp.sub(sp.arg("y"), sp.div(sp.arg("h"), 2))),
            sp.pen_up(),
            sp.stop_this_script(),
        ]),
        sp.set_var("RC_P", 4),
        sp.if_(sp.gt(sp.arg("h"), 20), [sp.set_var("RC_P", 6)]),
        sp.if_(sp.gt(sp.arg("h"), 80), [sp.set_var("RC_P", 10)]),
        sp.if_(sp.gt(sp.var("RC_P"), sp.arg("w")), [sp.set_var("RC_P", sp.arg("w"))]),
        sp.if_(sp.gt(sp.var("RC_P"), sp.arg("h")), [sp.set_var("RC_P", sp.arg("h"))]),
        sp.set_var("RC_R", sp.div(sp.var("RC_P"), 2)),
        sp.pen_size(sp.add(sp.var("RC_P"), 1)),
        sp.set_var("RC_X1", sp.add(sp.arg("x"), sp.var("RC_R"))),
        sp.set_var("RC_X2", sp.sub(sp.add(sp.arg("x"), sp.arg("w")), sp.var("RC_R"))),
        sp.set_var("RC_Y", sp.sub(sp.arg("y"), sp.var("RC_R"))),
        sp.set_var("RC_YEND", sp.add(sp.sub(sp.arg("y"), sp.arg("h")), sp.var("RC_R"))),
        sp.repeat_until(sp.lt(sp.var("RC_Y"), sp.var("RC_YEND")), [
            sp.goto_xy(sp.var("RC_X1"), sp.var("RC_Y")),
            sp.pen_down(),
            sp.goto_xy(sp.var("RC_X2"), sp.var("RC_Y")),
            sp.pen_up(),
            sp.change_var("RC_Y", sp.sub(0, sp.var("RC_P"))),
        ]),
        sp.goto_xy(sp.var("RC_X1"), sp.var("RC_YEND")),
        sp.pen_down(),
        sp.goto_xy(sp.var("RC_X2"), sp.var("RC_YEND")),
        sp.pen_up(),
        # Crisp 1px outer frame to cover round-cap notches
        sp.pen_size(2),
        sp.set_var("RC_X1", sp.add(sp.arg("x"), 1)),
        sp.set_var("RC_X2", sp.sub(sp.add(sp.arg("x"), sp.arg("w")), 1)),
        sp.set_var("RC_Y", sp.sub(sp.arg("y"), 1)),
        sp.set_var("RC_YEND", sp.add(sp.sub(sp.arg("y"), sp.arg("h")), 1)),
        sp.goto_xy(sp.var("RC_X1"), sp.var("RC_Y")),
        sp.pen_down(),
        sp.goto_xy(sp.var("RC_X2"), sp.var("RC_Y")),
        sp.goto_xy(sp.var("RC_X2"), sp.var("RC_YEND")),
        sp.goto_xy(sp.var("RC_X1"), sp.var("RC_YEND")),
        sp.goto_xy(sp.var("RC_X1"), sp.var("RC_Y")),
        sp.pen_up(),
    ])

    # gfx_gradient_rect(x, y, w, h, col1, col2) - smooth 8-band CSS3 linear-gradient
    sp.fill_proc("gfx_gradient_rect", [
        sp.call_proc("gfx_color_parse", [sp.arg("col1")]),
        sp.if_(sp.eq(sp.var("GHEX"), "none"), [sp.stop_this_script()]),
        sp.set_var("GR_R1", sp.var("GR")),
        sp.set_var("GR_G1", sp.var("GG")),
        sp.set_var("GR_B1", sp.var("GB")),
        sp.call_proc("gfx_color_parse", [sp.arg("col2")]),
        sp.if_(sp.eq(sp.var("GHEX"), "none"), [
            sp.call_proc("gfx_rect", [sp.arg("x"), sp.arg("y"), sp.arg("w"), sp.arg("h"), sp.arg("col1")]),
            sp.stop_this_script(),
        ]),
        sp.set_var("GR_R2", sp.var("GR")),
        sp.set_var("GR_G2", sp.var("GG")),
        sp.set_var("GR_B2", sp.var("GB")),
        sp.set_var("GR_N", sp.round(sp.div(sp.arg("h"), 5))),
        sp.if_(sp.lt(sp.var("GR_N"), 10), [sp.set_var("GR_N", 10)]),
        sp.if_(sp.gt(sp.var("GR_N"), 48), [sp.set_var("GR_N", 48)]),
        sp.set_var("GR_H", sp.div(sp.arg("h"), sp.var("GR_N"))),
        # Keep pen size thin enough (<= 6px) with full edge stroke so left/right borders stay crisp & flat (no scallops!)
        sp.set_var("RC_X1", sp.add(sp.arg("x"), 2)),
        sp.set_var("RC_X2", sp.sub(sp.add(sp.arg("x"), sp.arg("w")), 2)),
        sp.if_(sp.gt(sp.var("RC_X1"), sp.var("RC_X2")), [
            sp.set_var("RC_X1", sp.add(sp.arg("x"), sp.div(sp.arg("w"), 2))),
            sp.set_var("RC_X2", sp.var("RC_X1")),
        ]),
        sp.pen_up(),
        sp.pen_size(sp.add(sp.var("GR_H"), 1.0)),
        sp.set_var("GR_I", 0),
        sp.repeat(sp.var("GR_N"), [
            sp.set_var("GR_T", sp.div(sp.var("GR_I"), sp.sub(sp.var("GR_N"), 1))),
            sp.set_var("GR_R", sp.round(sp.add(sp.var("GR_R1"), sp.mul(sp.sub(sp.var("GR_R2"), sp.var("GR_R1")), sp.var("GR_T"))))),
            sp.set_var("GR_G", sp.round(sp.add(sp.var("GR_G1"), sp.mul(sp.sub(sp.var("GR_G2"), sp.var("GR_G1")), sp.var("GR_T"))))),
            sp.set_var("GR_B", sp.round(sp.add(sp.var("GR_B1"), sp.mul(sp.sub(sp.var("GR_B2"), sp.var("GR_B1")), sp.var("GR_T"))))),
            sp.pen_color(sp.add(sp.mul(sp.var("GR_R"), 65536), sp.add(sp.mul(sp.var("GR_G"), 256), sp.var("GR_B")))),
            sp.set_var("RC_Y", sp.sub(sp.arg("y"), sp.mul(sp.add(sp.var("GR_I"), 0.5), sp.var("GR_H")))),
            sp.goto_xy(sp.var("RC_X1"), sp.var("RC_Y")),
            sp.pen_down(),
            sp.goto_xy(sp.var("RC_X2"), sp.var("RC_Y")),
            sp.pen_up(),
            sp.change_var("GR_I", 1),
        ]),
    ])

    # gfx_shadow(x, y, w, h, r) - soft drop shadow offset (+1, -2)
    sp.fill_proc("gfx_shadow", [
        sp.call_proc("gfx_round_rect", [
            sp.add(sp.arg("x"), 1),
            sp.sub(sp.arg("y"), 2),
            sp.arg("w"),
            sp.arg("h"),
            sp.arg("r"),
            "#e2e6ee",
        ]),
    ])

    sp.fill_proc("gfx_rect_border", [
        sp.call_proc("gfx_color_parse", [sp.arg("col")]),
        sp.if_(sp.lor(sp.eq(sp.var("GHEX"), "none"), sp.lor(sp.lt(sp.arg("w"), 1), sp.lt(sp.arg("h"), 1))), [
            sp.stop_this_script(),
        ]),
        sp.pen_color(sp.var("GCOL_NUM")),
        sp.pen_size(sp.arg("lw")),
        sp.set_var("RB_R", sp.div(sp.arg("lw"), 2)),
        sp.pen_up(),
        sp.goto_xy(sp.add(sp.arg("x"), sp.var("RB_R")), sp.sub(sp.arg("y"), sp.var("RB_R"))),
        sp.pen_down(),
        sp.goto_xy(sp.sub(sp.add(sp.arg("x"), sp.arg("w")), sp.var("RB_R")), sp.sub(sp.arg("y"), sp.var("RB_R"))),
        sp.goto_xy(sp.sub(sp.add(sp.arg("x"), sp.arg("w")), sp.var("RB_R")), sp.add(sp.sub(sp.arg("y"), sp.arg("h")), sp.var("RB_R"))),
        sp.goto_xy(sp.add(sp.arg("x"), sp.var("RB_R")), sp.add(sp.sub(sp.arg("y"), sp.arg("h")), sp.var("RB_R"))),
        sp.goto_xy(sp.add(sp.arg("x"), sp.var("RB_R")), sp.sub(sp.arg("y"), sp.var("RB_R"))),
        sp.pen_up(),
    ])

    sp.fill_proc("gfx_round_rect", [
        sp.call_proc("gfx_color_parse", [sp.arg("col")]),
        sp.if_(sp.lor(sp.eq(sp.var("GHEX"), "none"), sp.lor(sp.lt(sp.arg("w"), 1), sp.lt(sp.arg("h"), 1))), [
            sp.stop_this_script(),
        ]),
        sp.pen_color(sp.var("GCOL_NUM")),
        sp.set_var("RR_R", sp.arg("r")),
        sp.if_(sp.gt(sp.mul(sp.var("RR_R"), 2), sp.arg("h")), [sp.set_var("RR_R", sp.div(sp.arg("h"), 2))]),
        sp.if_(sp.gt(sp.mul(sp.var("RR_R"), 2), sp.arg("w")), [sp.set_var("RR_R", sp.div(sp.arg("w"), 2))]),
        sp.if_(sp.lt(sp.var("RR_R"), 2), [
            sp.call_proc("gfx_rect", [sp.arg("x"), sp.arg("y"), sp.arg("w"), sp.arg("h"), sp.arg("col")]),
            sp.stop_this_script(),
        ]),
        sp.pen_up(),
        sp.pen_size(sp.mul(sp.var("RR_R"), 2)),
        sp.goto_xy(sp.add(sp.arg("x"), sp.var("RR_R")), sp.sub(sp.arg("y"), sp.var("RR_R"))),
        sp.pen_down(),
        sp.goto_xy(sp.sub(sp.add(sp.arg("x"), sp.arg("w")), sp.var("RR_R")), sp.sub(sp.arg("y"), sp.var("RR_R"))),
        sp.pen_up(),
        sp.goto_xy(sp.add(sp.arg("x"), sp.var("RR_R")), sp.add(sp.sub(sp.arg("y"), sp.arg("h")), sp.var("RR_R"))),
        sp.pen_down(),
        sp.goto_xy(sp.sub(sp.add(sp.arg("x"), sp.arg("w")), sp.var("RR_R")), sp.add(sp.sub(sp.arg("y"), sp.arg("h")), sp.var("RR_R"))),
        sp.pen_up(),
        sp.if_(sp.gt(sp.arg("h"), sp.mul(sp.var("RR_R"), 2)), [
            sp.call_proc("gfx_rect", [
                sp.arg("x"),
                sp.sub(sp.arg("y"), sp.var("RR_R")),
                sp.arg("w"),
                sp.sub(sp.arg("h"), sp.mul(sp.var("RR_R"), 2)),
                sp.arg("col"),
            ]),
        ]),
    ])

    sp.fill_proc("gfx_circle", [
        sp.call_proc("gfx_color_parse", [sp.arg("col")]),
        sp.if_(sp.eq(sp.var("GHEX"), "none"), [sp.stop_this_script()]),
        sp.pen_color(sp.var("GCOL_NUM")),
        sp.pen_size(sp.mul(sp.arg("r"), 2)),
        sp.pen_up(),
        sp.goto_xy(sp.arg("cx"), sp.arg("cy")),
        sp.pen_down(),
        sp.pen_up(),
    ])

    sp.fill_proc("gfx_line", [
        sp.call_proc("gfx_color_parse", [sp.arg("col")]),
        sp.if_(sp.eq(sp.var("GHEX"), "none"), [sp.stop_this_script()]),
        sp.pen_color(sp.var("GCOL_NUM")),
        sp.pen_size(sp.arg("lw")),
        sp.pen_up(),
        sp.goto_xy(sp.arg("x1"), sp.arg("y1")),
        sp.pen_down(),
        sp.goto_xy(sp.arg("x2"), sp.arg("y2")),
        sp.pen_up(),
    ])

    sp.fill_proc("gfx_char_w", [
        sp.if_else(sp.contains(ASCII_CHARS, sp.arg("ch")), [
            sp.set_var("GFX_CW", sp.mul(sp.arg("sz"), 0.58)),
            sp.if_(sp.contains("il.,:;|!'`/", sp.arg("ch")), [sp.set_var("GFX_CW", sp.mul(sp.arg("sz"), 0.36))]),
            sp.if_(sp.contains("mwMW@", sp.arg("ch")), [sp.set_var("GFX_CW", sp.mul(sp.arg("sz"), 0.78))]),
        ], [
            sp.set_var("GFX_CW", sp.mul(sp.arg("sz"), 0.98)),
        ]),
    ])

    sp.fill_proc("gfx_measure_text", [
        sp.set_var("MT_STR", sp.arg("txt")),
        sp.set_var("MT_LEN", sp.length(sp.var("MT_STR"))),
        sp.if_(sp.lt(sp.var("MT_LEN"), 1), [
            sp.set_var("GFX_TEXT_H", 0),
            sp.set_var("GFX_TEXT_W", 0),
            sp.stop_this_script(),
        ]),
        sp.if_else(sp.lt(sp.arg("sz"), 8), [
            sp.set_var("MT_LH", sp.add(sp.arg("sz"), 2)),
        ], [
            sp.set_var("MT_LH", sp.add(sp.arg("sz"), 4)),
        ]),
        sp.set_var("MT_MAXW", sp.arg("maxw")),
        sp.if_(sp.lt(sp.var("MT_MAXW"), 16), [sp.set_var("MT_MAXW", 16)]),
        sp.set_var("MT_X", 0),
        sp.set_var("MT_MAX_X", 0),
        sp.set_var("MT_LINES", 1),
        sp.set_var("MT_I", 1),
        sp.repeat(sp.var("MT_LEN"), [
            sp.set_var("MT_CH", sp.letter_of(sp.var("MT_I"), sp.var("MT_STR"))),
            sp.if_else(sp.eq(sp.var("MT_CH"), "\n"), [
                sp.if_(sp.land(sp.gt(sp.arg("max_lines"), 0), sp.lnot(sp.lt(sp.var("MT_LINES"), sp.arg("max_lines")))), [
                    sp.set_var("GFX_TEXT_H", sp.mul(sp.var("MT_LINES"), sp.var("MT_LH"))),
                    sp.set_var("GFX_TEXT_W", sp.var("MT_MAX_X")),
                    sp.stop_this_script(),
                ]),
                sp.set_var("MT_X", 0),
                sp.change_var("MT_LINES", 1),
            ], [
                sp.call_proc("gfx_char_w", [sp.var("MT_CH"), sp.arg("sz")]),
                sp.if_(sp.gt(sp.add(sp.var("MT_X"), sp.var("GFX_CW")), sp.var("MT_MAXW")), [
                    sp.if_(sp.land(sp.gt(sp.arg("max_lines"), 0), sp.lnot(sp.lt(sp.var("MT_LINES"), sp.arg("max_lines")))), [
                        sp.set_var("GFX_TEXT_H", sp.mul(sp.var("MT_LINES"), sp.var("MT_LH"))),
                        sp.set_var("GFX_TEXT_W", sp.var("MT_MAX_X")),
                        sp.stop_this_script(),
                    ]),
                    sp.set_var("MT_X", 0),
                    sp.change_var("MT_LINES", 1),
                ]),
                sp.change_var("MT_X", sp.var("GFX_CW")),
                sp.if_(sp.gt(sp.var("MT_X"), sp.var("MT_MAX_X")), [sp.set_var("MT_MAX_X", sp.var("MT_X"))]),
            ]),
            sp.change_var("MT_I", 1),
        ]),
        sp.set_var("GFX_TEXT_H", sp.mul(sp.var("MT_LINES"), sp.var("MT_LH"))),
        sp.set_var("GFX_TEXT_W", sp.var("MT_MAX_X")),
    ])

    # gfx_draw_text - pixel-snapped crisp stamp rendering
    sp.fill_proc("gfx_draw_text", [
        sp.set_var("DT_STR", sp.arg("txt")),
        sp.set_var("DT_LEN", sp.length(sp.var("DT_STR"))),
        sp.if_(sp.lt(sp.var("DT_LEN"), 1), [
            sp.set_var("GFX_LAST_Y", sp.arg("y")),
            sp.stop_this_script(),
        ]),
        sp.set_var("DT_SZ", sp.arg("sz")),
        sp.if_else(sp.lt(sp.var("DT_SZ"), 1), [
            sp.set_var("DT_SZ", 10),
        ], [
            sp.if_(sp.lt(sp.var("DT_SZ"), 5), [sp.set_var("DT_SZ", 5)]),
        ]),
        sp.if_else(sp.lt(sp.var("DT_SZ"), 8), [
            sp.set_var("DT_LH", sp.add(sp.var("DT_SZ"), 2)),
        ], [
            sp.set_var("DT_LH", sp.add(sp.var("DT_SZ"), 4)),
        ]),
        sp.set_var("DT_MAXW", sp.arg("maxw")),
        sp.if_(sp.lt(sp.var("DT_MAXW"), 5), [sp.set_var("DT_MAXW", 5)]),
        sp.set_var("DT_X", sp.arg("x")),
        sp.set_var("DT_Y", sp.arg("y")),
        sp.set_var("DT_LINES", 1),
        sp.call_proc("gfx_set_tint", [sp.arg("col")]),
        sp.set_var("DT_I", 1),
        sp.repeat(sp.var("DT_LEN"), [
            sp.set_var("DT_CH", sp.letter_of(sp.var("DT_I"), sp.var("DT_STR"))),
            sp.if_else(sp.eq(sp.var("DT_CH"), "\n"), [
                sp.if_(sp.land(sp.gt(sp.arg("max_lines"), 0), sp.lnot(sp.lt(sp.var("DT_LINES"), sp.arg("max_lines")))), [
                    sp.clear_effects(),
                    sp.set_size(100),
                    sp.switch_costume("px"),
                    sp.set_var("GFX_LAST_Y", sp.sub(sp.var("DT_Y"), sp.var("DT_LH"))),
                    sp.stop_this_script(),
                ]),
                sp.set_var("DT_X", sp.arg("x")),
                sp.change_var("DT_Y", sp.sub(0, sp.var("DT_LH"))),
                sp.change_var("DT_LINES", 1),
            ], [
                sp.call_proc("gfx_char_w", [sp.var("DT_CH"), sp.var("DT_SZ")]),
                sp.if_(sp.gt(sp.add(sp.var("DT_X"), sp.var("GFX_CW")), sp.add(sp.arg("x"), sp.var("DT_MAXW"))), [
                    sp.if_(sp.land(sp.gt(sp.arg("max_lines"), 0), sp.lnot(sp.lt(sp.var("DT_LINES"), sp.arg("max_lines")))), [
                        sp.clear_effects(),
                        sp.set_size(100),
                        sp.switch_costume("px"),
                        sp.set_var("GFX_LAST_Y", sp.sub(sp.var("DT_Y"), sp.var("DT_LH"))),
                        sp.stop_this_script(),
                    ]),
                    sp.set_var("DT_X", sp.arg("x")),
                    sp.change_var("DT_Y", sp.sub(0, sp.var("DT_LH"))),
                    sp.change_var("DT_LINES", 1),
                ]),
                sp.if_(sp.lnot(sp.eq(sp.var("DT_CH"), " ")), [
                    sp.if_else(sp.eq(sp.var("DT_CLIP"), 1), [
                        sp.if_(sp.land(sp.lt(sp.var("DT_Y"), sp.add(sp.var("VP_TOP"), 2)), sp.gt(sp.sub(sp.var("DT_Y"), sp.var("DT_SZ")), sp.sub(sp.var("VP_BOT"), 2))), [
                            sp.goto_xy(
                                sp.round(sp.add(sp.var("DT_X"), sp.div(sp.var("GFX_CW"), 2))),
                                sp.round(sp.sub(sp.var("DT_Y"), sp.div(sp.var("DT_SZ"), 2))),
                            ),
                            sp.switch_costume("g_unknown"),
                            sp.switch_costume(sp.join("g_", sp.var("DT_CH"))),
                            sp.set_size(sp.mul(sp.div(sp.var("DT_SZ"), 18), 100)),
                            sp.pen_stamp(),
                        ]),
                    ], [
                        sp.goto_xy(
                            sp.round(sp.add(sp.var("DT_X"), sp.div(sp.var("GFX_CW"), 2))),
                            sp.round(sp.sub(sp.var("DT_Y"), sp.div(sp.var("DT_SZ"), 2))),
                        ),
                        sp.switch_costume("g_unknown"),
                        sp.switch_costume(sp.join("g_", sp.var("DT_CH"))),
                        sp.set_size(sp.mul(sp.div(sp.var("DT_SZ"), 18), 100)),
                        sp.pen_stamp(),
                    ]),
                ]),
                sp.change_var("DT_X", sp.var("GFX_CW")),
            ]),
            sp.change_var("DT_I", 1),
        ]),
        sp.clear_effects(),
        sp.set_size(100),
        sp.switch_costume("px"),
        sp.set_var("GFX_LAST_Y", sp.sub(sp.var("DT_Y"), sp.var("DT_LH"))),
    ])

    sp.fill_proc("gfx_draw_data_px", [
        sp.set_var("DP_STR", sp.arg("src")),
        sp.set_var("DP_LEN", sp.length(sp.var("DP_STR"))),
        # Fast HD RLE branch: data:image/rle,WxH;#rgb,#rgb,...;LENxIDX,LENxIDX,...
        sp.if_(sp.contains(sp.var("DP_STR"), "data:image/rle,"), [
            sp.set_var("DP_I", 16),
            sp.set_var("DP_TOK", ""),
            sp.repeat_until(sp.lor(sp.gt(sp.var("DP_I"), sp.var("DP_LEN")), sp.eq(sp.letter_of(sp.var("DP_I"), sp.var("DP_STR")), "x")), [
                sp.set_var("DP_TOK", sp.join(sp.var("DP_TOK"), sp.letter_of(sp.var("DP_I"), sp.var("DP_STR")))),
                sp.change_var("DP_I", 1),
            ]),
            sp.set_var("DP_CW", sp.add(sp.var("DP_TOK"), 0)),
            sp.change_var("DP_I", 1),
            sp.set_var("DP_TOK", ""),
            sp.repeat_until(sp.lor(sp.gt(sp.var("DP_I"), sp.var("DP_LEN")), sp.eq(sp.letter_of(sp.var("DP_I"), sp.var("DP_STR")), ";")), [
                sp.set_var("DP_TOK", sp.join(sp.var("DP_TOK"), sp.letter_of(sp.var("DP_I"), sp.var("DP_STR")))),
                sp.change_var("DP_I", 1),
            ]),
            sp.set_var("DP_CHH", sp.add(sp.var("DP_TOK"), 0)),
            sp.change_var("DP_I", 1),
            sp.if_(sp.lor(sp.lt(sp.var("DP_CW"), 1), sp.lt(sp.var("DP_CHH"), 1)), [sp.stop_this_script()]),
            # Parse palette into DP_PAL (24-bit ints) until ';'
            sp.list_delete_all("DP_PAL"),
            sp.set_var("DP_TOK", ""),
            sp.repeat_until(sp.gt(sp.var("DP_I"), sp.var("DP_LEN")), [
                sp.set_var("DP_CH", sp.letter_of(sp.var("DP_I"), sp.var("DP_STR"))),
                sp.if_else(sp.lor(sp.eq(sp.var("DP_CH"), ","), sp.eq(sp.var("DP_CH"), ";")), [
                    sp.if_(sp.gt(sp.length(sp.var("DP_TOK")), 0), [
                        sp.call_proc("gfx_color_parse", [sp.var("DP_TOK")]),
                        sp.list_add("DP_PAL", sp.var("GCOL_NUM")),
                        sp.set_var("DP_TOK", ""),
                    ]),
                    sp.change_var("DP_I", 1),
                    sp.if_(sp.eq(sp.var("DP_CH"), ";"), [
                        sp.set_var("DP_PREV", sp.var("DP_I")),
                        sp.set_var("DP_I", sp.add(sp.var("DP_LEN"), 2)),
                    ]),
                ], [
                    sp.set_var("DP_TOK", sp.join(sp.var("DP_TOK"), sp.var("DP_CH"))),
                    sp.change_var("DP_I", 1),
                ]),
            ]),
            sp.set_var("DP_I", sp.var("DP_PREV")),
            sp.set_var("DP_PW", sp.div(sp.arg("w"), sp.var("DP_CW"))),
            sp.set_var("DP_PH", sp.div(sp.arg("h"), sp.var("DP_CHH"))),
            sp.set_var("DP_PX", 0),
            sp.set_var("DP_PY", 0),
            sp.set_var("DP_TOK", ""),
            sp.set_var("DP_RCNT", 0),
            sp.pen_up(),
            sp.pen_size(sp.add(sp.var("DP_PH"), 0.8)),
            sp.repeat_until(sp.lor(sp.gt(sp.var("DP_I"), sp.add(sp.var("DP_LEN"), 1)), sp.lnot(sp.lt(sp.var("DP_PY"), sp.var("DP_CHH")))), [
                sp.set_var("DP_CH", sp.letter_of(sp.var("DP_I"), sp.var("DP_STR"))),
                sp.if_else(sp.eq(sp.var("DP_CH"), "x"), [
                    sp.set_var("DP_RCNT", sp.add(sp.var("DP_TOK"), 0)),
                    sp.set_var("DP_TOK", ""),
                ], [
                    sp.if_else(sp.lor(sp.eq(sp.var("DP_CH"), ","), sp.gt(sp.var("DP_I"), sp.var("DP_LEN"))), [
                        sp.if_(sp.land(sp.gt(sp.var("DP_RCNT"), 0), sp.gt(sp.length(sp.var("DP_TOK")), 0)), [
                            sp.set_var("DP_RIDX", sp.add(sp.var("DP_TOK"), 0)),
                            sp.set_var("DP_Y", sp.sub(sp.arg("y"), sp.mul(sp.add(sp.var("DP_PY"), 0.5), sp.var("DP_PH")))),
                            sp.if_(sp.land(sp.lt(sp.var("DP_Y"), sp.var("VP_TOP")), sp.gt(sp.var("DP_Y"), sp.var("VP_BOT"))), [
                                sp.pen_color(sp.item_of("DP_PAL", sp.var("DP_RIDX"))),
                                sp.goto_xy(sp.add(sp.arg("x"), sp.mul(sp.var("DP_PX"), sp.var("DP_PW"))), sp.var("DP_Y")),
                                sp.pen_down(),
                                sp.goto_xy(sp.add(sp.arg("x"), sp.mul(sp.add(sp.var("DP_PX"), sp.var("DP_RCNT")), sp.var("DP_PW"))), sp.var("DP_Y")),
                                sp.pen_up(),
                            ]),
                            sp.change_var("DP_PX", sp.var("DP_RCNT")),
                            sp.if_(sp.lnot(sp.lt(sp.var("DP_PX"), sp.var("DP_CW"))), [
                                sp.set_var("DP_PX", 0),
                                sp.change_var("DP_PY", 1),
                            ]),
                        ]),
                        sp.set_var("DP_TOK", ""),
                        sp.set_var("DP_RCNT", 0),
                    ], [
                        sp.set_var("DP_TOK", sp.join(sp.var("DP_TOK"), sp.var("DP_CH"))),
                    ]),
                ]),
                sp.change_var("DP_I", 1),
            ]),
            sp.stop_this_script(),
        ]),
        sp.set_var("DP_I", 15),
        sp.set_var("DP_TOK", ""),
        sp.repeat_until(sp.lor(sp.gt(sp.var("DP_I"), sp.var("DP_LEN")), sp.eq(sp.letter_of(sp.var("DP_I"), sp.var("DP_STR")), "x")), [
            sp.set_var("DP_TOK", sp.join(sp.var("DP_TOK"), sp.letter_of(sp.var("DP_I"), sp.var("DP_STR")))),
            sp.change_var("DP_I", 1),
        ]),
        sp.set_var("DP_CW", sp.add(sp.var("DP_TOK"), 0)),
        sp.change_var("DP_I", 1),
        sp.set_var("DP_TOK", ""),
        sp.repeat_until(sp.lor(sp.gt(sp.var("DP_I"), sp.var("DP_LEN")), sp.eq(sp.letter_of(sp.var("DP_I"), sp.var("DP_STR")), ";")), [
            sp.set_var("DP_TOK", sp.join(sp.var("DP_TOK"), sp.letter_of(sp.var("DP_I"), sp.var("DP_STR")))),
            sp.change_var("DP_I", 1),
        ]),
        sp.set_var("DP_CHH", sp.add(sp.var("DP_TOK"), 0)),
        sp.change_var("DP_I", 1),
        sp.if_(sp.lor(sp.lt(sp.var("DP_CW"), 1), sp.lt(sp.var("DP_CHH"), 1)), [sp.stop_this_script()]),
        sp.set_var("DP_PW", sp.div(sp.arg("w"), sp.var("DP_CW"))),
        sp.set_var("DP_PH", sp.div(sp.arg("h"), sp.var("DP_CHH"))),
        sp.set_var("DP_PX", 0),
        sp.set_var("DP_PY", 0),
        sp.set_var("DP_TOK", ""),
        sp.set_var("DP_PREV", ""),
        sp.set_var("DP_RUN", 0),
        sp.pen_up(),
        sp.pen_size(sp.add(sp.var("DP_PH"), 1)),
        sp.repeat_until(sp.gt(sp.var("DP_I"), sp.add(sp.var("DP_LEN"), 1)), [
            sp.set_var("DP_CH", sp.letter_of(sp.var("DP_I"), sp.var("DP_STR"))),
            sp.if_else(sp.lor(sp.eq(sp.var("DP_CH"), ","), sp.lor(sp.eq(sp.var("DP_CH"), ";"), sp.gt(sp.var("DP_I"), sp.var("DP_LEN")))), [
                sp.if_(sp.gt(sp.length(sp.var("DP_TOK")), 0), [
                    sp.if_else(sp.land(sp.eq(sp.var("DP_TOK"), sp.var("DP_PREV")), sp.gt(sp.var("DP_RUN"), 0)), [
                        sp.change_var("DP_RUN", 1),
                    ], [
                        sp.if_(sp.gt(sp.var("DP_RUN"), 0), [
                            sp.set_var("DP_Y", sp.sub(sp.arg("y"), sp.mul(sp.add(sp.var("DP_PY"), 0.5), sp.var("DP_PH")))),
                            sp.if_(sp.land(sp.lt(sp.var("DP_Y"), sp.var("VP_TOP")), sp.gt(sp.var("DP_Y"), sp.var("VP_BOT"))), [
                                sp.call_proc("gfx_set_pen_hex", [sp.var("DP_PREV")]),
                                sp.goto_xy(sp.add(sp.arg("x"), sp.mul(sp.sub(sp.var("DP_PX"), sp.var("DP_RUN")), sp.var("DP_PW"))), sp.var("DP_Y")),
                                sp.pen_down(),
                                sp.goto_xy(sp.add(sp.arg("x"), sp.mul(sp.var("DP_PX"), sp.var("DP_PW"))), sp.var("DP_Y")),
                                sp.pen_up(),
                            ]),
                        ]),
                        sp.set_var("DP_PREV", sp.var("DP_TOK")),
                        sp.set_var("DP_RUN", 1),
                    ]),
                    sp.set_var("DP_TOK", ""),
                ]),
                sp.change_var("DP_PX", 1),
                sp.if_(sp.lor(sp.eq(sp.var("DP_CH"), ";"), sp.gt(sp.var("DP_I"), sp.var("DP_LEN"))), [
                    sp.if_(sp.gt(sp.var("DP_RUN"), 0), [
                        sp.set_var("DP_Y", sp.sub(sp.arg("y"), sp.mul(sp.add(sp.var("DP_PY"), 0.5), sp.var("DP_PH")))),
                        sp.if_(sp.land(sp.lt(sp.var("DP_Y"), sp.var("VP_TOP")), sp.gt(sp.var("DP_Y"), sp.var("VP_BOT"))), [
                            sp.call_proc("gfx_set_pen_hex", [sp.var("DP_PREV")]),
                            sp.goto_xy(sp.add(sp.arg("x"), sp.mul(sp.sub(sp.var("DP_PX"), sp.var("DP_RUN")), sp.var("DP_PW"))), sp.var("DP_Y")),
                            sp.pen_down(),
                            sp.goto_xy(sp.add(sp.arg("x"), sp.mul(sp.var("DP_PX"), sp.var("DP_PW"))), sp.var("DP_Y")),
                            sp.pen_up(),
                        ]),
                    ]),
                    sp.set_var("DP_RUN", 0),
                    sp.set_var("DP_PREV", ""),
                    sp.set_var("DP_PX", 0),
                    sp.change_var("DP_PY", 1),
                ]),
            ], [
                sp.set_var("DP_TOK", sp.join(sp.var("DP_TOK"), sp.var("DP_CH"))),
            ]),
            sp.change_var("DP_I", 1),
        ]),
    ])

    sp.fill_proc("gfx_draw_image", [
        sp.set_var("DI_STR", sp.arg("src")),
        sp.if_(sp.lor(sp.contains(sp.var("DI_STR"), "data:image/px,"), sp.contains(sp.var("DI_STR"), "data:image/rle,")), [
            sp.call_proc("gfx_draw_data_px", [sp.var("DI_STR"), sp.arg("x"), sp.arg("y"), sp.arg("w"), sp.arg("h")]),
            sp.stop_this_script(),
        ]),
        sp.set_var("DI_CY", sp.sub(sp.arg("y"), sp.div(sp.arg("h"), 2))),
        sp.if_(sp.lor(sp.gt(sp.arg("y"), sp.add(sp.var("VP_TOP"), 24)), sp.lt(sp.sub(sp.arg("y"), sp.arg("h")), sp.sub(sp.var("VP_BOT"), 24))), [
            sp.stop_this_script(),
        ]),
        sp.clear_effects(),
        sp.switch_costume(sp.var("DI_STR")),
        sp.if_else(sp.eq(sp.var("DI_STR"), "img_logo"), [
            sp.set_size(sp.mul(sp.div(sp.arg("w"), 48), 100)),
        ], [
            sp.set_size(sp.mul(sp.div(sp.arg("w"), 120), 100)),
        ]),
        sp.goto_xy(sp.round(sp.add(sp.arg("x"), sp.div(sp.arg("w"), 2))), sp.round(sp.var("DI_CY"))),
        sp.pen_stamp(),
        sp.set_size(100),
        sp.switch_costume("px"),
    ])

    sp.fill_proc("gfx_replay_canvas", [
        sp.set_var("CV_I", 1),
        sp.set_var("CV_N", sp.list_len("CV_CMD")),
        sp.repeat(sp.var("CV_N"), [
            sp.set_var("CV_OP", sp.item_of("CV_CMD", sp.var("CV_I"))),
            sp.set_var("CV_C", sp.item_of("CV_COL", sp.var("CV_I"))),
            sp.if_(sp.eq(sp.var("CV_OP"), "rect"), [
                sp.call_proc("gfx_rect", [
                    sp.add(sp.arg("ox"), sp.item_of("CV_A1", sp.var("CV_I"))),
                    sp.sub(sp.arg("oy"), sp.item_of("CV_A2", sp.var("CV_I"))),
                    sp.item_of("CV_A3", sp.var("CV_I")),
                    sp.item_of("CV_A4", sp.var("CV_I")),
                    sp.var("CV_C"),
                ]),
            ]),
            sp.if_(sp.eq(sp.var("CV_OP"), "srect"), [
                sp.call_proc("gfx_rect_border", [
                    sp.add(sp.arg("ox"), sp.item_of("CV_A1", sp.var("CV_I"))),
                    sp.sub(sp.arg("oy"), sp.item_of("CV_A2", sp.var("CV_I"))),
                    sp.item_of("CV_A3", sp.var("CV_I")),
                    sp.item_of("CV_A4", sp.var("CV_I")),
                    sp.var("CV_C"),
                    1,
                ]),
            ]),
            sp.if_(sp.eq(sp.var("CV_OP"), "circle"), [
                sp.call_proc("gfx_circle", [
                    sp.add(sp.arg("ox"), sp.item_of("CV_A1", sp.var("CV_I"))),
                    sp.sub(sp.arg("oy"), sp.item_of("CV_A2", sp.var("CV_I"))),
                    sp.item_of("CV_A3", sp.var("CV_I")),
                    sp.var("CV_C"),
                ]),
            ]),
            sp.if_(sp.eq(sp.var("CV_OP"), "line"), [
                sp.call_proc("gfx_line", [
                    sp.add(sp.arg("ox"), sp.item_of("CV_A1", sp.var("CV_I"))),
                    sp.sub(sp.arg("oy"), sp.item_of("CV_A2", sp.var("CV_I"))),
                    sp.add(sp.arg("ox"), sp.item_of("CV_A3", sp.var("CV_I"))),
                    sp.sub(sp.arg("oy"), sp.item_of("CV_A4", sp.var("CV_I"))),
                    sp.var("CV_C"),
                    2,
                ]),
            ]),
            sp.if_(sp.eq(sp.var("CV_OP"), "text"), [
                sp.call_proc("gfx_draw_text", [
                    sp.item_of("CV_A3", sp.var("CV_I")),
                    sp.add(sp.arg("ox"), sp.item_of("CV_A1", sp.var("CV_I"))),
                    sp.sub(sp.arg("oy"), sp.item_of("CV_A2", sp.var("CV_I"))),
                    sp.arg("cw"),
                    sp.var("CV_C"),
                    11,
                    1,
                ]),
            ]),
            sp.change_var("CV_I", 1),
        ]),
    ])

    # gfx_load_pal(digits, start_pos, count) -> populates FB_PAL with 24-bit RGB ints
    sp.fill_proc("gfx_load_pal", [
        sp.list_delete_all("FB_PAL"),
        sp.set_var("FB_POS", sp.arg("start_pos")),
        sp.set_var("FB_PCNT", sp.arg("count")),
        sp.repeat(sp.var("FB_PCNT"), [
            sp.list_add("FB_PAL", sp.add(sp.join_all(
                sp.letter_of(sp.var("FB_POS"), sp.arg("digits")),
                sp.letter_of(sp.add(sp.var("FB_POS"), 1), sp.arg("digits")),
                sp.letter_of(sp.add(sp.var("FB_POS"), 2), sp.arg("digits")),
                sp.letter_of(sp.add(sp.var("FB_POS"), 3), sp.arg("digits")),
                sp.letter_of(sp.add(sp.var("FB_POS"), 4), sp.arg("digits")),
                sp.letter_of(sp.add(sp.var("FB_POS"), 5), sp.arg("digits")),
                sp.letter_of(sp.add(sp.var("FB_POS"), 6), sp.arg("digits")),
                sp.letter_of(sp.add(sp.var("FB_POS"), 7), sp.arg("digits")),
            ), 0)),
            sp.change_var("FB_POS", 8),
        ]),
    ])

    # gfx_int_to_hex(col_int) -> DL_HEX ("#rrggbb")
    sp.fill_proc("gfx_int_to_hex", [
        sp.set_var("DL_TMP", sp.floor(sp.arg("col_int"))),
        sp.set_var("DL_HEX", "#"),
        sp.set_var("DL_TMP", sp.mod(sp.var("DL_TMP"), 16777216)),
        sp.set_var("DL_HEX", sp.join(sp.var("DL_HEX"), sp.letter_of(sp.add(sp.mod(sp.floor(sp.div(sp.var("DL_TMP"), 1048576)), 16), 1), HEX_DIGITS))),
        sp.set_var("DL_HEX", sp.join(sp.var("DL_HEX"), sp.letter_of(sp.add(sp.mod(sp.floor(sp.div(sp.var("DL_TMP"), 65536)), 16), 1), HEX_DIGITS))),
        sp.set_var("DL_HEX", sp.join(sp.var("DL_HEX"), sp.letter_of(sp.add(sp.mod(sp.floor(sp.div(sp.var("DL_TMP"), 4096)), 16), 1), HEX_DIGITS))),
        sp.set_var("DL_HEX", sp.join(sp.var("DL_HEX"), sp.letter_of(sp.add(sp.mod(sp.floor(sp.div(sp.var("DL_TMP"), 256)), 16), 1), HEX_DIGITS))),
        sp.set_var("DL_HEX", sp.join(sp.var("DL_HEX"), sp.letter_of(sp.add(sp.mod(sp.floor(sp.div(sp.var("DL_TMP"), 16)), 16), 1), HEX_DIGITS))),
        sp.set_var("DL_HEX", sp.join(sp.var("DL_HEX"), sp.letter_of(sp.add(sp.mod(sp.var("DL_TMP"), 16), 1), HEX_DIGITS))),
    ])

    # gfx_dl_rect(x, y, w, h, r, col_int) -> fast native 24-bit int rect / rounded rect
    sp.fill_proc("gfx_dl_rect", [
        sp.if_(sp.lor(sp.lt(sp.arg("w"), 1), sp.lt(sp.arg("h"), 1)), [
            sp.stop_this_script(),
        ]),
        sp.pen_color(sp.arg("col_int")),
        sp.pen_up(),
        sp.set_var("RR_R", sp.arg("r")),
        sp.if_(sp.gt(sp.mul(sp.var("RR_R"), 2), sp.arg("h")), [sp.set_var("RR_R", sp.div(sp.arg("h"), 2))]),
        sp.if_(sp.gt(sp.mul(sp.var("RR_R"), 2), sp.arg("w")), [sp.set_var("RR_R", sp.div(sp.arg("w"), 2))]),
        sp.if_else(sp.lt(sp.var("RR_R"), 2), [
            sp.if_(sp.lt(sp.arg("h"), 3), [
                sp.pen_size(sp.arg("h")),
                sp.goto_xy(sp.arg("x"), sp.sub(sp.arg("y"), sp.div(sp.arg("h"), 2))),
                sp.pen_down(),
                sp.goto_xy(sp.add(sp.arg("x"), sp.arg("w")), sp.sub(sp.arg("y"), sp.div(sp.arg("h"), 2))),
                sp.pen_up(),
                sp.stop_this_script(),
            ]),
            sp.set_var("RC_P", 4),
            sp.if_(sp.gt(sp.arg("h"), 20), [sp.set_var("RC_P", 6)]),
            sp.if_(sp.gt(sp.arg("h"), 80), [sp.set_var("RC_P", 10)]),
            sp.if_(sp.gt(sp.var("RC_P"), sp.arg("w")), [sp.set_var("RC_P", sp.arg("w"))]),
            sp.if_(sp.gt(sp.var("RC_P"), sp.arg("h")), [sp.set_var("RC_P", sp.arg("h"))]),
            sp.set_var("RC_R", sp.div(sp.var("RC_P"), 2)),
            sp.pen_size(sp.add(sp.var("RC_P"), 1)),
            sp.set_var("RC_X1", sp.add(sp.arg("x"), sp.var("RC_R"))),
            sp.set_var("RC_X2", sp.sub(sp.add(sp.arg("x"), sp.arg("w")), sp.var("RC_R"))),
            sp.set_var("RC_Y", sp.sub(sp.arg("y"), sp.var("RC_R"))),
            sp.set_var("RC_YEND", sp.add(sp.sub(sp.arg("y"), sp.arg("h")), sp.var("RC_R"))),
            sp.repeat_until(sp.lt(sp.var("RC_Y"), sp.var("RC_YEND")), [
                sp.goto_xy(sp.var("RC_X1"), sp.var("RC_Y")),
                sp.pen_down(),
                sp.goto_xy(sp.var("RC_X2"), sp.var("RC_Y")),
                sp.pen_up(),
                sp.change_var("RC_Y", sp.sub(0, sp.var("RC_P"))),
            ]),
            sp.goto_xy(sp.var("RC_X1"), sp.var("RC_YEND")),
            sp.pen_down(),
            sp.goto_xy(sp.var("RC_X2"), sp.var("RC_YEND")),
            sp.pen_up(),
            sp.pen_size(2),
            sp.set_var("RC_X1", sp.add(sp.arg("x"), 1)),
            sp.set_var("RC_X2", sp.sub(sp.add(sp.arg("x"), sp.arg("w")), 1)),
            sp.set_var("RC_Y", sp.sub(sp.arg("y"), 1)),
            sp.set_var("RC_YEND", sp.add(sp.sub(sp.arg("y"), sp.arg("h")), 1)),
            sp.goto_xy(sp.var("RC_X1"), sp.var("RC_Y")),
            sp.pen_down(),
            sp.goto_xy(sp.var("RC_X2"), sp.var("RC_Y")),
            sp.goto_xy(sp.var("RC_X2"), sp.var("RC_YEND")),
            sp.goto_xy(sp.var("RC_X1"), sp.var("RC_YEND")),
            sp.goto_xy(sp.var("RC_X1"), sp.var("RC_Y")),
            sp.pen_up(),
        ], [
            sp.pen_size(sp.mul(sp.var("RR_R"), 2)),
            sp.goto_xy(sp.add(sp.arg("x"), sp.var("RR_R")), sp.sub(sp.arg("y"), sp.var("RR_R"))),
            sp.pen_down(),
            sp.goto_xy(sp.sub(sp.add(sp.arg("x"), sp.arg("w")), sp.var("RR_R")), sp.sub(sp.arg("y"), sp.var("RR_R"))),
            sp.goto_xy(sp.sub(sp.add(sp.arg("x"), sp.arg("w")), sp.var("RR_R")), sp.add(sp.sub(sp.arg("y"), sp.arg("h")), sp.var("RR_R"))),
            sp.goto_xy(sp.add(sp.arg("x"), sp.var("RR_R")), sp.add(sp.sub(sp.arg("y"), sp.arg("h")), sp.var("RR_R"))),
            sp.goto_xy(sp.add(sp.arg("x"), sp.var("RR_R")), sp.sub(sp.arg("y"), sp.var("RR_R"))),
            sp.pen_up(),
            # Fill interior if taller than 2*r
            sp.if_(sp.gt(sp.arg("h"), sp.mul(sp.var("RR_R"), 2)), [
                sp.set_var("RC_P", sp.mul(sp.var("RR_R"), 2)),
                sp.set_var("RC_Y", sp.sub(sp.arg("y"), sp.var("RC_P"))),
                sp.set_var("RC_YEND", sp.add(sp.sub(sp.arg("y"), sp.arg("h")), sp.var("RR_R"))),
                sp.repeat_until(sp.lt(sp.var("RC_Y"), sp.var("RC_YEND")), [
                    sp.goto_xy(sp.add(sp.arg("x"), sp.var("RR_R")), sp.var("RC_Y")),
                    sp.pen_down(),
                    sp.goto_xy(sp.sub(sp.add(sp.arg("x"), sp.arg("w")), sp.var("RR_R")), sp.var("RC_Y")),
                    sp.pen_up(),
                    sp.change_var("RC_Y", sp.sub(0, sp.var("RC_P"))),
                ]),
            ]),
        ]),
    ])

    def _dl_num(start_expr, width: int):
        if width == 1:
            return sp.add(sp.letter_of(start_expr, sp.var("DL_SRC")), 0)
        parts = [sp.letter_of(sp.add(start_expr, i) if i else start_expr, sp.var("DL_SRC")) for i in range(width)]
        return sp.add(sp.join_all(*parts), 0)

    # gfx_draw_dl_stream(dl_str) -> Real Chromium Blink Display-List + RLE patches (Mode 2)
    sp.fill_proc("gfx_draw_dl_stream", [
        sp.set_var("DL_SRC", sp.arg("dl_str")),
        sp.set_var("DL_LEN", sp.length(sp.var("DL_SRC"))),
        sp.call_proc("gfx_dl_rect", [sp.var("VP_LEFT"), sp.var("VP_TOP"), sp.var("VP_W"), sp.sub(sp.var("VP_TOP"), sp.var("VP_BOT")), 0, 16777215]),
        sp.set_var("DT_CLIP", 1),
        sp.if_(sp.lt(sp.var("DL_LEN"), 2), [sp.stop_this_script()]),
        sp.set_var("DL_P", 2),
        sp.repeat_until(sp.gt(sp.var("DL_P"), sp.var("DL_LEN")), [
            sp.set_var("DL_OP", sp.letter_of(sp.var("DL_P"), sp.var("DL_SRC"))),
            sp.change_var("DL_P", 1),
            sp.if_(sp.eq(sp.var("DL_OP"), "0"), [sp.stop_this_script()]),
            # Opcode 1: X(3) Y(3) W(3) H(3) R(2) CC(3) -> filled solid/rounded rect
            sp.if_(sp.eq(sp.var("DL_OP"), "1"), [
                sp.set_var("DL_X", _dl_num(sp.var("DL_P"), 3)),
                sp.set_var("DL_Y", _dl_num(sp.add(sp.var("DL_P"), 3), 3)),
                sp.set_var("DL_W", _dl_num(sp.add(sp.var("DL_P"), 6), 3)),
                sp.set_var("DL_H", _dl_num(sp.add(sp.var("DL_P"), 9), 3)),
                sp.set_var("DL_R", _dl_num(sp.add(sp.var("DL_P"), 12), 2)),
                sp.set_var("DL_C1", _dl_num(sp.add(sp.var("DL_P"), 14), 3)),
                sp.change_var("DL_P", 17),
                sp.set_var("DL_COL", sp.item_of("FB_PAL", sp.var("DL_C1"))),
                sp.set_var("DL_DY", sp.sub(sp.var("VP_TOP"), sp.var("DL_Y"))),
                sp.if_(sp.land(sp.gt(sp.var("DL_DY"), sp.var("VP_BOT")), sp.gt(sp.var("DL_W"), 0)), [
                    sp.call_proc("gfx_dl_rect", [sp.add(sp.var("VP_LEFT"), sp.var("DL_X")), sp.var("DL_DY"), sp.var("DL_W"), sp.var("DL_H"), sp.var("DL_R"), sp.var("DL_COL")]),
                ]),
            ]),
            # Opcode 2: X(3) Y(3) W(3) H(3) C1(3) C2(3) -> 8-band vertical linear gradient
            sp.if_(sp.eq(sp.var("DL_OP"), "2"), [
                sp.set_var("DL_X", _dl_num(sp.var("DL_P"), 3)),
                sp.set_var("DL_Y", _dl_num(sp.add(sp.var("DL_P"), 3), 3)),
                sp.set_var("DL_W", _dl_num(sp.add(sp.var("DL_P"), 6), 3)),
                sp.set_var("DL_H", _dl_num(sp.add(sp.var("DL_P"), 9), 3)),
                sp.set_var("DL_C1", _dl_num(sp.add(sp.var("DL_P"), 12), 3)),
                sp.set_var("DL_C2", _dl_num(sp.add(sp.var("DL_P"), 15), 3)),
                sp.change_var("DL_P", 18),
                sp.set_var("DL_COL", sp.item_of("FB_PAL", sp.var("DL_C1"))),
                sp.set_var("DL_COL2", sp.item_of("FB_PAL", sp.var("DL_C2"))),
                sp.set_var("DL_R1", sp.mod(sp.floor(sp.div(sp.var("DL_COL"), 65536)), 256)),
                sp.set_var("DL_G1", sp.mod(sp.floor(sp.div(sp.var("DL_COL"), 256)), 256)),
                sp.set_var("DL_B1", sp.mod(sp.var("DL_COL"), 256)),
                sp.set_var("DL_R2", sp.mod(sp.floor(sp.div(sp.var("DL_COL2"), 65536)), 256)),
                sp.set_var("DL_G2", sp.mod(sp.floor(sp.div(sp.var("DL_COL2"), 256)), 256)),
                sp.set_var("DL_B2", sp.mod(sp.var("DL_COL2"), 256)),
                sp.set_var("DL_GR_H", sp.div(sp.var("DL_H"), 8)),
                sp.set_var("DL_DY", sp.sub(sp.var("VP_TOP"), sp.var("DL_Y"))),
                sp.set_var("RC_X1", sp.add(sp.add(sp.var("VP_LEFT"), sp.var("DL_X")), sp.div(sp.add(sp.var("DL_GR_H"), 1.5), 2))),
                sp.set_var("RC_X2", sp.sub(sp.add(sp.var("VP_LEFT"), sp.add(sp.var("DL_X"), sp.var("DL_W"))), sp.div(sp.add(sp.var("DL_GR_H"), 1.5), 2))),
                sp.if_(sp.gt(sp.var("RC_X1"), sp.var("RC_X2")), [
                    sp.set_var("RC_X1", sp.add(sp.var("VP_LEFT"), sp.add(sp.var("DL_X"), sp.div(sp.var("DL_W"), 2)))),
                    sp.set_var("RC_X2", sp.var("RC_X1")),
                ]),
                sp.pen_up(),
                sp.pen_size(sp.add(sp.var("DL_GR_H"), 1.5)),
                sp.set_var("DL_GR_I", 0),
                sp.repeat(8, [
                    sp.set_var("DL_GR_T", sp.div(sp.var("DL_GR_I"), 7)),
                    sp.pen_color(sp.add(
                        sp.mul(sp.round(sp.add(sp.var("DL_R1"), sp.mul(sp.sub(sp.var("DL_R2"), sp.var("DL_R1")), sp.var("DL_GR_T")))), 65536),
                        sp.add(
                            sp.mul(sp.round(sp.add(sp.var("DL_G1"), sp.mul(sp.sub(sp.var("DL_G2"), sp.var("DL_G1")), sp.var("DL_GR_T")))), 256),
                            sp.round(sp.add(sp.var("DL_B1"), sp.mul(sp.sub(sp.var("DL_B2"), sp.var("DL_B1")), sp.var("DL_GR_T")))),
                        ),
                    )),
                    sp.set_var("DL_RY", sp.sub(sp.var("DL_DY"), sp.mul(sp.add(sp.var("DL_GR_I"), 0.5), sp.var("DL_GR_H")))),
                    sp.if_(sp.land(sp.lt(sp.var("DL_RY"), sp.var("VP_TOP")), sp.gt(sp.var("DL_RY"), sp.var("VP_BOT"))), [
                        sp.goto_xy(sp.var("RC_X1"), sp.var("DL_RY")),
                        sp.pen_down(),
                        sp.goto_xy(sp.var("RC_X2"), sp.var("DL_RY")),
                        sp.pen_up(),
                    ]),
                    sp.change_var("DL_GR_I", 1),
                ]),
            ]),
            # Opcode 3: X(3) Y(3) W(3) H(3) LW(1) CC(3) -> border / horizontal line
            sp.if_(sp.eq(sp.var("DL_OP"), "3"), [
                sp.set_var("DL_X", _dl_num(sp.var("DL_P"), 3)),
                sp.set_var("DL_Y", _dl_num(sp.add(sp.var("DL_P"), 3), 3)),
                sp.set_var("DL_W", _dl_num(sp.add(sp.var("DL_P"), 6), 3)),
                sp.set_var("DL_H", _dl_num(sp.add(sp.var("DL_P"), 9), 3)),
                sp.set_var("DL_LW", _dl_num(sp.add(sp.var("DL_P"), 12), 1)),
                sp.set_var("DL_C1", _dl_num(sp.add(sp.var("DL_P"), 13), 3)),
                sp.change_var("DL_P", 16),
                sp.if_(sp.lt(sp.var("DL_LW"), 1), [sp.set_var("DL_LW", 1)]),
                sp.set_var("DL_COL", sp.item_of("FB_PAL", sp.var("DL_C1"))),
                sp.set_var("DL_DY", sp.sub(sp.var("VP_TOP"), sp.var("DL_Y"))),
                sp.if_(sp.land(sp.gt(sp.var("DL_DY"), sp.var("VP_BOT")), sp.gt(sp.var("DL_W"), 0)), [
                    sp.pen_color(sp.var("DL_COL")),
                    sp.pen_size(sp.var("DL_LW")),
                    sp.pen_up(),
                    sp.goto_xy(sp.add(sp.var("VP_LEFT"), sp.var("DL_X")), sp.var("DL_DY")),
                    sp.pen_down(),
                    sp.goto_xy(sp.add(sp.var("VP_LEFT"), sp.add(sp.var("DL_X"), sp.var("DL_W"))), sp.var("DL_DY")),
                    sp.if_(sp.gt(sp.var("DL_H"), 1), [
                        sp.goto_xy(sp.add(sp.var("VP_LEFT"), sp.add(sp.var("DL_X"), sp.var("DL_W"))), sp.sub(sp.var("DL_DY"), sp.var("DL_H"))),
                        sp.goto_xy(sp.add(sp.var("VP_LEFT"), sp.var("DL_X")), sp.sub(sp.var("DL_DY"), sp.var("DL_H"))),
                        sp.goto_xy(sp.add(sp.var("VP_LEFT"), sp.var("DL_X")), sp.var("DL_DY")),
                    ]),
                    sp.pen_up(),
                ]),
            ]),
            # Opcode 4: X(3) Y(3) W(3) SZ(2) ROWS(2) CC(3) N(3) + N*4 CHAR_MAP digits -> crisp text run
            sp.if_(sp.eq(sp.var("DL_OP"), "4"), [
                sp.set_var("DL_X", _dl_num(sp.var("DL_P"), 3)),
                sp.set_var("DL_Y", _dl_num(sp.add(sp.var("DL_P"), 3), 3)),
                sp.set_var("DL_W", _dl_num(sp.add(sp.var("DL_P"), 6), 3)),
                sp.set_var("DL_SZ", _dl_num(sp.add(sp.var("DL_P"), 9), 2)),
                sp.set_var("DL_ROWS", _dl_num(sp.add(sp.var("DL_P"), 11), 2)),
                sp.set_var("DL_C1", _dl_num(sp.add(sp.var("DL_P"), 13), 3)),
                sp.set_var("DL_N", _dl_num(sp.add(sp.var("DL_P"), 16), 3)),
                sp.change_var("DL_P", 19),
                sp.set_var("DL_TXT", ""),
                sp.set_var("DL_I", 0),
                sp.repeat(sp.var("DL_N"), [
                    sp.set_var("DL_CH_IDX", _dl_num(sp.var("DL_P"), 4)),
                    sp.change_var("DL_P", 4),
                    sp.if_else(sp.eq(sp.var("DL_CH_IDX"), 0), [
                        sp.set_var("DL_TXT", sp.join(sp.var("DL_TXT"), "\n")),
                    ], [
                        sp.if_(sp.land(sp.gt(sp.var("DL_CH_IDX"), 0), sp.lnot(sp.gt(sp.var("DL_CH_IDX"), sp.list_len("CHAR_MAP")))), [
                            sp.set_var("DL_TXT", sp.join(sp.var("DL_TXT"), sp.item_of("CHAR_MAP", sp.var("DL_CH_IDX")))),
                        ]),
                    ]),
                    sp.change_var("DL_I", 1),
                ]),
                sp.set_var("DL_COL", sp.item_of("FB_PAL", sp.var("DL_C1"))),
                sp.call_proc("gfx_int_to_hex", [sp.var("DL_COL")]),
                sp.set_var("DL_DY", sp.sub(sp.var("VP_TOP"), sp.var("DL_Y"))),
                sp.if_(sp.land(sp.gt(sp.var("DL_DY"), sp.var("VP_BOT")), sp.gt(sp.var("DL_N"), 0)), [
                    sp.call_proc("gfx_draw_text", [
                        sp.var("DL_TXT"),
                        sp.add(sp.var("VP_LEFT"), sp.var("DL_X")),
                        sp.var("DL_DY"),
                        sp.var("DL_W"),
                        sp.var("DL_HEX"),
                        sp.var("DL_SZ"),
                        sp.var("DL_ROWS"),
                    ]),
                ]),
            ]),
            # Opcode 5: X(3) Y(3) W(3) H(3) STEP(1) RUNS(4) + RUNS*(LEN(2)+CC(3)) -> RLE raster patch
            sp.if_(sp.eq(sp.var("DL_OP"), "5"), [
                sp.set_var("DL_X", _dl_num(sp.var("DL_P"), 3)),
                sp.set_var("DL_Y", _dl_num(sp.add(sp.var("DL_P"), 3), 3)),
                sp.set_var("DL_W", _dl_num(sp.add(sp.var("DL_P"), 6), 3)),
                sp.set_var("DL_H", _dl_num(sp.add(sp.var("DL_P"), 9), 3)),
                sp.set_var("DL_STEP", _dl_num(sp.add(sp.var("DL_P"), 12), 1)),
                sp.set_var("DL_RUNS", _dl_num(sp.add(sp.var("DL_P"), 13), 4)),
                sp.change_var("DL_P", 17),
                sp.if_(sp.lt(sp.var("DL_STEP"), 1), [sp.set_var("DL_STEP", 1)]),
                sp.set_var("DL_R", sp.floor(sp.div(sp.sub(sp.var("DL_STEP"), 1), 2))),
                sp.set_var("DL_RX", 0),
                sp.set_var("DL_RY", 0),
                sp.pen_up(),
                sp.pen_size(sp.var("DL_STEP")),
                sp.repeat(sp.var("DL_RUNS"), [
                    sp.set_var("DL_RLEN", _dl_num(sp.var("DL_P"), 2)),
                    sp.set_var("DL_C1", _dl_num(sp.add(sp.var("DL_P"), 2), 3)),
                    sp.change_var("DL_P", 5),
                    sp.set_var("DL_DY", sp.sub(sp.sub(sp.var("VP_TOP"), sp.var("DL_Y")), sp.add(sp.var("DL_RY"), sp.var("DL_R")))),
                    sp.if_(sp.land(sp.gt(sp.var("DL_DY"), sp.var("VP_BOT")), sp.lt(sp.var("DL_RY"), sp.var("DL_H"))), [
                        sp.pen_color(sp.item_of("FB_PAL", sp.var("DL_C1"))),
                        sp.goto_xy(sp.add(sp.var("VP_LEFT"), sp.add(sp.var("DL_X"), sp.var("DL_RX"))), sp.var("DL_DY")),
                        sp.pen_down(),
                        sp.goto_xy(sp.add(sp.var("VP_LEFT"), sp.sub(sp.add(sp.add(sp.var("DL_X"), sp.var("DL_RX")), sp.var("DL_RLEN")), 1)), sp.var("DL_DY")),
                        sp.pen_up(),
                    ]),
                    sp.change_var("DL_RX", sp.var("DL_RLEN")),
                    sp.if_(sp.lnot(sp.lt(sp.var("DL_RX"), sp.var("DL_W"))), [
                        sp.set_var("DL_RX", 0),
                        sp.change_var("DL_RY", sp.var("DL_STEP")),
                    ]),
                ]),
            ]),
        ]),
    ])

    # gfx_draw_cloud_frame(frame_str) -> exact 1:1 or STEP>1 Chromium RLE framebuffer
    # Format: '1' + WWW(3) + HHH(3) + SS(2) + (LLL(3) + CCC(3))*
    sp.fill_proc("gfx_draw_cloud_frame", [
        sp.set_var("FB_SRC", sp.arg("frame_str")),
        sp.set_var("FB_LEN", sp.length(sp.var("FB_SRC"))),
        sp.if_(sp.lt(sp.var("FB_LEN"), 15), [sp.stop_this_script()]),
        sp.set_var("FB_W", sp.add(sp.join_all(
            sp.letter_of(2, sp.var("FB_SRC")),
            sp.letter_of(3, sp.var("FB_SRC")),
            sp.letter_of(4, sp.var("FB_SRC")),
        ), 0)),
        sp.set_var("FB_H", sp.add(sp.join_all(
            sp.letter_of(5, sp.var("FB_SRC")),
            sp.letter_of(6, sp.var("FB_SRC")),
            sp.letter_of(7, sp.var("FB_SRC")),
        ), 0)),
        sp.set_var("FB_STEP", sp.add(sp.join_all(
            sp.letter_of(8, sp.var("FB_SRC")),
            sp.letter_of(9, sp.var("FB_SRC")),
        ), 0)),
        sp.if_(sp.lt(sp.var("FB_STEP"), 1), [sp.set_var("FB_STEP", 1)]),
        sp.set_var("FB_HALF", sp.floor(sp.div(sp.sub(sp.var("FB_STEP"), 1), 2))),
        sp.pen_up(),
        sp.pen_size(sp.var("FB_STEP")),
        sp.set_var("FB_POS", 10),
        sp.set_var("FB_X", 0),
        sp.set_var("FB_Y", 0),
        sp.repeat_until(sp.lor(sp.gt(sp.add(sp.var("FB_POS"), 5), sp.var("FB_LEN")), sp.lnot(sp.lt(sp.var("FB_Y"), sp.var("FB_H")))), [
            sp.set_var("FB_RUN", sp.add(sp.join_all(
                sp.letter_of(sp.var("FB_POS"), sp.var("FB_SRC")),
                sp.letter_of(sp.add(sp.var("FB_POS"), 1), sp.var("FB_SRC")),
                sp.letter_of(sp.add(sp.var("FB_POS"), 2), sp.var("FB_SRC")),
            ), 0)),
            sp.set_var("FB_CIDX", sp.add(sp.join_all(
                sp.letter_of(sp.add(sp.var("FB_POS"), 3), sp.var("FB_SRC")),
                sp.letter_of(sp.add(sp.var("FB_POS"), 4), sp.var("FB_SRC")),
                sp.letter_of(sp.add(sp.var("FB_POS"), 5), sp.var("FB_SRC")),
            ), 0)),
            sp.set_var("FB_DRAW_Y", sp.sub(sp.sub(sp.var("VP_TOP"), sp.var("FB_Y")), sp.var("FB_HALF"))),
            sp.if_(sp.gt(sp.var("FB_DRAW_Y"), sp.sub(sp.var("VP_BOT"), 1)), [
                sp.pen_color(sp.item_of("FB_PAL", sp.var("FB_CIDX"))),
                sp.goto_xy(sp.add(sp.var("VP_LEFT"), sp.add(sp.var("FB_X"), sp.var("FB_HALF"))), sp.var("FB_DRAW_Y")),
                sp.pen_down(),
                sp.goto_xy(sp.add(sp.var("VP_LEFT"), sp.sub(sp.add(sp.var("FB_X"), sp.var("FB_RUN")), sp.add(1, sp.var("FB_HALF")))), sp.var("FB_DRAW_Y")),
                sp.pen_up(),
            ]),
            sp.change_var("FB_X", sp.var("FB_RUN")),
            sp.if_(sp.lnot(sp.lt(sp.var("FB_X"), sp.var("FB_W"))), [
                sp.set_var("FB_X", 0),
                sp.change_var("FB_Y", sp.var("FB_STEP")),
            ]),
            sp.change_var("FB_POS", 6),
        ]),
    ])

    # gfx_draw_local_fb() -> scrollable MHTML_FB1 scanlines + clickable link hitboxes
    sp.fill_proc("gfx_draw_local_fb", [
        sp.list_delete_all("HIT_X1"),
        sp.list_delete_all("HIT_Y1"),
        sp.list_delete_all("HIT_X2"),
        sp.list_delete_all("HIT_Y2"),
        sp.list_delete_all("HIT_TYPE"),
        sp.list_delete_all("HIT_DATA"),
        sp.pen_up(),
        sp.pen_size(1),
        sp.set_var("FB_START_Y", sp.add(sp.round(sp.var("SCROLL_Y")), 1)),
        sp.set_var("FB_END_Y", sp.add(sp.var("FB_START_Y"), sp.sub(sp.var("VP_TOP"), sp.var("VP_BOT")))),
        sp.if_(sp.gt(sp.var("FB_END_Y"), sp.list_len("FB_ROWS")), [
            sp.set_var("FB_END_Y", sp.list_len("FB_ROWS")),
        ]),
        sp.set_var("FB_RI", sp.var("FB_START_Y")),
        sp.set_var("FB_DRAW_Y", sp.var("VP_TOP")),
        sp.repeat_until(sp.gt(sp.var("FB_RI"), sp.var("FB_END_Y")), [
            sp.set_var("FB_ROW_STR", sp.item_of("FB_ROWS", sp.var("FB_RI"))),
            sp.set_var("FB_ROW_L", sp.length(sp.var("FB_ROW_STR"))),
            sp.set_var("FB_ROW_P", 1),
            sp.set_var("FB_X", 0),
            sp.repeat_until(sp.gt(sp.add(sp.var("FB_ROW_P"), 5), sp.var("FB_ROW_L")), [
                sp.set_var("FB_RUN", sp.add(sp.join_all(
                    sp.letter_of(sp.var("FB_ROW_P"), sp.var("FB_ROW_STR")),
                    sp.letter_of(sp.add(sp.var("FB_ROW_P"), 1), sp.var("FB_ROW_STR")),
                    sp.letter_of(sp.add(sp.var("FB_ROW_P"), 2), sp.var("FB_ROW_STR")),
                ), 0)),
                sp.set_var("FB_CIDX", sp.add(sp.join_all(
                    sp.letter_of(sp.add(sp.var("FB_ROW_P"), 3), sp.var("FB_ROW_STR")),
                    sp.letter_of(sp.add(sp.var("FB_ROW_P"), 4), sp.var("FB_ROW_STR")),
                    sp.letter_of(sp.add(sp.var("FB_ROW_P"), 5), sp.var("FB_ROW_STR")),
                ), 0)),
                sp.pen_color(sp.item_of("FB_PAL", sp.var("FB_CIDX"))),
                sp.goto_xy(sp.add(sp.var("VP_LEFT"), sp.var("FB_X")), sp.var("FB_DRAW_Y")),
                sp.pen_down(),
                sp.goto_xy(sp.add(sp.var("VP_LEFT"), sp.sub(sp.add(sp.var("FB_X"), sp.var("FB_RUN")), 1)), sp.var("FB_DRAW_Y")),
                sp.pen_up(),
                sp.change_var("FB_X", sp.var("FB_RUN")),
                sp.change_var("FB_ROW_P", 6),
            ]),
            sp.change_var("FB_RI", 1),
            sp.change_var("FB_DRAW_Y", -1),
        ]),
        # Register scrolled link hitboxes inside [VP_BOT, VP_TOP]
        sp.set_var("FB_LI", 1),
        sp.repeat(sp.list_len("FB_LHREF"), [
            sp.set_var("FB_LY1V", sp.sub(sp.var("VP_TOP"), sp.sub(sp.item_of("FB_LY1", sp.var("FB_LI")), sp.var("SCROLL_Y")))),
            sp.set_var("FB_LY2V", sp.sub(sp.var("VP_TOP"), sp.sub(sp.item_of("FB_LY2", sp.var("FB_LI")), sp.var("SCROLL_Y")))),
            sp.if_(sp.land(sp.gt(sp.var("FB_LY1V"), sp.var("VP_BOT")), sp.lt(sp.var("FB_LY2V"), sp.var("VP_TOP"))), [
                sp.list_add("HIT_X1", sp.add(sp.var("VP_LEFT"), sp.item_of("FB_LX1", sp.var("FB_LI")))),
                sp.list_add("HIT_Y1", sp.var("FB_LY1V")),
                sp.list_add("HIT_X2", sp.add(sp.var("VP_LEFT"), sp.item_of("FB_LX2", sp.var("FB_LI")))),
                sp.list_add("HIT_Y2", sp.var("FB_LY2V")),
                sp.list_add("HIT_TYPE", "link"),
                sp.list_add("HIT_DATA", sp.item_of("FB_LHREF", sp.var("FB_LI"))),
            ]),
            sp.change_var("FB_LI", 1),
        ]),
        sp.set_var("DOC_SCROLL_MAX", sp.sub(sp.list_len("FB_ROWS"), sp.sub(sp.var("VP_TOP"), sp.var("VP_BOT")))),
        sp.if_(sp.lt(sp.var("DOC_SCROLL_MAX"), 0), [sp.set_var("DOC_SCROLL_MAX", 0)]),
        sp.if_(sp.lt(sp.var("SCROLL_Y"), 0), [sp.set_var("SCROLL_Y", 0)]),
        sp.if_(sp.gt(sp.var("SCROLL_Y"), sp.var("DOC_SCROLL_MAX")), [sp.set_var("SCROLL_Y", sp.var("DOC_SCROLL_MAX"))]),
    ])
