"""The lead's D836 (repair 19): a screen reader's activations queued behind a long task, through the accessibility bus
(AT-SPI over D-Bus; dbus-python, no registry daemon), for tests/test_stall_browser.py - after round 19's verifier's own
client. Run by the system's Python (/usr/bin/python3 -I: dbus-python), never by the test's.
Usage: ax_stall.py <bus address> <exact name> <n> <gap ms>
  Finds the ONE 'push button' of that exact name inside a 'document web', prints 'READY {...}', waits for a line 'GO' on
  stdin, then n times: reads the accessible's name, calls org.a11y.atspi.Action.DoAction(0) (a screen reader's
  activation, Orca's path), ``gap`` ms from request to request; prints 'DONE {...}': each request's name read just before
  it and its result."""
import json
import sys
import time

import dbus

ACC, PROPS, ACTION = 'org.a11y.atspi.Accessible', 'org.freedesktop.DBus.Properties', 'org.a11y.atspi.Action'
ROOT = '/org/a11y/atspi/accessible/root'


def main():
    address, want, n, gap = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    bus = dbus.bus.BusConnection(address)
    obj = lambda name, path: bus.get_object(name, path, introspect=False)
    role = lambda o: str(dbus.Interface(o, ACC).GetRoleName(timeout=5))
    label = lambda o: str(dbus.Interface(o, PROPS).Get(ACC, 'Name', timeout=5))
    hits, started = [], time.time()

    def walk(name, path, in_doc, depth):
        if depth > 80 or time.time() - started > 90:
            return
        o = obj(name, path)
        try:
            r, nm = role(o), label(o)
        except dbus.DBusException:
            return
        here = in_doc or r == 'document web'
        if here and r == 'push button' and nm == want:
            hits.append((name, path))
        try:
            children = [(str(k[0]), str(k[1])) for k in dbus.Interface(o, ACC).GetChildren(timeout=10)]
        except dbus.DBusException:
            return
        for k in children:
            walk(k[0], k[1], here, depth + 1)

    for name in [str(x) for x in bus.list_names() if str(x).startswith(':')]:
        try:
            if role(obj(name, ROOT)) != 'application':
                continue
        except dbus.DBusException:
            continue
        walk(name, ROOT, False, 0)
    if len(hits) != 1:
        print('READY ' + json.dumps({'error': f'{len(hits)} push buttons named exactly {want!r} inside a document'}), flush=True)
        sys.exit(2)
    o = obj(*hits[0])
    action = dbus.Interface(o, ACTION)
    print('READY ' + json.dumps({'name': label(o)}), flush=True)
    if sys.stdin.readline().strip() != 'GO':
        print('DONE ' + json.dumps({'error': 'no GO'}), flush=True)
        sys.exit(2)
    presses = []
    for i in range(n):
        start = time.monotonic()
        before = label(o)
        presses.append({'name_before': before, 'ok': bool(action.DoAction(0, timeout=10))})
        if i < n - 1:
            time.sleep(max(0.0, gap / 1000 - (time.monotonic() - start)))
    print('DONE ' + json.dumps({'presses': presses}), flush=True)


main()
