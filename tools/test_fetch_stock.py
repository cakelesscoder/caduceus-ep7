#!/usr/bin/env python3
"""Fault tests of caduceus.py's stock firmware download, against a local stand-in for OM's servers. Offline.

  python3 -I tools/test_fetch_stock.py            every case, urllib path and curl path
  python3 -I tools/test_fetch_stock.py --live     also one real download from OM (111 MB), SHA-256 checked

The stand-in serves a catalog answer and a file of FAKE_SIZE random bytes, and can cut, stall, reset or refuse a
transfer. Each case says what the builder must do: return the whole file, or refuse with a message (never a
traceback, never a short or mixed-up file).
"""
import hashlib, http.server, importlib.util, io, contextlib, os, socket, struct, sys, threading, time, types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('caduceus', ROOT / 'caduceus.py')
cad = importlib.util.module_from_spec(spec); spec.loader.exec_module(cad)

FAKE_SIZE = 6 << 20
DATA = hashlib.shake_256(b'caduceus fetch test').digest(FAKE_SIZE)
state = {}


def catalog_xml(port, name=None, model='1420'):
    return (f"<?xml version='1.0' encoding='UTF-8' ?><firmware_result><firmware_infos><firmware_info>"
            f"<model_id>{model}</model_id><file_name>{name or cad.STOCK_NAME}</file_name>"
            f"<url>http://127.0.0.1:{port}/file?sig={state.get('sig', 0)}</url></firmware_info></firmware_infos>"
            f"</firmware_result>").encode()


class H(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *a):
        pass

    def do_POST(self):
        self.rfile.read(int(self.headers.get('Content-Length', 0)))
        state['cat_hits'] = state.get('cat_hits', 0) + 1
        mode = state.get('cat', 'ok')
        if mode == 'http500' and state['cat_hits'] <= state.get('cat_fail', 2):
            return self._send(500, b'busy')
        if mode == 'html':
            return self._send(200, b'<html><body>Sign in to the hotel Wi-Fi</body></html>')
        if mode == 'error':
            return self._send(200, b"<?xml version='1.0'?><firmware_result><error_message>maintenance</error_message></firmware_result>")
        if mode == 'newer':
            return self._send(200, catalog_xml(self.server.server_port, 'OLY_E_142_1200_0000_0000.BIN'))
        state['sig'] = state.get('sig', 0) + 1
        self._send(200, catalog_xml(self.server.server_port))

    def _send(self, code, body, extra=()):
        self.send_response(code)
        self.send_header('Content-Length', str(len(body)))
        for k, v in extra:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        state['file_hits'] = state.get('file_hits', 0) + 1
        n, mode = state['file_hits'], state.get('file', 'ok')
        sig = int(self.path.split('sig=')[1])
        if mode == 'expired' and sig < 2:                 # the first link is refused, a fresh one works
            return self._send(403, b'<Error><Code>AccessDenied</Code></Error>')
        if mode == 'http503' and n <= 2:
            return self._send(503, b'slow down')
        if mode == 'always403':
            return self._send(403, b'no')
        start = 0
        rng = self.headers.get('Range')
        if rng and mode != 'norange':
            start = int(rng.split('=')[1].split('-')[0])
            if start >= FAKE_SIZE:
                return self._send(416, b'')
        body = DATA[start:]
        self.send_response(206 if start else 200)
        self.send_header('Content-Length', str(len(body)))
        if start:
            self.send_header('Content-Range', f'bytes {start}-{FAKE_SIZE - 1}/{FAKE_SIZE}')
        self.end_headers()
        faulty = (mode in ('cut', 'reset', 'stall', 'norange') and n <= state.get('faults', 2)) or mode == 'cutalways'
        if not faulty:
            self.wfile.write(body); return
        part = body[:max(1, min(len(body) // 2, 1 << 20))] if mode != 'cutalways' else b''
        self.wfile.write(part); self.wfile.flush()
        if mode == 'stall':
            time.sleep(state.get('stall', 3))
        if mode == 'reset':
            self.connection.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack('ii', 1, 0))
        self.close_connection = True
        self.connection.close()


def run_case(name, fetch, want, **st):
    state.clear(); state.update(st)
    out, err = io.StringIO(), None
    t = time.time()
    try:
        with contextlib.redirect_stdout(out):
            data = fetch()
        got = 'file' if data == DATA else f'WRONG DATA ({len(data)} B)'
    except cad.Refuse as e:
        got, err = 'refuse', str(e)
    except BaseException as e:                              # a traceback for the user
        got, err = f'TRACEBACK {type(e).__name__}', str(e)
    ok = got == want
    print(f"{'PASS' if ok else 'FAIL'} {name}: want {want}, got {got}"
          + (f' [{err.splitlines()[0][:110]}]' if err else '') + f' ({time.time() - t:.1f}s, catalog x{state.get("cat_hits", 0)}, file x{state.get("file_hits", 0)})')
    return ok


CASES = [  # name, expected, server state
    ('clean download', 'file', {}),
    ('transfer cut twice, then whole', 'file', dict(file='cut')),
    ('connection reset twice', 'file', dict(file='reset')),
    ('transfer stalls past the timeout twice', 'file', dict(file='stall')),
    ('cut, and the server ignores Range', 'file', dict(file='norange')),
    ('link refused (expired), fresh link works', 'file', dict(file='expired')),
    ('503 twice, then whole', 'file', dict(file='http503')),
    ('catalog 500 twice, then answers', 'file', dict(cat='http500')),
    ('catalog answers HTML (captive portal)', 'refuse', dict(cat='html')),
    ('catalog answers an error', 'refuse', dict(cat='error')),
    ('catalog offers a newer firmware file', 'refuse', dict(cat='newer')),
    ('link always refused', 'refuse', dict(file='always403')),
    ('transfer never delivers a byte', 'refuse', dict(file='cutalways')),
]


def main():
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    cad.CATALOG = f'http://127.0.0.1:{srv.server_port}/catalog'
    cad.STOCK_SIZE = FAKE_SIZE
    cad.time = types.SimpleNamespace(sleep=lambda s: None, strftime=time.strftime, gmtime=time.gmtime, time=time.time)   # no back-off waits in the builder; the stand-in's own stalls stay real
    for k, v in (('DL_TIMEOUT', 1), ('CAT_TIMEOUT', 5)):    # short timeouts where the builder has them as constants
        if hasattr(cad, k):
            setattr(cad, k, v)
    paths = [('urllib', cad._fetch_urllib)]
    if cad._curl():
        paths.append(('curl', cad._fetch_curl))
    bad = 0
    for pname, fn in paths:
        def fetch(fn=fn):
            try:
                return fn()
            except cad.Refuse:
                raise
            except cad.FETCH_ERRORS as e:                   # what fetch_stock turns into a refusal
                raise cad.Refuse(f'download failed: {e}')
        for name, want, st in CASES:
            bad += not run_case(f'{pname}: {name}', fetch, want, **st)
    if '--live' in sys.argv:
        spec2 = importlib.util.spec_from_file_location('caduceus_live', ROOT / 'caduceus.py')
        live = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(live)
        for pname, fn in (('urllib', live._fetch_urllib), ('curl', live._fetch_curl)):
            t = time.time()
            with contextlib.redirect_stdout(io.StringIO()):
                d = fn()
            ok = hashlib.sha256(d).hexdigest() == live.STOCK_SHA
            bad += not ok
            print(f"{'PASS' if ok else 'FAIL'} live {pname}: {len(d)} B from OM in {time.time() - t:.0f}s, SHA-256 {'matches' if ok else 'DIFFERS'}")
    print('SUMMARY', 'ALL PASS' if not bad else f'{bad} FAILED')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
