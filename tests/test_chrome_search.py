#!/usr/bin/env python3
"""Headless regression tests verifying the fixed right sidebar never floats or moves."""
import os
from pathlib import Path
import re
import shlex
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


def production_functions():
    display = (ROOT / "hardcore_display.h").read_text()
    start = display.index("static ChromePlacementScore chrome_motion_score(")
    end = display.index("static void chrome_autoplace_prepare(", start)
    chrome = (ROOT / "hardcore_chrome.h").read_text()
    layout = re.search(r"^static ChromeLayout chrome_measure\(.*?^\}", chrome,
                       re.MULTILINE | re.DOTALL)
    if layout is None:
        raise AssertionError("production chrome_measure function not found")
    primary = re.search(r"^static ChromeLayout chrome_primary_measure\(.*?^\}", chrome, re.MULTILINE | re.DOTALL)
    return layout.group(0) + "\n" + primary.group(0) + "\n" + display[start:end]


HARNESS = r'''
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef struct { uint32_t ch, fg, bg; uint8_t attr, wflag; uint16_t link; } Cell;
#include "hardcore_reflow.h"
#include "hardcore_chrome_motion.h"
#include "hardcore_panel_reflow.h"
#define DEF_BG 0
#define SB_COLS 28
#define W_WIDE 1
typedef struct { int cols, rows, cx, cy, view, m_cursor_vis; } Term;
typedef struct {
    int top, grip_rows, tab_row, tab_capacity, tab_count;
    int settings_row, section_row, list_row, list_capacity, list_count, bottom;
} ChromeLayout;
static ChromeLayout g_chrome;
static int g_grid_on;
static int g_tab_underlay = 1, g_ntabs = 7, g_settings_open, fixture_items;
static uint32_t tick, tick_step;
static int chrome_min(int a, int b) { return a < b ? a : b; }
static int chrome_max(int a, int b) { return a > b ? a : b; }
static int first_row(void) { return 0; }
static int chrome_item_total(void) { return fixture_items; }
static int chrome_header_rows(void) { return 3; }
static uint32_t GetTickCount(void) { tick += tick_step; return tick; }
static int chrome_background_safe(const Cell *c) { return !c->bg; }
static uint32_t chrome_panel_background(const Cell *c) { return c->bg; }
static int cell_covers_chrome(const Cell *c) { return c->ch > ' '; }

/* PRODUCTION_FUNCTIONS */

int main(void) {
    for (int rows = 1; rows <= 60; rows += 5) {
        for (int dock = 0; dock < rows; dock += 7) {
            for (int open = 0; open <= 1; open++) {
                ChromeLayout a = chrome_primary_measure(rows, 0, g_ntabs, open, 1, dock, 12);
                assert(a.top == 0);
                assert(a.bottom <= rows);
                if (open && rows > a.tab_row) {
                    assert(a.section_row == a.tab_row + a.tab_count);
                    assert(a.list_row == a.section_row + 1);
                } else {
                    assert(a.section_row == -1);
                }
            }
        }
    }
    Term t = {.cols = 120, .rows = 40, .m_cursor_vis = 1};
    Cell *grid = calloc((size_t)t.cols * t.rows, sizeof(Cell));
    unsigned char *prot = calloc((size_t)t.rows, 1);
    assert(grid && prot);
    for (int i = 0; i < t.cols * t.rows; i++) grid[i].ch = ' ';
    for (int x = 0; x < t.cols; x++) grid[x].ch = 'X';
    g_chrome = chrome_primary_measure(t.rows, 0, g_ntabs, 0, 1, 15, 0);
    assert(g_chrome.top == 0);
    ChromePlacementScore winner = {0};
    assert(!chrome_tui_search(&t, grid, &winner));
    assert(winner.side == 1 && winner.row == 0);
    free(grid); free(prot);
    puts("PASS fixed sidebar stays pinned");
    return 0;
}
'''


class ChromeSearchTests(unittest.TestCase):
    def test_fixed_sidebar_stays_pinned_and_inline_config_fits(self):
        with tempfile.TemporaryDirectory(prefix="hc-chrome-search-") as tmp:
            folder = Path(tmp)
            source = folder / "search.c"
            executable = folder / "search"
            source.write_text(HARNESS.replace("/* PRODUCTION_FUNCTIONS */", production_functions()))
            command = shlex.split(os.environ.get("CC", "cc"))
            command += ["-std=c99", "-Wall", "-Wextra", "-Werror", "-Wno-unused-function",
                        "-I", str(ROOT), str(source), "-o", str(executable)]
            compiled = subprocess.run(command, capture_output=True, text=True, timeout=30)
            self.assertEqual(compiled.returncode, 0, compiled.stdout + compiled.stderr)
            result = subprocess.run([str(executable)], capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("PASS fixed sidebar stays pinned", result.stdout)


if __name__ == "__main__":
    unittest.main()
