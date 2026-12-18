# hardcore — build for Windows from x86-64 WSL (mingw-w64 and Linux C compilers),
# and for macOS with the Xcode command line tools.
#
# Windows (cross-builds also need LINUX_CC targeting x86-64 Linux with static libc):
#   make hardcore.exe → hardcore.exe          (explicit Windows cross-build)
#   make test         → unit tests + xterm.js fixtures + ConPTY/WSL and slurp tests
#   make bench/termbench.exe → the measuring tool (see bench/RESULTS.md)
#   make install      → copy to %LOCALAPPDATA%\hardcore\ and add Start menu + desktop shortcuts
#
# Linux/WSL: make builds the same engine as a native ANSI executable.
#           make install installs it as ~/.local/bin/hardcore.
#
# macOS:
#   make              → hardcore.app (and build/hardcore, the bare binary)
#   make test         → unit tests + xterm.js fixtures + headless forkpty/shell selftest
#   make install      → ~/Applications/hardcore.app + ~/.local/bin/hardcore

UNAME := $(shell uname -s)

CC      ?= x86_64-w64-mingw32-gcc
WINDRES ?= x86_64-w64-mingw32-windres
CFLAGS  ?= -O2 -Wall -Wextra -Wno-unused-parameter -Wno-missing-field-initializers
LIBS     = -mwindows -municode -ld3d11 -ldxgi -luuid -lmfuuid -lole32 -lgdi32 -luser32 -lkernel32 -lshell32 -lwinhttp -lbcrypt -static

ifeq ($(origin CC),default)
CC = x86_64-w64-mingw32-gcc
endif

MAC_CC    ?= clang
MAC_FLAGS  = -O2 -Wall -Wextra -Wno-unused-parameter -Wno-missing-field-initializers -Wno-deprecated-declarations \
             -mmacosx-version-min=11.0 -arch arm64 -arch x86_64
# Keep privacy descriptions in a bare copied executable as well as the app.
# NSBundle uses the external app Info.plist when a bundle is present.
MAC_INFO_FLAGS = -Wl,-sectcreate,__TEXT,__info_plist,tools/ExecutableInfo.plist
MAC_LIBS   = -framework Cocoa -framework Metal -framework QuartzCore -framework ApplicationServices -framework WebKit -framework ImageIO -framework AVFoundation -framework CoreMedia -framework CoreVideo -framework AudioToolbox -framework Speech -lutil
APP        = hardcore.app
APPDIR    ?= $(HOME)/Applications
BINDIR    ?= $(HOME)/.local/bin
HERE_HEADERS = hardcore_here.h hardcore_here_transport.h hardcore_here_ui.h hardcore_here_helpers.h hardcore_here_chrome.h hardcore_chrome_browser.h hardcore_chrome_relay.h hardcore_here_media.h hardcore_here_media_source.h hardcore_textile.h

.PHONY: all clean selftest install test mac-test slurp-test open-test

ifeq ($(UNAME),Darwin)
all: $(APP)
test: mac-test
install: $(APP)
	@python3 tools/install_mac.py "$(APP)" "$(APPDIR)" "$(BINDIR)"
else ifeq ($(UNAME),Linux)
all: build/hardcore
test: here-test
# Never over a link: in WSL ~/.local/bin/hardcore links to the Windows hardcore.exe
# (rc.bash makes it), and replacing it would take `hardcore upgrade` and friends away.
install: build/hardcore
	@if [ -L "$(BINDIR)/hardcore" ]; then \
	  echo "make install: $(BINDIR)/hardcore is a link to $$(readlink "$(BINDIR)/hardcore"); not replacing it."; \
	  echo "  For the Windows hardcore: make win-install or make win-upgrade. For this Linux build elsewhere: make install BINDIR=DIR"; \
	  exit 1; fi
	install -d "$(BINDIR)"
	install -m 755 build/hardcore "$(BINDIR)/hardcore"
else
all: hardcore.exe
test: win-test
install: win-install
endif

FONT = font/unifont-18.0.01.hex.gz font/hardcore-extra.hex

build/font.bin: $(FONT) tools/gen_font.py
	@mkdir -p build
	python3 tools/gen_font.py $@ $(FONT)

# the other fonts for the settings (each one's own glyphs) and their list
FONTS_SRC = font/terminus/ter-u24n.bdf.gz font/terminus/ter-u28n.bdf.gz font/terminus/ter-u32n.bdf.gz \
            font/terminus/ter-u16n.bdf.gz font/terminus/ter-u18n.bdf.gz font/terminus/ter-u20n.bdf.gz font/terminus/ter-u22n.bdf.gz font/terminus/OFL.TXT \
            font/tamzen/Tamzen8x15r.bdf.gz font/misc-fixed/7x13.bdf.gz font/sony/12x24.bdf.gz font/etl/lt1-24-etl.bdf.gz \
            font/tamzen/Tamzen8x16r.bdf.gz font/tamzen/Tamzen10x20r.bdf.gz font/tamzen/LICENSE \
            font/misc-fixed/9x18.bdf.gz font/misc-fixed/10x20.bdf.gz font/misc-fixed/COPYING \
            font/uw-ttyp0/t0-17-uni.bdf.gz font/uw-ttyp0/t0-18-uni.bdf.gz font/uw-ttyp0/LICENSE \
            font/courier/courier-75dpi-24.bdf.gz font/courier/courier-100dpi-24.bdf.gz font/courier/COPYING \
            font/hairline/hairline-12x26.bdf.gz font/hairline/hairline-12x28.bdf.gz font/hairline/hairline-12x30.bdf.gz \
            font/hairline/hairline-12x32.bdf.gz font/hairline/hairline-12x34.bdf.gz \
            font/hairline/hairline-13x28.bdf.gz font/hairline/hairline-14x28.bdf.gz \
            font/hairline/hairline-15x28.bdf.gz font/hairline/hairline-16x26.bdf.gz \
            font/hairline/hairline-13x25.bdf.gz font/hairline/hairline-13x26.bdf.gz font/hairline/hairline-13x27.bdf.gz \
            font/hairline/prince-william-13x27.bdf.gz font/hairline/OFL.txt

# One recipe owns both outputs. Apple's make 3.81 does not support grouped
# targets (&:), which otherwise runs two writers during a parallel build.
build/fonts.bin: $(FONTS_SRC) tools/gen_fonts.py
	@mkdir -p build
	python3 tools/gen_fonts.py build/fonts.bin build/fonts.inc

build/fonts.inc: build/fonts.bin
	@test -f $@ || python3 tools/gen_fonts.py build/fonts.bin build/fonts.inc

build/width.inc: font/ucd/EastAsianWidth.txt font/ucd/DerivedGeneralCategory.txt tools/gen_width.py
	@mkdir -p build
	python3 tools/gen_width.py font/ucd > $@

font/hardcore-extra.hex: tools/draw_extra.py tools/gen_fonts.py
	python3 $< > $@

build/hardcore.ico: tools/gen_icon.py
	@mkdir -p build
	python3 tools/gen_icon.py $@

build/res.o: hardcore.rc build/hardcore.ico
	$(WINDRES) $< -O coff -o $@

CONPTY_VER = 1.25.260930003
LINUX_CC ?= gcc
SLURP_SRC = slurp/linux.c slurp/reptyr/attach.c slurp/reptyr/reallocarray.c \
            slurp/reptyr/platform/linux/linux.c slurp/reptyr/platform/linux/linux_ptrace.c
SLURP_HEADERS = $(wildcard slurp/reptyr/*.h slurp/reptyr/platform/*.h slurp/reptyr/platform/linux/*.h slurp/reptyr/platform/linux/arch/*.h)

build/slurp-license.h: slurp/reptyr/COPYING
	@mkdir -p build
	python3 -c 'import json,pathlib; print("static const char slurp_license[] = "+json.dumps(pathlib.Path("slurp/reptyr/COPYING").read_text())+";")' > $@

build/slurp-linux: $(SLURP_SRC) $(SLURP_HEADERS) build/slurp-license.h
	@mkdir -p build
	$(LINUX_CC) -D_GNU_SOURCE -Os -Wall -Wextra -Wno-unused-parameter -static -s \
		-ffunction-sections -fdata-sections -Wl,--gc-sections -o $@ $(SLURP_SRC)

build/slurp-version.h: build/slurp-linux
	python3 -c 'import hashlib,pathlib; p=pathlib.Path("build/slurp-linux"); print("#define SLURP_VERSION L\""+hashlib.sha256(p.read_bytes()).hexdigest()[:16]+"\"")' > $@
# which commit a build is (hardcore --version, hardcore update and hardcore upgrade compare
# by it); the release number is HARDCORE_VERSION in hardcore.c. A Linux git, else
# Windows' git.exe (WSL without git, or a worktree git.exe made, whose .git points at
# C:/...). make BUILD=... COMMIT=... COMMIT_DATE=... overrides them.
GITQ = { git $(1) 2>/dev/null || git.exe $(1) 2>/dev/null; } | tr -d '\r'
BUILD := $(or $(shell $(call GITQ,describe --tags --always --dirty)),unknown)
COMMIT := $(shell $(call GITQ,rev-parse HEAD))
COMMIT_DATE := $(shell $(call GITQ,log -1 --format=%cI))
STAMP_FLAGS = -DHARDCORE_BUILD='"$(BUILD)"' -DHARDCORE_COMMIT='"$(COMMIT)"' -DHARDCORE_COMMIT_DATE='"$(COMMIT_DATE)"'

# rewritten only when the commit (or -dirty) changes, so a new commit rebuilds with its stamp
.PHONY: FORCE
build/stamp.txt: FORCE
	@mkdir -p build
	@echo '$(BUILD) $(COMMIT) $(COMMIT_DATE)' | cmp -s - $@ || echo '$(BUILD) $(COMMIT) $(COMMIT_DATE)' > $@

hardcore.exe: build/stamp.txt build/browser.inc hardcore_json.h hardcore_win_disk.h hardcore_disk_policy.h hardcore_win_cdp.h hardcore_browser_grid.h hardcore_browser_pixels.h hardcore_browser_image_geometry.h hardcore.c hardcore_win_menu.h hardcore_win_music.h hardcore_win_camera.h hardcore_win_capture.h hardcore_win_browser.h tools/files.py hardcore_grid.h hardcore_grid_state.h hardcore_grid_draw.h hardcore_grid_mac.m hardcore_chrome.h hardcore_chrome_draw.h hardcore_chrome_pack.h hardcore_chrome_motion.h hardcore_tv.h hardcore_tv_ui.h hardcore_tv_layout.h hardcore_tv_draw.h hardcore_tv_reflow.h hardcore_cutie.h hardcore_cutie_project.h hardcore_tab_preview.h hardcore_display.h hardcore_reflow.h hardcore_structured_reflow.h hardcore_panel_reflow.h hardcore_badge_reflow.h hardcore_slurp.h slurp/reptyr/COPYING build/slurp-version.h build/font.bin build/fonts.bin build/fonts.inc build/width.inc build/res.o vendor/conpty/conpty.dll vendor/conpty/OpenConsole.exe hardcore_font_menu.h
	$(CC) $(CFLAGS) -DFONT_BIN='"build/font.bin"' -DFONTS_BIN='"build/fonts.bin"' -DCONPTY_VER='L"$(CONPTY_VER)"' -DCONPTY_VER_A='"$(CONPTY_VER)"' \
		$(STAMP_FLAGS) -o $@ hardcore.c build/res.o $(LIBS)

win-test: hardcore.exe reflow-test
	./hardcore.exe --unit "$$(wslpath -w build/unit.txt)"; rc=$$?; tail -1 build/unit.txt; [ $$rc = 0 ]
	python3 tests/run_xtermjs.py
	python3 tests/test_courier_fonts.py
	python3 tests/test_hairline_font.py
	python3 tests/test_hairline_sizes.py
	python3 tests/test_hairline_widths.py
	python3 tests/test_hairline_compact.py
	python3 tests/test_small_fonts.py
	python3 tests/test_default_theme.py
	python3 tests/test_session_resume_windows.py
	python3 tests/test_upgrade.py
	python3 tests/test_ensure_tab_windows.py
	python3 tests/test_disk_reclaim_windows.py
	$(MAKE) --no-print-directory selftest
	$(MAKE) --no-print-directory slurp-test

slurp-test: hardcore.exe build/slurp-linux
	python3 tests/test_slurp_linux.py
	./hardcore.exe --slurp-selftest build/slurp-native-test.txt; rc=$$?; cat build/slurp-native-test.txt; [ $$rc = 0 ]
	./hardcore.exe --slurp-wsl-selftest build/slurp-wsl-test.txt; rc=$$?; cat build/slurp-wsl-test.txt; [ $$rc = 0 ]

bench/termbench.exe: bench/termbench.c
	$(CC) -O2 -Wall -o $@ $< -ld3d11 -ldxgi -lgdi32 -luser32 -luuid

selftest: hardcore.exe
	./hardcore.exe --selftest selftest.txt; rc=$$?; cat selftest.txt; exit $$rc

win-install: hardcore.exe
	powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools/install.ps1 -Exe "$$(wslpath -w hardcore.exe 2>/dev/null || echo hardcore.exe)"

# Build this checkout and swap it in for the installed hardcore, hot: every open window
# reloads into it and keeps its tabs, programs and Claude sessions (hardcore upgrade --self).
# hardcore upgrade does the same from the newest main; this is for a branch, or the first
# time, when the installed build is older than hardcore upgrade.
.PHONY: win-upgrade
win-upgrade: hardcore.exe
	./hardcore.exe upgrade --self | cat

# ── macOS ──────────────────────────────────────────────────────────────

# The shader, compiled ahead of time when Xcode's metal compiler is there
# (the app compiles the same source at startup when it isn't).
HAVE_METAL := $(shell command -v xcrun >/dev/null 2>&1 && xcrun --find metal >/dev/null 2>&1 && echo 1)
ifeq ($(HAVE_METAL),1)
METALLIB = build/hardcore.metallib
MAC_FLAGS += -DHAVE_METALLIB
endif

build/hardcore.metallib: hardcore.metal
	@mkdir -p build
	xcrun metal -O2 -mmacosx-version-min=11.0 -c $< -o build/hardcore.air
	xcrun metallib build/hardcore.air -o $@

build/browser.inc: tools/embed_browser.py browser/project.js browser/welcome.html $(wildcard browser/adapters/*.js)
	python3 tools/embed_browser.py

ifeq ($(UNAME),Linux)
build/hardcore: build/stamp.txt hardcore.c $(HERE_HEADERS) build/font.bin build/fonts.bin build/fonts.inc build/width.inc
	$(LINUX_CC) -O2 -Wall -Wextra -Wno-unused-function -Wno-unused-variable -Wno-unused-parameter -DFONT_BIN='"build/font.bin"' -DFONTS_BIN='"build/fonts.bin"' $(STAMP_FLAGS) -o $@ hardcore.c -lutil -pthread -lm
else
build/hardcore: build/stamp.txt hardcore_mac_launch.h hardcore_browser_chrome_view.h $(HERE_HEADERS) tools/ExecutableInfo.plist

build/hardcore: hardcore_open.h hardcore_mac_open.m

build/hardcore: hardcore_mac_music.m hardcore_music_panel.m hardcore_recording_view_geometry.h hardcore_clips_panel.m hardcore_recording_jobs.m hardcore_camera_capture.h hardcore_camera_capture.m hardcore_camera_panel.m hardcore_recording.m hardcore_recording_library.m build/browser.inc hardcore_browser_image_geometry.h hardcore_browser_mac.m hardcore_browser_label.h hardcore_browser_ui.h hardcore_browser_images.h hardcore_browser_pixels.h hardcore_browser_cli.h hardcore_browser_grid.h hardcore.c hardcore_grid.h hardcore_grid_state.h hardcore_grid_draw.h hardcore_grid_mac.m hardcore_chrome.h hardcore_chrome_draw.h hardcore_chrome_pack.h hardcore_chrome_motion.h hardcore_tv.h hardcore_tv_ui.h hardcore_tv_layout.h hardcore_tv_draw.h hardcore_tv_reflow.h hardcore_cutie.h hardcore_cutie_project.h hardcore_tab_preview.h hardcore_display.h hardcore_reflow.h hardcore_structured_reflow.h hardcore_panel_reflow.h hardcore_badge_reflow.h hardcore_mac.m hardcore_mac_update.h hardcore.metal build/font.bin build/fonts.bin build/fonts.inc build/width.inc $(METALLIB) hardcore_font_menu.h hardcore_mac_dock.m hardcore_mac_caf.m hardcore_mac_transfer.m hardcore_mac_terminal.m hardcore_mac_bridge_refresh.m hardcore_mac_tmux_metadata.m
	$(MAC_CC) $(MAC_FLAGS) -x objective-c -DFONT_BIN='"build/font.bin"' -DFONTS_BIN='"build/fonts.bin"' $(STAMP_FLAGS) -o $@ hardcore.c $(MAC_INFO_FLAGS) $(MAC_LIBS)

endif

build/hardcore.icns: tools/gen_icon.py
	@mkdir -p build
	python3 tools/gen_icon.py $@

CLAUDE_PLUGINS = plugins/.claude-plugin/marketplace.json \
                 $(wildcard plugins/*/.claude-plugin/*.json plugins/*/hooks/*.json plugins/*/hooks/*.js plugins/*/README.md)

build/recording-export: tools/recording_export.m
	@mkdir -p build
	clang -O2 -fobjc-arc -mmacosx-version-min=11.0 -arch arm64 -arch x86_64 -framework Foundation -framework AppKit -framework AVFoundation -framework CoreMedia -framework CoreVideo -framework CoreGraphics -framework ImageIO $< -o $@

# hcmd: the Markdown / text reader Cmd+click opens files in (tools/hcmd/hcmd.c, libc only)
build/hcmd: tools/hcmd/hcmd.c
	@mkdir -p build
	$(MAC_CC) -O2 -Wall -Wextra -Wno-unused-parameter -mmacosx-version-min=11.0 -arch arm64 -arch x86_64 -o $@ $<

# Cmd+click file opening and hcmd, headless: path detection, handlers, split
# geometry, hcmd's rendering against fixtures and its live terminal behaviour
build/test_open: tests/test_open.c hardcore_open.h hardcore_grid.h
	@mkdir -p build
	$(MAC_CC) -O2 -Wall -Wextra -o $@ tests/test_open.c
open-test: build/test_open build/hcmd
	build/test_open
	python3 tests/test_hcmd.py build/hcmd

$(APP): build/hcmd build/recording-export $(wildcard recording/*.html recording/*.js recording/*.css) tools/files.py build/hardcore build/hardcore.icns tools/Info.plist tools/update_mac.py tools/claude_slurp.py tools/claude_handoff.py tools/slurp_mac.py $(CLAUDE_PLUGINS)
	rm -rf $@
	mkdir -p $@/Contents/MacOS $@/Contents/Resources
	cp build/hardcore $@/Contents/MacOS/hardcore
	cp build/hcmd $@/Contents/MacOS/hcmd
	codesign --force --sign - $@/Contents/MacOS/hcmd
	cp build/hardcore.icns $@/Contents/Resources/hardcore.icns
	cp build/recording-export $@/Contents/Resources/
	codesign --force --sign - $@/Contents/Resources/recording-export
	mkdir -p $@/Contents/Resources/recording
	cp recording/*.html recording/*.js recording/*.css $@/Contents/Resources/recording/
	cp tools/update_mac.py $@/Contents/Resources/update_mac.py
	cp tools/claude_slurp.py tools/claude_handoff.py tools/slurp_mac.py tools/files.py $@/Contents/Resources/
	mkdir -p $@/Contents/Resources/plugins
	cp -R plugins/.claude-plugin plugins/hardcore-slurp plugins/hardcore-slurp-driver $@/Contents/Resources/plugins/
	sed 's/@VERSION@/$(shell sed -n 's/^#define HARDCORE_VERSION "\(.*\)"/\1/p' hardcore.c)/' tools/Info.plist > $@/Contents/Info.plist
	codesign --force --sign - $@

mac-test: build/hardcore reflow-test browser-test open-test
	python3 tests/test_cutie_browser.py
	python3 tests/test_browser_cli.py
	build/hardcore --unit build/unit.txt; rc=$$?; tail -1 build/unit.txt; [ $$rc = 0 ]
	python3 tests/run_xtermjs.py
	python3 tests/test_mac_install.py
	python3 tests/test_mac_launch.py
	python3 tests/test_mac_child_env.py
	python3 tests/test_mac_caf.py
	python3 tests/test_files.py
	python3 tests/test_tab_preview.py
	python3 tests/test_mac_import_resize.py
	python3 tests/test_mac_frame_order.py
	python3 tests/test_mac_dock.py
	python3 tests/test_mac_bridge_activation.py
	python3 tests/test_mac_bridge_refresh.py
	python3 tests/test_mac_terminal.py
	python3 tests/test_mac_tmux_metadata.py
	python3 tests/test_mac_slurp_report.py
	python3 tests/test_mac_session_labels.py
	python3 tests/test_mac_slurp_dispatch.py
	python3 tests/test_mac_update_dispatch.py
	python3 tests/test_courier_fonts.py
	python3 tests/test_hairline_font.py
	python3 tests/test_hairline_sizes.py
	python3 tests/test_hairline_widths.py
	python3 tests/test_hairline_compact.py
	python3 tests/test_small_fonts.py
	python3 tests/test_default_theme.py
	build/hardcore --selftest build/selftest.txt; rc=$$?; cat build/selftest.txt; exit $$rc

clean:
	rm -rf build hardcore.exe selftest.txt $(APP)

# Release asset consumed by the macOS updater (GitHub supplies the SHA-256).
.PHONY: mac-release
mac-release: $(APP)
	rm -f build/hardcore-macos.zip
	ditto -c -k --keepParent --norsrc $(APP) build/hardcore-macos.zip

# Build and deterministic regressions without live shell-clone or GUI probes.
.PHONY: mac-offline-test
mac-offline-test: mac-release reflow-test browser-test here-test recording-test music-test
	python3 tests/test_cutie_browser.py
	python3 tests/test_mac_caf.py
	python3 tests/test_files.py
	python3 tests/test_tab_preview.py
	python3 tests/test_browser_cli.py
	python3 tests/test_mac_browser_ipc.py
	build/hardcore --unit build/unit.txt; rc=$$?; tail -1 build/unit.txt; [ $$rc = 0 ]
	python3 tests/run_xtermjs.py
	python3 tests/test_mac_install.py
	python3 tests/test_mac_child_env.py
	python3 tests/test_mac_update.py
	python3 tests/test_mac_update_dispatch.py
	python3 tests/test_courier_fonts.py
	python3 tests/test_hairline_font.py
	python3 tests/test_hairline_sizes.py
	python3 tests/test_hairline_widths.py
	python3 tests/test_hairline_compact.py
	python3 tests/test_small_fonts.py
	python3 tests/test_default_theme.py
	$(MAKE) claude-adapter-test
	python3 tests/test_mac_dock.py
	python3 tests/test_mac_bridge_refresh.py
	python3 tests/test_mac_terminal.py
	python3 tests/test_mac_tmux_metadata.py
	python3 tests/test_mac_slurp_report.py
	python3 tests/test_mac_session_labels.py
	python3 tests/test_mac_slurp_dispatch.py
	python3 tools/verify_mac_slurp.py --offline

# GUI integration tests use isolated sockets/shells; Terminal test needs Automation
# and Accessibility permission and creates/closes only its own test tab.
.PHONY: mac-integration-test mac-takeover-test mac-host-test mac-exit-watch-test mac-pty-lifetime-test
mac-pty-lifetime-test:
	python3 tests/test_mac_pty_lifetime.py

.PHONY: claude-adapter-test
claude-adapter-test:
	python3 tests/test_claude_slurp_cli.py
	python3 tests/test_slurp_mac.py
	python3 tests/test_claude_handoff.py
	python3 tests/test_mac_terminal_retire.py
	node --test plugins/hardcore-slurp/tests/*.test.mjs

.PHONY: claude-window-test
claude-window-test: build/hardcore
	python3 tests/test_claude_handoff_window.py

mac-exit-watch-test:
	python3 tests/test_mac_exit_watch.py

mac-host-test: build/hardcore
	python3 tests/test_mac_host.py

TAKEOVER_REPEAT ?= 3
mac-takeover-test: build/hardcore
	python3 tests/test_mac_takeover.py --repeat $(TAKEOVER_REPEAT)

mac-integration-test: mac-release
	python3 tests/test_mac_launch.py
	python3 tests/test_mac_bridge_activation.py
	$(MAKE) mac-pty-lifetime-test
	$(MAKE) mac-exit-watch-test
	python3 tests/test_mac_update.py
	python3 tests/test_mac_handoff.py
	python3 tests/test_mac_terminal.py --live
	$(MAKE) mac-host-test
	$(MAKE) mac-takeover-test

# Compatibility name for the same release archive.
.PHONY: release-mac
release-mac: mac-release

# Requires a logged-in desktop. Uses disposable app bundles and isolated config.
.PHONY: mac-update-test
mac-update-test: $(APP)
	python3 tests/test_update_mac.py

# Opt-in desktop integration: disposable real application sessions in Windows Terminal.
build/slurp-driver.exe: tests/slurp_driver.c hardcore.c hardcore_grid.h hardcore_grid_state.h hardcore_grid_draw.h hardcore_grid_mac.m hardcore_chrome.h hardcore_chrome_draw.h hardcore_chrome_pack.h hardcore_chrome_motion.h hardcore_tv.h hardcore_tv_ui.h hardcore_tv_layout.h hardcore_tv_draw.h hardcore_tv_reflow.h hardcore_cutie.h hardcore_cutie_project.h hardcore_tab_preview.h hardcore_display.h hardcore_reflow.h hardcore_structured_reflow.h hardcore_panel_reflow.h hardcore_badge_reflow.h hardcore_slurp.h slurp/reptyr/COPYING build/slurp-version.h build/font.bin build/fonts.bin build/fonts.inc build/width.inc build/res.o vendor/conpty/conpty.dll vendor/conpty/OpenConsole.exe hardcore_font_menu.h
	$(CC) $(CFLAGS) -DFONT_BIN='"build/font.bin"' -DFONTS_BIN='"build/fonts.bin"' -DCONPTY_VER='L"$(CONPTY_VER)"' -DCONPTY_VER_A='"$(CONPTY_VER)"' \
		-o $@ tests/slurp_driver.c build/res.o $(filter-out -mwindows,$(LIBS))

.PHONY: slurp-app-test
slurp-app-test: build/slurp-driver.exe
	python3 tests/test_slurp_apps.py

# Native settings clicks and D3D captures in a disposable, isolated Windows app.
.PHONY: font-settings-test
font-settings-test: hardcore.exe
	python3 tests/test_font_settings_windows.py

# Pure display-only paragraph reflow: also runnable without a desktop.
.PHONY: reflow-test chrome-test disk-test
# WSL disk reclaim: the rules, then hardcore disk on small test VHDX files and the card (fake sizes)
disk-test: hardcore.exe
	@mkdir -p build
	cc -std=c99 -O2 -Wall -Wextra -Werror tests/test_disk_policy.c -o build/test-disk-policy
	build/test-disk-policy
	python3 tests/test_disk_reclaim_windows.py

reflow-test:
	@mkdir -p build
	cc -std=c99 -O2 -Wall -Wextra -Werror tests/test_disk_policy.c -o build/test-disk-policy
	build/test-disk-policy
	cc -std=c99 -O2 -Wall -Wextra tests/test_grid_layout.c -o build/test-grid-layout
	build/test-grid-layout
	cc -std=c99 -O2 -Wall -Wextra tests/test_reflow.c -o build/test-reflow
	build/test-reflow
	cc -std=c99 -O2 -Wall -Wextra tests/test_reflow_records.c -o build/test-reflow-records
	build/test-reflow-records
	python3 tests/test_reflow_panels.py
	python3 tests/test_reflow_float.py
	cc -std=c99 -O2 -Wall -Wextra tests/test_chrome_motion.c -o build/test-chrome-motion
	build/test-chrome-motion
	python3 tests/test_chrome_pack.py
	python3 tests/test_chrome_edges.py
	python3 tests/test_chrome_header.py
	python3 tests/test_chrome_capture.py
	python3 tests/test_chrome_search.py
	python3 tests/test_tv.py
	python3 tests/test_tv_layout.py
	python3 tests/test_tv_hit.py
	python3 tests/test_tv_reflow.py
	python3 tests/test_cutie_project.py
	python3 tests/test_cutie_cache.py
	cc -std=c99 -O2 -Wall -Wextra tests/test_tab_preview.c -o build/test-tab-preview
	build/test-tab-preview

chrome-test: $(APP)
	python3 tests/test_sidebar_scroll_mac.py
	python3 tests/test_titlebar_folder_mac.py
	python3 tests/test_grid_mac.py
	python3 tests/test_grid_stress_mac.py
	python3 tests/test_grid_resize_mac.py
	python3 tests/test_input_mac.py
	python3 tests/test_header_cursor_mac.py
	python3 tests/test_chrome_float_mac.py
	python3 tests/test_chrome_mac.py
	python3 tests/test_chrome_adaptive_mac.py
	python3 tests/test_chrome_complex_mac.py
	python3 tests/test_tv_mac.py
	python3 tests/test_cutie_mac.py
	python3 tests/test_tab_preview_mac.py

.PHONY: browser-test
browser-test: build/browser.inc
	cc -std=c99 -O2 -Wall -Wextra tests/test_browser_grid.c -o build/test-browser-grid
	build/test-browser-grid
	python3 tests/test_browser_image_decode.py
	node --check browser/project.js
	node tests/test_browser_dom.js
	cc -std=c99 -O2 -Wall -Wextra -Wno-unused-function tests/browser_document_dump.c -o build/browser-document-dump
	node tests/test_wikipedia.js --preview

# The terminal backend is compiled into the normal executable. Python is only
# the test driver; the fixture deliberately copies just the executable.
.PHONY: here-test mac-here-test
here-test: build/hardcore
	python3 tests/test_here_dispatch.py
	python3 tests/test_native_here.py
	python3 tests/test_native_here_transport.py
	python3 tests/test_here_native_helpers.py
	python3 tests/test_native_here_ui.py
	python3 tests/test_textile.py
	python3 tests/test_here_media_source.py
	python3 tests/test_here_executable_info.py
	python3 tests/test_here_media.py
mac-here-test: here-test

# Real installed Chrome; isolated temporary profiles and local fixture pages.
.PHONY: chrome-browser-test
chrome-browser-test: build/browser.inc
	python3 tests/test_chrome_browser.py

.PHONY: mac-browser-images-test
mac-browser-images-test: $(APP)
	python3 tests/test_browser_images_mac.py

.PHONY: recording-test recording-native-test
recording-test: build/recording-export
	clang -O1 tests/test_recording_view_geometry.m -o build/test-recording-view-geometry -framework Foundation
	build/test-recording-view-geometry
	node tests/test_recording.js
	node tests/test_recording_host.js
	clang -O1 -Wno-deprecated-declarations -Wno-unused-function tests/test_recording_host.m -o build/test-recording-host -framework Cocoa -framework WebKit
	build/test-recording-host
	python3 tests/test_recording_export.py
	clang -O1 -Wno-deprecated-declarations tests/test_camera_capture.m -o build/test-camera-capture -framework Cocoa -framework AVFoundation -framework CoreMedia -framework CoreVideo -framework AudioToolbox -framework Speech -framework QuartzCore
	build/test-camera-capture
	clang -O1 -Wno-deprecated-declarations -Wno-unused-function tests/test_camera_panel.m -o build/test-camera-panel -framework Cocoa -framework AVFoundation -framework CoreMedia -framework CoreVideo -framework AudioToolbox -framework Speech -framework QuartzCore
	build/test-camera-panel
	clang -O1 -Wno-deprecated-declarations -Wno-unused-function tests/test_camera_compositing.m -o build/test-camera-compositing -framework Cocoa -framework AVFoundation -framework CoreMedia -framework CoreVideo -framework AudioToolbox -framework Speech -framework QuartzCore -framework Metal
	build/test-camera-compositing
	clang -O1 -Wno-deprecated-declarations -fno-objc-arc tests/fixtures/recording_library_check.m -o build/test-recording-library -framework Cocoa -framework WebKit
	build/test-recording-library

recording-native-test: $(APP) recording-test
	python3 tests/test_recording_native.py

# Music tests use fake or muted local media; they never play streamed audio.
.PHONY: music-test music-native-test
music-test:
	@mkdir -p build
	clang -O1 -Wall -Wextra -Wno-unused-function tests/test_music_backend.m -o build/test-music-backend -framework Foundation -framework AVFoundation -framework CoreMedia
	build/test-music-backend
	clang -O1 -fno-objc-arc -Wall -Wextra -Werror -Wno-unused-function -Wno-unused-parameter tests/test_music_panel.m -o build/test-music-panel -framework Cocoa
	build/test-music-panel

music-native-test: $(APP) music-test
	python3 tests/test_music_native.py
