"""The lead's D827 (repair 18): a screen reader's acts through the accessibility bus (AT-SPI over D-Bus; dbus-python, no
registry daemon), for tests/test_ax_browser.py - after round 18's verifier's own client, with one act more. Run by the
system's Python (/usr/bin/python3 -I: dbus-python), never by the test's.
Usage: ax_act.py <bus address> press|focus|find <exact name> [role, default 'push button']
  press: org.a11y.atspi.Action.DoAction(0) on the ONE accessible of that role and exact name inside a 'document web'
         (Orca's activation; NVDA's accDoDefaultAction and VoiceOver's AXPress reach the same Blink default action)
  focus: org.a11y.atspi.Component.GrabFocus() on it (a screen reader moving the focus, never activating)
Prints one JSON line: the accessible name read just before the act, its actions, the result."""
import json
import sys
import time

import dbus

ACC, PROPS, ACTION, COMP = 'org.a11y.atspi.Accessible', 'org.freedesktop.DBus.Properties', 'org.a11y.atspi.Action', 'org.a11y.atspi.Component'
ROOT = '/org/a11y/atspi/accessible/root'


def main():
    address, cmd, want = sys.argv[1], sys.argv[2], sys.argv[3]
    want_role = sys.argv[4] if len(sys.argv) > 4 else 'push button'
    bus = dbus.bus.BusConnection(address)
    obj = lambda name, path: bus.get_object(name, path, introspect=False)
    role = lambda o: str(dbus.Interface(o, ACC).GetRoleName(timeout=5))
    label = lambda o: str(dbus.Interface(o, PROPS).Get(ACC, 'Name', timeout=5))
    kids = lambda o: [(str(k[0]), str(k[1])) for k in dbus.Interface(o, ACC).GetChildren(timeout=10)]
    apps = []
    for name in bus.list_names():
        name = str(name)
        if not name.startswith(':'):
            continue
        try:
            if role(obj(name, ROOT)) == 'application':
                apps.append(name)
        except dbus.DBusException:
            continue
    hits, started = [], time.time()

    def walk(name, path, in_doc, depth):
        if depth > 80 or time.time() - started > 90:
            return
        o = obj(name, path)
        try:
            r, n = role(o), label(o)
        except dbus.DBusException:
            return
        here = in_doc or r == 'document web'
        if here and r == want_role and n == want:
            hits.append((name, path))
        try:
            children = kids(o)
        except dbus.DBusException:
            return
        for k in children:
            walk(k[0], k[1], here, depth + 1)

    for name in apps:
        walk(name, ROOT, False, 0)
    out = {'cmd': cmd, 'want': want, 'role': want_role, 'hits': len(hits)}
    if len(hits) != 1:
        out['error'] = f'{len(hits)} accessibles of that role named exactly {want!r} inside a document'
        print(json.dumps(out))
        sys.exit(2)
    o = obj(*hits[0])
    out['name_before'] = label(o)
    if cmd == 'press':
        actions = dbus.Interface(o, ACTION)
        count = int(dbus.Interface(o, PROPS).Get(ACTION, 'NActions', timeout=5))
        out['actions'] = [str(actions.GetName(i, timeout=5)) for i in range(count)]
        out['ok'] = bool(actions.DoAction(0, timeout=10))
    elif cmd == 'focus':
        out['ok'] = bool(dbus.Interface(o, COMP).GrabFocus(timeout=10))
    print(json.dumps(out))


main()
