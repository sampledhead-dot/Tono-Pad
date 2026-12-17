"""TonoPad 26.12.67 · bajos reales OMB2 cargados desde su zip: instrumentos, bajo de las 4 notas graves, banco entero."""
import http.server, threading, functools
from playwright.sync_api import sync_playwright
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ZIP = os.environ.get("OMB2_ZIP", "/tmp/omb2pack/SampledHead-BajoReal-OMB2.zip")   # el zip NO va en el repositorio (sonidos de terceros): sampledhead-recursos
if not os.path.exists(ZIP): print("Falta el zip de OMB2 (variable OMB2_ZIP)"); sys.exit(0)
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
        pg.goto("http://127.0.0.1:8767/index.html"); pg.wait_for_function("window.TP && TP._state", timeout=30000); pg.wait_for_timeout(1500)
        print("== %dx%d ==" % (W, H))
        if W == 1280:
            check(pg.evaluate("document.getElementById('ombAdd').textContent").startswith("＋ Añadir"), "botón «Añadir bajos reales OMB2»")
            pg.set_input_files("#ombFile", ZIP)
            pg.wait_for_function("TP._inst().list.filter(r => r.pack === 'omb2').length === 8", timeout=120000)
            L = pg.evaluate("TP._inst().list.filter(r => r.pack === 'omb2').sort((a,b)=>a.ord-b.ord).map(r => [r.id, r.name, r.chops.length, r.notes])")
            check(len(L) == 8 and L[0][1] == "Bajo real · Púa larga" and all(x[2] == 32 for x in L), "8 instrumentos de 32 notas: %s" % [x[1] for x in L])
            opts = pg.evaluate("[...document.querySelectorAll('#bassSel optgroup')].map(g => g.label + ':' + g.children.length)")
            check(any(o.startswith("Bajos reales OMB2:8") for o in opts), "el selector del bajo trae los bajos reales: %s" % opts)
            pg.evaluate("(() => { const k = document.getElementById('kind'); k.value = 'roles'; k.dispatchEvent(new Event('change')); })()"); pg.wait_for_timeout(300)
            pg.evaluate("document.getElementById('bassSel').closest('details') && (document.getElementById('bassSel').closest('details').open = true); document.querySelectorAll('details').forEach(d => d.open = true)")
            pg.evaluate("(() => { const k = document.getElementById('bassSel'); k.value = 'ui:omb2-dedo'; k.dispatchEvent(new Event('change')); })()"); pg.wait_for_timeout(2500)
            r = pg.evaluate("""(() => { const S = TP._state, P = TP._padsFor(S.cur).filter(p => p.zone === 'bass'); return { bass: S.bass, n: P.length, sid: P.map(p => p.sid), plan: P.map(p => TP._planPad(p)[0].chop) }; })()""")
            check(r["bass"] == "ui:omb2-dedo" and r["n"] == 4 and all(x == "ui:omb2-dedo" for x in r["sid"]) and all(c >= 0 for c in r["plan"]), "las 4 notas graves con el bajo Dedo (muestras): %s" % r)
            pk = pg.evaluate("""async () => { const S = TP._state, p = TP._padsFor(S.cur).filter(p => p.zone === 'bass')[0]; const o = await TP._renderPadRaw(p, 44100); let m = 0; for (const v of o.L) m = Math.max(m, Math.abs(v)); return [m, o.L.length]; }""")
            check(pk[0] > 0.05, "el pad del bajo suena (pico %.2f, %d muestras)" % (pk[0], pk[1]))
            pg.reload(); pg.wait_for_function("window.TP && TP._state", timeout=30000); pg.wait_for_timeout(2000)
            check(pg.evaluate("TP._inst().list.filter(r => r.pack === 'omb2').length") == 8, "siguen guardados al volver a abrir")
            pg.screenshot(path="/tmp/tonopad_omb2.png")
        else:
            pg.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)"); pg.wait_for_timeout(300)
            sw = pg.evaluate("document.documentElement.scrollWidth"); check(sw <= W, "360: sin desbordar (%d)" % sw)
            pg.evaluate("document.getElementById('ombAdd').scrollIntoView({block:'center'})"); pg.wait_for_timeout(200); pg.screenshot(path="/tmp/tonopad_omb2_m.png")
        ctx.close()
    br.close()
srv.shutdown()
check(not errs, "sin errores de página: %s" % errs[:3])
print("\nFALLOS: %d" % len(fails) if fails else "\nTODO BIEN")
