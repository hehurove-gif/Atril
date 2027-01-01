"""Controles de notificación (Media Session). No prueba si el teléfono deja hablar con la pantalla apagada."""
from comun import *

ESPIA = """
window.acciones={};
const real=navigator.mediaSession.setActionHandler.bind(navigator.mediaSession);
navigator.mediaSession.setActionHandler=(a,f)=>{acciones[a]=f;real(a,f)};
window.audios=[];const A=window.Audio;window.Audio=function(...x){const a=new A(...x);audios.push(a);return a};
"""


def correr():
    with entorno() as nav:
        pg = nav.new_context(viewport={'width': 360, 'height': 700}).new_page()
        errores = []
        pg.on('pageerror', lambda e: errores.append(str(e)))
        pg.add_init_script(VOZ + ESPIA)
        pg.route('**/cdnjs.cloudflare.com/**', lambda r: r.fulfill(
            path=str(AQUI / 'node_modules' / LIBS[r.request.url.rsplit('/', 1)[1]]), content_type='text/javascript'))
        pg.goto(URL)
        texto = '\n\n'.join(f'# Capítulo {c}\n\n' + ' '.join(f'Oración {c}.{n} del libro.' for n in range(40)) for c in (1, 2, 3))
        pg.set_input_files('#archivo', {'name': 'viaje.md', 'mimeType': 'text/markdown', 'buffer': texto.encode()})
        pg.locator('.libro button').first.click()
        pg.wait_for_selector('.hoja')
        ev = pg.evaluate
        estado = lambda: ev('navigator.mediaSession.playbackState')
        pg.click('#play'); pg.wait_for_timeout(600)
        revisa('al leer suena el audio de fondo', ev('!audios[0].paused && audios[0].loop && audios[0].duration>=5'),
               ev('[audios[0].paused,audios[0].duration]'))
        revisa('la sesión dice que está sonando', estado() == 'playing', estado())
        revisa('la notificación lleva libro y capítulo',
               ev('[navigator.mediaSession.metadata.title,navigator.mediaSession.metadata.artist]') == ['viaje', 'Capítulo 1'],
               ev('[navigator.mediaSession.metadata.title,navigator.mediaSession.metadata.artist]'))
        ev('acciones.pause()'); pg.wait_for_timeout(100)
        revisa('pausar desde la notificación', not ev('sonando') and ev('audios[0].paused') and estado() == 'paused', estado())
        ev('acciones.play()'); pg.wait_for_timeout(200)
        revisa('reanudar desde la notificación', ev('sonando') and estado() == 'playing')
        ev('acciones.nexttrack()'); pg.wait_for_timeout(200)
        revisa('capítulo siguiente', ev('navigator.mediaSession.metadata.artist') == 'Capítulo 2' and 'Capítulo 2' in ev('said.at(-1).text'),
               ev('said.at(-1).text'))
        p = ev('progresoCapitulo()'); largo = ev('libro.largo/(cps*1)')
        revisa('la barra es la del capítulo', 0 <= p['pos'] <= p['dur'] < largo / 2, (p, largo))
        ev(f"acciones.seekto({{seekTime:{p['dur'] / 2}}})"); pg.wait_for_timeout(200)
        revisa('arrastrar la barra salta dentro del capítulo', 15 <= ev('i') - ev('libro.lista[1].i') <= 25 and ev('navigator.mediaSession.metadata.artist') == 'Capítulo 2', (ev('i'), ev('libro.lista[1].i')))
        antes = ev('i'); ev('acciones.seekforward()'); pg.wait_for_timeout(200)
        revisa('adelantar 10 s', ev('i') > antes, (antes, ev('i')))
        ev('acciones.previoustrack()'); pg.wait_for_timeout(200)
        revisa('capítulo anterior', ev('navigator.mediaSession.metadata.artist') == 'Capítulo 1')
        ev("Object.defineProperty(document,'hidden',{value:false,configurable:true});speechSynthesis.speaking=false;speechSynthesis.pending=false;vozCola.length=0")
        n = ev('said.length'); ev("document.dispatchEvent(new Event('visibilitychange'))"); pg.wait_for_timeout(200)
        revisa('al volver a la app retoma la voz cortada', ev('said.length') > n and ev('sonando'))
        pg.click('#regresar'); pg.wait_for_timeout(200)
        revisa('en la biblioteca se quita la notificación', ev('navigator.mediaSession.metadata') is None and estado() == 'none', estado())
        revisa('sin errores de página', not errores, errores)


correr()
raise SystemExit(resumen())
