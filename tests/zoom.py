"""Zoom propio con pellizco real (dos dedos) en un teléfono simulado."""
import io
from reportlab.pdfgen import canvas
from comun import *


def pdf():
    b = io.BytesIO()
    c = canvas.Canvas(b, pagesize=(400, 600))
    for n in range(12):
        for k in range(20):
            c.drawString(40, 560 - k * 24, f'Página {n + 1}, renglón {k + 1} de prueba.')
        c.showPage()
    c.save()
    return {'name': 'hojas.pdf', 'mimeType': 'application/pdf', 'buffer': b.getvalue()}


def pellizca(pg, cdp, desde, hasta, y=300):
    x = pg.viewport_size['width'] / 2
    dedos = lambda d: [{'x': x - d / 2, 'y': y, 'id': 1}, {'x': x + d / 2, 'y': y, 'id': 2}]
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': dedos(desde)})
    for n in range(1, 9):
        cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': dedos(desde + (hasta - desde) * n / 8)})
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
    pg.wait_for_timeout(900)


def correr():
    with entorno() as nav:
        pg = nav.new_context(viewport={'width': 360, 'height': 700}, device_scale_factor=2, has_touch=True, is_mobile=True).new_page()
        errores = []
        pg.on('pageerror', lambda e: errores.append(str(e)))
        pg.add_init_script(VOZ)
        pg.route('**/cdnjs.cloudflare.com/**', lambda r: r.fulfill(
            path=str(AQUI / 'node_modules' / LIBS[r.request.url.rsplit('/', 1)[1]]), content_type='text/javascript'))
        pg.goto(URL)
        cdp = pg.context.new_cdp_session(pg)
        ancho = lambda sel: pg.evaluate(f'document.querySelector("{sel}").getBoundingClientRect().width')
        escala = lambda: pg.evaluate('visualViewport.scale')

        pg.set_input_files('#archivo', pdf())
        pg.locator('.libro', has_text='hojas').get_by_role('button', name='Abrir').or_(
            pg.locator('.libro button').first).first.click()
        pg.wait_for_selector('.pag canvas')
        base, pie, puntos = ancho('.pag'), ancho('footer'), pg.evaluate('document.querySelector(".pag canvas").width')
        pellizca(pg, cdp, 100, 250)
        revisa('PDF: la página crece', ancho('.pag') > base * 2, (base, ancho('.pag')))
        revisa('la interfaz no crece', ancho('footer') == pie and escala() == 1, (ancho('footer'), escala()))
        revisa('la página no se sale del documento', pg.evaluate('document.documentElement.scrollWidth <= innerWidth'))
        revisa('se puede desplazar de lado', pg.evaluate('$("texto").scrollWidth > $("texto").clientWidth'))
        nitidez = pg.evaluate('document.querySelector(".pag canvas").width')
        revisa('la página se vuelve a dibujar más nítida', nitidez > puntos * 1.8, (puntos, nitidez))
        revisa('aparece el botón para quitar el zoom', pg.is_visible('#zoom'), pg.inner_text('#zoom'))
        pg.click('#zoom'); pg.wait_for_timeout(500)
        revisa('el botón regresa a 100 %', abs(ancho('.pag') - base) < 1 and not pg.is_visible('#zoom'), ancho('.pag'))
        pellizca(pg, cdp, 100, 900)
        revisa('tope de 4×', abs(ancho('.pag') / base - 4) < .05, ancho('.pag') / base)
        revisa('el lienzo respeta el máximo de memoria',
               pg.evaluate('Math.max(...[...document.querySelectorAll("canvas")].map(c=>c.width*c.height))') <= 8.1e6)
        pellizca(pg, cdp, 300, 20)
        revisa('no baja de 100 % en PDF', abs(ancho('.pag') - base) < 1, ancho('.pag'))
        pellizca(pg, cdp, 100, 180)
        antes = ancho('.pag')
        pg.click('#regresar')

        pg.set_input_files('#archivo', {'name': 'novela.txt', 'mimeType': 'text/plain',
                                        'buffer': ('Una frase de la novela que sigue y sigue. ' * 300).encode()})
        pg.locator('.libro', has_text='novela').locator('button').first.click()
        pg.wait_for_selector('.hoja')
        letra = lambda: pg.evaluate('parseFloat(getComputedStyle(document.querySelector(".hoja")).fontSize)')
        chica = letra()
        revisa('el zoom del PDF no pasa al texto', not pg.is_visible('#zoom'), chica)
        pellizca(pg, cdp, 100, 200)
        revisa('texto: crece la letra', letra() > chica * 1.7, (chica, letra()))
        revisa('texto: se reacomoda sin desplazar de lado', pg.evaluate('$("texto").scrollWidth <= $("texto").clientWidth + 1'))
        grande = letra()
        pg.click('#regresar')
        pg.locator('.libro', has_text='hojas').locator('button').first.click()
        pg.wait_for_selector('.pag canvas')
        revisa('recuerda el zoom de PDF', abs(ancho('.pag') - antes) < 1, (antes, ancho('.pag')))
        pg.click('#regresar')
        pg.locator('.libro', has_text='novela').locator('button').first.click()
        pg.wait_for_selector('.hoja')
        revisa('recuerda el zoom de texto', abs(letra() - grande) < .1, (grande, letra()))
        revisa('sin errores de página', not errores, errores)


correr()
raise SystemExit(resumen())
