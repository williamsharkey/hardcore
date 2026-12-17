#!/usr/bin/env python3
"""Check the fixed sidebar and scrollback using an isolated Metal window."""
from pathlib import Path
import tempfile

from test_chrome_mac import NativeApp, pixel


def check(app, width):
    app.send(f"cmd resize {width},591")
    app.hover(-1, -1)
    rows = app.chrome()["rows"]
    blank = [""] * rows
    c = app.feed(blank)
    cw, ch = c["cell"]["width"], c["cell"]["height"]
    edge = c["cols"] * cw
    assert edge == c["dock"]["x"] * cw
    empty = app.snap(f"empty-{width}")
    app.feed(blank, prefix="\r\n" * (20000 + rows))
    assert app.state()["tabs"][0]["hist"] == 20000
    full = app.snap(f"full-{width}")

    # The divider occupies exactly the first device pixel of the sidebar.
    # A full scrollback used to tint most of the last terminal column gray.
    y = 7 * ch
    line = pixel(full, edge, y)
    bg = pixel(full, edge - 2 * cw, y)
    bar = pixel(full, edge + cw, y)
    assert len({line, bg, bar}) == 3
    for image in (empty, full):
        assert image.crop(edge - cw, 0, cw, image.height) == bg * (cw * image.height)
        assert image.crop(edge, 0, 1, image.height) == line * image.height
        assert pixel(image, edge + 1, y) == bar

    # Click and drag inside the sidebar padding. The thumb follows the
    # viewport and never covers a terminal cell or activates the tab below.
    x = edge + cw // 2
    assert pixel(full, x, rows * ch - 2) != bar
    app.send(f"cmd pointer down {x},{y}")
    assert app.state()["tabs"][0]["view"] > 0
    app.send(f"cmd pointer drag {x},0")
    app.send(f"cmd pointer up {x},0")
    assert app.state()["tabs"][0]["view"] == 20000
    top = app.snap(f"top-{width}")
    assert pixel(top, x, 2) != bar
    assert top.crop(edge - cw, 0, cw + 1, top.height) == full.crop(edge - cw, 0, cw + 1, full.height)
    app.send(f"cmd wheel {x},{y},-1")
    assert app.state()["tabs"][0]["view"] == 19997


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="hc-sidebar-") as tmp:
        root = Path(tmp)
        with NativeApp(root / "app", 1, root / "images") as app:
            for width in (996, 1001):
                check(app, width)
    print("PASS fixed sidebar has a one-pixel divider and leaves the final terminal cell intact")
