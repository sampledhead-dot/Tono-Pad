"""TonoPad 26.12.69 · bajos reales OMB2 incluidos en la app (bajos/omb2): instrumentos de serie, las 4 notas graves, banco entero."""
import http.server, threading, functools, os, sys
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8767), functools.partial(Q, directory=ROOT)); threading.Thread(target=srv.serve_forever, daemon=True).start()
fails = []; errs = []
def check(c, m): print(("  OK   " if c else "  FALLA ") + m); (None if c else fails.append(m))
with sync_playwright() as pw:
    br = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    for W, H in ((1280, 860), (360, 800)):
        ctx = br.new_context(viewport={"width": W, "height": H}, service_workers="block")
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto("http://127.0.0.1:8767/index.html"); pg.wait_for_function("window.TP && TP._state", timeout=30000)
        pg.wait_for_function("TP._inst().list.filter(r => r.pack === 'omb2').length === 8", timeout=30000)
        print("== %dx%d ==" % (W, H))
        if W == 1280:
            L = pg.evaluate("TP._inst().list.filter(r => r.pack === 'omb2').sort((a,b)=>a.ord-b.ord).map(r => [r.id, r.name, !!r.builtin])")
            check(len(L) == 8 and L[0][1] == "Bajo real · Púa larga" and all(x[2] for x in L), "8 bajos reales de serie, sin cargar nada: %s" % [x[1] for x in L])
            opts = pg.evaluate("[...document.querySelectorAll('#bassSel optgroup')].map(g => g.label + ':' + g.children.length)")
            check(any(o.startswith("Bajos reales OMB2:8") for o in opts), "el selector del bajo trae los bajos reales: %s" % opts)
            pg.evaluate("(() => { const k = document.getElementById('kind'); k.value = 'roles'; k.dispatchEvent(new Event('change')); })()"); pg.wait_for_timeout(300)
            pg.evaluate("(() => { const k = document.getElementById('bassSel'); k.value = 'ui:omb2-dedo'; k.dispatchEvent(new Event('change')); })()")
            pg.wait_for_function("TP._inst().loaded['omb2-dedo']", timeout=30000); pg.wait_for_timeout(500)
            r = pg.evaluate("""(() => { const S = TP._state, P = TP._padsFor(S.cur).filter(p => p.zone === 'bass'); return { bass: S.bass, n: P.length, sid: P.map(p => p.sid), plan: P.map(p => TP._planPad(p)[0].chop), chops: TP._inst().loaded['omb2-dedo'].chops.length }; })()""")
            check(r["bass"] == "ui:omb2-dedo" and r["n"] == 4 and all(x == "ui:omb2-dedo" for x in r["sid"]) and all(c >= 0 for c in r["plan"]) and r["chops"] == 32, "las 4 notas graves con el bajo Dedo (32 notas): %s" % r)
            pk = pg.evaluate("""async () => { const S = TP._state, p = TP._padsFor(S.cur).filter(p => p.zone === 'bass')[0]; const o = await TP._renderPadRaw(p, 44100); let m = 0; for (const v of o.L) m = Math.max(m, Math.abs(v)); return m; }""")
            check(pk > 0.05, "el pad del bajo suena (pico %.2f)" % pk)
            # banco entero con «Bajo real · Sub»
            pk2 = pg.evaluate("""async () => { await TP._ensureInst('omb2-sub'); const S = TP._state; const p = Object.assign({}, TP._padsFor(S.cur)[0], { sid: 'ui:omb2-sub', notes: [40] }); const o = await TP._renderPadRaw(p, 44100); let m = 0; for (const v of o.L) m = Math.max(m, Math.abs(v)); return m; }""")
            check(pk2 > 0.05, "un pad con «Bajo real · Sub» suena (pico %.2f)" % pk2)
            pg.screenshot(path="/tmp/tonopad_omb2.png")
        else:
            pg.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)"); pg.wait_for_timeout(300)
            sw = pg.evaluate("document.documentElement.scrollWidth"); check(sw <= W, "360: sin desbordar (%d)" % sw)
        ctx.close()
    br.close()
srv.shutdown()
check(not errs, "sin errores de página: %s" % errs[:3])
print("\nFALLOS: %d" % len(fails) if fails else "\nTODO BIEN"); sys.exit(1 if fails else 0)
