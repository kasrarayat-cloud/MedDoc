"""The lead's D840 (A) (repair 20): REAL X11 key input through the XTEST extension (libXtst by ctypes) on the DISPLAY
xvfb-run gives, for tests/test_hold_browser.py - after round 20's verifiers' own helpers. Run by the system's Python
(/usr/bin/python3 -I), never by the test's.
Usage: x_hold.py info                  the keyboard's auto-repeat state (the global flag, Xkb's delay and interval)
       x_hold.py hold <keysym> <ms>    the key pressed, kept down <ms>, released - the X server makes any auto-repeat
Prints one JSON line. Synthetic input only."""
import ctypes
import json
import sys
import time

x11 = ctypes.CDLL('libX11.so.6')
xtst = ctypes.CDLL('libXtst.so.6')
x11.XOpenDisplay.restype = ctypes.c_void_p
x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
x11.XCloseDisplay.argtypes = [ctypes.c_void_p]
x11.XSync.argtypes = [ctypes.c_void_p, ctypes.c_int]
x11.XStringToKeysym.argtypes = [ctypes.c_char_p]
x11.XStringToKeysym.restype = ctypes.c_ulong
x11.XKeysymToKeycode.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
x11.XKeysymToKeycode.restype = ctypes.c_ubyte
x11.XAutoRepeatOn.argtypes = [ctypes.c_void_p]
x11.XkbGetAutoRepeatRate.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_uint)]
x11.XkbGetAutoRepeatRate.restype = ctypes.c_int
xtst.XTestFakeKeyEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_int, ctypes.c_ulong]
xtst.XTestFakeKeyEvent.restype = ctypes.c_int
xtst.XTestQueryExtension.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
                                     ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int)]


class KeyboardState(ctypes.Structure):
    _fields_ = [('key_click_percent', ctypes.c_int), ('bell_percent', ctypes.c_int), ('bell_pitch', ctypes.c_uint),
                ('bell_duration', ctypes.c_uint), ('led_mask', ctypes.c_ulong), ('global_auto_repeat', ctypes.c_int),
                ('auto_repeats', ctypes.c_char * 32)]


x11.XGetKeyboardControl.argtypes = [ctypes.c_void_p, ctypes.POINTER(KeyboardState)]


def main():
    dpy = x11.XOpenDisplay(None)
    if not dpy:
        print(json.dumps({'error': 'no display'}))
        return 2
    a, b, c, d = (ctypes.c_int() for _ in range(4))
    out = {'xtest': bool(xtst.XTestQueryExtension(dpy, ctypes.byref(a), ctypes.byref(b), ctypes.byref(c), ctypes.byref(d)))}
    x11.XAutoRepeatOn(dpy)  # the server's own auto-repeat, as a desktop's keyboard has it
    state = KeyboardState()
    x11.XGetKeyboardControl(dpy, ctypes.byref(state))
    delay, interval = ctypes.c_uint(), ctypes.c_uint()
    x11.XkbGetAutoRepeatRate(dpy, 0x100, ctypes.byref(delay), ctypes.byref(interval))  # XkbUseCoreKbd
    out.update(global_auto_repeat=state.global_auto_repeat, repeat_delay_ms=delay.value, repeat_interval_ms=interval.value)
    if sys.argv[1] == 'hold':
        name, hold = sys.argv[2], int(sys.argv[3])
        code = x11.XKeysymToKeycode(dpy, x11.XStringToKeysym(name.encode()))
        out.update(key=name, keycode=code, hold_ms=hold)
        xtst.XTestFakeKeyEvent(dpy, code, 1, 0)
        x11.XSync(dpy, 0)
        start = time.monotonic()
        time.sleep(hold / 1000)
        xtst.XTestFakeKeyEvent(dpy, code, 0, 0)
        x11.XSync(dpy, 0)
        out['held_ms'] = round((time.monotonic() - start) * 1000, 1)
    x11.XCloseDisplay(dpy)
    print(json.dumps(out))
    return 0


sys.exit(main())
