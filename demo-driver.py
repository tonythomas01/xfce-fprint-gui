#!/usr/bin/env python3
"""Demo driver for xfprint (GIF recording only - not part of the app).

Runs the real xfprint window on the current display and feeds it a *synthetic*
EnrollStatus stream so the enrolment progress can be screen-recorded without
a physical finger on the sensor.  This is only used to produce the README's
demo GIF; the real application is xfprint/xfprint.py.
"""
import importlib.util
import os
import sys
import time

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("xfprint", os.path.join(HERE, "xfprint", "xfprint.py"))
xf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(xf)


class DemoApp(xf.FprintApp):
    def __init__(self, client):
        super().__init__(client)
        self.fake_enrolled = False
        self._real_enrolled = client.enrolled

        def enrolled(path, user):
            fingers = self._real_enrolled(path, user)
            if self.fake_enrolled and "left-index-finger" not in fingers:
                fingers = list(fingers) + ["left-index-finger"]
            return fingers

        client.enrolled = enrolled

    def do_activate(self):
        self.win = xf.FprintWindow(self, self.client)
        self.win.show_all()
        self.win._refresh_enrolled()
        GLib.timeout_add(1800, self.step_select)
        GLib.timeout_add(3000, self.step_click_enroll)
        GLib.timeout_add(3700, self.step_stage, None)
        GLib.timeout_add(10500, self.step_done)
        GLib.timeout_add(12500, self.step_finish)

    def _fake_status(self, result, done):
        self.win.on_enroll_status(None, None, "EnrollStatus",
                                  GLib.Variant("(sb)", (result, done)))

    def step_select(self):
        # pick a finger in the dropdown
        self.win.finger_combo.set_active_id("left-index-finger")
        return False

    def step_click_enroll(self):
        # bypass Claim/EnrollStart (no real device) but run the same UI path
        self.win.enrolling = True
        self.win.enroll_btn.set_sensitive(False)
        self.win.cancel_btn.set_sensitive(True)
        self.win.finger_combo.set_sensitive(False)
        self.win.progress.set_fraction(0.0)
        self.win.progress.set_text("")
        self.win.status.set_text("Touch the sensor repeatedly to enrol Left index.")
        self._stage = 0
        return False

    def step_stage(self, _):
        if self._stage < 10:
            self._fake_status("enroll-stage-passed", False)
            self._stage += 1
            return True
        return False

    def step_done(self):
        self.fake_enrolled = True
        self._fake_status("enroll-completed", True)
        return False

    def step_finish(self):
        self.quit()
        return False


def main():
    app = DemoApp(xf.FprintClient())
    app.run(["xfprint-demo"])


if __name__ == "__main__":
    main()
