PREFIX ?= /usr/local
BINDIR ?= $(PREFIX)/bin
APPLICATIONS_DIR ?= $(PREFIX)/share/applications
ICON_DIR ?= $(PREFIX)/share/icons/hicolor/scalable/apps
DESTDIR ?=

PYTHON ?= python3

.PHONY: install install-user uninstall check lint

## Install system-wide (use sudo, or set DESTDIR for packaging)
install:
	install -Dm755 xfprint/xfprint.py $(DESTDIR)$(BINDIR)/xfprint
	install -Dm644 xfce-fprint.desktop $(DESTDIR)$(APPLICATIONS_DIR)/xfprint.desktop
	install -Dm644 xfprint.svg $(DESTDIR)$(ICON_DIR)/xfprint.svg

## Install for the current user only (no root needed)
install-user:
	install -Dm755 xfprint/xfprint.py $(HOME)/.local/bin/xfprint
	install -Dm644 xfce-fprint.desktop $(HOME)/.local/share/applications/xfprint.desktop
	install -Dm644 xfprint.svg $(HOME)/.local/share/icons/hicolor/scalable/apps/xfprint.svg

uninstall:
	rm -f $(DESTDIR)$(BINDIR)/xfprint
	rm -f $(DESTDIR)$(APPLICATIONS_DIR)/xfprint.desktop
	rm -f $(DESTDIR)$(ICON_DIR)/xfprint.svg

## Sanity checks: syntax + deps
check:
	$(PYTHON) -m py_compile xfprint/xfprint.py
	@echo "syntax ok"

lint: check
	@if command -v ruff >/dev/null 2>&1; then ruff check xfprint/xfprint.py; \
	 elif command -v flake8 >/dev/null 2>&1; then flake8 xfprint/xfprint.py; \
	 else echo "ruff/flake8 not installed; skipping lint"; fi
