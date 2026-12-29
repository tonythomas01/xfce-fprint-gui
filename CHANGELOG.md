# Changelog

All notable changes to this project are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.2] - 2026-12-29

### Added

- Demo GIF in the README (simulated enrolment) and `demo-driver.py` used to
  record it.
- README section on what fingerprint authentication enables (lock screen,
  `sudo`, polkit).
- Fedora spec file (`xfce-fprint-gui.spec`) for packaging and Copr builds.

## [0.1.1] - 2026-12-29

### Added

- `Makefile` with `install`, `install-user`, `uninstall`, `check` and `lint`
  targets (honours `PREFIX`/`DESTDIR` for packaging).
- Application icon (`xfprint.svg`) and a desktop entry that uses it.
- GitHub Actions CI: syntax check (`make check`) and desktop-entry validation.

### Changed

- README install instructions updated to use `make`.

## [0.1.0] - 2026-12-29

First public release.

### Added

- GTK3 GUI for `fprintd`: list fingerprint devices, show enrolled fingers for
  the current user, enrol a finger with live progress, delete enrolments.
- `--list` mode for scripting / quick checks.
- `--version` flag.
- Desktop entry (`xfce-fprint.desktop`) so the app shows up in application
  menus as **xfprint**.
- Works with any sensor supported by the installed `libfprint`, including TOD
  drivers such as the proprietary Broadcom ControlVault 3 (`0a5c:5843`)
  driver.
- Handles the `Claim`/`Release` requirements of `fprintd`, including a clear
  "device is busy" message with the `systemctl restart fprintd` hint when a
  previous client left the sensor claimed.

[0.1.2]: https://github.com/tonythomas01/xfce-fprint-gui/releases/tag/v0.1.2
[0.1.1]: https://github.com/tonythomas01/xfce-fprint-gui/releases/tag/v0.1.1
[0.1.0]: https://github.com/tonythomas01/xfce-fprint-gui/releases/tag/v0.1.0
