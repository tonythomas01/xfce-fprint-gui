# xfce-fprint-gui

A small GTK3 frontend for [`fprintd`](https://fprint.freedesktop.org/), the
Linux fingerprint authentication daemon. The installed command is `xfprint`.

GNOME and KDE Plasma ship fingerprint enrolment panels in their settings apps.
Xfce, i3, Openbox and most other lightweight desktops do not. `xfce-fprint-gui`
fills that gap: it talks to the same `fprintd` D-Bus API those panels use, so it
works with any sensor supported by your installed `libfprint` (including TOD
drivers such as the Broadcom ControlVault 3 driver).

![Screenshot of the xfprint window](screenshot.png)

![Animated demo: enrolling a finger](demo.gif)

*(The demo GIF replays the enrolment UI with a simulated status stream — see
`demo-driver.py` — so no physical touch is needed to record it. The real app
gets the same status events from `fprintd`.)*

## Features

- Lists available fingerprint devices
- Shows which fingers are enrolled for the current user and lets you delete them
- Enrols a finger with live progress and status feedback
- `--list` mode for scripting / quick checks

## Requirements

- Python 3
- `python3-gobject` (PyGObject)
- `python3-gobject-base` (GLib/Gio typelib)
- GTK 3
- `fprintd` running and accessible over the system bus

On Fedora:

```bash
sudo dnf install fprintd python3-gobject gtk3
```

## Run

```bash
./xfprint/xfprint.py
```

or from a terminal, to just see the state:

```bash
./xfprint/xfprint.py --list
```

## Install

For the current user (no root needed):

```bash
make install-user
```

System-wide:

```bash
sudo make install
```

(`make install` honours `PREFIX` and `DESTDIR`, so it can also be used for
packaging.)

Either way, it appears in your application menu as **xfprint** with its own
icon. To remove it again:

```bash
sudo make uninstall
```

### Manual install (without make)

```bash
install -Dm755 xfprint/xfprint.py ~/.local/bin/xfprint
install -Dm644 xfce-fprint.desktop ~/.local/share/applications/xfprint.desktop
install -Dm644 xfprint.svg ~/.local/share/icons/hicolor/scalable/apps/xfprint.svg
```

## How it works

`xfprint` is a thin wrapper around the `net.reactivated.Fprint` D-Bus service:

- `Manager.GetDevices` — enumerate devices
- `Device.ListEnrolledFingers` — list enrolled fingers
- `Device.Claim` / `Device.Release` — take and give back the sensor
- `Device.EnrollStart` / `EnrollStop` — start/stop enrolment
- `Device.EnrollStatus` signal — progress and completion
- `Device.DeleteEnrolledFinger` — remove an enrolment

It does not require root for normal operation; `fprintd` handles privilege
separation through polkit.

> **Note:** `fprintd` only allows one client to hold a claimed device at a
> time. If a previous client (or an interrupted session) left the device
> claimed, `xfprint` reports the sensor as busy — `sudo systemctl restart
> fprintd` clears it.

## What it enables

Enrolling a finger with `xfprint` makes fingerprint authentication available
wherever PAM touches `system-auth` on Fedora:

- **Lock screen / login** (verified with `xfce4-screensaver` on Xfce 4.20)
- **`sudo`** (PAM grants via `pam_fprintd`; confirmed in the audit log)
- **polkit prompts** and TTY login, which also go through `system-auth`

`xfprint` itself only manages enrolment templates — it does not need to run for
authentication to work. Password login remains available as the fallback.

> If a service's PAM file does not reference `system-auth` (e.g. a custom
> greeter), add `auth sufficient pam_fprintd.so` to it.

## Status

Early-stage but functional. Tested on Fedora 45 (Xfce 4.20) with a Broadcom
BCM58200 ControlVault 3 sensor using the `libfprint-tod` Broadcom driver.

Current version: `0.1.2` — see [CHANGELOG.md](CHANGELOG.md) for what changed.
Check it with `xfprint --version`.

On that particular driver, standalone verification occasionally reports a
spurious `verify-no-match` when the driver fails to deliver its match result
before completion (a timing quirk in the proprietary driver). A retry usually
succeeds.

## Licence

MIT
