Name:           xfce-fprint-gui
Version:        0.1.2
Release:        1%{?dist}
Summary:        GTK3 fingerprint enrolment frontend for fprintd (xfprint)

License:        MIT
URL:            https://github.com/tonythomas01/xfce-fprint-gui
# Source tarball is created from the repo checkout by .copr/Makefile
# (upstream: https://github.com/tonythomas01/xfce-fprint-gui/archive/refs/tags/v0.1.2.tar.gz)
Source0:        %{name}-%{version}.tar.gz

BuildArch:      noarch

BuildRequires:  desktop-file-utils
BuildRequires:  python3
Requires:       python3
Requires:       python3-gobject
Requires:       gtk3
Requires:       fprintd

%description
xfprint is a small GTK3 frontend for fprintd, the Linux fingerprint
authentication daemon.

GNOME and KDE Plasma ship fingerprint enrolment panels in their settings apps;
Xfce, i3, Openbox and most other lightweight desktops do not.  xfprint fills
that gap: it talks to the same fprintd D-Bus API those panels use, so it works
with any sensor supported by your installed libfprint (including TOD drivers
such as the Broadcom ControlVault 3 driver).

It can list fingerprint devices, show the enrolled fingers for the current
user, enrol a finger with live progress, and delete enrolments.


%prep
%autosetup -n %{name}-%{version}


%build
# nothing to compile - pure Python


%install
install -Dm755 xfprint/xfprint.py %{buildroot}%{_bindir}/xfprint
install -Dm644 xfce-fprint.desktop %{buildroot}%{_datadir}/applications/xfprint.desktop
install -Dm644 xfprint.svg %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/xfprint.svg


%check
desktop-file-validate %{buildroot}%{_datadir}/applications/xfprint.desktop
python3 -m py_compile xfprint/xfprint.py


%files
%{_bindir}/xfprint
%{_datadir}/applications/xfprint.desktop
%{_datadir}/icons/hicolor/scalable/apps/xfprint.svg
%license LICENSE
%doc README.md CHANGELOG.md


%changelog
* Tue Dec 29 2026 Tony Thomas <01tonythomas@gmail.com> - 0.1.2-1
- First package of xfce-fprint-gui 0.1.2
