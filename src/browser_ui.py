#!/usr/bin/env python3
"""
Chrome-like Modern Multi-Tab UI, Navigation, Bookmarks, History, Theme,
and DevTools Console/REPL in Official Scratch 3.0.
"""
from __future__ import annotations

from builtin_sites import BUILTIN_SITES
from sb3_builder import TargetBuilder


def build_browser_ui(sp: TargetBuilder) -> None:
    st = sp.project.stage

    # Preloaded sites lists
    st.add_list("SITE_URLS", [u for u, _, _ in BUILTIN_SITES])
    st.add_list("SITE_TITLES", [t for _, t, _ in BUILTIN_SITES])
    st.add_list("SITE_HTML", [h for _, _, h in BUILTIN_SITES])

    # Multi-tab state (up to 6 tabs)
    st.add_list("TAB_URLS", ["chrome://newtab"])
    st.add_list("TAB_TITLES", ["新しいタブ"])
    st.add_list("TAB_SCROLL", [0])

    # Navigation history
    st.add_list("HIST_URLS", ["chrome://newtab"])

    # Bookmarks bar (synced with Firebase Cloud Firestore when connected)
    st.add_list("BM_URLS", [
        "chrome://newtab",
        "https://www.yahoo.co.jp/",
        "https://www.google.com/",
        "https://formslab.scratch.jp",
        "https://jslab.scratch.jp",
        "https://css3.scratch.jp",
        "chrome://paste",
        "chrome://settings",
    ])
    st.add_list("BM_TITLES", [
        "ホーム", "Yahoo!", "Google", "フォーム", "JSラボ", "CSS3", "HTML貼付", "設定",
    ])

    # Exact 10 Cloud variables (Official scratch.mit.edu max cap = 10, max 256 digits each)
    # Mode 1 (☁ PING=1): Local WS unlimited-length (ws://127.0.0.1:8766)
    # Mode 2 (☁ PING=2): scratchattach 256-digit safe burst mode (scratch.mit.edu & TurboWarp)
    st.add_cloud_var("☁ PING", 0)
    st.add_cloud_var("☁ REQ", 0)
    st.add_cloud_var("☁ REQ_SEQ", 0)
    st.add_cloud_var("☁ ACK", 0)
    st.add_cloud_var("☁ SEQ", 0)
    st.add_cloud_var("☁ PAL", 0)
    st.add_cloud_var("☁ META", 0)
    st.add_cloud_var("☁ FRAME", 0)
    st.add_cloud_var("☁ C4", 0)
    st.add_cloud_var("☁ C5", 0)
    st.add_list("CHAR_MAP", [])
    st.add_list("CLD_TX_REQ", [])
    st.add_list("CLD_TX_SEQ", [])

    # MHTML upload list + hidden monitor over viewport
    st.add_list("MHTML_IMPORT", [])
    sp.project.add_list_monitor("MHTML_IMPORT", x=24, y=86, width=432, height=190, visible=False)

    # Chrome UI hitboxes (separate from page HIT_* so scrolling doesn't disturb)
    for ln in ("UI_X1", "UI_Y1", "UI_X2", "UI_Y2", "UI_ACT", "UI_ARG"):
        st.add_list(ln, [])

    # Browser state vars
    for v in (
        "ACTIVE_TAB", "HIST_IDX", "DEVTOOLS_OPEN", "DIRTY",
        "UI_I", "UI_N", "UI_TAB_W", "UI_TX", "UI_BG_STRIP", "UI_BG_BAR",
        "UI_BG_OMNI", "UI_INK", "UI_SUB", "UI_LINE", "UI_TAB_ACT",
        "UI_TAB_INACT", "CUR_URL", "LOAD_HTML", "LOAD_IDX", "MX", "MY",
        "WAS_DOWN", "HIT_I", "HIT_FOUND", "SB_H", "SB_Y", "DT_I",
        "DT_LINE", "DT_Y", "BM_I", "BM_X", "BM_LBL",
        "IMP_I", "IMP_N", "IMP_LINE", "IMP_URL", "IMP_TITLE", "IMP_HTML", "IMP_PFX", "IMP_P", "IMP_L", "IMP_BUF",
        "DEC_I", "DEC_L", "DEC_CH", "DEC_NX", "DEC_OUT",
        "CLD_LAST", "CLD_I", "CLD_L", "CLD_IDX", "CLD_OUT", "CLD_CH",
        "CLD_REQ_SEQ", "CLD_PROMPT", "CLD_LINE_NO", "CLD_BUF", "CLD_TABS",
        "CLD_TX_TIME", "CLD_TX_PART", "CLD_TX_TOT", "CLD_TX_SLICE", "CLD_TX_P", "CLD_TX_END",
        "CLD_ACC", "CLD_EXPECT_FID", "CLD_EXPECT_IDX", "CLD_FID", "CLD_KIND",
        "CLD_BIDX", "CLD_BTOT", "CLD_CHUNK", "CLD_CP", "CLD_CL",
        "CLD_PAL_L", "CLD_META_L", "CLD_HDR_P", "CLD_SUB",
        "CLD_FRAME_BUF", "CLD_DL_BUF",
        "RENDER_MODE", "FB_MOD_STR", "FB_MOD_P", "FB_MOD_L", "FB_MOD_C",
        "ACT_NI", "ACT_TYPE",
        "SB_DRAG", "SB_PCT", "SB_TRACK_TOP", "SB_TRACK_H", "SB_POS_PCT",
        "NAV_RAW", "NAV_NORM", "NAV_IS_URL", "NAV_URL_OUT",
        "SEARCH_ENGINE",
        "CLD_LOADING", "CLD_LOAD_T", "CLD_LOAD_ANIM", "CLD_LOAD_MSG", "CLD_LOAD_LAST",
        "CLD_HELLO_T", "CLD_HELLO_N",
        "BM_DEL_I", "BM_SYNC_P", "BM_SYNC_L", "BM_SYNC_T", "BM_SYNC_U", "BM_SYNC_MODE",
        "SRCH_I", "SRCH_HITS", "SRCH_Q", "SRCH_M", "SRCH_TMP",
        "CUSTOM_HTML", "RAW_TRIM", "RAW_I", "RAW_L",
        "FS_P", "FS_L", "FS_URL", "FS_ID", "FS_VAL", "FS_NI",
        "FRM_NI", "FRM_CUR", "FRM_ROOT", "FRM_QS", "FRM_ACT", "FRM_NM", "FRM_V",
        "FRM_TY", "FRM_IN", "FRM_RAD_N", "FRM_SEL_OPTS", "FRM_SEL_I", "FRM_SEL_BUF",
        "FRM_SEL_CNT", "FRM_SEL_PICK", "FRM_NUM", "FRM_MIN", "FRM_MAX", "FRM_STEP",
        "FRM_PCT", "FRM_OC", "FRM_HIT_TY",
    ):
        st.add_var(v, 0)

    for name, params in [
        ("ui_add_hit", ["x1", "y1", "x2", "y2", "act", "arg"]),
        ("ui_theme_colors", []),
        ("browser_build_internal", ["url"]),
        ("mhtml_unescape", ["s"]),
        ("browser_import_mhtml", []),
        ("cloud_encode_req", ["url"]),
        ("cloud_pump_tx", []),
        ("cloud_send_cmd", ["cmd"]),
        ("cloud_decode_res", ["digits"]),
        ("cloud_parse_meta", ["meta_digits"]),
        ("cloud_check_prompt", []),
        ("cloud_slice", ["s", "start_pos", "length"]),
        ("cloud_append_chunk", ["chunk"]),
        ("cloud_apply_burst", []),
        ("cloud_apply_update", []),
        ("browser_load_url", ["url", "push_hist"]),
        ("browser_load_raw_html", ["html_str"]),
        ("browser_paste_html", []),
        ("browser_navigate_input", ["q"]),
        ("browser_prompt_omni", []),
        ("browser_scroll_by", ["local_dy", "cloud_dy"]),
        ("browser_new_tab", ["url"]),
        ("browser_close_tab", ["idx"]),
        ("browser_switch_tab", ["idx"]),
        ("browser_draw_chrome", []),
        ("browser_draw_loading_bar", []),
        ("browser_draw_devtools", []),
        ("browser_redraw", []),
        ("browser_handle_click", ["mx", "my"]),
        ("browser_init", []),
    ]:
        sp.declare_proc(name, params, warp=True)

    # ui_add_hit
    sp.fill_proc("ui_add_hit", [
        sp.list_add("UI_X1", sp.arg("x1")),
        sp.list_add("UI_Y1", sp.arg("y1")),
        sp.list_add("UI_X2", sp.arg("x2")),
        sp.list_add("UI_Y2", sp.arg("y2")),
        sp.list_add("UI_ACT", sp.arg("act")),
        sp.list_add("UI_ARG", sp.arg("arg")),
    ])

    # ui_theme_colors()
    sp.fill_proc("ui_theme_colors", [
        sp.if_else(sp.eq(sp.var("DARK_MODE"), 1), [
            sp.set_var("UI_BG_STRIP", "#202124"),
            sp.set_var("UI_BG_BAR", "#35363a"),
            sp.set_var("UI_BG_OMNI", "#202124"),
            sp.set_var("UI_TAB_ACT", "#35363a"),
            sp.set_var("UI_TAB_INACT", "#292a2d"),
            sp.set_var("UI_INK", "#e8eaed"),
            sp.set_var("UI_SUB", "#9aa0a6"),
            sp.set_var("UI_LINE", "#4a4d52"),
        ], [
            sp.set_var("UI_BG_STRIP", "#dee1e6"),
            sp.set_var("UI_BG_BAR", "#ffffff"),
            sp.set_var("UI_BG_OMNI", "#f1f3f4"),
            sp.set_var("UI_TAB_ACT", "#ffffff"),
            sp.set_var("UI_TAB_INACT", "#d2d5db"),
            sp.set_var("UI_INK", "#202124"),
            sp.set_var("UI_SUB", "#5f6368"),
            sp.set_var("UI_LINE", "#dadce0"),
        ]),
    ])

    # browser_build_internal(url) -> LOAD_HTML (Settings, Firebase Bookmarks, History, MHTML, Offline Guide)
    sp.fill_proc("browser_build_internal", [
        sp.set_var("LOAD_HTML", "<html><head><title>404</title></head><body><h1>ページが見つかりません</h1><p>URLを確認してください。</p><a href=\"chrome://newtab\">新しいタブへ戻る</a></body></html>"),
        sp.if_(sp.eq(sp.arg("url"), "chrome://bookmarks"), [
            sp.set_var("LOAD_HTML", "<html><head><title>ブックマーク</title><style>body{background:#f8fbff;color:#202124;padding:8px;}h1{font-size:16px;color:#0b57d0;margin:4px 0;}.bar{display:flex;gap:6px;margin:6px 0;}.item{background:#ffffff;border:1px solid #d8e0ed;border-radius:8px;padding:6px;margin:4px 0;}</style></head><body><h1>★ ブックマーク管理 (Firebase同期)</h1><div class=\"bar\"><button onclick=\"bm_add_prompt\">★ URLを追加</button><button onclick=\"bm_sync\">🔄 Firebase同期</button><a href=\"chrome://settings\">⚙ 設定へ</a></div>"),
            sp.set_var("BM_I", 1),
            sp.repeat(sp.list_len("BM_URLS"), [
                sp.set_var("LOAD_HTML", sp.join_all(
                    sp.var("LOAD_HTML"),
                    "<div class=\"item\"><a href=\"",
                    sp.item_of("BM_URLS", sp.var("BM_I")),
                    "\">",
                    sp.item_of("BM_TITLES", sp.var("BM_I")),
                    "</a> <button onclick=\"bm_del:",
                    sp.var("BM_I"),
                    "\">🗑 削除</button></div>",
                )),
                sp.change_var("BM_I", 1),
            ]),
            sp.set_var("LOAD_HTML", sp.join(sp.var("LOAD_HTML"), "</body></html>")),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.eq(sp.arg("url"), "chrome://history"), [
            sp.set_var("LOAD_HTML", "<html><head><title>履歴</title></head><body><h1>閲覧履歴</h1>"),
            sp.set_var("BM_I", 1),
            sp.repeat(sp.list_len("HIST_URLS"), [
                sp.set_var("LOAD_HTML", sp.join_all(
                    sp.var("LOAD_HTML"),
                    "<div><a href=\"",
                    sp.item_of("HIST_URLS", sp.var("BM_I")),
                    "\">",
                    sp.item_of("HIST_URLS", sp.var("BM_I")),
                    "</a></div>",
                )),
                sp.change_var("BM_I", 1),
            ]),
            sp.set_var("LOAD_HTML", sp.join(sp.var("LOAD_HTML"), "</body></html>")),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.eq(sp.arg("url"), "chrome://settings"), [
            sp.if_else(sp.eq(sp.var("SEARCH_ENGINE"), "yahoo"), [
                sp.set_var("SRCH_TMP", "<div style=\"background:#ffffff;border:1px solid #d8e0ed;border-radius:8px;padding:7px;margin:5px 0;\"><h2>🔍 既定の検索エンジン</h2><p>現在: <b>Yahoo! JAPAN 検索</b> (search.yahoo.co.jp)</p><button onclick=\"set_engine:google\">Google 検索 に切替</button><button onclick=\"set_engine:yahoo\">✓ Yahoo! JAPAN (選択中)</button></div>"),
            ], [
                sp.set_var("SRCH_TMP", "<div style=\"background:#ffffff;border:1px solid #d8e0ed;border-radius:8px;padding:7px;margin:5px 0;\"><h2>🔍 既定の検索エンジン</h2><p>現在: <b>Google 検索</b> (google.com/search)</p><button onclick=\"set_engine:google\">✓ Google 検索 (選択中)</button><button onclick=\"set_engine:yahoo\">Yahoo! JAPAN に切替</button></div>"),
            ]),
            sp.set_var("LOAD_HTML", sp.join_all(
                "<html><head><title>設定</title><style>body{background:#f5f7fb;color:#202124;padding:8px;}h1{font-size:16px;color:#0b57d0;margin:4px 0;}h2{font-size:12px;color:#1f2430;margin:3px 0;}.card{background:#ffffff;border:1px solid #d8e0ed;border-radius:8px;padding:7px;margin:5px 0;}</style></head><body><h1>⚙ ScratchChrome 4.0 設定</h1>",
                sp.var("SRCH_TMP"),
                "<div class=\"card\"><h2>🎨 表示・ブックマーク・システム</h2><button onclick=\"toggle_theme\">☀ テーマ切替 (ライト/ダーク)</button><button onclick=\"bm_sync\">🔄 Firebaseブックマーク同期</button><p>エンジン: Retina日本語フォント + HD画像 + ES2026 JS + Real Chromium V8</p></div>",
                "<div class=\"card\"><a href=\"chrome://bookmarks\">★ ブックマーク管理</a> <a href=\"chrome://history\">閲覧履歴</a> <a href=\"chrome://mhtml\">MHTML読込</a> <a href=\"https://jslab.scratch.jp\">⚡ ES2026 JSラボ</a></div></body></html>",
            )),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.eq(sp.arg("url"), "chrome://mhtml"), [
            sp.set_var("LOAD_HTML", "<html><head><title>MHTML読込</title></head><body><h1>MHTML リスト読込</h1><p>1. mhtml_converter.html で .mhtml / URL を _scratch.txt に変換</p><p>2. 下の「リストを表示」を押し、MHTML_IMPORT を右クリック→インポート</p><p>3. 「リストから描画」を押すとスクロール対応で描画します</p><button onclick=\"mhtml_show\">リストを表示 (インポート用)</button><button onclick=\"mhtml_load\">リストから描画</button><button onclick=\"mhtml_clear\">リストをクリア</button></body></html>"),
            sp.stop_this_script(),
        ]),
        # Clean offline notice (pseudo built-in search engine removed in v4.0)
        sp.set_var("SRCH_Q", sp.arg("url")),
        sp.set_var("LOAD_HTML", sp.join_all(
            "<html><head><title>外部サイト接続待機</title></head><body><h1>🌐 外部サイト接続待機中 (PING=0)</h1><p>要求URL: ",
            sp.var("SRCH_Q"),
            "</p><p>検索エンジン設定: ",
            sp.var("SEARCH_ENGINE"),
            "</p><p>外部サイトや本物のGoogle/Yahoo!検索を開くには、ScratchChromeサーバー接続が必要です。</p><button onclick=\"browser_omni\">🔍 URL・検索語を再入力</button><a href=\"chrome://settings\">⚙ 検索エンジン設定</a><a href=\"chrome://bookmarks\">★ ブックマーク</a><a href=\"chrome://newtab\">新しいタブへ戻る</a></body></html>",
        )),
    ])

    # browser_load_raw_html(html_str) -> renders pasted single-file HTML immediately
    sp.fill_proc("browser_load_raw_html", [
        sp.set_var("CUSTOM_HTML", sp.arg("html_str")),
        sp.if_else(sp.eq(sp.var("☁ PING"), 1), [
            # Local WS /play unlimited-length mode -> send straight to Real Chromium
            sp.call_proc("cloud_encode_req", [sp.join("HTML:", sp.var("CUSTOM_HTML"))]),
            sp.set_var("☁ REQ", sp.var("CLD_OUT")),
            sp.change_var("CLD_REQ_SEQ", 1),
            sp.set_var("☁ REQ_SEQ", sp.var("CLD_REQ_SEQ")),
        ], [
            # Offline (PING=0) or scratchattach 256-digit mode (PING=2) -> instant built-in HTML5/CSS3/JS render
            sp.set_var("RENDER_MODE", "dom"),
            sp.set_var("SCROLL_Y", 0),
            sp.call_proc("dom_parse_html", [sp.var("CUSTOM_HTML")]),
            sp.call_proc("js_run_page_scripts", []),
            sp.if_(sp.lor(sp.eq(sp.var("PAGE_TITLE"), ""), sp.eq(sp.var("PAGE_TITLE"), "無題")), [
                sp.set_var("PAGE_TITLE", "カスタムHTML"),
            ]),
            sp.list_replace("TAB_URLS", sp.var("ACTIVE_TAB"), "local://custom.html"),
            sp.list_replace("TAB_TITLES", sp.var("ACTIVE_TAB"), sp.var("PAGE_TITLE")),
            sp.list_replace("TAB_SCROLL", sp.var("ACTIVE_TAB"), 0),
            sp.list_add("HIST_URLS", "local://custom.html"),
            sp.set_var("HIST_IDX", sp.list_len("HIST_URLS")),
            sp.call_proc("js_console_log", ["INFO", sp.join("統合型HTMLを描画しました: ", sp.var("PAGE_TITLE"))]),
            sp.set_var("DIRTY", 1),
        ]),
    ])

    # browser_paste_html() -> 1-click prompt for Ctrl+V single-file HTML
    sp.fill_proc("browser_paste_html", [
        sp.ask_and_wait("統合型HTML (<!DOCTYPE html> / <style> / <script> 込み) を Ctrl+V で貼り付け:"),
        sp.if_(sp.gt(sp.length(sp.answer()), 0), [
            sp.call_proc("browser_load_raw_html", [sp.answer()]),
        ]),
    ])

    # browser_navigate_input(q) -> smart aliases, direct HTML paste, wakeup cloud NAV, offline fallback
    sp.fill_proc("browser_navigate_input", [
        sp.set_var("NAV_RAW", sp.arg("q")),
        sp.if_(sp.lt(sp.length(sp.var("NAV_RAW")), 1), [sp.stop_this_script()]),
        # Direct paste shortcut: chrome://paste or paste
        sp.if_(sp.lor(sp.eq(sp.var("NAV_RAW"), "chrome://paste"), sp.eq(sp.var("NAV_RAW"), "paste")), [
            sp.call_proc("browser_paste_html", []),
            sp.stop_this_script(),
        ]),
        # Trim leading whitespace to detect direct pasted HTML (<...)
        sp.set_var("RAW_L", sp.length(sp.var("NAV_RAW"))),
        sp.set_var("RAW_I", 1),
        sp.repeat_until(sp.lor(sp.gt(sp.var("RAW_I"), sp.var("RAW_L")), sp.lnot(sp.contains(" \t\r\n", sp.letter_of(sp.var("RAW_I"), sp.var("NAV_RAW"))))), [
            sp.change_var("RAW_I", 1),
        ]),
        sp.if_(sp.eq(sp.letter_of(sp.var("RAW_I"), sp.var("NAV_RAW")), "<"), [
            sp.set_var("RAW_TRIM", ""),
            sp.repeat_until(sp.gt(sp.var("RAW_I"), sp.var("RAW_L")), [
                sp.set_var("RAW_TRIM", sp.join(sp.var("RAW_TRIM"), sp.letter_of(sp.var("RAW_I"), sp.var("NAV_RAW")))),
                sp.change_var("RAW_I", 1),
            ]),
            sp.call_proc("browser_load_raw_html", [sp.var("RAW_TRIM")]),
            sp.stop_this_script(),
        ]),
        # Detect data:text/html,... URLs
        sp.if_(sp.contains(sp.var("NAV_RAW"), "data:text/html,"), [
            sp.set_var("RAW_TRIM", ""),
            sp.set_var("RAW_I", 16),
            sp.repeat_until(sp.gt(sp.var("RAW_I"), sp.var("RAW_L")), [
                sp.set_var("RAW_TRIM", sp.join(sp.var("RAW_TRIM"), sp.letter_of(sp.var("RAW_I"), sp.var("NAV_RAW")))),
                sp.change_var("RAW_I", 1),
            ]),
            sp.call_proc("browser_load_raw_html", [sp.var("RAW_TRIM")]),
            sp.stop_this_script(),
        ]),
        sp.set_var("NAV_NORM", sp.var("NAV_RAW")),
        sp.if_(sp.eq(sp.var("NAV_RAW"), "newtab"), [sp.set_var("NAV_NORM", "chrome://newtab")]),
        sp.if_(sp.eq(sp.var("NAV_RAW"), "mhtml"), [sp.set_var("NAV_NORM", "chrome://mhtml")]),
        sp.if_(sp.eq(sp.var("NAV_RAW"), "settings"), [sp.set_var("NAV_NORM", "chrome://settings")]),
        sp.if_(sp.eq(sp.var("NAV_RAW"), "bookmarks"), [sp.set_var("NAV_NORM", "chrome://bookmarks")]),
        sp.if_(sp.eq(sp.var("NAV_RAW"), "history"), [sp.set_var("NAV_NORM", "chrome://history")]),
        sp.if_(sp.eq(sp.var("NAV_RAW"), "editor"), [sp.set_var("NAV_NORM", "chrome://editor")]),
        sp.if_(sp.gt(sp.item_num_of("SITE_URLS", sp.join("https://", sp.var("NAV_NORM"))), 0), [
            sp.set_var("NAV_NORM", sp.join("https://", sp.var("NAV_NORM"))),
        ]),
        sp.if_else(sp.lor(
            sp.contains("|chrome://newtab|chrome://mhtml|chrome://bookmarks|chrome://history|chrome://settings|chrome://editor|", sp.join_all("|", sp.var("NAV_NORM"), "|")),
            sp.land(sp.lnot(sp.eq(sp.var("RENDER_MODE"), "fb_cloud")), sp.gt(sp.item_num_of("SITE_URLS", sp.var("NAV_NORM")), 0)),
        ), [
            sp.call_proc("browser_load_url", [sp.var("NAV_NORM"), 1]),
        ], [
            # Determine if URL vs search keyword; route keywords to configured real search engine (Google / Yahoo! JAPAN)
            sp.set_var("NAV_IS_URL", 0),
            sp.if_(sp.lor(
                sp.lor(sp.contains(sp.var("NAV_NORM"), "http://"), sp.contains(sp.var("NAV_NORM"), "https://")),
                sp.lor(sp.contains(sp.var("NAV_NORM"), "chrome://"), sp.eq(sp.join_all(sp.letter_of(1, sp.var("NAV_NORM")), sp.letter_of(2, sp.var("NAV_NORM")), sp.letter_of(3, sp.var("NAV_NORM"))), "js:")),
            ), [
                sp.set_var("NAV_IS_URL", 1),
            ]),
            sp.if_(sp.land(
                sp.contains(sp.var("NAV_NORM"), "."),
                sp.land(sp.lnot(sp.contains(sp.var("NAV_NORM"), " ")), sp.lnot(sp.contains(sp.var("NAV_NORM"), "　"))),
            ), [
                sp.set_var("NAV_IS_URL", 1),
            ]),
            sp.if_else(sp.eq(sp.var("NAV_IS_URL"), 1), [
                sp.set_var("NAV_URL_OUT", sp.var("NAV_NORM")),
            ], [
                sp.if_else(sp.eq(sp.var("SEARCH_ENGINE"), "yahoo"), [
                    sp.set_var("NAV_URL_OUT", sp.join("https://search.yahoo.co.jp/search?p=", sp.var("NAV_RAW"))),
                ], [
                    sp.set_var("NAV_URL_OUT", sp.join("https://www.google.com/search?hl=ja&q=", sp.var("NAV_RAW"))),
                ]),
            ]),
            sp.if_else(sp.eq(sp.var("☁ PING"), 0), [
                sp.call_proc("browser_load_url", [sp.var("NAV_URL_OUT"), 1]),
            ], [
                sp.call_proc("cloud_send_cmd", [sp.join("NAV:", sp.var("NAV_URL_OUT"))]),
                sp.if_(sp.eq(sp.var("☁ PING"), 2), [
                    sp.call_proc("js_console_log", ["INFO", sp.join("取得中: ", sp.var("NAV_URL_OUT"))]),
                ]),
            ]),
        ]),
    ])

    # browser_prompt_omni() -> asks for URL/keyword/js:
    sp.fill_proc("browser_prompt_omni", [
        sp.ask_and_wait("URL / 検索語 / js:... を入力:"),
        sp.if_(sp.gt(sp.length(sp.answer()), 0), [
            sp.call_proc("browser_navigate_input", [sp.answer()]),
        ]),
    ])

    # browser_scroll_by(local_dy, cloud_dy) -> unified scroll handler for keys & scrollbar buttons
    sp.fill_proc("browser_scroll_by", [
        sp.if_else(sp.lor(sp.eq(sp.var("RENDER_MODE"), "fb_cloud"), sp.eq(sp.var("RENDER_MODE"), "dl_cloud")), [
            sp.call_proc("cloud_send_cmd", [sp.join("SCROLL:", sp.arg("cloud_dy"))]),
        ], [
            sp.change_var("SCROLL_Y", sp.arg("local_dy")),
            sp.if_(sp.lt(sp.var("SCROLL_Y"), 0), [
                sp.set_var("SCROLL_Y", 0),
            ]),
            sp.if_(sp.gt(sp.var("SCROLL_Y"), sp.var("DOC_SCROLL_MAX")), [
                sp.set_var("SCROLL_Y", sp.var("DOC_SCROLL_MAX")),
            ]),
            sp.set_var("DIRTY", 1),
        ]),
    ])

    # mhtml_unescape(s) -> DEC_OUT (decodes MHTML_V2 PapaParse-safe escapes)
    sp.fill_proc("mhtml_unescape", [
        sp.set_var("DEC_OUT", ""),
        sp.set_var("DEC_I", 1),
        sp.set_var("DEC_L", sp.length(sp.arg("s"))),
        sp.repeat_until(sp.gt(sp.var("DEC_I"), sp.var("DEC_L")), [
            sp.set_var("DEC_CH", sp.letter_of(sp.var("DEC_I"), sp.arg("s"))),
            sp.if_else(sp.eq(sp.var("DEC_CH"), "~"), [
                sp.set_var("DEC_NX", sp.letter_of(sp.add(sp.var("DEC_I"), 1), sp.arg("s"))),
                sp.if_else(sp.eq(sp.var("DEC_NX"), "~"), [sp.set_var("DEC_OUT", sp.join(sp.var("DEC_OUT"), "~"))], [
                    sp.if_else(sp.eq(sp.var("DEC_NX"), "c"), [sp.set_var("DEC_OUT", sp.join(sp.var("DEC_OUT"), ","))], [
                        sp.if_else(sp.eq(sp.var("DEC_NX"), "s"), [sp.set_var("DEC_OUT", sp.join(sp.var("DEC_OUT"), ";"))], [
                            sp.if_else(sp.eq(sp.var("DEC_NX"), "q"), [sp.set_var("DEC_OUT", sp.join(sp.var("DEC_OUT"), "\""))], [
                                sp.if_else(sp.eq(sp.var("DEC_NX"), "a"), [sp.set_var("DEC_OUT", sp.join(sp.var("DEC_OUT"), "'"))], [
                                    sp.if_else(sp.eq(sp.var("DEC_NX"), "p"), [sp.set_var("DEC_OUT", sp.join(sp.var("DEC_OUT"), "|"))], [
                                        sp.set_var("DEC_OUT", sp.join(sp.var("DEC_OUT"), sp.var("DEC_NX"))),
                                    ]),
                                ]),
                            ]),
                        ]),
                    ]),
                ]),
                sp.change_var("DEC_I", 2),
            ], [
                sp.set_var("DEC_OUT", sp.join(sp.var("DEC_OUT"), sp.var("DEC_CH"))),
                sp.change_var("DEC_I", 1),
            ]),
        ]),
    ])

    # cloud_encode_req(url) -> case-sensitive O(1) costume-number encoding into CLD_OUT (<= 241 digits for <= 60 chars)
    # Costumes 1..7 are image assets; costumes 8..(7+len(CHAR_MAP)) are g_<CHAR_MAP[i]> in exact sorted order.
    sp.fill_proc("cloud_encode_req", [
        sp.set_var("CLD_OUT", "1"),
        sp.set_var("CLD_I", 1),
        sp.set_var("CLD_L", sp.length(sp.arg("url"))),
        sp.repeat(sp.var("CLD_L"), [
            sp.set_var("CLD_CH", sp.letter_of(sp.var("CLD_I"), sp.arg("url"))),
            sp.switch_costume("g_unknown"),
            sp.switch_costume(sp.join("g_", sp.var("CLD_CH"))),
            sp.set_var("CLD_IDX", sp.sub(sp.costume_number(), 7)),
            sp.if_(sp.lor(sp.lt(sp.var("CLD_IDX"), 1), sp.gt(sp.var("CLD_IDX"), sp.list_len("CHAR_MAP"))), [
                sp.set_var("CLD_IDX", 1),
            ]),
            sp.if_(sp.lt(sp.var("CLD_IDX"), 10), [sp.set_var("CLD_IDX", sp.join("0", sp.var("CLD_IDX")))]),
            sp.if_(sp.lt(sp.var("CLD_IDX"), 100), [sp.set_var("CLD_IDX", sp.join("0", sp.var("CLD_IDX")))]),
            sp.if_(sp.lt(sp.var("CLD_IDX"), 1000), [sp.set_var("CLD_IDX", sp.join("0", sp.var("CLD_IDX")))]),
            sp.set_var("CLD_OUT", sp.join(sp.var("CLD_OUT"), sp.var("CLD_IDX"))),
            sp.change_var("CLD_I", 1),
        ]),
        sp.switch_costume("px"),
    ])

    # cloud_slice(s, start_pos, length) -> CLD_SUB
    sp.fill_proc("cloud_slice", [
        sp.set_var("CLD_SUB", ""),
        sp.set_var("CLD_CP", sp.arg("start_pos")),
        sp.set_var("CLD_CL", sp.length(sp.arg("s"))),
        sp.if_(sp.gt(sp.add(sp.arg("start_pos"), sp.sub(sp.arg("length"), 1)), sp.var("CLD_CL")), [
            sp.set_var("CLD_TX_END", sp.var("CLD_CL")),
        ]),
        sp.if_(sp.lnot(sp.gt(sp.add(sp.arg("start_pos"), sp.sub(sp.arg("length"), 1)), sp.var("CLD_CL"))), [
            sp.set_var("CLD_TX_END", sp.add(sp.arg("start_pos"), sp.sub(sp.arg("length"), 1))),
        ]),
        sp.repeat_until(sp.gt(sp.var("CLD_CP"), sp.var("CLD_TX_END")), [
            sp.set_var("CLD_SUB", sp.join(sp.var("CLD_SUB"), sp.letter_of(sp.var("CLD_CP"), sp.arg("s")))),
            sp.change_var("CLD_CP", 1),
        ]),
    ])

    # cloud_pump_tx() -> sends queued 241-digit command packets respecting scratch.mit.edu ACK/pacing
    sp.fill_proc("cloud_pump_tx", [
        sp.if_(sp.gt(sp.list_len("CLD_TX_REQ"), 0), [
            sp.if_(sp.lor(
                sp.lor(sp.eq(sp.var("CLD_TX_TIME"), 0), sp.eq(sp.var("☁ PING"), 1)),
                sp.lor(sp.eq(sp.var("☁ ACK"), sp.var("☁ REQ_SEQ")), sp.gt(sp.sub(sp.timer(), sp.var("CLD_TX_TIME")), 0.25)),
            ), [
                sp.set_var("☁ REQ", sp.item_of("CLD_TX_REQ", 1)),
                sp.set_var("☁ REQ_SEQ", sp.item_of("CLD_TX_SEQ", 1)),
                sp.list_delete("CLD_TX_REQ", 1),
                sp.list_delete("CLD_TX_SEQ", 1),
                sp.if_else(sp.gt(sp.list_len("CLD_TX_REQ"), 0), [
                    sp.set_var("CLD_TX_TIME", sp.timer()),
                ], [
                    sp.set_var("CLD_TX_TIME", 0),
                ]),
            ]),
        ]),
    ])

    # cloud_decode_res(digits) -> DEC_OUT (decodes 4-digit CHAR_MAP indices)
    sp.fill_proc("cloud_decode_res", [
        sp.set_var("DEC_OUT", ""),
        sp.set_var("CLD_I", 2),
        sp.set_var("CLD_L", sp.length(sp.arg("digits"))),
        sp.repeat_until(sp.gt(sp.add(sp.var("CLD_I"), 3), sp.var("CLD_L")), [
            sp.set_var("CLD_IDX", sp.add(sp.join_all(
                sp.letter_of(sp.var("CLD_I"), sp.arg("digits")),
                sp.letter_of(sp.add(sp.var("CLD_I"), 1), sp.arg("digits")),
                sp.letter_of(sp.add(sp.var("CLD_I"), 2), sp.arg("digits")),
                sp.letter_of(sp.add(sp.var("CLD_I"), 3), sp.arg("digits")),
            ), 0)),
            sp.if_else(sp.eq(sp.var("CLD_IDX"), 0), [
                sp.set_var("DEC_OUT", sp.join(sp.var("DEC_OUT"), "\n")),
            ], [
                sp.if_(sp.land(sp.gt(sp.var("CLD_IDX"), 0), sp.lnot(sp.gt(sp.var("CLD_IDX"), sp.list_len("CHAR_MAP")))), [
                    sp.set_var("DEC_OUT", sp.join(sp.var("DEC_OUT"), sp.item_of("CHAR_MAP", sp.var("CLD_IDX")))),
                ]),
            ]),
            sp.change_var("CLD_I", 4),
        ]),
    ])

    # cloud_send_cmd(cmd) -> chunks cmd into <= 60-char (<= 241-digit) packets & pumps first synchronously
    sp.fill_proc("cloud_send_cmd", [
        sp.if_(sp.lt(sp.length(sp.arg("cmd")), 1), [sp.stop_this_script()]),
        sp.set_var("CLD_REQ_SEQ", sp.add(sp.mod(sp.var("CLD_REQ_SEQ"), 8000), 1)),
        sp.set_var("CLD_TX_TOT", sp.floor(sp.div(sp.add(sp.length(sp.arg("cmd")), 59), 60))),
        sp.if_(sp.gt(sp.var("CLD_TX_TOT"), 9), [sp.set_var("CLD_TX_TOT", 9)]),
        sp.set_var("CLD_TX_PART", 1),
        sp.repeat(sp.var("CLD_TX_TOT"), [
            sp.set_var("CLD_TX_P", sp.add(1, sp.mul(sp.sub(sp.var("CLD_TX_PART"), 1), 60))),
            sp.set_var("CLD_TX_END", sp.mul(sp.var("CLD_TX_PART"), 60)),
            sp.if_(sp.gt(sp.var("CLD_TX_END"), sp.length(sp.arg("cmd"))), [
                sp.set_var("CLD_TX_END", sp.length(sp.arg("cmd"))),
            ]),
            sp.set_var("CLD_TX_SLICE", ""),
            sp.repeat_until(sp.gt(sp.var("CLD_TX_P"), sp.var("CLD_TX_END")), [
                sp.set_var("CLD_TX_SLICE", sp.join(sp.var("CLD_TX_SLICE"), sp.letter_of(sp.var("CLD_TX_P"), sp.arg("cmd")))),
                sp.change_var("CLD_TX_P", 1),
            ]),
            sp.call_proc("cloud_encode_req", [sp.var("CLD_TX_SLICE")]),
            sp.list_add("CLD_TX_REQ", sp.var("CLD_OUT")),
            sp.list_add("CLD_TX_SEQ", sp.add(sp.mul(sp.var("CLD_REQ_SEQ"), 100), sp.add(sp.mul(sp.var("CLD_TX_PART"), 10), sp.var("CLD_TX_TOT")))),
            sp.change_var("CLD_TX_PART", 1),
        ]),
        sp.call_proc("cloud_pump_tx", []),
        # Start animated loading indicator for navigation / interaction / sync commands
        sp.if_(sp.land(
            sp.gt(sp.var("☁ PING"), 0),
            sp.lor(
                sp.lor(sp.contains(sp.arg("cmd"), "NAV:"), sp.contains(sp.arg("cmd"), "CLICK:")),
                sp.lor(
                    sp.lor(sp.eq(sp.arg("cmd"), "RELOAD"), sp.lor(sp.eq(sp.arg("cmd"), "BACK"), sp.eq(sp.arg("cmd"), "FWD"))),
                    sp.lor(sp.contains(sp.arg("cmd"), "BM_"), sp.lor(sp.contains(sp.arg("cmd"), "SWITCH:"), sp.contains(sp.arg("cmd"), "NEWTAB:"))),
                ),
            ),
        ), [
            sp.set_var("CLD_LOADING", 1),
            sp.set_var("CLD_LOAD_T", sp.timer()),
            sp.set_var("CLD_LOAD_LAST", sp.timer()),
            sp.set_var("CLD_LOAD_ANIM", 0),
            sp.set_var("CLD_BIDX", 0),
            sp.set_var("CLD_BTOT", 0),
            sp.if_else(sp.contains(sp.arg("cmd"), "BM_"), [
                sp.set_var("CLD_LOAD_MSG", "Firebase同期"),
            ], [
                sp.set_var("CLD_LOAD_MSG", "通信中"),
            ]),
            sp.call_proc("browser_draw_loading_bar", []),
        ]),
    ])

    # cloud_parse_meta(meta_digits) -> updates tabs, CUR_URL, CLD_PROMPT, JS_CONSOLE
    sp.fill_proc("cloud_parse_meta", [
        sp.call_proc("cloud_decode_res", [sp.arg("meta_digits")]),
        sp.set_var("FB_MOD_STR", sp.var("DEC_OUT")),
        sp.set_var("FB_MOD_L", sp.length(sp.var("FB_MOD_STR"))),
        sp.if_(sp.gt(sp.var("FB_MOD_L"), 0), [
            sp.list_delete_all("TAB_URLS"),
            sp.list_delete_all("TAB_TITLES"),
            sp.list_delete_all("TAB_SCROLL"),
            sp.list_delete_all("JS_CONSOLE"),
            sp.set_var("CLD_LINE_NO", 1),
            sp.set_var("CLD_BUF", ""),
            sp.set_var("FB_MOD_P", 1),
            sp.set_var("CLD_PROMPT", ""),
            sp.set_var("CUR_URL", ""),
            sp.set_var("CLD_TABS", 1),
            sp.repeat_until(sp.gt(sp.var("FB_MOD_P"), sp.add(sp.var("FB_MOD_L"), 1)), [
                sp.set_var("FB_MOD_C", sp.letter_of(sp.var("FB_MOD_P"), sp.var("FB_MOD_STR"))),
                sp.if_else(sp.lor(sp.eq(sp.var("FB_MOD_C"), "\n"), sp.gt(sp.var("FB_MOD_P"), sp.var("FB_MOD_L"))), [
                    sp.if_(sp.eq(sp.var("CLD_LINE_NO"), 1), [sp.set_var("ACTIVE_TAB", sp.add(sp.var("CLD_BUF"), 0))]),
                    sp.if_(sp.eq(sp.var("CLD_LINE_NO"), 2), [sp.set_var("CLD_TABS", sp.add(sp.var("CLD_BUF"), 0))]),
                    sp.if_(sp.eq(sp.var("CLD_LINE_NO"), 3), [sp.set_var("CUR_URL", sp.var("CLD_BUF"))]),
                    sp.if_(sp.eq(sp.var("CLD_LINE_NO"), 4), [sp.set_var("CLD_PROMPT", sp.var("CLD_BUF"))]),
                    sp.if_(sp.land(sp.gt(sp.var("CLD_LINE_NO"), 4), sp.lt(sp.var("CLD_LINE_NO"), 11)), [
                        sp.if_(sp.lnot(sp.gt(sp.sub(sp.var("CLD_LINE_NO"), 4), sp.var("CLD_TABS"))), [
                            sp.list_add("TAB_TITLES", sp.var("CLD_BUF")),
                            sp.list_add("TAB_URLS", sp.var("CUR_URL")),
                            sp.list_add("TAB_SCROLL", 0),
                        ]),
                    ]),
                    sp.if_(sp.eq(sp.var("CLD_LINE_NO"), 11), [
                        sp.set_var("SCROLL_Y", sp.add(sp.var("CLD_BUF"), 0)),
                    ]),
                    sp.if_(sp.eq(sp.var("CLD_LINE_NO"), 12), [
                        sp.set_var("DOC_SCROLL_MAX", sp.add(sp.var("CLD_BUF"), 0)),
                    ]),
                    sp.if_(sp.land(sp.gt(sp.var("CLD_LINE_NO"), 12), sp.gt(sp.length(sp.var("CLD_BUF")), 0)), [
                        sp.list_add("JS_CONSOLE", sp.var("CLD_BUF")),
                    ]),
                    sp.set_var("CLD_BUF", ""),
                    sp.change_var("CLD_LINE_NO", 1),
                ], [
                    sp.set_var("CLD_BUF", sp.join(sp.var("CLD_BUF"), sp.var("FB_MOD_C"))),
                ]),
                sp.change_var("FB_MOD_P", 1),
            ]),
            sp.if_(sp.lt(sp.list_len("TAB_URLS"), 1), [
                sp.list_add("TAB_URLS", sp.var("CUR_URL")),
                sp.list_add("TAB_TITLES", "Chromium"),
                sp.list_add("TAB_SCROLL", 0),
                sp.set_var("ACTIVE_TAB", 1),
            ]),
        ]),
    ])

    # cloud_check_prompt() -> asks user for input/select when Chromium focuses an <input>/<select>
    sp.fill_proc("cloud_check_prompt", [
        sp.if_(sp.contains(sp.var("CLD_PROMPT"), "INPUT:"), [
            sp.set_var("CLD_PROMPT", ""),
            sp.ask_and_wait("入力するテキスト:"),
            sp.if_(sp.gt(sp.length(sp.answer()), 0), [
                sp.call_proc("cloud_send_cmd", [sp.join("TYPE:", sp.answer())]),
            ]),
            sp.stop_this_script(),
        ]),
        sp.if_(sp.contains(sp.var("CLD_PROMPT"), "SELECT:"), [
            sp.set_var("GSTR", sp.var("CLD_PROMPT")),
            sp.set_var("CLD_PROMPT", ""),
            sp.ask_and_wait(sp.join("選択肢の番号または名前を入力 (", sp.join(sp.var("GSTR"), "):"))),
            sp.if_(sp.gt(sp.length(sp.answer()), 0), [
                sp.call_proc("cloud_send_cmd", [sp.join("TYPE:", sp.answer())]),
            ]),
        ]),
    ])

    # cloud_append_chunk(chunk) -> strips leading '1' guard digit and appends to CLD_ACC
    sp.fill_proc("cloud_append_chunk", [
        sp.set_var("CLD_CL", sp.length(sp.arg("chunk"))),
        sp.if_(sp.gt(sp.var("CLD_CL"), 1), [
            sp.set_var("CLD_CP", 2),
            sp.repeat_until(sp.gt(sp.var("CLD_CP"), sp.var("CLD_CL")), [
                sp.set_var("CLD_ACC", sp.join(sp.var("CLD_ACC"), sp.letter_of(sp.var("CLD_CP"), sp.arg("chunk")))),
                sp.change_var("CLD_CP", 1),
            ]),
        ]),
    ])

    # cloud_apply_burst() -> Mode 2 (☁ PING == 2): scratchattach 256-digit burst receiver
    sp.fill_proc("cloud_apply_burst", [
        sp.set_var("CLD_LAST", sp.var("☁ SEQ")),
        sp.set_var("CLD_FID", sp.floor(sp.div(sp.var("CLD_LAST"), 100000))),
        sp.set_var("CLD_KIND", sp.mod(sp.floor(sp.div(sp.var("CLD_LAST"), 10000)), 10)),
        sp.set_var("CLD_BIDX", sp.mod(sp.floor(sp.div(sp.var("CLD_LAST"), 100)), 100)),
        sp.set_var("CLD_BTOT", sp.mod(sp.var("CLD_LAST"), 100)),
        sp.if_(sp.land(sp.eq(sp.var("CLD_BIDX"), 1), sp.lnot(sp.eq(sp.var("CLD_FID"), sp.var("CLD_EXPECT_FID")))), [
            sp.set_var("CLD_ACC", ""),
            sp.set_var("CLD_EXPECT_FID", sp.var("CLD_FID")),
            sp.set_var("CLD_EXPECT_IDX", 1),
        ]),
        sp.if_(sp.land(sp.eq(sp.var("CLD_FID"), sp.var("CLD_EXPECT_FID")), sp.eq(sp.var("CLD_BIDX"), sp.var("CLD_EXPECT_IDX"))), [
            sp.call_proc("cloud_append_chunk", [sp.var("☁ PAL")]),
            sp.call_proc("cloud_append_chunk", [sp.var("☁ META")]),
            sp.call_proc("cloud_append_chunk", [sp.var("☁ FRAME")]),
            sp.call_proc("cloud_append_chunk", [sp.var("☁ C4")]),
            sp.call_proc("cloud_append_chunk", [sp.var("☁ C5")]),
            sp.change_var("CLD_EXPECT_IDX", 1),
            sp.set_var("☁ ACK", sp.var("CLD_LAST")),
            sp.if_(sp.lt(sp.var("CLD_BIDX"), sp.var("CLD_BTOT")), [
                sp.set_var("CLD_LOADING", 1),
                sp.set_var("CLD_LOAD_MSG", "受信中"),
                sp.call_proc("browser_draw_loading_bar", []),
            ]),
            sp.if_(sp.eq(sp.var("CLD_BIDX"), sp.var("CLD_BTOT")), [
                sp.set_var("CLD_LOADING", 0),
                sp.set_var("CLD_EXPECT_FID", -1),
                # Envelope: PAL_LEN(5) + PAL_STR + META_LEN(5) + META_STR + BODY_STR
                sp.call_proc("cloud_slice", [sp.var("CLD_ACC"), 1, 5]),
                sp.set_var("CLD_PAL_L", sp.add(sp.var("CLD_SUB"), 0)),
                sp.set_var("CLD_HDR_P", 6),
                sp.if_(sp.gt(sp.var("CLD_PAL_L"), 4), [
                    sp.call_proc("cloud_slice", [sp.var("CLD_ACC"), sp.var("CLD_HDR_P"), sp.var("CLD_PAL_L")]),
                    sp.set_var("FB_MOD_STR", sp.var("CLD_SUB")),
                    sp.set_var("FB_MOD_L", sp.add(sp.join_all(
                        sp.letter_of(2, sp.var("FB_MOD_STR")),
                        sp.letter_of(3, sp.var("FB_MOD_STR")),
                        sp.letter_of(4, sp.var("FB_MOD_STR")),
                    ), 0)),
                    sp.call_proc("gfx_load_pal", [sp.var("FB_MOD_STR"), 5, sp.var("FB_MOD_L")]),
                ]),
                sp.change_var("CLD_HDR_P", sp.var("CLD_PAL_L")),
                sp.call_proc("cloud_slice", [sp.var("CLD_ACC"), sp.var("CLD_HDR_P"), 5]),
                sp.set_var("CLD_META_L", sp.add(sp.var("CLD_SUB"), 0)),
                sp.change_var("CLD_HDR_P", 5),
                sp.if_(sp.gt(sp.var("CLD_META_L"), 0), [
                    sp.call_proc("cloud_slice", [sp.var("CLD_ACC"), sp.var("CLD_HDR_P"), sp.var("CLD_META_L")]),
                    sp.if_else(sp.eq(sp.var("CLD_KIND"), 3), [
                        # Scratch-First DOM mode: META is just CUR_URL (preserves all local Scratch tabs!)
                        sp.call_proc("cloud_decode_res", [sp.var("CLD_SUB")]),
                        sp.set_var("CUR_URL", sp.var("DEC_OUT")),
                    ], [
                        sp.if_(sp.land(sp.lnot(sp.eq(sp.var("CLD_KIND"), 4)), sp.lnot(sp.eq(sp.var("CLD_KIND"), 5))), [
                            sp.call_proc("cloud_parse_meta", [sp.var("CLD_SUB")]),
                        ]),
                    ]),
                ]),
                sp.change_var("CLD_HDR_P", sp.var("CLD_META_L")),
                sp.call_proc("cloud_slice", [sp.var("CLD_ACC"), sp.var("CLD_HDR_P"), sp.add(sp.sub(sp.length(sp.var("CLD_ACC")), sp.var("CLD_HDR_P")), 1)]),
                sp.if_else(sp.eq(sp.var("CLD_KIND"), 1), [
                    sp.set_var("CLD_FRAME_BUF", sp.var("CLD_SUB")),
                    sp.set_var("RENDER_MODE", "fb_cloud"),
                ], [
                    sp.if_else(sp.eq(sp.var("CLD_KIND"), 3), [
                        # Scratch-First Mode: decode raw compact HTML and render 100% natively inside Scratch!
                        sp.call_proc("cloud_decode_res", [sp.var("CLD_SUB")]),
                        sp.set_var("RENDER_MODE", "dom"),
                        sp.set_var("SCROLL_Y", 0),
                        sp.call_proc("dom_parse_html", [sp.var("DEC_OUT")]),
                        sp.call_proc("js_run_page_scripts", []),
                        sp.list_replace("TAB_URLS", sp.var("ACTIVE_TAB"), sp.var("CUR_URL")),
                        sp.list_replace("TAB_TITLES", sp.var("ACTIVE_TAB"), sp.var("PAGE_TITLE")),
                        sp.list_replace("TAB_SCROLL", sp.var("ACTIVE_TAB"), 0),
                        sp.list_add("HIST_URLS", sp.var("CUR_URL")),
                        sp.set_var("HIST_IDX", sp.list_len("HIST_URLS")),
                        sp.call_proc("js_console_log", ["INFO", sp.join("Scratch描画完了: ", sp.var("PAGE_TITLE"))]),
                    ], [
                        sp.if_else(sp.eq(sp.var("CLD_KIND"), 4), [
                            # JS fetch() scratchattach proxy response -> deliver straight into Scratch JS engine!
                            sp.call_proc("cloud_decode_res", [sp.var("CLD_SUB")]),
                            sp.set_var("JS_FETCH_RES", sp.var("DEC_OUT")),
                            sp.call_proc("js_env_set", ["FETCH_DATA", sp.var("DEC_OUT")]),
                            sp.call_proc("js_env_set", ["response", sp.var("DEC_OUT")]),
                            sp.call_proc("js_env_set", ["data", sp.var("DEC_OUT")]),
                            sp.call_proc("js_console_log", ["FETCH OK", sp.var("DEC_OUT")]),
                            sp.if_(sp.gt(sp.length(sp.var("JS_FETCH_CB")), 0), [
                                sp.if_else(sp.gt(sp.item_num_of("JS_FN_N", sp.var("JS_FETCH_CB")), 0), [
                                    sp.call_proc("js_call_onclick", [sp.join(sp.var("JS_FETCH_CB"), "()")]),
                                ], [
                                    sp.if_(sp.gt(sp.item_num_of("DOM_ID", sp.var("JS_FETCH_CB")), 0), [
                                        sp.list_replace("DOM_TEXT", sp.item_num_of("DOM_ID", sp.var("JS_FETCH_CB")), sp.var("DEC_OUT")),
                                    ]),
                                ]),
                            ]),
                        ], [
                            sp.if_else(sp.eq(sp.var("CLD_KIND"), 5), [
                                # Firebase Bookmarks Sync: lines of title|url
                                sp.call_proc("cloud_decode_res", [sp.var("CLD_SUB")]),
                                sp.set_var("BM_SYNC_L", sp.length(sp.var("DEC_OUT"))),
                                sp.if_(sp.gt(sp.var("BM_SYNC_L"), 0), [
                                    sp.list_delete_all("BM_TITLES"),
                                    sp.list_delete_all("BM_URLS"),
                                    sp.set_var("BM_SYNC_P", 1),
                                    sp.set_var("BM_SYNC_T", ""),
                                    sp.set_var("BM_SYNC_U", ""),
                                    sp.set_var("BM_SYNC_MODE", 0),
                                    sp.repeat_until(sp.gt(sp.var("BM_SYNC_P"), sp.add(sp.var("BM_SYNC_L"), 1)), [
                                        sp.set_var("CLD_CH", sp.letter_of(sp.var("BM_SYNC_P"), sp.var("DEC_OUT"))),
                                        sp.if_else(sp.lor(sp.eq(sp.var("CLD_CH"), "\n"), sp.gt(sp.var("BM_SYNC_P"), sp.var("BM_SYNC_L"))), [
                                            sp.if_(sp.gt(sp.length(sp.var("BM_SYNC_U")), 0), [
                                                sp.if_(sp.lt(sp.length(sp.var("BM_SYNC_T")), 1), [sp.set_var("BM_SYNC_T", sp.var("BM_SYNC_U"))]),
                                                sp.list_add("BM_TITLES", sp.var("BM_SYNC_T")),
                                                sp.list_add("BM_URLS", sp.var("BM_SYNC_U")),
                                            ]),
                                            sp.set_var("BM_SYNC_T", ""),
                                            sp.set_var("BM_SYNC_U", ""),
                                            sp.set_var("BM_SYNC_MODE", 0),
                                        ], [
                                            sp.if_else(sp.land(sp.eq(sp.var("CLD_CH"), "|"), sp.eq(sp.var("BM_SYNC_MODE"), 0)), [
                                                sp.set_var("BM_SYNC_MODE", 1),
                                            ], [
                                                sp.if_else(sp.eq(sp.var("BM_SYNC_MODE"), 0), [
                                                    sp.set_var("BM_SYNC_T", sp.join(sp.var("BM_SYNC_T"), sp.var("CLD_CH"))),
                                                ], [
                                                    sp.set_var("BM_SYNC_U", sp.join(sp.var("BM_SYNC_U"), sp.var("CLD_CH"))),
                                                ]),
                                            ]),
                                        ]),
                                        sp.change_var("BM_SYNC_P", 1),
                                    ]),
                                    sp.call_proc("js_console_log", ["INFO", sp.join("Firebase同期完了: ", sp.list_len("BM_URLS"))]),
                                    sp.if_(sp.eq(sp.item_of("TAB_URLS", sp.var("ACTIVE_TAB")), "chrome://bookmarks"), [
                                        sp.call_proc("browser_load_url", ["chrome://bookmarks", 0]),
                                    ]),
                                ]),
                            ], [
                                sp.set_var("CLD_DL_BUF", sp.var("CLD_SUB")),
                                sp.set_var("RENDER_MODE", "dl_cloud"),
                            ]),
                        ]),
                    ]),
                ]),
                sp.call_proc("browser_redraw", []),
                sp.call_proc("cloud_check_prompt", []),
            ]),
        ]),
    ])

    # cloud_apply_update() -> Mode 1 (☁ PING == 1): Local WS full-length frame
    sp.fill_proc("cloud_apply_update", [
        sp.set_var("CLD_LOADING", 0),
        sp.set_var("CLD_LAST", sp.var("☁ SEQ")),
        sp.set_var("RENDER_MODE", "fb_cloud"),
        sp.set_var("CLD_FRAME_BUF", sp.var("☁ FRAME")),
        # Load palette from ☁ PAL ('1' + PPP(3) + PPP * 8 digits)
        sp.set_var("FB_MOD_STR", sp.var("☁ PAL")),
        sp.if_(sp.gt(sp.length(sp.var("FB_MOD_STR")), 4), [
            sp.set_var("FB_MOD_L", sp.add(sp.join_all(
                sp.letter_of(2, sp.var("FB_MOD_STR")),
                sp.letter_of(3, sp.var("FB_MOD_STR")),
                sp.letter_of(4, sp.var("FB_MOD_STR")),
            ), 0)),
            sp.call_proc("gfx_load_pal", [sp.var("FB_MOD_STR"), 5, sp.var("FB_MOD_L")]),
        ]),
        sp.call_proc("cloud_parse_meta", [sp.var("☁ META")]),
        sp.call_proc("browser_redraw", []),
        sp.call_proc("cloud_check_prompt", []),
    ])

    # browser_import_mhtml() - supports MHTML_FB1 (Real Chromium framebuffer), MHTML_V2, and MHTML_V1
    sp.fill_proc("browser_import_mhtml", [
        sp.hide_list("MHTML_IMPORT"),
        sp.set_var("IMP_N", sp.list_len("MHTML_IMPORT")),
        sp.if_(sp.lt(sp.var("IMP_N"), 1), [
            sp.call_proc("js_console_log", ["WARN", "MHTML_IMPORT が空です"]),
            sp.set_var("DIRTY", 1),
            sp.stop_this_script(),
        ]),
        # Fast branch: MHTML_FB1 (Real Chromium RLE scanlines + links)
        sp.if_(sp.eq(sp.item_of("MHTML_IMPORT", 1), "MHTML_FB1"), [
            sp.list_delete_all("FB_PAL"),
            sp.list_delete_all("FB_ROWS"),
            sp.list_delete_all("FB_LX1"),
            sp.list_delete_all("FB_LY1"),
            sp.list_delete_all("FB_LX2"),
            sp.list_delete_all("FB_LY2"),
            sp.list_delete_all("FB_LHREF"),
            sp.set_var("IMP_URL", "mhtml://chromium"),
            sp.set_var("IMP_TITLE", "Chromiumページ"),
            sp.set_var("IMP_I", 2),
            sp.repeat(sp.sub(sp.var("IMP_N"), 1), [
                sp.set_var("IMP_LINE", sp.item_of("MHTML_IMPORT", sp.var("IMP_I"))),
                sp.set_var("IMP_L", sp.length(sp.var("IMP_LINE"))),
                sp.set_var("IMP_PFX", sp.join_all(
                    sp.letter_of(1, sp.var("IMP_LINE")),
                    sp.letter_of(2, sp.var("IMP_LINE")),
                    sp.letter_of(3, sp.var("IMP_LINE")),
                    sp.letter_of(4, sp.var("IMP_LINE")),
                )),
                sp.if_(sp.eq(sp.var("IMP_PFX"), "URL:"), [
                    sp.set_var("IMP_BUF", ""),
                    sp.set_var("IMP_P", 5),
                    sp.repeat_until(sp.gt(sp.var("IMP_P"), sp.var("IMP_L")), [
                        sp.set_var("IMP_BUF", sp.join(sp.var("IMP_BUF"), sp.letter_of(sp.var("IMP_P"), sp.var("IMP_LINE")))),
                        sp.change_var("IMP_P", 1),
                    ]),
                    sp.call_proc("mhtml_unescape", [sp.var("IMP_BUF")]),
                    sp.set_var("IMP_URL", sp.var("DEC_OUT")),
                ]),
                sp.if_(sp.eq(sp.var("IMP_PFX"), "TITL"), [
                    sp.set_var("IMP_BUF", ""),
                    sp.set_var("IMP_P", 7),
                    sp.repeat_until(sp.gt(sp.var("IMP_P"), sp.var("IMP_L")), [
                        sp.set_var("IMP_BUF", sp.join(sp.var("IMP_BUF"), sp.letter_of(sp.var("IMP_P"), sp.var("IMP_LINE")))),
                        sp.change_var("IMP_P", 1),
                    ]),
                    sp.call_proc("mhtml_unescape", [sp.var("IMP_BUF")]),
                    sp.set_var("IMP_TITLE", sp.var("DEC_OUT")),
                ]),
                sp.if_(sp.eq(sp.var("IMP_PFX"), "PAL:"), [
                    sp.call_proc("gfx_load_pal", [sp.var("IMP_LINE"), 5, sp.floor(sp.div(sp.sub(sp.var("IMP_L"), 4), 8))]),
                ]),
                sp.if_(sp.eq(sp.var("IMP_PFX"), "ROW:"), [
                    sp.set_var("IMP_BUF", ""),
                    sp.set_var("IMP_P", 5),
                    sp.repeat_until(sp.gt(sp.var("IMP_P"), sp.var("IMP_L")), [
                        sp.set_var("IMP_BUF", sp.join(sp.var("IMP_BUF"), sp.letter_of(sp.var("IMP_P"), sp.var("IMP_LINE")))),
                        sp.change_var("IMP_P", 1),
                    ]),
                    sp.list_add("FB_ROWS", sp.var("IMP_BUF")),
                ]),
                sp.if_(sp.eq(sp.var("IMP_PFX"), "LINK"), [
                    # Format: LINK:x1(3):y1(4):x2(3):y2(4):href
                    sp.list_add("FB_LX1", sp.add(sp.join_all(sp.letter_of(6, sp.var("IMP_LINE")), sp.letter_of(7, sp.var("IMP_LINE")), sp.letter_of(8, sp.var("IMP_LINE"))), 0)),
                    sp.list_add("FB_LY1", sp.add(sp.join_all(sp.letter_of(10, sp.var("IMP_LINE")), sp.letter_of(11, sp.var("IMP_LINE")), sp.letter_of(12, sp.var("IMP_LINE")), sp.letter_of(13, sp.var("IMP_LINE"))), 0)),
                    sp.list_add("FB_LX2", sp.add(sp.join_all(sp.letter_of(15, sp.var("IMP_LINE")), sp.letter_of(16, sp.var("IMP_LINE")), sp.letter_of(17, sp.var("IMP_LINE"))), 0)),
                    sp.list_add("FB_LY2", sp.add(sp.join_all(sp.letter_of(19, sp.var("IMP_LINE")), sp.letter_of(20, sp.var("IMP_LINE")), sp.letter_of(21, sp.var("IMP_LINE")), sp.letter_of(22, sp.var("IMP_LINE"))), 0)),
                    sp.set_var("IMP_BUF", ""),
                    sp.set_var("IMP_P", 24),
                    sp.repeat_until(sp.gt(sp.var("IMP_P"), sp.var("IMP_L")), [
                        sp.set_var("IMP_BUF", sp.join(sp.var("IMP_BUF"), sp.letter_of(sp.var("IMP_P"), sp.var("IMP_LINE")))),
                        sp.change_var("IMP_P", 1),
                    ]),
                    sp.call_proc("mhtml_unescape", [sp.var("IMP_BUF")]),
                    sp.list_add("FB_LHREF", sp.var("DEC_OUT")),
                ]),
                sp.change_var("IMP_I", 1),
            ]),
            sp.set_var("RENDER_MODE", "fb_local"),
            sp.set_var("SCROLL_Y", 0),
            sp.set_var("DOC_SCROLL_MAX", sp.sub(sp.list_len("FB_ROWS"), sp.sub(sp.var("VP_TOP"), sp.var("VP_BOT")))),
            sp.if_(sp.lt(sp.var("DOC_SCROLL_MAX"), 0), [sp.set_var("DOC_SCROLL_MAX", 0)]),
            sp.set_var("PAGE_TITLE", sp.var("IMP_TITLE")),
            sp.list_replace("TAB_URLS", sp.var("ACTIVE_TAB"), sp.var("IMP_URL")),
            sp.list_replace("TAB_TITLES", sp.var("ACTIVE_TAB"), sp.var("IMP_TITLE")),
            sp.list_add("HIST_URLS", sp.var("IMP_URL")),
            sp.set_var("HIST_IDX", sp.list_len("HIST_URLS")),
            sp.call_proc("js_console_log", ["INFO", sp.join("Chromium FB1読込: ", sp.var("IMP_TITLE"))]),
            sp.set_var("DIRTY", 1),
            sp.stop_this_script(),
        ]),
        sp.set_var("RENDER_MODE", "dom"),
        sp.set_var("IMP_URL", "mhtml://imported"),
        sp.set_var("IMP_TITLE", "MHTMLページ"),
        sp.set_var("IMP_HTML", ""),
        sp.set_var("IMP_PFX", 0),  # 1 when MHTML_V2 escaping is active
        sp.set_var("IMP_I", 1),
        sp.repeat(sp.var("IMP_N"), [
            sp.set_var("IMP_LINE", sp.item_of("MHTML_IMPORT", sp.var("IMP_I"))),
            sp.if_else(sp.eq(sp.var("IMP_LINE"), "MHTML_V2"), [
                sp.set_var("IMP_PFX", 1),
            ], [
                sp.if_else(sp.eq(sp.var("IMP_LINE"), "MHTML_V1"), [
                    sp.set_var("IMP_PFX", 0),
                ], [
                    sp.set_var("IMP_L", sp.length(sp.var("IMP_LINE"))),
                    sp.if_else(sp.eq(sp.join_all(
                        sp.letter_of(1, sp.var("IMP_LINE")),
                        sp.letter_of(2, sp.var("IMP_LINE")),
                        sp.letter_of(3, sp.var("IMP_LINE")),
                        sp.letter_of(4, sp.var("IMP_LINE")),
                    ), "URL:"), [
                        sp.set_var("IMP_BUF", ""),
                        sp.set_var("IMP_P", 5),
                        sp.repeat_until(sp.gt(sp.var("IMP_P"), sp.var("IMP_L")), [
                            sp.set_var("IMP_BUF", sp.join(sp.var("IMP_BUF"), sp.letter_of(sp.var("IMP_P"), sp.var("IMP_LINE")))),
                            sp.change_var("IMP_P", 1),
                        ]),
                        sp.if_(sp.eq(sp.var("IMP_PFX"), 1), [
                            sp.call_proc("mhtml_unescape", [sp.var("IMP_BUF")]),
                            sp.set_var("IMP_BUF", sp.var("DEC_OUT")),
                        ]),
                        sp.set_var("IMP_URL", sp.var("IMP_BUF")),
                    ], [
                        sp.if_else(sp.eq(sp.join_all(
                            sp.letter_of(1, sp.var("IMP_LINE")),
                            sp.letter_of(2, sp.var("IMP_LINE")),
                            sp.letter_of(3, sp.var("IMP_LINE")),
                            sp.letter_of(4, sp.var("IMP_LINE")),
                            sp.letter_of(5, sp.var("IMP_LINE")),
                            sp.letter_of(6, sp.var("IMP_LINE")),
                        ), "TITLE:"), [
                            sp.set_var("IMP_BUF", ""),
                            sp.set_var("IMP_P", 7),
                            sp.repeat_until(sp.gt(sp.var("IMP_P"), sp.var("IMP_L")), [
                                sp.set_var("IMP_BUF", sp.join(sp.var("IMP_BUF"), sp.letter_of(sp.var("IMP_P"), sp.var("IMP_LINE")))),
                                sp.change_var("IMP_P", 1),
                            ]),
                            sp.if_(sp.eq(sp.var("IMP_PFX"), 1), [
                                sp.call_proc("mhtml_unescape", [sp.var("IMP_BUF")]),
                                sp.set_var("IMP_BUF", sp.var("DEC_OUT")),
                            ]),
                            sp.set_var("IMP_TITLE", sp.var("IMP_BUF")),
                        ], [
                            sp.if_else(sp.eq(sp.join_all(
                                sp.letter_of(1, sp.var("IMP_LINE")),
                                sp.letter_of(2, sp.var("IMP_LINE")),
                                sp.letter_of(3, sp.var("IMP_LINE")),
                                sp.letter_of(4, sp.var("IMP_LINE")),
                                sp.letter_of(5, sp.var("IMP_LINE")),
                            ), "HTML:"), [
                                sp.set_var("IMP_BUF", ""),
                                sp.set_var("IMP_P", 6),
                                sp.repeat_until(sp.gt(sp.var("IMP_P"), sp.var("IMP_L")), [
                                    sp.set_var("IMP_BUF", sp.join(sp.var("IMP_BUF"), sp.letter_of(sp.var("IMP_P"), sp.var("IMP_LINE")))),
                                    sp.change_var("IMP_P", 1),
                                ]),
                                sp.if_(sp.eq(sp.var("IMP_PFX"), 1), [
                                    sp.call_proc("mhtml_unescape", [sp.var("IMP_BUF")]),
                                    sp.set_var("IMP_BUF", sp.var("DEC_OUT")),
                                ]),
                                sp.set_var("IMP_HTML", sp.join(sp.var("IMP_HTML"), sp.var("IMP_BUF"))),
                            ], [
                                sp.set_var("IMP_HTML", sp.join_all(sp.var("IMP_HTML"), " ", sp.var("IMP_LINE"))),
                            ]),
                        ]),
                    ]),
                ]),
            ]),
            sp.change_var("IMP_I", 1),
        ]),
        sp.list_replace("TAB_URLS", sp.var("ACTIVE_TAB"), sp.var("IMP_URL")),
        sp.list_replace("TAB_SCROLL", sp.var("ACTIVE_TAB"), 0),
        sp.set_var("SCROLL_Y", 0),
        sp.call_proc("dom_parse_html", [sp.var("IMP_HTML")]),
        sp.if_(sp.gt(sp.length(sp.var("IMP_TITLE")), 0), [
            sp.set_var("PAGE_TITLE", sp.var("IMP_TITLE")),
        ]),
        sp.call_proc("js_run_page_scripts", []),
        sp.list_replace("TAB_TITLES", sp.var("ACTIVE_TAB"), sp.var("PAGE_TITLE")),
        sp.list_add("HIST_URLS", sp.var("IMP_URL")),
        sp.set_var("HIST_IDX", sp.list_len("HIST_URLS")),
        sp.call_proc("js_console_log", ["INFO", sp.join("MHTML読込完了: ", sp.var("PAGE_TITLE"))]),
        sp.set_var("DIRTY", 1),
    ])

    # browser_load_url(url, push_hist)
    sp.fill_proc("browser_load_url", [
        sp.set_var("RENDER_MODE", "dom"),
        sp.set_var("CUR_URL", sp.arg("url")),
        sp.list_replace("TAB_URLS", sp.var("ACTIVE_TAB"), sp.var("CUR_URL")),
        sp.list_replace("TAB_SCROLL", sp.var("ACTIVE_TAB"), 0),
        sp.set_var("SCROLL_Y", 0),
        # Check built-in js: or data: URL
        sp.if_else(sp.eq(sp.join_all(sp.letter_of(1, sp.var("CUR_URL")), sp.letter_of(2, sp.var("CUR_URL")), sp.letter_of(3, sp.var("CUR_URL"))), "js:"), [
            sp.set_var("JS_TMP", ""),
            sp.set_var("UI_I", 4),
            sp.repeat_until(sp.gt(sp.var("UI_I"), sp.length(sp.var("CUR_URL"))), [
                sp.set_var("JS_TMP", sp.join(sp.var("JS_TMP"), sp.letter_of(sp.var("UI_I"), sp.var("CUR_URL")))),
                sp.change_var("UI_I", 1),
            ]),
            sp.call_proc("js_run_code", [sp.var("JS_TMP")]),
            sp.set_var("DIRTY", 1),
            sp.stop_this_script(),
        ], [
            sp.set_var("LOAD_IDX", sp.item_num_of("SITE_URLS", sp.var("CUR_URL"))),
            sp.if_else(sp.gt(sp.var("LOAD_IDX"), 0), [
                sp.set_var("LOAD_HTML", sp.item_of("SITE_HTML", sp.var("LOAD_IDX"))),
            ], [
                # External http(s) link click while connected to server (PING=1 /play or PING=2 scratchattach)
                sp.if_(sp.land(
                    sp.gt(sp.var("☁ PING"), 0),
                    sp.lor(sp.contains(sp.var("CUR_URL"), "http://"), sp.contains(sp.var("CUR_URL"), "https://")),
                ), [
                    sp.call_proc("cloud_send_cmd", [sp.join("NAV:", sp.var("CUR_URL"))]),
                    sp.call_proc("js_console_log", ["INFO", sp.join("リンク取得中: ", sp.var("CUR_URL"))]),
                    sp.set_var("DIRTY", 1),
                    sp.stop_this_script(),
                ]),
                sp.call_proc("browser_build_internal", [sp.var("CUR_URL")]),
            ]),
        ]),
        sp.call_proc("dom_parse_html", [sp.var("LOAD_HTML")]),
        sp.call_proc("js_run_page_scripts", []),
        sp.list_replace("TAB_TITLES", sp.var("ACTIVE_TAB"), sp.var("PAGE_TITLE")),
        sp.if_(sp.eq(sp.arg("push_hist"), 1), [
            sp.list_add("HIST_URLS", sp.var("CUR_URL")),
            sp.set_var("HIST_IDX", sp.list_len("HIST_URLS")),
        ]),
        sp.set_var("DIRTY", 1),
    ])

    # browser_new_tab(url)
    sp.fill_proc("browser_new_tab", [
        sp.if_else(sp.lt(sp.list_len("TAB_URLS"), 6), [
            sp.list_add("TAB_URLS", sp.arg("url")),
            sp.list_add("TAB_TITLES", "新しいタブ"),
            sp.list_add("TAB_SCROLL", 0),
            sp.set_var("ACTIVE_TAB", sp.list_len("TAB_URLS")),
            sp.call_proc("browser_load_url", [sp.arg("url"), 1]),
        ], [
            sp.call_proc("js_console_log", ["WARN", "タブ上限(6)です"]),
            sp.set_var("DIRTY", 1),
        ]),
    ])

    # browser_close_tab(idx)
    sp.fill_proc("browser_close_tab", [
        sp.if_(sp.gt(sp.list_len("TAB_URLS"), 1), [
            sp.list_delete("TAB_URLS", sp.arg("idx")),
            sp.list_delete("TAB_TITLES", sp.arg("idx")),
            sp.list_delete("TAB_SCROLL", sp.arg("idx")),
            sp.if_(sp.gt(sp.var("ACTIVE_TAB"), sp.list_len("TAB_URLS")), [
                sp.set_var("ACTIVE_TAB", sp.list_len("TAB_URLS")),
            ]),
            sp.call_proc("browser_load_url", [sp.item_of("TAB_URLS", sp.var("ACTIVE_TAB")), 0]),
        ]),
    ])

    # browser_switch_tab(idx)
    sp.fill_proc("browser_switch_tab", [
        sp.if_(sp.land(sp.gt(sp.arg("idx"), 0), sp.lnot(sp.gt(sp.arg("idx"), sp.list_len("TAB_URLS")))), [
            sp.set_var("ACTIVE_TAB", sp.arg("idx")),
            sp.call_proc("browser_load_url", [sp.item_of("TAB_URLS", sp.var("ACTIVE_TAB")), 0]),
        ]),
    ])

    # browser_draw_chrome()
    sp.fill_proc("browser_draw_chrome", [
        sp.call_proc("ui_theme_colors", []),
        sp.list_delete_all("UI_X1"),
        sp.list_delete_all("UI_Y1"),
        sp.list_delete_all("UI_X2"),
        sp.list_delete_all("UI_Y2"),
        sp.list_delete_all("UI_ACT"),
        sp.list_delete_all("UI_ARG"),
        # 1. Slim Tab Strip (y=180..159, 21px)
        sp.call_proc("gfx_rect", [-240, 180, 480, 21, sp.var("UI_BG_STRIP")]),
        sp.if_(sp.lt(sp.list_len("TAB_URLS"), 1), [
            sp.list_add("TAB_URLS", "chrome://newtab"),
            sp.list_add("TAB_TITLES", "新しいタブ"),
            sp.list_add("TAB_SCROLL", 0),
            sp.set_var("ACTIVE_TAB", 1),
        ]),
        sp.set_var("UI_N", sp.list_len("TAB_URLS")),
        sp.set_var("UI_TAB_W", sp.div(420, sp.var("UI_N"))),
        sp.if_(sp.gt(sp.var("UI_TAB_W"), 126), [sp.set_var("UI_TAB_W", 126)]),
        sp.set_var("UI_I", 1),
        sp.repeat(sp.var("UI_N"), [
            sp.set_var("UI_TX", sp.add(-236, sp.mul(sp.sub(sp.var("UI_I"), 1), sp.add(sp.var("UI_TAB_W"), 3)))),
            sp.if_else(sp.eq(sp.var("UI_I"), sp.var("ACTIVE_TAB")), [
                sp.call_proc("gfx_round_rect", [sp.var("UI_TX"), 177, sp.var("UI_TAB_W"), 18, 5, sp.var("UI_TAB_ACT")]),
            ], [
                sp.call_proc("gfx_round_rect", [sp.var("UI_TX"), 176, sp.var("UI_TAB_W"), 16, 4, sp.var("UI_TAB_INACT")]),
            ]),
            sp.call_proc("gfx_draw_text", [
                sp.item_of("TAB_TITLES", sp.var("UI_I")),
                sp.add(sp.var("UI_TX"), 5),
                173,
                sp.sub(sp.var("UI_TAB_W"), 20),
                sp.var("UI_INK"),
                9,
                1,
            ]),
            # Close × button on tab
            sp.call_proc("gfx_draw_text", ["×", sp.sub(sp.add(sp.var("UI_TX"), sp.var("UI_TAB_W")), 12), 173, 12, sp.var("UI_SUB"), 9, 1]),
            sp.call_proc("ui_add_hit", [
                sp.sub(sp.add(sp.var("UI_TX"), sp.var("UI_TAB_W")), 15), 178,
                sp.add(sp.var("UI_TX"), sp.var("UI_TAB_W")), 159,
                "tab_close", sp.var("UI_I"),
            ]),
            sp.call_proc("ui_add_hit", [
                sp.var("UI_TX"), 178,
                sp.sub(sp.add(sp.var("UI_TX"), sp.var("UI_TAB_W")), 16), 159,
                "tab_sel", sp.var("UI_I"),
            ]),
            sp.change_var("UI_I", 1),
        ]),
        # New tab '+' button
        sp.set_var("UI_TX", sp.add(-232, sp.mul(sp.var("UI_N"), sp.add(sp.var("UI_TAB_W"), 3)))),
        sp.call_proc("gfx_circle", [sp.add(sp.var("UI_TX"), 8), 169, 7, sp.var("UI_TAB_INACT")]),
        sp.call_proc("gfx_draw_text", ["＋", sp.add(sp.var("UI_TX"), 4), 174, 12, sp.var("UI_INK"), 9, 1]),
        sp.call_proc("ui_add_hit", [sp.var("UI_TX"), 178, sp.add(sp.var("UI_TX"), 19), 159, "tab_new", ""]),
        # 2. Slim Toolbar (y=159..135, 24px)
        sp.call_proc("gfx_rect", [-240, 159, 480, 24, sp.var("UI_BG_BAR")]),
        # Nav buttons
        sp.call_proc("gfx_draw_text", ["←", -233, 153, 16, sp.var("UI_INK"), 11, 1]),
        sp.call_proc("ui_add_hit", [-236, 158, -214, 136, "back", ""]),
        sp.call_proc("gfx_draw_text", ["→", -211, 153, 16, sp.var("UI_INK"), 11, 1]),
        sp.call_proc("ui_add_hit", [-214, 158, -192, 136, "fwd", ""]),
        sp.call_proc("gfx_draw_text", ["↻", -189, 153, 16, sp.var("UI_INK"), 11, 1]),
        sp.call_proc("ui_add_hit", [-192, 158, -170, 136, "reload", ""]),
        # Omnibox
        sp.call_proc("gfx_round_rect", [-166, 156, 232, 19, 9, sp.var("UI_BG_OMNI")]),
        sp.call_proc("gfx_draw_text", [sp.item_of("TAB_URLS", sp.var("ACTIVE_TAB")), -157, 151, 214, sp.var("UI_INK"), 9, 1]),
        sp.call_proc("ui_add_hit", [-166, 157, 66, 136, "omni", ""]),
        # Zoom － / ＋ buttons
        sp.call_proc("gfx_round_rect", [70, 156, 17, 19, 5, sp.var("UI_BG_OMNI")]),
        sp.call_proc("gfx_draw_text", ["－", 74, 151, 11, sp.var("UI_INK"), 9, 1]),
        sp.call_proc("ui_add_hit", [70, 157, 87, 136, "zoom_out", ""]),
        sp.call_proc("gfx_round_rect", [89, 156, 17, 19, 5, sp.var("UI_BG_OMNI")]),
        sp.call_proc("gfx_draw_text", ["＋", 93, 151, 11, sp.var("UI_INK"), 9, 1]),
        sp.call_proc("ui_add_hit", [89, 157, 106, 136, "zoom_in", ""]),
        # Right buttons: Bookmark ★, Bookmarks 📑, Settings ⚙, Theme ☀, DevTools <>
        sp.call_proc("gfx_draw_text", ["★", 112, 153, 15, "#fbbc04", 11, 1]),
        sp.call_proc("ui_add_hit", [108, 158, 128, 136, "bm_add", ""]),
        sp.call_proc("gfx_draw_text", ["📑", 134, 153, 15, "#1a73e8", 11, 1]),
        sp.call_proc("ui_add_hit", [130, 158, 150, 136, "bm_page", ""]),
        sp.call_proc("gfx_draw_text", ["⚙", 156, 153, 15, sp.var("UI_INK"), 11, 1]),
        sp.call_proc("ui_add_hit", [152, 158, 172, 136, "settings_page", ""]),
        sp.call_proc("gfx_draw_text", ["☀", 178, 153, 15, sp.var("UI_INK"), 11, 1]),
        sp.call_proc("ui_add_hit", [174, 158, 194, 136, "theme", ""]),
        sp.call_proc("gfx_draw_text", ["<>", 204, 152, 22, "#1a73e8", 9, 1]),
        sp.call_proc("ui_add_hit", [198, 158, 236, 136, "devtools", ""]),
        # 3. Slim Bookmarks bar (y=135..118, 17px)
        sp.call_proc("gfx_rect", [-240, 135, 480, 17, sp.var("UI_BG_BAR")]),
        sp.call_proc("gfx_line", [-240, 118, 240, 118, sp.var("UI_LINE"), 1]),
        sp.set_var("BM_X", -232),
        sp.set_var("BM_I", 1),
        sp.repeat(sp.list_len("BM_TITLES"), [
            sp.if_(sp.lt(sp.var("BM_X"), 130), [
                sp.set_var("BM_LBL", sp.item_of("BM_TITLES", sp.var("BM_I"))),
                sp.call_proc("gfx_draw_text", [sp.var("BM_LBL"), sp.var("BM_X"), 132, 54, sp.var("UI_SUB"), 8, 1]),
                sp.call_proc("ui_add_hit", [
                    sp.var("BM_X"), 135, sp.add(sp.var("BM_X"), 56), 118,
                    "nav", sp.item_of("BM_URLS", sp.var("BM_I")),
                ]),
                sp.change_var("BM_X", 58),
            ]),
            sp.change_var("BM_I", 1),
        ]),
        # 4. Single Interactive Scrollbar hitboxes (top ▲ & bottom ▼)
        sp.call_proc("ui_add_hit", [229, sp.var("VP_TOP"), 240, sp.sub(sp.var("VP_TOP"), 14), "sb_up", ""]),
        sp.call_proc("ui_add_hit", [229, sp.add(sp.var("VP_BOT"), 14), 240, sp.var("VP_BOT"), "sb_dn", ""]),
    ])

    # browser_draw_loading_bar() -> Chrome-blue animated progress strip + spinner status pill (non-destructive)
    sp.fill_proc("browser_draw_loading_bar", [
        sp.set_var("DT_CLIP", 0),
        # 3px progress track along bottom of toolbar (y=137..134)
        sp.call_proc("gfx_rect", [-240, 137, 480, 3, "#dbeafe"]),
        sp.if_else(sp.land(sp.gt(sp.var("CLD_BTOT"), 0), sp.eq(sp.var("CLD_FID"), sp.var("CLD_EXPECT_FID"))), [
            # Determinate progress bar based on burst index / total
            sp.set_var("UI_TX", sp.round(sp.mul(480, sp.div(sp.var("CLD_BIDX"), sp.var("CLD_BTOT"))))),
            sp.if_(sp.lt(sp.var("UI_TX"), 24), [sp.set_var("UI_TX", 24)]),
            sp.call_proc("gfx_rect", [-240, 137, sp.var("UI_TX"), 3, "#1a73e8"]),
        ], [
            # Indeterminate sliding bar while server renders
            sp.set_var("UI_TX", sp.add(-240, sp.mod(sp.mul(sp.var("CLD_LOAD_ANIM"), 48), 380))),
            sp.call_proc("gfx_rect", [sp.var("UI_TX"), 137, 110, 3, "#1a73e8"]),
        ]),
        # Compact live status pill on right side of bookmarks bar (x=140..236, y=134..119)
        sp.call_proc("gfx_round_rect", [140, 134, 96, 15, 4, "#e8f0fe"]),
        sp.set_var("BM_LBL", sp.letter_of(sp.add(sp.mod(sp.var("CLD_LOAD_ANIM"), 4), 1), "◐◓◑◒")),
        sp.if_else(sp.land(sp.gt(sp.var("CLD_BTOT"), 0), sp.eq(sp.var("CLD_FID"), sp.var("CLD_EXPECT_FID"))), [
            sp.call_proc("gfx_draw_text", [
                sp.join_all(sp.var("BM_LBL"), " ", sp.var("CLD_LOAD_MSG"), " ", sp.var("CLD_BIDX"), "/", sp.var("CLD_BTOT")),
                144, 131, 90, "#0b57d0", 8, 1,
            ]),
        ], [
            sp.call_proc("gfx_draw_text", [
                sp.join_all(sp.var("BM_LBL"), " ", sp.var("CLD_LOAD_MSG"), " ", sp.floor(sp.sub(sp.timer(), sp.var("CLD_LOAD_T"))), "s"),
                144, 131, 90, "#0b57d0", 8, 1,
            ]),
        ]),
    ])

    # browser_draw_devtools()
    sp.fill_proc("browser_draw_devtools", [
        sp.call_proc("gfx_rect", [-240, -105, 480, 75, "#202124"]),
        sp.call_proc("gfx_line", [-240, -105, 240, -105, "#4a4d52", 1]),
        sp.call_proc("gfx_draw_text", ["DevTools Console", -232, -108, 160, "#8ab4f8", 10, 1]),
        sp.call_proc("gfx_round_rect", [140, -108, 90, 16, 4, "#1a73e8"]),
        sp.call_proc("gfx_draw_text", ["> JS実行", 152, -110, 76, "#ffffff", 9, 1]),
        sp.call_proc("ui_add_hit", [140, -108, 230, -124, "repl", ""]),
        # Show last 4 console lines
        sp.set_var("DT_Y", -126),
        sp.set_var("DT_I", sp.sub(sp.list_len("JS_CONSOLE"), 3)),
        sp.if_(sp.lt(sp.var("DT_I"), 1), [sp.set_var("DT_I", 1)]),
        sp.repeat_until(sp.gt(sp.var("DT_I"), sp.list_len("JS_CONSOLE")), [
            sp.call_proc("gfx_draw_text", [
                sp.item_of("JS_CONSOLE", sp.var("DT_I")),
                -232, sp.var("DT_Y"), 460, "#81c995", 9, 1,
            ]),
            sp.change_var("DT_Y", -12),
            sp.change_var("DT_I", 1),
        ]),
    ])

    # browser_redraw()
    sp.fill_proc("browser_redraw", [
        sp.set_var("VP_LEFT", -240),
        sp.set_var("VP_W", 471),
        sp.set_var("VP_TOP", 117),
        sp.if_else(sp.eq(sp.var("DEVTOOLS_OPEN"), 1), [
            sp.set_var("VP_BOT", -104),
        ], [
            sp.set_var("VP_BOT", -180),
        ]),
        # Skip pen_clear() in cloud modes so the Stage backdrop never flashes through during scroll/redraw
        sp.if_(sp.lnot(sp.lor(sp.eq(sp.var("RENDER_MODE"), "dl_cloud"), sp.eq(sp.var("RENDER_MODE"), "fb_cloud"))), [
            sp.pen_clear(),
        ]),
        sp.if_else(sp.eq(sp.var("RENDER_MODE"), "fb_cloud"), [
            sp.call_proc("gfx_draw_cloud_frame", [sp.var("CLD_FRAME_BUF")]),
        ], [
            sp.if_else(sp.eq(sp.var("RENDER_MODE"), "dl_cloud"), [
                sp.call_proc("gfx_draw_dl_stream", [sp.var("CLD_DL_BUF")]),
            ], [
                sp.if_else(sp.eq(sp.var("RENDER_MODE"), "fb_local"), [
                    sp.call_proc("gfx_draw_local_fb", []),
                ], [
                    sp.call_proc("page_render", []),
                ]),
            ]),
        ]),
        # Single Interactive Scrollbar track, ▲/▼ buttons, and proportional thumb (x=231..240)
        sp.set_var("SB_TRACK_TOP", sp.sub(sp.var("VP_TOP"), 14)),
        sp.set_var("SB_TRACK_H", sp.sub(sp.sub(sp.var("VP_TOP"), sp.var("VP_BOT")), 28)),
        sp.call_proc("gfx_rect", [231, sp.var("VP_TOP"), 9, sp.sub(sp.var("VP_TOP"), sp.var("VP_BOT")), "#eef0f3"]),
        sp.call_proc("gfx_line", [231, sp.var("VP_TOP"), 231, sp.var("VP_BOT"), "#d2d6dc", 1]),
        sp.call_proc("gfx_draw_text", ["▲", 232, sp.sub(sp.var("VP_TOP"), 3), 8, "#5f6368", 8, 1]),
        sp.call_proc("gfx_draw_text", ["▼", 232, sp.add(sp.var("VP_BOT"), 11), 8, "#5f6368", 8, 1]),
        sp.if_(sp.gt(sp.var("DOC_SCROLL_MAX"), 0), [
            sp.set_var("SB_H", sp.round(sp.mul(sp.var("SB_TRACK_H"), sp.div(sp.sub(sp.var("VP_TOP"), sp.var("VP_BOT")), sp.add(sp.sub(sp.var("VP_TOP"), sp.var("VP_BOT")), sp.var("DOC_SCROLL_MAX")))))),
            sp.if_(sp.lt(sp.var("SB_H"), 22), [sp.set_var("SB_H", 22)]),
            sp.if_(sp.gt(sp.var("SB_H"), sp.sub(sp.var("SB_TRACK_H"), 4)), [sp.set_var("SB_H", sp.sub(sp.var("SB_TRACK_H"), 4))]),
            sp.set_var("SB_POS_PCT", sp.div(sp.var("SCROLL_Y"), sp.var("DOC_SCROLL_MAX"))),
            sp.if_(sp.lt(sp.var("SB_POS_PCT"), 0), [sp.set_var("SB_POS_PCT", 0)]),
            sp.if_(sp.gt(sp.var("SB_POS_PCT"), 1), [sp.set_var("SB_POS_PCT", 1)]),
            sp.set_var("SB_Y", sp.sub(sp.var("SB_TRACK_TOP"), sp.mul(sp.var("SB_POS_PCT"), sp.sub(sp.var("SB_TRACK_H"), sp.var("SB_H"))))),
            sp.call_proc("gfx_round_rect", [232, sp.var("SB_Y"), 7, sp.var("SB_H"), 3, "#7f868d"]),
        ]),
        sp.set_var("DT_CLIP", 0),
        sp.if_(sp.eq(sp.var("DEVTOOLS_OPEN"), 1), [
            sp.call_proc("browser_draw_devtools", []),
        ]),
        sp.call_proc("browser_draw_chrome", []),
        sp.if_(sp.eq(sp.var("CLD_LOADING"), 1), [
            sp.call_proc("browser_draw_loading_bar", []),
        ]),
        sp.set_var("DIRTY", 0),
    ])

    # browser_handle_click(mx, my)
    sp.fill_proc("browser_handle_click", [
        # 1. Check Chrome UI hitboxes first
        sp.set_var("HIT_I", 1),
        sp.repeat(sp.list_len("UI_X1"), [
            sp.if_(sp.land(
                sp.land(sp.lnot(sp.lt(sp.arg("mx"), sp.item_of("UI_X1", sp.var("HIT_I")))), sp.lnot(sp.gt(sp.arg("mx"), sp.item_of("UI_X2", sp.var("HIT_I"))))),
                sp.land(sp.lnot(sp.gt(sp.arg("my"), sp.item_of("UI_Y1", sp.var("HIT_I")))), sp.lnot(sp.lt(sp.arg("my"), sp.item_of("UI_Y2", sp.var("HIT_I"))))),
            ), [
                sp.set_var("GSTR", sp.item_of("UI_ACT", sp.var("HIT_I"))),
                sp.set_var("GSTR2", sp.item_of("UI_ARG", sp.var("HIT_I"))),
                sp.if_(sp.eq(sp.var("GSTR"), "tab_sel"), [
                    sp.if_else(sp.lor(sp.eq(sp.var("RENDER_MODE"), "fb_cloud"), sp.eq(sp.var("RENDER_MODE"), "dl_cloud")), [sp.call_proc("cloud_send_cmd", [sp.join("SWITCH:", sp.var("GSTR2"))])], [sp.call_proc("browser_switch_tab", [sp.var("GSTR2")])]),
                    sp.stop_this_script(),
                ]),
                sp.if_(sp.eq(sp.var("GSTR"), "tab_close"), [
                    sp.if_else(sp.lor(sp.eq(sp.var("RENDER_MODE"), "fb_cloud"), sp.eq(sp.var("RENDER_MODE"), "dl_cloud")), [sp.call_proc("cloud_send_cmd", [sp.join("CLOSETAB:", sp.var("GSTR2"))])], [sp.call_proc("browser_close_tab", [sp.var("GSTR2")])]),
                    sp.stop_this_script(),
                ]),
                sp.if_(sp.eq(sp.var("GSTR"), "tab_new"), [
                    sp.if_else(sp.lor(sp.eq(sp.var("RENDER_MODE"), "fb_cloud"), sp.eq(sp.var("RENDER_MODE"), "dl_cloud")), [sp.call_proc("cloud_send_cmd", ["NEWTAB:"])], [sp.call_proc("browser_new_tab", ["chrome://newtab"])]),
                    sp.stop_this_script(),
                ]),
                sp.if_(sp.eq(sp.var("GSTR"), "nav"), [
                    sp.call_proc("browser_navigate_input", [sp.var("GSTR2")]),
                    sp.stop_this_script(),
                ]),
                sp.if_(sp.eq(sp.var("GSTR"), "reload"), [
                    sp.if_else(sp.lor(sp.eq(sp.var("RENDER_MODE"), "fb_cloud"), sp.eq(sp.var("RENDER_MODE"), "dl_cloud")), [sp.call_proc("cloud_send_cmd", ["RELOAD"])], [sp.call_proc("browser_load_url", [sp.item_of("TAB_URLS", sp.var("ACTIVE_TAB")), 0])]),
                    sp.stop_this_script(),
                ]),
                sp.if_(sp.eq(sp.var("GSTR"), "back"), [
                    sp.if_else(sp.lor(sp.eq(sp.var("RENDER_MODE"), "fb_cloud"), sp.eq(sp.var("RENDER_MODE"), "dl_cloud")), [sp.call_proc("cloud_send_cmd", ["BACK"])], [
                        sp.if_(sp.gt(sp.var("HIST_IDX"), 1), [
                            sp.change_var("HIST_IDX", -1),
                            sp.call_proc("browser_load_url", [sp.item_of("HIST_URLS", sp.var("HIST_IDX")), 0]),
                        ]),
                    ]),
                    sp.stop_this_script(),
                ]),
                sp.if_(sp.eq(sp.var("GSTR"), "fwd"), [
                    sp.if_else(sp.lor(sp.eq(sp.var("RENDER_MODE"), "fb_cloud"), sp.eq(sp.var("RENDER_MODE"), "dl_cloud")), [sp.call_proc("cloud_send_cmd", ["FWD"])], [
                        sp.if_(sp.lt(sp.var("HIST_IDX"), sp.list_len("HIST_URLS")), [
                            sp.change_var("HIST_IDX", 1),
                            sp.call_proc("browser_load_url", [sp.item_of("HIST_URLS", sp.var("HIST_IDX")), 0]),
                        ]),
                    ]),
                    sp.stop_this_script(),
                ]),
                sp.if_(sp.eq(sp.var("GSTR"), "omni"), [
                    sp.call_proc("browser_prompt_omni", []),
                    sp.stop_this_script(),
                ]),
                sp.if_(sp.eq(sp.var("GSTR"), "zoom_in"), [
                    sp.if_else(sp.lor(sp.eq(sp.var("RENDER_MODE"), "fb_cloud"), sp.eq(sp.var("RENDER_MODE"), "dl_cloud")), [
                        sp.call_proc("cloud_send_cmd", ["ZOOM:IN"]),
                    ], [
                        sp.change_var("DOM_ZOOM", 0.15),
                        sp.if_(sp.gt(sp.var("DOM_ZOOM"), 1.3), [sp.set_var("DOM_ZOOM", 1.3)]),
                        sp.set_var("DIRTY", 1),
                    ]),
                    sp.stop_this_script(),
                ]),
                sp.if_(sp.eq(sp.var("GSTR"), "zoom_out"), [
                    sp.if_else(sp.lor(sp.eq(sp.var("RENDER_MODE"), "fb_cloud"), sp.eq(sp.var("RENDER_MODE"), "dl_cloud")), [
                        sp.call_proc("cloud_send_cmd", ["ZOOM:OUT"]),
                    ], [
                        sp.change_var("DOM_ZOOM", -0.15),
                        sp.if_(sp.lt(sp.var("DOM_ZOOM"), 0.65), [sp.set_var("DOM_ZOOM", 0.65)]),
                        sp.set_var("DIRTY", 1),
                    ]),
                    sp.stop_this_script(),
                ]),
                sp.if_(sp.eq(sp.var("GSTR"), "sb_up"), [
                    sp.call_proc("browser_scroll_by", [-56, -240]),
                    sp.stop_this_script(),
                ]),
                sp.if_(sp.eq(sp.var("GSTR"), "sb_dn"), [
                    sp.call_proc("browser_scroll_by", [56, 240]),
                    sp.stop_this_script(),
                ]),
                sp.if_(sp.eq(sp.var("GSTR"), "bm_add"), [
                    sp.set_var("BM_SYNC_U", sp.item_of("TAB_URLS", sp.var("ACTIVE_TAB"))),
                    sp.set_var("BM_SYNC_T", sp.item_of("TAB_TITLES", sp.var("ACTIVE_TAB"))),
                    sp.if_(sp.eq(sp.item_num_of("BM_URLS", sp.var("BM_SYNC_U")), 0), [
                        sp.list_add("BM_URLS", sp.var("BM_SYNC_U")),
                        sp.list_add("BM_TITLES", sp.var("BM_SYNC_T")),
                    ]),
                    sp.if_(sp.gt(sp.var("☁ PING"), 0), [
                        sp.call_proc("cloud_send_cmd", [sp.join_all("BM_ADD:", sp.var("BM_SYNC_T"), "|", sp.var("BM_SYNC_U"))]),
                    ]),
                    sp.call_proc("js_console_log", ["INFO", sp.join("ブックマーク追加: ", sp.var("BM_SYNC_T"))]),
                    sp.set_var("DIRTY", 1),
                    sp.stop_this_script(),
                ]),
                sp.if_(sp.eq(sp.var("GSTR"), "bm_page"), [
                    sp.call_proc("browser_load_url", ["chrome://bookmarks", 1]),
                    sp.if_(sp.gt(sp.var("☁ PING"), 0), [
                        sp.call_proc("cloud_send_cmd", ["BM_SYNC"]),
                    ]),
                    sp.stop_this_script(),
                ]),
                sp.if_(sp.eq(sp.var("GSTR"), "settings_page"), [
                    sp.call_proc("browser_load_url", ["chrome://settings", 1]),
                    sp.stop_this_script(),
                ]),
                sp.if_(sp.eq(sp.var("GSTR"), "theme"), [
                    sp.set_var("DARK_MODE", sp.sub(1, sp.var("DARK_MODE"))),
                    sp.set_var("DIRTY", 1),
                    sp.stop_this_script(),
                ]),
                sp.if_(sp.eq(sp.var("GSTR"), "devtools"), [
                    sp.set_var("DEVTOOLS_OPEN", sp.sub(1, sp.var("DEVTOOLS_OPEN"))),
                    sp.if_else(sp.lor(sp.eq(sp.var("RENDER_MODE"), "fb_cloud"), sp.eq(sp.var("RENDER_MODE"), "dl_cloud")), [
                        sp.call_proc("cloud_send_cmd", [sp.join("DEVTOOLS:", sp.var("DEVTOOLS_OPEN"))]),
                    ], [
                        sp.set_var("DIRTY", 1),
                    ]),
                    sp.stop_this_script(),
                ]),
                sp.if_(sp.eq(sp.var("GSTR"), "repl"), [
                    sp.ask_and_wait("JSコードを入力:"),
                    sp.if_(sp.gt(sp.length(sp.answer()), 0), [
                        sp.if_else(sp.lor(sp.eq(sp.var("RENDER_MODE"), "fb_cloud"), sp.eq(sp.var("RENDER_MODE"), "dl_cloud")), [
                            sp.call_proc("cloud_send_cmd", [sp.join("REPL:", sp.answer())]),
                        ], [
                            sp.call_proc("js_run_code", [sp.answer()]),
                            sp.set_var("DIRTY", 1),
                        ]),
                    ]),
                    sp.stop_this_script(),
                ]),
            ]),
            sp.change_var("HIT_I", 1),
        ]),
        # 2. Check scrollbar track drag/jump first (x=229..240)
        sp.if_(sp.land(
            sp.land(sp.gt(sp.arg("mx"), 228), sp.gt(sp.var("DOC_SCROLL_MAX"), 0)),
            sp.land(sp.lt(sp.arg("my"), sp.sub(sp.var("VP_TOP"), 13)), sp.gt(sp.arg("my"), sp.add(sp.var("VP_BOT"), 13))),
        ), [
            sp.set_var("SB_DRAG", 1),
            sp.set_var("SB_PCT", sp.div(sp.sub(sp.var("SB_TRACK_TOP"), sp.arg("my")), sp.sub(sp.var("SB_TRACK_H"), sp.var("SB_H")))),
            sp.if_(sp.lt(sp.var("SB_PCT"), 0), [sp.set_var("SB_PCT", 0)]),
            sp.if_(sp.gt(sp.var("SB_PCT"), 1), [sp.set_var("SB_PCT", 1)]),
            sp.if_else(sp.lor(sp.eq(sp.var("RENDER_MODE"), "fb_cloud"), sp.eq(sp.var("RENDER_MODE"), "dl_cloud")), [
                sp.set_var("SCROLL_Y", sp.round(sp.mul(sp.var("SB_PCT"), sp.var("DOC_SCROLL_MAX")))),
                sp.call_proc("cloud_send_cmd", [sp.join("SCROLLTO:", sp.round(sp.mul(sp.var("SB_PCT"), 1000)))]),
            ], [
                sp.set_var("SCROLL_Y", sp.round(sp.mul(sp.var("SB_PCT"), sp.var("DOC_SCROLL_MAX")))),
                sp.set_var("DIRTY", 1),
            ]),
            sp.stop_this_script(),
        ]),
        # 3. Check page content hitboxes ONLY when click is strictly inside viewport
        sp.if_(sp.land(sp.lt(sp.arg("my"), sp.var("VP_TOP")), sp.gt(sp.arg("my"), sp.var("VP_BOT"))), [
            # In live Chromium cloud mode, forward exact viewport click directly to Blink!
            sp.if_(sp.lor(sp.eq(sp.var("RENDER_MODE"), "fb_cloud"), sp.eq(sp.var("RENDER_MODE"), "dl_cloud")), [
                sp.call_proc("cloud_send_cmd", [sp.join_all("CLICK:", sp.round(sp.sub(sp.arg("mx"), sp.var("VP_LEFT"))), ":", sp.round(sp.sub(sp.var("VP_TOP"), sp.arg("my"))))]),
                sp.stop_this_script(),
            ]),
            sp.set_var("HIT_I", 1),
            sp.repeat(sp.list_len("HIT_X1"), [
                sp.if_(sp.land(
                    sp.land(sp.gt(sp.arg("mx"), sp.item_of("HIT_X1", sp.var("HIT_I"))), sp.lt(sp.arg("mx"), sp.item_of("HIT_X2", sp.var("HIT_I")))),
                    sp.land(sp.lt(sp.arg("my"), sp.item_of("HIT_Y1", sp.var("HIT_I"))), sp.gt(sp.arg("my"), sp.item_of("HIT_Y2", sp.var("HIT_I")))),
                ), [
                    sp.if_else(sp.eq(sp.item_of("HIT_TYPE", sp.var("HIT_I")), "link"), [
                        sp.call_proc("browser_load_url", [sp.item_of("HIT_DATA", sp.var("HIT_I")), 1]),
                    ], [
                        sp.if_else(sp.eq(sp.item_of("HIT_TYPE", sp.var("HIT_I")), "details"), [
                            sp.set_var("ACT_NI", sp.item_of("HIT_DATA", sp.var("HIT_I"))),
                            sp.list_replace("DOM_OPEN", sp.var("ACT_NI"), sp.sub(1, sp.item_of("DOM_OPEN", sp.var("ACT_NI")))),
                            sp.set_var("DIRTY", 1),
                        ], [
                            sp.set_var("FRM_HIT_TY", sp.item_of("HIT_TYPE", sp.var("HIT_I"))),
                            sp.if_else(sp.eq(sp.var("FRM_HIT_TY"), "range"), [
                                # 1-click proportional range slider snapped to step
                                sp.set_var("ACT_NI", sp.item_of("HIT_DATA", sp.var("HIT_I"))),
                                sp.set_var("FRM_MIN", sp.add(sp.item_of("DOM_MIN", sp.var("ACT_NI")), 0)),
                                sp.set_var("FRM_MAX", sp.add(sp.item_of("DOM_MAX", sp.var("ACT_NI")), 0)),
                                sp.if_(sp.lnot(sp.gt(sp.var("FRM_MAX"), sp.var("FRM_MIN"))), [sp.set_var("FRM_MAX", sp.add(sp.var("FRM_MIN"), 100))]),
                                sp.set_var("FRM_STEP", sp.add(sp.item_of("DOM_STEP", sp.var("ACT_NI")), 0)),
                                sp.if_(sp.lnot(sp.gt(sp.var("FRM_STEP"), 0)), [sp.set_var("FRM_STEP", 1)]),
                                sp.set_var("FRM_PCT", sp.div(sp.sub(sp.arg("mx"), sp.add(sp.item_of("LAY_X", sp.var("ACT_NI")), 6)), sp.sub(sp.item_of("LAY_W", sp.var("ACT_NI")), 44))),
                                sp.if_(sp.lt(sp.var("FRM_PCT"), 0), [sp.set_var("FRM_PCT", 0)]),
                                sp.if_(sp.gt(sp.var("FRM_PCT"), 1), [sp.set_var("FRM_PCT", 1)]),
                                sp.set_var("FRM_NUM", sp.add(sp.var("FRM_MIN"), sp.mul(sp.round(sp.div(sp.mul(sp.var("FRM_PCT"), sp.sub(sp.var("FRM_MAX"), sp.var("FRM_MIN"))), sp.var("FRM_STEP"))), sp.var("FRM_STEP")))),
                                sp.if_(sp.lt(sp.var("FRM_NUM"), sp.var("FRM_MIN")), [sp.set_var("FRM_NUM", sp.var("FRM_MIN"))]),
                                sp.if_(sp.gt(sp.var("FRM_NUM"), sp.var("FRM_MAX")), [sp.set_var("FRM_NUM", sp.var("FRM_MAX"))]),
                                sp.list_replace("DOM_VAL", sp.var("ACT_NI"), sp.var("FRM_NUM")),
                                sp.set_var("FRM_OC", sp.item_of("DOM_ONCHANGE", sp.var("ACT_NI"))),
                                sp.if_(sp.gt(sp.length(sp.var("FRM_OC")), 0), [sp.call_proc("js_exec_block", [sp.var("FRM_OC")])]),
                                sp.set_var("DIRTY", 1),
                            ], [
                            sp.if_else(sp.eq(sp.var("FRM_HIT_TY"), "select"), [
                                # Numbered dropdown selection
                                sp.set_var("ACT_NI", sp.item_of("HIT_DATA", sp.var("HIT_I"))),
                                sp.set_var("FRM_SEL_OPTS", sp.item_of("DOM_OPTS", sp.var("ACT_NI"))),
                                sp.ask_and_wait(sp.join("番号または文字で選択 (", sp.join(sp.var("FRM_SEL_OPTS"), "):"))),
                                sp.if_(sp.gt(sp.length(sp.answer()), 0), [
                                    sp.set_var("FRM_SEL_PICK", sp.answer()),
                                    sp.set_var("FRM_NUM", sp.add(sp.var("FRM_SEL_PICK"), 0)),
                                    sp.if_else(sp.gt(sp.var("FRM_NUM"), 0), [
                                        # Walk 1-based option index separated by |
                                        sp.set_var("FRM_SEL_I", 1),
                                        sp.set_var("FRM_SEL_CNT", 1),
                                        sp.set_var("FRM_SEL_BUF", ""),
                                        sp.repeat_until(sp.gt(sp.var("FRM_SEL_I"), sp.length(sp.var("FRM_SEL_OPTS"))), [
                                            sp.if_else(sp.eq(sp.letter_of(sp.var("FRM_SEL_I"), sp.var("FRM_SEL_OPTS")), "|"), [
                                                sp.if_(sp.eq(sp.var("FRM_SEL_CNT"), sp.var("FRM_NUM")), [
                                                    sp.set_var("FRM_SEL_PICK", sp.var("FRM_SEL_BUF")),
                                                ]),
                                                sp.set_var("FRM_SEL_BUF", ""),
                                                sp.change_var("FRM_SEL_CNT", 1),
                                            ], [
                                                sp.set_var("FRM_SEL_BUF", sp.join(sp.var("FRM_SEL_BUF"), sp.letter_of(sp.var("FRM_SEL_I"), sp.var("FRM_SEL_OPTS")))),
                                            ]),
                                            sp.change_var("FRM_SEL_I", 1),
                                        ]),
                                        sp.if_(sp.eq(sp.var("FRM_SEL_CNT"), sp.var("FRM_NUM")), [
                                            sp.set_var("FRM_SEL_PICK", sp.var("FRM_SEL_BUF")),
                                        ]),
                                    ], []),
                                    sp.list_replace("DOM_VAL", sp.var("ACT_NI"), sp.var("FRM_SEL_PICK")),
                                    sp.set_var("FRM_OC", sp.item_of("DOM_ONCHANGE", sp.var("ACT_NI"))),
                                    sp.if_(sp.gt(sp.length(sp.var("FRM_OC")), 0), [sp.call_proc("js_exec_block", [sp.var("FRM_OC")])]),
                                    sp.set_var("DIRTY", 1),
                                ]),
                            ], [
                            sp.if_else(sp.eq(sp.var("FRM_HIT_TY"), "form_submit_node"), [
                                sp.set_var("ACT_NI", sp.item_of("HIT_DATA", sp.var("HIT_I"))),
                                sp.set_var("FRM_OC", sp.item_of("DOM_ONCLICK", sp.var("ACT_NI"))),
                                sp.if_(sp.gt(sp.length(sp.var("FRM_OC")), 0), [sp.call_proc("js_call_onclick", [sp.var("FRM_OC")])]),
                                # Walk ancestor <form>
                                sp.set_var("FRM_ROOT", 0),
                                sp.set_var("FRM_CUR", sp.item_of("DOM_PARENT", sp.var("ACT_NI"))),
                                sp.repeat_until(sp.lor(sp.lt(sp.var("FRM_CUR"), 1), sp.gt(sp.var("FRM_ROOT"), 0)), [
                                    sp.if_(sp.eq(sp.item_of("DOM_TAG", sp.var("FRM_CUR")), "form"), [sp.set_var("FRM_ROOT", sp.var("FRM_CUR"))]),
                                    sp.set_var("FRM_CUR", sp.item_of("DOM_PARENT", sp.var("FRM_CUR"))),
                                ]),
                                sp.set_var("FRM_ACT", ""),
                                sp.if_(sp.gt(sp.var("FRM_ROOT"), 0), [sp.set_var("FRM_ACT", sp.item_of("DOM_ACTION", sp.var("FRM_ROOT")))]),
                                # Serialize all named inputs/textareas/selects inside form (or whole page)
                                sp.set_var("FRM_QS", ""),
                                sp.set_var("FRM_NI", 1),
                                sp.repeat(sp.list_len("DOM_TAG"), [
                                    sp.if_(sp.contains("|input|textarea|select|", sp.join_all("|", sp.item_of("DOM_TAG", sp.var("FRM_NI")), "|")), [
                                        sp.set_var("FRM_IN", 0),
                                        sp.if_else(sp.eq(sp.var("FRM_ROOT"), 0), [
                                            sp.set_var("FRM_IN", 1),
                                        ], [
                                            sp.set_var("FRM_CUR", sp.item_of("DOM_PARENT", sp.var("FRM_NI"))),
                                            sp.repeat_until(sp.lor(sp.lt(sp.var("FRM_CUR"), 1), sp.eq(sp.var("FRM_IN"), 1)), [
                                                sp.if_(sp.eq(sp.var("FRM_CUR"), sp.var("FRM_ROOT")), [sp.set_var("FRM_IN", 1)]),
                                                sp.set_var("FRM_CUR", sp.item_of("DOM_PARENT", sp.var("FRM_CUR"))),
                                            ]),
                                        ]),
                                        sp.set_var("FRM_NM", sp.item_of("DOM_NAME", sp.var("FRM_NI"))),
                                        sp.if_(sp.land(sp.eq(sp.var("FRM_IN"), 1), sp.gt(sp.length(sp.var("FRM_NM")), 0)), [
                                            sp.set_var("FRM_TY", sp.item_of("DOM_TYPE", sp.var("FRM_NI"))),
                                            sp.if_else(sp.lor(sp.eq(sp.var("FRM_TY"), "checkbox"), sp.eq(sp.var("FRM_TY"), "radio")), [
                                                sp.if_(sp.eq(sp.item_of("DOM_OPEN", sp.var("FRM_NI")), 1), [
                                                    sp.if_(sp.gt(sp.length(sp.var("FRM_QS")), 0), [sp.set_var("FRM_QS", sp.join(sp.var("FRM_QS"), "&"))]),
                                                    sp.set_var("FRM_QS", sp.join_all(sp.var("FRM_QS"), sp.var("FRM_NM"), "=", sp.item_of("DOM_VAL", sp.var("FRM_NI")))),
                                                ]),
                                            ], [
                                                sp.if_(sp.lnot(sp.contains("|submit|reset|button|", sp.join_all("|", sp.var("FRM_TY"), "|"))), [
                                                    sp.if_(sp.gt(sp.length(sp.var("FRM_QS")), 0), [sp.set_var("FRM_QS", sp.join(sp.var("FRM_QS"), "&"))]),
                                                    sp.set_var("FRM_QS", sp.join_all(sp.var("FRM_QS"), sp.var("FRM_NM"), "=", sp.item_of("DOM_VAL", sp.var("FRM_NI")))),
                                                ]),
                                            ]),
                                        ]),
                                    ]),
                                    sp.change_var("FRM_NI", 1),
                                ]),
                                sp.call_proc("js_console_log", ["INFO", sp.join("FORM SUBMIT: ", sp.var("FRM_QS"))]),
                                sp.if_else(sp.gt(sp.length(sp.var("FRM_ACT")), 0), [
                                    sp.if_else(sp.contains(sp.var("FRM_ACT"), "?"), [
                                        sp.call_proc("browser_navigate_input", [sp.join_all(sp.var("FRM_ACT"), "&", sp.var("FRM_QS"))]),
                                    ], [
                                        sp.call_proc("browser_navigate_input", [sp.join_all(sp.var("FRM_ACT"), "?", sp.var("FRM_QS"))]),
                                    ]),
                                ], [
                                    sp.set_var("DIRTY", 1),
                                ]),
                            ], [
                            sp.if_else(sp.eq(sp.var("FRM_HIT_TY"), "form_reset_node"), [
                                sp.set_var("ACT_NI", sp.item_of("HIT_DATA", sp.var("HIT_I"))),
                                sp.set_var("FRM_NI", 1),
                                sp.repeat(sp.list_len("DOM_TAG"), [
                                    sp.if_(sp.contains("|input|textarea|select|", sp.join_all("|", sp.item_of("DOM_TAG", sp.var("FRM_NI")), "|")), [
                                        sp.list_replace("DOM_VAL", sp.var("FRM_NI"), sp.item_of("DOM_DEFVAL", sp.var("FRM_NI"))),
                                        sp.if_(sp.lor(sp.eq(sp.item_of("DOM_TYPE", sp.var("FRM_NI")), "checkbox"), sp.eq(sp.item_of("DOM_TYPE", sp.var("FRM_NI")), "radio")), [
                                            sp.list_replace("DOM_OPEN", sp.var("FRM_NI"), 0),
                                        ]),
                                    ]),
                                    sp.change_var("FRM_NI", 1),
                                ]),
                                sp.call_proc("js_console_log", ["INFO", "フォームをリセットしました"]),
                                sp.set_var("DIRTY", 1),
                            ], [
                            sp.if_else(sp.eq(sp.var("FRM_HIT_TY"), "input"), [
                                sp.set_var("ACT_NI", sp.item_of("HIT_DATA", sp.var("HIT_I"))),
                                sp.set_var("ACT_TYPE", sp.item_of("DOM_TYPE", sp.var("ACT_NI"))),
                                sp.if_else(sp.eq(sp.var("ACT_TYPE"), "checkbox"), [
                                    sp.list_replace("DOM_OPEN", sp.var("ACT_NI"), sp.sub(1, sp.item_of("DOM_OPEN", sp.var("ACT_NI")))),
                                ], [
                                    sp.if_else(sp.eq(sp.var("ACT_TYPE"), "radio"), [
                                        # Mutual exclusion across same name attribute!
                                        sp.set_var("FRM_RAD_N", sp.item_of("DOM_NAME", sp.var("ACT_NI"))),
                                        sp.if_(sp.gt(sp.length(sp.var("FRM_RAD_N")), 0), [
                                            sp.set_var("FRM_NI", 1),
                                            sp.repeat(sp.list_len("DOM_TAG"), [
                                                sp.if_(sp.land(sp.eq(sp.item_of("DOM_TYPE", sp.var("FRM_NI")), "radio"), sp.eq(sp.item_of("DOM_NAME", sp.var("FRM_NI")), sp.var("FRM_RAD_N"))), [
                                                    sp.list_replace("DOM_OPEN", sp.var("FRM_NI"), 0),
                                                ]),
                                                sp.change_var("FRM_NI", 1),
                                            ]),
                                        ]),
                                        sp.list_replace("DOM_OPEN", sp.var("ACT_NI"), 1),
                                    ], [
                                        sp.if_else(sp.eq(sp.var("ACT_TYPE"), "color"), [
                                            sp.ask_and_wait("色を入力 (#rrggbb 例: #ff5722):"),
                                        ], [
                                            sp.if_else(sp.eq(sp.var("ACT_TYPE"), "number"), [
                                                sp.ask_and_wait(sp.join_all("数値を入力 (", sp.item_of("DOM_MIN", sp.var("ACT_NI")), "〜", sp.item_of("DOM_MAX", sp.var("ACT_NI")), "):")),
                                            ], [
                                                sp.if_else(sp.contains("|date|datetime-local|month|week|", sp.join_all("|", sp.var("ACT_TYPE"), "|")), [
                                                    sp.ask_and_wait("日付を入力 (例: 2026-12-30):"),
                                                ], [
                                                    sp.if_else(sp.eq(sp.var("ACT_TYPE"), "time"), [
                                                        sp.ask_and_wait("時刻を入力 (例: 14:30):"),
                                                    ], [
                                                        sp.if_else(sp.eq(sp.var("ACT_TYPE"), "file"), [
                                                            sp.ask_and_wait("ファイル名を入力 (例: photo.png):"),
                                                        ], [
                                                            sp.ask_and_wait("入力値を変更:"),
                                                        ]),
                                                    ]),
                                                ]),
                                            ]),
                                        ]),
                                        sp.set_var("FRM_V", sp.answer()),
                                        sp.if_(sp.eq(sp.var("ACT_TYPE"), "number"), [
                                            sp.set_var("FRM_NUM", sp.add(sp.var("FRM_V"), 0)),
                                            sp.set_var("FRM_MIN", sp.add(sp.item_of("DOM_MIN", sp.var("ACT_NI")), 0)),
                                            sp.set_var("FRM_MAX", sp.add(sp.item_of("DOM_MAX", sp.var("ACT_NI")), 0)),
                                            sp.if_(sp.lt(sp.var("FRM_NUM"), sp.var("FRM_MIN")), [sp.set_var("FRM_NUM", sp.var("FRM_MIN"))]),
                                            sp.if_(sp.land(sp.gt(sp.var("FRM_MAX"), sp.var("FRM_MIN")), sp.gt(sp.var("FRM_NUM"), sp.var("FRM_MAX"))), [sp.set_var("FRM_NUM", sp.var("FRM_MAX"))]),
                                            sp.set_var("FRM_V", sp.var("FRM_NUM")),
                                        ]),
                                        sp.list_replace("DOM_VAL", sp.var("ACT_NI"), sp.var("FRM_V")),
                                    ]),
                                ]),
                                sp.set_var("FRM_OC", sp.item_of("DOM_ONCHANGE", sp.var("ACT_NI"))),
                                sp.if_(sp.gt(sp.length(sp.var("FRM_OC")), 0), [sp.call_proc("js_exec_block", [sp.var("FRM_OC")])]),
                                sp.set_var("DIRTY", 1),
                            ], [
                                sp.set_var("GSTR", sp.item_of("HIT_DATA", sp.var("HIT_I"))),
                                sp.if_else(sp.eq(sp.var("GSTR"), "mhtml_show"), [
                                    sp.show_list("MHTML_IMPORT"),
                                ], [
                                    sp.if_else(sp.eq(sp.var("GSTR"), "mhtml_load"), [
                                        sp.call_proc("browser_import_mhtml", []),
                                    ], [
                                        sp.if_else(sp.eq(sp.var("GSTR"), "mhtml_clear"), [
                                            sp.list_delete_all("MHTML_IMPORT"),
                                            sp.hide_list("MHTML_IMPORT"),
                                            sp.call_proc("js_console_log", ["INFO", "MHTML_IMPORT をクリア"]),
                                            sp.set_var("DIRTY", 1),
                                        ], [
                                            sp.if_else(sp.eq(sp.var("GSTR"), "browser_omni"), [
                                                sp.call_proc("browser_prompt_omni", []),
                                            ], [
                                                sp.if_else(sp.eq(sp.var("GSTR"), "html_paste"), [
                                                    sp.call_proc("browser_paste_html", []),
                                                ], [
                                                    sp.if_else(sp.eq(sp.var("GSTR"), "html_sample"), [
                                                        sp.call_proc("browser_load_raw_html", [
                                                            "<!DOCTYPE html><html><head><title>サンプル統合型サイト</title><style>/* sample */ body{background:#f0f4ff;color:#1f2430;padding:8px;}.hero{background:linear-gradient(120deg,#0b57d0,#00acc1);color:#fff;border-radius:10px;padding:10px;text-align:center;}.hero h1{font-size:17px;color:#fff;}.cards{display:grid;grid-template-columns:2;gap:6px;margin:6px;}.card{background:#fff;border:1px solid #d0d7e4;border-radius:8px;padding:6px;}</style></head><body><div class=\"hero\"><h1>統合型HTML ライブデモ</h1><p>コピペするだけでCSSとJSが動きます</p></div><div class=\"cards\"><div class=\"card\"><h2>カウント</h2><p id=\"cnt\">0</p><button id=\"inc\" onclick=\"addOne()\">＋1 増やす</button></div><div class=\"card\"><h2>テーマ</h2><button onclick=\"toggleBg()\">背景色を変更</button></div></div><script>let count = 0; function addOne(){ count++; document.getElementById(\"cnt\").innerText = \"クリック数: \" + count; } function toggleBg(){ document.body.style.background = \"#1e293b\"; }</script></body></html>"
                                                        ]),
                                                    ], [
                                                        sp.if_else(sp.eq(sp.var("GSTR"), "html_export"), [
                                                            sp.list_delete_all("MHTML_IMPORT"),
                                                            sp.list_add("MHTML_IMPORT", sp.var("CUSTOM_HTML")),
                                                            sp.show_list("MHTML_IMPORT"),
                                                            sp.call_proc("js_console_log", ["INFO", "CUSTOM_HTMLをMHTML_IMPORTへ出力"]),
                                                            sp.set_var("DIRTY", 1),
                                                        ], [
                                                            sp.if_else(sp.contains(sp.var("GSTR"), "form_submit:"), [
                                                                # Format: form_submit:<url_prefix>|<input_id>
                                                                sp.set_var("FS_URL", ""),
                                                                sp.set_var("FS_ID", ""),
                                                                sp.set_var("FS_L", sp.length(sp.var("GSTR"))),
                                                                sp.set_var("FS_P", 13),
                                                                sp.repeat_until(sp.lor(sp.gt(sp.var("FS_P"), sp.var("FS_L")), sp.eq(sp.letter_of(sp.var("FS_P"), sp.var("GSTR")), "|")), [
                                                                    sp.set_var("FS_URL", sp.join(sp.var("FS_URL"), sp.letter_of(sp.var("FS_P"), sp.var("GSTR")))),
                                                                    sp.change_var("FS_P", 1),
                                                                ]),
                                                                sp.change_var("FS_P", 1),
                                                                sp.repeat_until(sp.gt(sp.var("FS_P"), sp.var("FS_L")), [
                                                                    sp.set_var("FS_ID", sp.join(sp.var("FS_ID"), sp.letter_of(sp.var("FS_P"), sp.var("GSTR")))),
                                                                    sp.change_var("FS_P", 1),
                                                                ]),
                                                                sp.set_var("FS_VAL", ""),
                                                                sp.set_var("FS_NI", sp.item_num_of("DOM_ID", sp.var("FS_ID"))),
                                                                sp.if_(sp.gt(sp.var("FS_NI"), 0), [
                                                                    sp.set_var("FS_VAL", sp.item_of("DOM_VAL", sp.var("FS_NI"))),
                                                                ]),
                                                                sp.if_(sp.lt(sp.length(sp.var("FS_VAL")), 1), [
                                                                    sp.ask_and_wait("検索語・入力値を入力:"),
                                                                    sp.set_var("FS_VAL", sp.answer()),
                                                                    sp.if_(sp.gt(sp.var("FS_NI"), 0), [
                                                                        sp.list_replace("DOM_VAL", sp.var("FS_NI"), sp.var("FS_VAL")),
                                                                    ]),
                                                                ]),
                                                                sp.if_(sp.gt(sp.length(sp.var("FS_VAL")), 0), [
                                                                    sp.if_else(sp.eq(sp.var("FS_URL"), "search://"), [
                                                                        sp.call_proc("browser_navigate_input", [sp.var("FS_VAL")]),
                                                                    ], [
                                                                        sp.call_proc("browser_navigate_input", [sp.join(sp.var("FS_URL"), sp.var("FS_VAL"))]),
                                                                    ]),
                                                                ]),
                                                            ], [
                                                                sp.if_else(sp.eq(sp.var("GSTR"), "set_engine:google"), [
                                                                    sp.set_var("SEARCH_ENGINE", "google"),
                                                                    sp.if_else(sp.gt(sp.item_num_of("LS_K", "sc_search_engine"), 0), [
                                                                        sp.list_replace("LS_V", sp.item_num_of("LS_K", "sc_search_engine"), "google"),
                                                                    ], [
                                                                        sp.list_add("LS_K", "sc_search_engine"),
                                                                        sp.list_add("LS_V", "google"),
                                                                    ]),
                                                                    sp.if_(sp.gt(sp.var("☁ PING"), 0), [
                                                                        sp.call_proc("cloud_send_cmd", ["SET_ENGINE:google"]),
                                                                    ]),
                                                                    sp.call_proc("js_console_log", ["INFO", "検索エンジン: Google"]),
                                                                    sp.call_proc("browser_load_url", ["chrome://settings", 0]),
                                                                ], [
                                                                    sp.if_else(sp.eq(sp.var("GSTR"), "set_engine:yahoo"), [
                                                                        sp.set_var("SEARCH_ENGINE", "yahoo"),
                                                                        sp.if_else(sp.gt(sp.item_num_of("LS_K", "sc_search_engine"), 0), [
                                                                            sp.list_replace("LS_V", sp.item_num_of("LS_K", "sc_search_engine"), "yahoo"),
                                                                        ], [
                                                                            sp.list_add("LS_K", "sc_search_engine"),
                                                                            sp.list_add("LS_V", "yahoo"),
                                                                        ]),
                                                                        sp.if_(sp.gt(sp.var("☁ PING"), 0), [
                                                                            sp.call_proc("cloud_send_cmd", ["SET_ENGINE:yahoo"]),
                                                                        ]),
                                                                        sp.call_proc("js_console_log", ["INFO", "検索エンジン: Yahoo! JAPAN"]),
                                                                        sp.call_proc("browser_load_url", ["chrome://settings", 0]),
                                                                    ], [
                                                                        sp.if_else(sp.eq(sp.var("GSTR"), "toggle_theme"), [
                                                                            sp.set_var("DARK_MODE", sp.sub(1, sp.var("DARK_MODE"))),
                                                                            sp.set_var("DIRTY", 1),
                                                                        ], [
                                                                            sp.if_else(sp.eq(sp.var("GSTR"), "bm_sync"), [
                                                                                sp.if_else(sp.gt(sp.var("☁ PING"), 0), [
                                                                                    sp.call_proc("cloud_send_cmd", ["BM_SYNC"]),
                                                                                    sp.call_proc("js_console_log", ["INFO", "Firebaseブックマーク同期要求"]),
                                                                                ], [
                                                                                    sp.call_proc("js_console_log", ["WARN", "オフライン: ローカル一覧を表示中"]),
                                                                                    sp.set_var("DIRTY", 1),
                                                                                ]),
                                                                            ], [
                                                                                sp.if_else(sp.eq(sp.var("GSTR"), "bm_add_prompt"), [
                                                                                    sp.ask_and_wait("追加するURLを入力 (例: https://www.yahoo.co.jp/):"),
                                                                                    sp.set_var("BM_SYNC_U", sp.answer()),
                                                                                    sp.if_(sp.gt(sp.length(sp.var("BM_SYNC_U")), 0), [
                                                                                        sp.ask_and_wait("ブックマーク名を入力:"),
                                                                                        sp.set_var("BM_SYNC_T", sp.answer()),
                                                                                        sp.if_(sp.lt(sp.length(sp.var("BM_SYNC_T")), 1), [sp.set_var("BM_SYNC_T", sp.var("BM_SYNC_U"))]),
                                                                                        sp.if_(sp.eq(sp.item_num_of("BM_URLS", sp.var("BM_SYNC_U")), 0), [
                                                                                            sp.list_add("BM_URLS", sp.var("BM_SYNC_U")),
                                                                                            sp.list_add("BM_TITLES", sp.var("BM_SYNC_T")),
                                                                                        ]),
                                                                                        sp.if_(sp.gt(sp.var("☁ PING"), 0), [
                                                                                            sp.call_proc("cloud_send_cmd", [sp.join_all("BM_ADD:", sp.var("BM_SYNC_T"), "|", sp.var("BM_SYNC_U"))]),
                                                                                        ]),
                                                                                        sp.call_proc("browser_load_url", ["chrome://bookmarks", 0]),
                                                                                    ]),
                                                                                ], [
                                                                                    sp.if_else(sp.contains(sp.var("GSTR"), "bm_del:"), [
                                                                                        sp.set_var("BM_DEL_I", ""),
                                                                                        sp.set_var("FS_P", 8),
                                                                                        sp.repeat_until(sp.gt(sp.var("FS_P"), sp.length(sp.var("GSTR"))), [
                                                                                            sp.set_var("BM_DEL_I", sp.join(sp.var("BM_DEL_I"), sp.letter_of(sp.var("FS_P"), sp.var("GSTR")))),
                                                                                            sp.change_var("FS_P", 1),
                                                                                        ]),
                                                                                        sp.set_var("BM_DEL_I", sp.add(sp.var("BM_DEL_I"), 0)),
                                                                                        sp.if_(sp.land(sp.gt(sp.var("BM_DEL_I"), 0), sp.lnot(sp.gt(sp.var("BM_DEL_I"), sp.list_len("BM_URLS")))), [
                                                                                            sp.set_var("BM_SYNC_U", sp.item_of("BM_URLS", sp.var("BM_DEL_I"))),
                                                                                            sp.list_delete("BM_URLS", sp.var("BM_DEL_I")),
                                                                                            sp.list_delete("BM_TITLES", sp.var("BM_DEL_I")),
                                                                                            sp.if_(sp.gt(sp.var("☁ PING"), 0), [
                                                                                                sp.call_proc("cloud_send_cmd", [sp.join("BM_DEL:", sp.var("BM_SYNC_U"))]),
                                                                                            ]),
                                                                                            sp.call_proc("js_console_log", ["INFO", sp.join("ブックマーク削除: ", sp.var("BM_SYNC_U"))]),
                                                                                            sp.call_proc("browser_load_url", ["chrome://bookmarks", 0]),
                                                                                        ]),
                                                                                    ], [
                                                                                        sp.call_proc("js_call_onclick", [sp.var("GSTR")]),
                                                                                        sp.if_(sp.eq(sp.var("JS_NEEDS_RELOAD_HTML"), 1), [
                                                                                            sp.set_var("JS_NEEDS_RELOAD_HTML", 0),
                                                                                            sp.call_proc("dom_parse_html", [sp.var("JS_CUSTOM_HTML")]),
                                                                                        ]),
                                                                                        sp.set_var("DIRTY", 1),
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
                    ]),
                    sp.stop_this_script(),
                ]),
                sp.change_var("HIT_I", 1),
            ]),
        ]),
    ])

    # browser_init()
    sp.fill_proc("browser_init", [
        sp.hide(),
        sp.pen_up(),
        sp.list_delete_all("TAB_URLS"),
        sp.list_delete_all("TAB_TITLES"),
        sp.list_delete_all("TAB_SCROLL"),
        sp.list_delete_all("HIST_URLS"),
        sp.list_add("TAB_URLS", "chrome://newtab"),
        sp.list_add("TAB_TITLES", "新しいタブ"),
        sp.list_add("TAB_SCROLL", 0),
        sp.list_add("HIST_URLS", "chrome://newtab"),
        sp.set_var("ACTIVE_TAB", 1),
        sp.set_var("HIST_IDX", 1),
        sp.set_var("DARK_MODE", 0),
        sp.set_var("DOM_ZOOM", 0.92),
        sp.set_var("SEARCH_ENGINE", "google"),
        sp.if_(sp.gt(sp.item_num_of("LS_K", "sc_search_engine"), 0), [
            sp.set_var("SEARCH_ENGINE", sp.item_of("LS_V", sp.item_num_of("LS_K", "sc_search_engine"))),
        ]),
        sp.set_var("CLD_LOADING", 0),
        sp.set_var("CLD_LOAD_T", 0),
        sp.set_var("CLD_LOAD_LAST", 0),
        sp.set_var("CLD_LOAD_ANIM", 0),
        sp.set_var("CLD_LOAD_MSG", "通信中"),
        sp.set_var("DEVTOOLS_OPEN", 0),
        sp.set_var("SCROLL_Y", 0),
        sp.set_var("SB_DRAG", 0),
        sp.set_var("SB_H", 36),
        sp.set_var("SB_TRACK_TOP", 103),
        sp.set_var("SB_TRACK_H", 269),
        sp.set_var("WAS_DOWN", 0),
        sp.set_var("RENDER_MODE", "dom"),
        sp.set_var("CLD_LAST", 0),
        sp.set_var("CLD_REQ_SEQ", sp.rand(100, 7900)),
        sp.set_var("CLD_TX_TIME", 0),
        sp.set_var("CLD_HELLO_T", sp.timer()),
        sp.set_var("CLD_HELLO_N", 0),
        sp.set_var("CLD_ACC", ""),
        sp.set_var("CLD_EXPECT_FID", -1),
        sp.set_var("CLD_EXPECT_IDX", 0),
        sp.set_var("CLD_FRAME_BUF", ""),
        sp.set_var("CLD_DL_BUF", ""),
        sp.list_delete_all("CLD_TX_REQ"),
        sp.list_delete_all("CLD_TX_SEQ"),
        sp.list_delete_all("JS_CONSOLE"),
        sp.call_proc("js_console_log", ["INFO", "ScratchChrome 4.0 起動 (ES2026 / HD / Firebase)"]),
        sp.call_proc("browser_load_url", ["chrome://newtab", 0]),
        sp.call_proc("browser_redraw", []),
        # Wake up any already-listening Python/scratchattach server immediately
        sp.call_proc("cloud_send_cmd", ["HELLO"]),
    ])

    # Event Hats
    sp.when_flag_clicked([
        sp.call_proc("browser_init", []),
        sp.forever([
            sp.if_(sp.eq(sp.var("JS_NAV_PENDING"), 1), [
                sp.set_var("JS_NAV_PENDING", 0),
                sp.call_proc("browser_navigate_input", [sp.var("JS_NAV_URL")]),
            ]),
            sp.if_(sp.eq(sp.var("JS_FETCH_PENDING"), 1), [
                sp.set_var("JS_FETCH_PENDING", 0),
                sp.if_(sp.eq(sp.var("☁ PING"), 0), [
                    sp.call_proc("js_console_log", ["WARN", "オフライン: scratchattach 起動で外部 fetch 可"]),
                ]),
                sp.call_proc("cloud_send_cmd", [sp.join("FETCH:", sp.var("JS_FETCH_URL"))]),
            ]),
            sp.call_proc("cloud_pump_tx", []),
            sp.if_(sp.land(
                sp.land(sp.eq(sp.var("☁ PING"), 0), sp.lt(sp.var("CLD_HELLO_N"), 5)),
                sp.gt(sp.sub(sp.timer(), sp.var("CLD_HELLO_T")), 10.0),
            ), [
                sp.set_var("CLD_HELLO_T", sp.timer()),
                sp.change_var("CLD_HELLO_N", 1),
                sp.call_proc("cloud_send_cmd", ["HELLO"]),
            ]),
            sp.if_(sp.land(sp.eq(sp.var("☁ PING"), 1), sp.lnot(sp.eq(sp.var("☁ SEQ"), sp.var("CLD_LAST")))), [
                sp.call_proc("cloud_apply_update", []),
            ]),
            sp.if_(sp.land(sp.eq(sp.var("☁ PING"), 2), sp.land(sp.gt(sp.var("☁ SEQ"), 0), sp.lnot(sp.eq(sp.var("☁ SEQ"), sp.var("CLD_LAST"))))), [
                sp.call_proc("cloud_apply_burst", []),
            ]),
            sp.if_(sp.eq(sp.var("DIRTY"), 1), [
                sp.call_proc("browser_redraw", []),
            ]),
            sp.if_(sp.eq(sp.var("CLD_LOADING"), 1), [
                sp.if_else(sp.gt(sp.sub(sp.timer(), sp.var("CLD_LOAD_T")), 25.0), [
                    sp.set_var("CLD_LOADING", 0),
                    sp.set_var("DIRTY", 1),
                ], [
                    sp.if_(sp.gt(sp.sub(sp.timer(), sp.var("CLD_LOAD_LAST")), 0.18), [
                        sp.set_var("CLD_LOAD_LAST", sp.timer()),
                        sp.change_var("CLD_LOAD_ANIM", 1),
                        sp.call_proc("browser_draw_loading_bar", []),
                    ]),
                ]),
            ]),
            sp.if_else(sp.mouse_down(), [
                sp.if_else(sp.eq(sp.var("WAS_DOWN"), 0), [
                    sp.set_var("WAS_DOWN", 1),
                    sp.call_proc("browser_handle_click", [sp.mouse_x(), sp.mouse_y()]),
                ], [
                    sp.if_(sp.land(sp.eq(sp.var("SB_DRAG"), 1), sp.gt(sp.var("DOC_SCROLL_MAX"), 0)), [
                        sp.set_var("SB_PCT", sp.div(sp.sub(sp.var("SB_TRACK_TOP"), sp.mouse_y()), sp.sub(sp.var("SB_TRACK_H"), sp.var("SB_H")))),
                        sp.if_(sp.lt(sp.var("SB_PCT"), 0), [sp.set_var("SB_PCT", 0)]),
                        sp.if_(sp.gt(sp.var("SB_PCT"), 1), [sp.set_var("SB_PCT", 1)]),
                        sp.if_(sp.lnot(sp.lor(sp.eq(sp.var("RENDER_MODE"), "fb_cloud"), sp.eq(sp.var("RENDER_MODE"), "dl_cloud"))), [
                            sp.set_var("SCROLL_Y", sp.round(sp.mul(sp.var("SB_PCT"), sp.var("DOC_SCROLL_MAX")))),
                            sp.set_var("DIRTY", 1),
                        ]),
                    ]),
                ]),
            ], [
                sp.if_(sp.eq(sp.var("SB_DRAG"), 1), [
                    sp.set_var("SB_DRAG", 0),
                    sp.if_(sp.lor(sp.eq(sp.var("RENDER_MODE"), "fb_cloud"), sp.eq(sp.var("RENDER_MODE"), "dl_cloud")), [
                        sp.call_proc("cloud_send_cmd", [sp.join("SCROLLTO:", sp.round(sp.mul(sp.var("SB_PCT"), 1000)))]),
                    ]),
                ]),
                sp.set_var("WAS_DOWN", 0),
            ]),
        ]),
    ])

    sp.when_key_pressed("down arrow", [
        sp.call_proc("browser_scroll_by", [42, 220]),
    ])

    sp.when_key_pressed("up arrow", [
        sp.call_proc("browser_scroll_by", [-42, -220]),
    ])

    sp.when_key_pressed("s", [
        sp.call_proc("browser_scroll_by", [42, 220]),
    ])

    sp.when_key_pressed("w", [
        sp.call_proc("browser_scroll_by", [-42, -220]),
    ])

    sp.when_key_pressed("space", [
        sp.call_proc("browser_scroll_by", [140, 420]),
    ])

    sp.when_key_pressed("m", [
        sp.call_proc("browser_import_mhtml", []),
    ])
