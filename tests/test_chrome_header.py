#!/usr/bin/env python3
"""Exercise production header layout, painted labels and hit targets headlessly."""
import os
from pathlib import Path
import re
import shlex
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


def function(source, name):
    match = re.search(r"static (?:int|void|ChromeLayout) " + name + r"\([^)]*\)\s*\{", source)
    if not match:
        raise AssertionError(f"missing production helper {name}")
    depth, end = 1, match.end()
    while depth:
        depth += (source[end] == "{") - (source[end] == "}")
        end += 1
    return source[match.start():end]


HARNESS = r'''
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>
#define SB_COLS 28
#define CW 12
#define CH 26
#define UI_FONT
#define UI_DONE
#define TAB_HOVER 1
#define AMBER 2
#define TK_BROWSER 1
#define NFAMILIES 10
ENUM
typedef struct {
    int top, grip_rows, tab_row, tab_capacity, tab_count;
    int settings_row, section_row, list_row, list_capacity, list_count, bottom;
} ChromeLayout;
static int music_visible, music_playing, music_loading;
static int mac_music_menu_visible(void) { return music_visible; }
static int mac_music_playing(void) { return music_playing; }
static int mac_music_loading(void) { return music_loading; }
static void mac_music_compact_label(wchar_t *out,int capacity) {
    if (capacity > 0) { wcsncpy(out,L"#72 01:23 of 50:00",capacity-1);out[capacity-1]=0; }
}
static int g_grid_on,g_grid_ids[64];
static struct { int extra; } g_grid;
#define _snwprintf swprintf
HEADER
static ChromeLayout g_chrome;
static int g_chrome_drag;
static int g_tab_offset, g_settings_open, g_settings_tab, g_setting_offset[3];
static int g_ntabs=4;
typedef struct { int kind,id; struct { int hcount,alt; } t; } TestTab;
typedef TestTab Tab;
static int caption_h(void) { return 0; }
static TestTab tab;
static TestTab *g_tabs[64];
static struct { int light, dark; } FAMILIES[10];
static struct { uint32_t text, detail, dim, red; } g_look={3,4,5,6};
static int chrome_min(int a,int b) { return a<b?a:b; }
static int chrome_max(int a,int b) { return a>b?a:b; }
static int sidebar_x(void) { return 72*CW; }
static int sidebar_w(void) { return SB_COLS*CW; }
static void tab_layout(void) {}
static TestTab *active_tab(void) { return &tab; }
static int chrome_tv_hit(int x,int y,int *idx) { (void)x;(void)y;(void)idx;return HIT_NONE; }
static int chrome_page_hit(int col,int offset,int capacity,int total,int tab,int *direction) {
    (void)col;(void)offset;(void)capacity;(void)total;(void)tab;(void)direction;return 0;
}
static int chrome_item_total(void) { return 10; }
static int font_menu_hit(int item,int col) { (void)item;(void)col;return -1; }
static int chrome_pager_geometry(int offset,int capacity,int total,int tab,int *next,int *counter) {
    (void)offset;(void)capacity;(void)total;(void)tab;(void)next;(void)counter;return 0;
}
static int scheme_index(int key) { return key; }
static float row_y(int r) { return (float)(r*CH); }
static int caf_active;
static int mac_caf_active(void) { return caf_active; }
static int mac_record_active(void) { return 0; }
static int export_active;
static int mac_record_exports_active(void) { return export_active; }
#define DRIP_MS 80
static unsigned GetTickCount(void) { return 80; }
static int g_ndrip=2;
static uint16_t g_drip[]={0x2801,0x2802};
static int fills, glyphs, frames, sides, row_fills;
static struct { int col,row; wchar_t text[32]; uint32_t color; } labels[20];
static float fx,fy,fr,fb;
static void fill_rect(float x,float y,float right,float bottom,uint32_t color,float alpha) {
    assert(right>x && bottom>y && alpha>0 && alpha<=1);
    if(color==TAB_HOVER){fills++;fx=x;fy=y;fr=right;fb=bottom;}
}
static void grid_text(const wchar_t *text,int col,int row,uint32_t color) {
    assert(glyphs<20); assert(col>=0 && col+(int)wcslen(text)<SB_COLS);
    assert(row>=g_chrome.top && row<g_chrome.tab_row);
    labels[glyphs].col=col; labels[glyphs].row=row; labels[glyphs].color=color;
    wcsncpy(labels[glyphs++].text,text,31);
}
static void chrome_row_fill(int row,int active,int hovered) {
    assert(row>=g_chrome.top && row<g_chrome.tab_row && !active && !hovered);row_fills++;
}
static void chrome_frame(int row,uint32_t color) { assert(row==g_chrome.top && color==g_look.dim);frames++; }
static void chrome_sides(int row,uint32_t color) { assert(row>g_chrome.top && row<g_chrome.tab_row && color==g_look.dim);sides++; }
static void chrome_rule(int row,uint32_t color) {(void)row;(void)color;}
FUNCTIONS
static void geometry(void) {
    for(music_visible=0;music_visible<=1;music_visible++)
      for(int rows=0;rows<=80;rows++)for(int tabs=0;tabs<=64;tabs+=4)
      for(int dock=-10;dock<100;dock+=11)for(int underlay=0;underlay<=2;underlay++) {
        ChromeLayout a=chrome_primary_measure(rows,4,tabs,0,underlay,dock,11);
        assert(a.top>=0 && a.bottom>=a.top && a.bottom<=rows);
        assert(a.tab_row==a.top+a.grip_rows);
        assert(a.tab_count>=0 && a.tab_count<=tabs && a.tab_count<=a.tab_capacity);
        assert(a.grip_rows==chrome_min(3+music_visible,rows-a.top));
        assert(a.settings_row==-1 && a.section_row==-1 && a.list_row==-1);
        assert(a.tab_capacity==chrome_min(tabs,rows-a.tab_row));
        assert(a.bottom==a.tab_row+a.tab_count);
        ChromeLayout open=chrome_primary_measure(rows,4,tabs,1,underlay,dock,11);
        assert(open.top==a.top && open.bottom>=open.top && open.bottom<=rows);
        if(rows>open.tab_row) {
            assert(open.section_row>=open.tab_row && open.section_row<rows);
            assert(open.list_row==open.section_row+1 && open.list_row+open.list_count<=rows);
        }
#ifdef _WIN32
        /* Caption lights push the header down when the window has room. */
        if(rows>=5) assert(a.top==4);
#else
        assert(a.top==0);
#endif
    }
}
static void targets(void) {
    music_visible=0;
    g_chrome=chrome_primary_measure(40,1,g_ntabs,0,1,8,0);
    int idx=-1;
    unsigned char occupied[3][SB_COLS]={{0}};
    const wchar_t *expected[]={L"⚙config",L"cam",L"CAF",L"+term",L"+www",L"files",L"music",L"Grid",L"Expand"};
    assert(CHROME_HEADER_CONTROL_COUNT==9);
    for(int i=0;i<CHROME_HEADER_CONTROL_COUNT;i++) {
        const ChromeHeaderControl *c=CHROME_HEADER_CONTROLS+i;
        assert(!wcscmp(c->label,expected[i]) && c->col>0 && c->width>=(int)wcslen(c->label));
        assert(c->row>=0 && c->row<3 && c->col+c->width<SB_COLS);
        if(c->hit==HIT_GRID_EXPAND)continue;
        for(int x=c->col;x<c->col+c->width;x++) {
            assert(!occupied[c->row][x]++);
            assert(hit_tabbar(sidebar_x()+x*CW,(g_chrome.top+c->row)*CH,&idx)==c->hit);
        }
    }
    for(int y=0;y<3;y++)for(int x=0;x<SB_COLS;x++)if(!occupied[y][x]) {
        assert(chrome_header_hit(y,x)==HIT_CHROME_INERT);
        assert(hit_tabbar(sidebar_x()+x*CW,(g_chrome.top+y)*CH,&idx)==HIT_CHROME_INERT);
    }
    assert(hit_tabbar(sidebar_x()+3*CW,g_chrome.tab_row*CH,&idx)==HIT_TAB && idx==0);
    assert(hit_tabbar(sidebar_x()+3*CW,(g_chrome.bottom+2)*CH,&idx)==HIT_BAR);
    assert(hit_tabbar(sidebar_x()-1,g_chrome.top*CH,&idx)==HIT_NONE);
    tab.t.hcount=20000;
    assert(hit_tabbar(sidebar_x()-1,g_chrome.tab_row*CH,&idx)==HIT_NONE);
    assert(hit_tabbar(sidebar_x()+CW/2,g_chrome.tab_row*CH,&idx)==HIT_SCROLLBAR);
    assert(hit_tabbar(sidebar_x()+CW,g_chrome.tab_row*CH,&idx)==HIT_TAB);
    tab.t.alt=1;
    assert(hit_tabbar(sidebar_x()+CW/2,g_chrome.tab_row*CH,&idx)==HIT_TAB);
    tab.t.alt=tab.t.hcount=0;
    g_settings_open=1;
    g_chrome=chrome_primary_measure(40,1,g_ntabs,1,1,0,10);
    assert(g_chrome.section_row==g_chrome.tab_row+g_chrome.tab_count);
    assert(hit_tabbar(sidebar_x()+2*CW,g_chrome.section_row*CH,&idx)==HIT_STAB && idx==0);
    assert(hit_tabbar(sidebar_x()+(SB_COLS-2)*CW,g_chrome.section_row*CH,&idx)==HIT_STAB && idx==1);
    g_settings_open=0;
}
static void reset_paint(void) { fills=glyphs=frames=sides=row_fills=0;memset(labels,0,sizeof(labels)); }
static void paint(void) {
    music_visible=0;
    g_chrome=chrome_primary_measure(40,1,g_ntabs,0,1,8,0);
    chrome_render_header(HIT_NONE);
    assert(glyphs==8 && !frames && !sides && row_fills==3 && !fills);
    for(int i=0;i<CHROME_HEADER_CONTROL_COUNT;i++) {
        const ChromeHeaderControl *c=CHROME_HEADER_CONTROLS+i;
        if(c->hit==HIT_GRID_EXPAND)continue;
        assert(labels[i].col==c->col && labels[i].row==g_chrome.top+c->row);
        assert(!wcscmp(labels[i].text,c->hit==HIT_CAF?L"caf":c->label));
        reset_paint();chrome_render_header(c->hit);
        assert(fills==1 && fx==c->col*CW && fr==(c->col+c->width)*CW);
        assert(fy==(g_chrome.top+c->row)*CH && fb==fy+CH);
        assert(labels[i].color==g_look.text);
    }
    caf_active=1;reset_paint();chrome_render_header(HIT_NONE);
    assert(labels[2].color==AMBER && !wcscmp(labels[2].text,L"CAF"));
    g_settings_open=1;reset_paint();chrome_render_header(HIT_NONE);
    assert(labels[0].color==AMBER);
    g_settings_open=0;
    export_active=1;reset_paint();chrome_render_header(HIT_NONE);
    assert(glyphs==9 && labels[2].col==17 && labels[2].color==AMBER);
    assert(labels[2].text[0]==0x2802); /* same drip frame as busy terminal tabs */
    export_active=0;
    g_chrome=chrome_primary_measure(1,1,g_ntabs,0,1,8,0);
    reset_paint();chrome_render_header(HIT_NONE);
    assert(glyphs==3 && row_fills==1 && !frames && !sides);
}
static void music(void) {
    int idx=-1;
    music_visible=1;
    g_chrome=chrome_primary_measure(40,1,g_ntabs,0,1,8,0);
    int music_row=g_chrome.top+3;
    assert(g_chrome.grip_rows==4 && g_chrome.tab_row==g_chrome.top+4);
    unsigned char occupied[SB_COLS]={0};
    for(int i=0;i<CHROME_MUSIC_CONTROL_COUNT;i++) {
        const ChromeHeaderControl *c=CHROME_MUSIC_CONTROLS+i;
        assert(c->row==3 && c->col>0 && c->col+c->width<SB_COLS);
        for(int col=c->col;col<c->col+c->width;col++) {
            assert(!occupied[col]++);
            assert(hit_tabbar(sidebar_x()+col*CW,music_row*CH,&idx)==c->hit);
            assert(tabbar_action(sidebar_x()+col*CW,music_row*CH));
        }
        reset_paint();chrome_render_header(c->hit);
        /* Music launcher and track control intentionally share the action. */
        assert(fills>=1 && fx==c->col*CW && fr==(c->col+c->width)*CW && fy==music_row*CH);
    }
    for(int col=0;col<SB_COLS;col++)if(!occupied[col])
        assert(hit_tabbar(sidebar_x()+col*CW,music_row*CH,&idx)==HIT_CHROME_INERT);
    reset_paint();chrome_render_header(HIT_NONE);
    assert(glyphs==9 && row_fills==4 && !frames && !sides && !fills);
    assert(!wcscmp(labels[8].text,L"#72 01:23 "));
    music_playing=1;reset_paint();chrome_render_header(HIT_NONE);
    assert(glyphs==9); /* Transport icons are pixel geometry, not fallback glyphs. */
    music_playing=0;
    g_grid_on=1;g_grid.extra=1;g_tabs[0]=&tab;g_ntabs=1;
    assert(chrome_header_hit(2,12)==HIT_GRID_EXPAND);
    reset_paint();chrome_render_header(HIT_NONE);assert(glyphs==10);
    g_grid.extra=0;assert(chrome_header_hit(2,12)==HIT_CHROME_INERT);
    g_grid_on=0;
    for(int rows=0;rows<=4;rows++) {
        g_chrome=chrome_primary_measure(rows,1,g_ntabs,0,1,8,0);
        reset_paint();chrome_render_header(HIT_NONE);
        assert(row_fills==g_chrome.grip_rows && g_chrome.bottom==rows);
    }
}
int main(int argc,char **argv) {
    assert(argc==2);
    if(!strcmp(argv[1],"geometry"))geometry();
    else if(!strcmp(argv[1],"targets"))targets();
    else if(!strcmp(argv[1],"paint"))paint();
    else if(!strcmp(argv[1],"music"))music();
    else assert(0);
    return 0;
}
'''


class ChromeHeaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        chrome = (ROOT / "hardcore_chrome.h").read_text()
        draw = (ROOT / "hardcore_chrome_draw.h").read_text()
        enum = re.search(r"enum \{.*?\};", chrome, re.S).group(0)
        header_start = chrome.index("/* Label and hit geometry")
        header_end = chrome.index("static ChromeLayout g_chrome;", header_start)
        functions = "\n".join(function(chrome, name) for name in
                              ("chrome_measure", "chrome_primary_measure", "chrome_scrollbar_visible", "hit_tabbar", "chrome_setting_hit", "tabbar_action"))
        functions += "\n" + function(draw, "chrome_button_outline")
        functions += "\n#ifndef _WIN32\n" + function(draw, "chrome_music_icon") + "\n#else\n"
        functions += "static void chrome_music_icon(int action,int col,int width,int row,uint32_t color){"
        functions += "(void)action;(void)col;(void)width;(void)row;(void)color;}\n#endif\n"
        functions += "\n" + function(draw, "chrome_render_header")
        cls.temp = tempfile.TemporaryDirectory(prefix="hc-chrome-header-")
        source = Path(cls.temp.name) / "test.c"
        source.write_text(HARNESS.replace("\nENUM\n", "\n" + enum + "\n")
                          .replace("\nHEADER\n", "\n" + chrome[header_start:header_end] + "\n")
                          .replace("\nFUNCTIONS\n", "\n" + functions + "\n"))
        cls.binaries = {}
        for platform in ("mac", "windows"):
            binary = Path(cls.temp.name) / platform
            command = shlex.split(os.environ.get("CC", "cc")) + ["-std=c99", "-Wall", "-Wextra",
                      "-Werror", "-Wno-unused-function", "-O1"]
            command += shlex.split(os.environ.get("CFLAGS", ""))
            if platform == "windows":
                command += ["-D_WIN32"]
            result = subprocess.run(command + [str(source), "-o", str(binary)], capture_output=True, text=True)
            if result.returncode:
                raise AssertionError(result.stderr)
            cls.binaries[platform] = binary

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def check(self, case):
        for platform, binary in self.binaries.items():
            with self.subTest(platform=platform):
                subprocess.run([str(binary), case], check=True, capture_output=True, text=True)

    def test_bounded_layout_and_windows_compatibility(self):
        self.check("geometry")

    def test_action_targets_gaps_and_packed_mapping(self):
        self.check("targets")

    def test_compact_music_geometry_state_and_transport_actions(self):
        self.check("music")

    def test_rendered_labels_and_hit_highlights_match(self):
        self.check("paint")


if __name__ == "__main__":
    unittest.main()
