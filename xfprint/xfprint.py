#!/usr/bin/env python3
"""xfprint - a tiny GTK3 frontend for fprintd, aimed at desktops without one.

GNOME and KDE ship fingerprint enrolment panels; Xfce, i3, Openbox and most
other lightweight desktops do not.  This is a small, dependency-free (GTK3 +
python3-gobject) GUI that talks to the same fprintd D-Bus API those panels use.

Usage:
    xfprint                      # open the GUI
    xfprint --list               # print devices and enrolled fingers, exit
"""

import argparse
import sys

import gi

gi.require_version("Gtk", "3.0")

from gi.repository import GLib, Gio, Gtk

BUS_NAME = "net.reactivated.Fprint"
MANAGER_PATH = "/net/reactivated/Fprint/Manager"
MANAGER_IFACE = "net.reactivated.Fprint.Manager"
DEVICE_IFACE = "net.reactivated.Fprint.Device"

APP_ID = "io.github.tonythomas01.XfceFprintGui"
APP_TITLE = "xfprint"
__version__ = "0.1.1"

FINGERS = [
    ("right-index-finger", "Right index"),
    ("right-middle-finger", "Right middle"),
    ("right-ring-finger", "Right ring"),
    ("right-little-finger", "Right little"),
    ("right-thumb", "Right thumb"),
    ("left-index-finger", "Left index"),
    ("left-middle-finger", "Left middle"),
    ("left-ring-finger", "Left ring"),
    ("left-little-finger", "Left little"),
    ("left-thumb", "Left thumb"),
]


class FprintClient:
    """Thin wrapper around fprintd's D-Bus API."""

    def __init__(self):
        self.bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)

    def _proxy(self, path, iface):
        return Gio.DBusProxy.new_sync(
            self.bus,
            Gio.DBusProxyFlags.NONE,
            None,
            BUS_NAME,
            path,
            iface,
            None,
        )

    def manager(self):
        return self._proxy(MANAGER_PATH, MANAGER_IFACE)

    def device(self, path):
        return self._proxy(path, DEVICE_IFACE)

    def devices(self):
        """Return a list of (object_path, name, type) for all devices."""
        try:
            mgr = self.manager()
            (paths,) = mgr.call_sync(
                "GetDevices", None, Gio.DBusCallFlags.NONE, -1, None
            ).unpack()
        except GLib.Error:
            return []
        out = []
        for path in paths:
            try:
                dev = self.device(path)
                props = dev.get_cached_property("name")
                name = props.get_string() if props else path
                out.append((path, name))
            except GLib.Error:
                continue
        return out

    def enrolled(self, path, user):
        dev = self.device(path)
        (fingers,) = dev.call_sync(
            "ListEnrolledFingers",
            GLib.Variant("(s)", (user,)),
            Gio.DBusCallFlags.NONE,
            -1,
            None,
        ).unpack()
        return fingers

    def delete_finger(self, path, finger):
        self.device(path).call_sync(
            "DeleteEnrolledFinger",
            GLib.Variant("(s)", (finger,)),
            Gio.DBusCallFlags.NONE,
            -1,
            None,
        )


class FprintWindow(Gtk.ApplicationWindow):
    def __init__(self, app, client):
        super().__init__(application=app, title=APP_TITLE)
        self.client = client
        self.set_default_size(440, 520)
        self.set_border_width(18)

        self.user = GLib.get_user_name()
        self.current_path = None
        self.device_names = []
        self.enrolling = False
        self._enroll_dev = None
        self._enroll_sub = 0

        self._build()
        self._load_devices()

    # ---- UI construction ----

    def _build(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.add(box)

        header = Gtk.Label()
        header.set_markup("<big><b>xfprint</b></big>")
        header.set_halign(Gtk.Align.START)
        box.pack_start(header, False, False, 0)

        sub = Gtk.Label(label=f"User: {self.user}")
        sub.set_halign(Gtk.Align.START)
        sub.get_style_context().add_class("dim-label")
        box.pack_start(sub, False, False, 0)

        # Device selector
        dev_row = Gtk.Box(spacing=6)
        dev_label = Gtk.Label(label="Device:")
        self.device_combo = Gtk.ComboBoxText()
        self.device_combo.connect("changed", self.on_device_changed)
        dev_row.pack_start(dev_label, False, False, 0)
        dev_row.pack_start(self.device_combo, True, True, 0)
        box.pack_start(dev_row, False, False, 0)

        # Enrolled list
        box.pack_start(Gtk.Separator(), False, False, 2)
        enr_label = Gtk.Label()
        enr_label.set_markup("<b>Enrolled fingers</b>")
        enr_label.set_halign(Gtk.Align.START)
        box.pack_start(enr_label, False, False, 0)

        self.listbox = Gtk.ListBox()
        self.listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        scroller = Gtk.ScrolledWindow()
        scroller.set_vexpand(True)
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.add(self.listbox)
        box.pack_start(scroller, True, True, 0)

        self.empty_label = Gtk.Label(label="No fingers enrolled yet.")
        self.empty_label.get_style_context().add_class("dim-label")
        box.pack_start(self.empty_label, False, False, 0)

        # Enroll controls
        box.pack_start(Gtk.Separator(), False, False, 2)
        enroll_label = Gtk.Label()
        enroll_label.set_markup("<b>Enroll a finger</b>")
        enroll_label.set_halign(Gtk.Align.START)
        box.pack_start(enroll_label, False, False, 0)

        enroll_row = Gtk.Box(spacing=6)
        self.finger_combo = Gtk.ComboBoxText()
        for fid, label in FINGERS:
            self.finger_combo.append(fid, label)
        self.finger_combo.set_active(0)
        self.enroll_btn = Gtk.Button(label="Enroll")
        self.enroll_btn.connect("clicked", self.on_enroll_clicked)
        self.cancel_btn = Gtk.Button(label="Cancel")
        self.cancel_btn.connect("clicked", self.on_cancel_clicked)
        self.cancel_btn.set_sensitive(False)
        enroll_row.pack_start(self.finger_combo, True, True, 0)
        enroll_row.pack_start(self.enroll_btn, False, False, 0)
        enroll_row.pack_start(self.cancel_btn, False, False, 0)
        box.pack_start(enroll_row, False, False, 0)

        # Progress + status
        self.progress = Gtk.ProgressBar()
        self.progress.set_show_text(True)
        box.pack_start(self.progress, False, False, 0)

        self.status = Gtk.Label(label="Ready.")
        self.status.set_halign(Gtk.Align.START)
        self.status.set_line_wrap(True)
        box.pack_start(self.status, False, False, 0)

    # ---- device handling ----

    def _load_devices(self):
        self.device_names = self.client.devices()
        self.device_combo.remove_all()
        if not self.device_names:
            self.status.set_text("No fingerprint device found.")
            self.enroll_btn.set_sensitive(False)
            return
        for _path, name in self.device_names:
            self.device_combo.append(name, name)
        self.device_combo.set_active(0)

    def on_device_changed(self, combo):
        idx = combo.get_active()
        if idx < 0 or idx >= len(self.device_names):
            return
        self.current_path = self.device_names[idx][0]
        self._refresh_enrolled()

    def _refresh_enrolled(self):
        for child in self.listbox.get_children():
            self.listbox.remove(child)
        if not self.current_path:
            return
        try:
            fingers = self.client.enrolled(self.current_path, self.user)
        except GLib.Error as e:
            if _no_prints_error(e):
                fingers = []
            else:
                self.status.set_text(f"Could not list fingers: {e.message}")
                return
        if not fingers:
            self.empty_label.show()
            return
        self.empty_label.hide()
        for f in fingers:
            row = self._make_finger_row(f)
            self.listbox.add(row)
        self.listbox.show_all()

    def _make_finger_row(self, finger):
        row = Gtk.Box(spacing=8)
        row.set_margin_top(4)
        row.set_margin_bottom(4)
        lbl = Gtk.Label(label=pretty_finger(finger))
        lbl.set_halign(Gtk.Align.START)
        row.pack_start(lbl, True, True, 0)
        btn = Gtk.Button(label="Delete")
        btn.connect("clicked", self.on_delete_clicked, finger)
        row.pack_start(btn, False, False, 0)
        return row

    def on_delete_clicked(self, _btn, finger):
        dev = self.client.device(self.current_path)
        try:
            try:
                dev.call_sync(
                    "Claim", GLib.Variant("(s)", (self.user,)),
                    Gio.DBusCallFlags.NONE, -1, None,
                )
            except GLib.Error:
                pass  # already claimed by us (or delete doesn't need it)
            self.client.delete_finger(self.current_path, finger)
            self.status.set_text(f"Deleted {pretty_finger(finger)}.")
            self._release_claim()
        except GLib.Error as e:
            self._release_claim()
            self.status.set_text(f"Delete failed: {e.message}")
        self._refresh_enrolled()

    # ---- enrollment flow ----

    def on_enroll_clicked(self, _btn):
        if not self.current_path:
            return
        finger = self.finger_combo.get_active_id()
        if not finger:
            return
        try:
            dev = self.client.device(self.current_path)
            # fprintd requires the client to claim the device for the user
            # before any operation (EnrollStart, VerifyStart, ...) is allowed.
            try:
                dev.call_sync(
                    "Claim",
                    GLib.Variant("(s)", (self.user,)),
                    Gio.DBusCallFlags.NONE,
                    -1,
                    None,
                )
            except GLib.Error as ce:
                if "AlreadyInUse" in ce.message:
                    # A previous client (or an earlier instance of this app)
                    # may still hold the device.  fprintd only allows a release
                    # from the claiming connection, so the user has to restart
                    # the daemon in that case.
                    self.status.set_text(
                        "Device is busy (claimed by another process). "
                        "Run: sudo systemctl restart fprintd"
                    )
                    return
                raise
            dev.call_sync(
                "EnrollStart",
                GLib.Variant("(s)", (finger,)),
                Gio.DBusCallFlags.NONE,
                -1,
                None,
            )
        except GLib.Error as e:
            self.status.set_text(f"Enroll start failed: {e.message}")
            self._release_claim()
            return

        self.enrolling = True
        self.enroll_btn.set_sensitive(False)
        self.cancel_btn.set_sensitive(True)
        self.finger_combo.set_sensitive(False)
        self.progress.set_fraction(0.0)
        self.progress.set_text("")
        self.status.set_text(
            "Touch the sensor repeatedly to enrol "
            f"{pretty_finger(finger)}."
        )
        self._enroll_dev = dev
        self._enroll_sub = dev.connect("g-signal", self.on_enroll_status)

    def on_enroll_status(self, proxy, _sender, signal_name, params):
        if signal_name != "EnrollStatus":
            return
        result, done = params.unpack()
        if not self.enrolling:
            return
        if done:
            self.enrolling = False
            self.enroll_btn.set_sensitive(True)
            self.cancel_btn.set_sensitive(False)
            self.finger_combo.set_sensitive(True)
            if result == "enroll-completed":
                self.progress.set_fraction(1.0)
                self.progress.set_text("Done")
                self.status.set_text("Finger enrolled.")
            else:
                self.progress.set_fraction(0.0)
                self.status.set_text(f"Enrol failed: {result}")
            self._disconnect_enroll()
            self._release_claim()
            self._refresh_enrolled()
        else:
            if result == "enroll-stage-passed":
                frac = self.progress.get_fraction()
                self.progress.set_fraction(min(frac + 0.1, 0.95))
                self.progress.set_text("Keep touching...")
            elif result == "enroll-retry-scan":
                self.status.set_text("Scan was blurry - try again.")
            elif result == "enroll-swipe-too-short":
                self.status.set_text("Hold longer / press more firmly.")
            elif result == "enroll-finger-not-centered":
                self.status.set_text("Centre your finger on the sensor.")
            else:
                self.status.set_text(f"Status: {result}")

    def on_cancel_clicked(self, _btn):
        if not self.enrolling:
            return
        try:
            self.client.device(self.current_path).call_sync(
                "EnrollStop", None, Gio.DBusCallFlags.NONE, -1, None
            )
        except GLib.Error:
            pass
        self._disconnect_enroll()
        self._release_claim()
        self.enrolling = False
        self.enroll_btn.set_sensitive(True)
        self.cancel_btn.set_sensitive(False)
        self.finger_combo.set_sensitive(True)
        self.progress.set_fraction(0.0)
        self.progress.set_text("")
        self.status.set_text("Enrolment cancelled.")

    def _disconnect_enroll(self):
        if self._enroll_dev is not None and self._enroll_sub:
            try:
                self._enroll_dev.disconnect(self._enroll_sub)
            except Exception:
                pass
        self._enroll_dev = None
        self._enroll_sub = 0

    def _release_claim(self):
        if not self.current_path:
            return
        try:
            self.client.device(self.current_path).call_sync(
                "Release", None, Gio.DBusCallFlags.NONE, -1, None
            )
        except GLib.Error:
            pass


class FprintApp(Gtk.Application):
    def __init__(self, client):
        super().__init__(application_id=APP_ID)
        self.client = client

    def do_activate(self):
        win = FprintWindow(self, self.client)
        win.show_all()
        # show_all() re-shows every child, including the "no fingers
        # enrolled" placeholder; refresh once more so the placeholder state
        # matches the actual enrolled list.
        win._refresh_enrolled()


def pretty_finger(finger):
    for fid, label in FINGERS:
        if fid == finger:
            return label
    return finger.replace("-", " ").capitalize()


def _no_prints_error(err):
    """True when an fprintd error just means 'nothing enrolled'.

    fprintd raises NoEnrolledPrints when the user has no templates; some TOD
    drivers (e.g. the proprietary Broadcom one) instead report a successful
    empty list with a protocol error string, so match both.
    """
    msg = err.message
    return "NoEnrolledPrints" in msg or "failed to provide a list of prints" in msg


def cli_list(client):
    devs = client.devices()
    if not devs:
        print("No fingerprint device found.")
        return 1
    user = GLib.get_user_name()
    for path, name in devs:
        print(f"Device: {name} ({path})")
        try:
            fingers = client.enrolled(path, user)
        except GLib.Error as e:
            if _no_prints_error(e):
                print("  no fingers enrolled")
                continue
            print(f"  could not list fingers: {e.message}")
            continue
        if not fingers:
            print("  no fingers enrolled")
        for f in fingers:
            print(f"  enrolled: {pretty_finger(f)}")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Fingerprint enrolment for fprintd")
    parser.add_argument("--list", action="store_true", help="list devices and fingers, then exit")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args()

    client = FprintClient()

    if args.list:
        sys.exit(cli_list(client))

    app = FprintApp(client)
    sys.exit(app.run(sys.argv[:1]))


if __name__ == "__main__":
    main()
