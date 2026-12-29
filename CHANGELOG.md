# Changelog

All notable changes to this project are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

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

[0.1.0]: https://github.com/tonythomas01/xfce-fprint-gui/releases/tag/v0.1.0
