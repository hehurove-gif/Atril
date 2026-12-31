"""Base de las pruebas: levanta wrangler dev con una base vacía, simula la voz y sirve las librerías sin CDN."""
import contextlib, pathlib, shutil, subprocess, tempfile, time, urllib.request, zipfile
from playwright.sync_api import sync_playwright

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
PUERTO = 8799
URL = f'http://localhost:{PUERTO}'
CLAVE = 'clave-de prueba ñ1'
TMP = pathlib.Path(tempfile.mkdtemp(prefix='atril-'))
LIBS = {'pdf.min.js': 'pdfjs-dist/build/pdf.min.js', 'pdf.worker.min.js': 'pdfjs-dist/build/pdf.worker.min.js',
        'jszip.min.js': 'jszip/dist/jszip.min.js'}
VOZ = """
// "said" son las locuciones que ya empezaron; "cola" la que suena y las que esperan. fin() termina la actual.
window.said=[];window.vozCola=[];
const arranca=u=>{said.push(u);setTimeout(()=>vozCola[0]===u&&u.onstart&&u.onstart(),5)};
window.fin=()=>{const u=vozCola.shift();u.onend&&u.onend();if(vozCola[0])arranca(vozCola[0])};
const fake={getVoices:()=>window.VOCES||[{name:'Prueba',lang:'es-MX'},{name:'English',lang:'en-US'}],cancel(){vozCola.length=0},
 speak(u){vozCola.push(u);if(vozCola.length===1)arranca(u)}};
Object.defineProperty(window,'speechSynthesis',{value:fake,configurable:true});
window.SpeechSynthesisUtterance=function(t){this.text=t};
"""
resultados = []


def revisa(nombre, ok, detalle=''):
    resultados.append((nombre, bool(ok)))
    print(('  ok    ' if ok else '  FALLA ') + nombre + ('' if ok else f'  -> {detalle}'), flush=True)


def resumen():
    mal = [n for n, ok in resultados if not ok]
    print(f'\n{len(resultados) - len(mal)} de {len(resultados)} pruebas pasan')
    return 1 if mal else 0


@contextlib.contextmanager
def entorno(clave=CLAVE):
    proyecto = TMP / f'p{time.time_ns()}'
    proyecto.mkdir()
    for x in ('src', 'public'):
        shutil.copytree(RAIZ / x, proyecto / x)
    shutil.copy(RAIZ / 'wrangler.jsonc', proyecto)
    if clave:
        (proyecto / '.dev.vars').write_text(f'ATRIL_CLAVE="{clave}"\n', encoding='utf-8')
    log = open(proyecto / 'wrangler.log', 'w')
    servidor = subprocess.Popen([str(AQUI / 'node_modules/.bin/wrangler'), 'dev', '--port', str(PUERTO)],
                                cwd=proyecto, stdout=log, stderr=log, start_new_session=True)
    try:
        for _ in range(60):
            time.sleep(1)
            try:
                urllib.request.urlopen(URL, timeout=2)
                break
            except OSError:
                pass
        with sync_playwright() as p:
            yield p.chromium.launch()
    finally:
        import os, signal
        os.killpg(servidor.pid, signal.SIGTERM)
        servidor.wait(20)
        time.sleep(1)


def _libreria(route):
    f = AQUI / 'node_modules' / LIBS[route.request.url.split('/')[-1]]
    route.fulfill(body=f.read_bytes(), content_type='application/javascript', headers={'access-control-allow-origin': '*'})


def pagina(navegador, extra='', sw='block', **kw):
    c = navegador.new_context(service_workers=sw, **kw)
    c.add_init_script(VOZ + extra)
    c.route('https://cdnjs.cloudflare.com/**', _libreria)
    pg = c.new_page()
    pg.errores = []
    pg.on('pageerror', lambda e: pg.errores.append(str(e)))
    pg.goto(URL)
    return c, pg


def archivo(nombre, contenido):
    f = TMP / nombre
    f.write_bytes(contenido.encode() if isinstance(contenido, str) else contenido)
    return str(f)


def zip_(nombre, partes):
    f = TMP / nombre
    with zipfile.ZipFile(f, 'w') as z:
        for k, v in partes.items():
            z.writestr(k, v)
    return str(f)


def pdf(nombre, paginas, **kw):
    from reportlab.pdfgen import canvas
    f = TMP / nombre
    c = canvas.Canvas(str(f), **kw)
    for lineas in paginas:
        for k, t in enumerate(lineas):
            c.drawString(72, 750 - 18 * k, t)
        c.showPage()
    c.save()
    return str(f)


def subir(pg, *rutas):
    pg.set_input_files('#archivo', list(rutas))
    pg.wait_for_function("!document.querySelector('#archivo').disabled", timeout=90000)
    pg.wait_for_timeout(300)


def abrir(pg, titulo):
    pg.locator('.libro').filter(has=pg.get_by_role('heading', name=titulo, exact=True)).locator('button').first.click()
    pg.wait_for_selector('footer:not([hidden])', timeout=30000)


def volver(pg):
    pg.click('#regresar')
    pg.wait_for_selector('#biblio:not([hidden])')
    pg.wait_for_timeout(300)


def titulos(pg):
    return pg.locator('.libro h2').all_inner_texts()
