"""Formatos, archivos problemáticos, reproducción y ajustes."""
import time
from comun import *

CONTAINER = '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="c.opf"/></rootfiles></container>'
OPF = ('<package xmlns="http://www.idpf.org/2007/opf"><manifest><item id="a" href="a.xhtml" media-type="application/xhtml+xml"/>'
       '</manifest><spine><itemref idref="a"/></spine></package>')
XHTML = '<html xmlns="http://www.w3.org/1999/xhtml"><body><h1>Capítulo 1</h1><p>Hola desde el EPUB. Segunda frase.</p></body></html>'
DOCX = ('<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r>'
        '<w:t>Hola desde Word.</w:t></w:r></w:p></w:body></w:document>')


def correr():
    with entorno() as b:
        c, pg = pagina(b)
        print('Formatos')
        buenos = [
            zip_('libro.epub', {'META-INF/container.xml': CONTAINER, 'c.opf': OPF, 'a.xhtml': XHTML}),
            zip_('word.docx', {'word/document.xml': DOCX}),
            archivo('notas.md', '# Título\n\nTexto **en negritas** y [enlace](http://x.com).'),
            archivo('pagina.html', '<h1>Hola</h1><p>Texto de la página.</p><script>window.hackeado=1</script><img src=x onerror="window.hackeado=1">'),
            archivo('viejo.txt', 'Canción en Windows. Año nuevo.'.encode('cp1252')),
            archivo('MAYUS.TXT', 'Extensión en mayúsculas.'),
            pdf('normal.pdf', [['Primera frase del PDF. Segunda frase.'], ['Página dos.']]),
        ]
        subir(pg, *buenos)
        t = titulos(pg)
        revisa('se añaden EPUB, DOCX, MD, HTML, TXT y PDF', len(t) == 7, (t, pg.inner_text('#estado')))
        for n, esperado in [('libro', 'Hola desde el EPUB'), ('word', 'Hola desde Word'), ('viejo', 'Canción en Windows'), ('pagina', 'Texto de la página')]:
            abrir(pg, n)
            revisa(f'contenido de {n}', esperado in pg.inner_text('#texto'), pg.inner_text('#texto')[:80])
            volver(pg)
        abrir(pg, 'notas')
        revisa('Markdown sin símbolos', '**' not in pg.inner_text('#texto') and 'http' not in pg.inner_text('#texto'))
        volver(pg)
        revisa('el HTML importado no ejecuta código', not pg.evaluate('window.hackeado'))

        print('Archivos problemáticos')
        antes = len(titulos(pg))
        malos = [
            archivo('cero.txt', ''), archivo('espacios.txt', '   \n  '), archivo('roto.pdf', 'no soy un pdf'),
            archivo('roto.epub', 'no soy un zip'), zip_('sin.docx', {'otra.xml': '<a/>'}), archivo('foto.jpg', b'\xff\xd8'),
            pdf('escaneado.pdf', [[]]), pdf('conclave.pdf', [['secreto']], encrypt='abc'),
            zip_('drm.epub', {'META-INF/encryption.xml': '<e><EncryptionMethod Algorithm="http://www.w3.org/2001/04/xmlenc#aes256-cbc"/></e>'}),
        ]
        subir(pg, *malos)
        e = pg.inner_text('#estado')
        revisa('ningún archivo malo entra a la biblioteca', len(titulos(pg)) == antes, titulos(pg))
        for f in malos:
            n = f.split('/')[-1]
            revisa(f'aviso para {n}', n in e, e)
        revisa('PDF con contraseña se explica', 'contraseña' in e.split('conclave.pdf')[-1].split('·')[0], e)
        revisa('el selector queda habilitado', pg.is_enabled('#archivo'))

        print('Nombres y textos raros')
        raro = 'rar#o & "x" 100% ? ñ 📚.txt'
        subir(pg, archivo(raro, 'Uno. Dos.'), archivo('largo' * 30 + '.txt', 'palabra ' * 2000), archivo('solo.txt', 'Sola'),
              archivo('signos.txt', '... !!! ???\n\n—'))
        abrir(pg, raro[:-4]); revisa('nombre con símbolos abre', 'Uno.' in pg.inner_text('#texto')); volver(pg)
        abrir(pg, 'largo' * 30)
        maximo = pg.evaluate('Math.max(...libro.frases.map(f=>f.length))')
        revisa('texto sin puntuación se parte en trozos', maximo <= 260, maximo)
        volver(pg)
        abrir(pg, 'solo'); pg.click('#play'); pg.wait_for_timeout(100); pg.evaluate('fin()')
        revisa('al terminar el libro se detiene', not pg.evaluate('sonando'))
        pg.click('#adelante'); pg.click('#atras'); revisa('saltar en un libro de una frase', not pg.errores, pg.errores); volver(pg)
        abrir(pg, 'signos'); pg.click('#play'); pg.wait_for_timeout(200)
        revisa('libro solo de signos no se queda colgado', not pg.evaluate('sonando'), pg.evaluate('said.map(u=>u.text)'))
        volver(pg)

        print('Controles')
        subir(pg, archivo('ctl.txt', '\n\n'.join(f'Frase número {n} del libro de controles.' for n in range(200))))
        abrir(pg, 'ctl'); pg.click('#play'); pg.wait_for_timeout(80)
        pg.select_option('#vel', '2'); pg.wait_for_timeout(50)
        revisa('cambiar velocidad sonando', pg.evaluate('said.at(-1).rate') == 2)
        for _ in range(60):
            pg.click('#atras')
        revisa('retroceder más allá del inicio', pg.evaluate('i') == 0)
        pg.click('#verPanel'); pg.fill('#pag', '9999'); pg.press('#pag', 'Enter'); pg.fill('#pag', '-3'); pg.press('#pag', 'Enter'); pg.click('#cerrarPanel')
        revisa('página fuera de rango no rompe', not pg.errores, pg.errores)
        pg.click('#play')
        pg.evaluate('ir(199)'); revisa('barra llega al final', pg.input_value('#barra') == '199')
        abiertos = pg.evaluate('said.length')
        pg.evaluate('ir(5)'); revisa('mover estando en pausa no suena', pg.evaluate('said.length') == abiertos)
        volver(pg); abrir(pg, 'ctl')
        revisa('se retoma donde se quedó', pg.evaluate('i') == 5, pg.evaluate('i'))
        pg.clock.install(); pg.select_option('#dormir', '10'); pg.click('#play'); pg.clock.fast_forward('11:00')
        revisa('el temporizador pausa', not pg.evaluate('sonando'))
        pg.clock.resume()

        pg.select_option('#dormir', 'cap'); revisa('temporizador al fin del capítulo se arma', pg.evaluate('finCap') is not None)
        pg.select_option('#dormir', '0')
        print('Lectura por tramos')
        volver(pg)
        subir(pg, archivo('tramos.txt', 'Primera corta. Segunda corta. Tercera corta.\n\n' + '\n\n'.join(f'Oración larga número {n} para que no quepa todo en un solo tramo de voz.' for n in range(12))))
        abrir(pg, 'tramos'); pg.click('#play'); pg.wait_for_timeout(80)
        d = pg.evaluate('said.at(-1).text')
        revisa('las oraciones cortas van juntas', 'Primera corta. Segunda corta. Tercera corta.' in d and len(d) <= 200, d)
        revisa('el siguiente tramo ya está en cola', pg.evaluate('vozCola.length') == 2, pg.evaluate('vozCola.length'))
        pg.evaluate("said.at(-1).onboundary({name:'word',charIndex:said.at(-1).text.indexOf('Segunda')})")
        revisa('el resaltado pasa a la segunda oración', pg.evaluate('i') == 1 and pg.inner_text('.pal') == 'Segunda', pg.evaluate('i'))
        pg.click('#play'); revisa('pausar recuerda la oración', pg.evaluate('i') == 1 and pg.evaluate('vozCola.length') == 0)
        pg.click('#play'); pg.wait_for_timeout(80)
        revisa('reanuda desde ahí', pg.evaluate('said.at(-1).text').startswith('Segunda'), pg.evaluate('said.at(-1).text'))
        leidas = []
        while pg.evaluate('sonando') and len(leidas) < 30:
            leidas.append(pg.evaluate('said.at(-1).text')); pg.evaluate('fin()'); pg.wait_for_timeout(30)
        todo = ' '.join(leidas)
        revisa('no se salta ni repite oraciones', all(todo.count(f'número {n} ') == 1 for n in range(12)), todo)
        revisa('al final se detiene', not pg.evaluate('sonando'))

        print('Marcadores y archivo reemplazado')
        pg.on('dialog', lambda d: d.accept('nota'))
        pg.evaluate('ir(10)'); pg.click('#guardar')
        d = pg.evaluate('marcadores()')
        revisa('guardar idea toma la frase y las dos anteriores', len(d) == 1 and (d[0]['i'], d[0]['j']) == (8, 10) and not pg.evaluate('sonando'), d)
        pg.click('#guardar'); revisa('no se duplica', len(pg.evaluate('marcadores()')) == 1)
        pg.click('#verPanel'); pg.click('#verIdeas'); pg.click('.idea .anotar'); pg.click('.idea .ampliar')
        d = pg.evaluate('marcadores()[0]')
        revisa('nota y ampliar', (d['i'], d['j'], d['nota']) == (7, 10, 'nota'), d)
        pg.click('.idea .borrar'); revisa('borrar', not pg.evaluate('marcadores()'))
        pg.click('#deshacer'); revisa('deshacer', len(pg.evaluate('marcadores()')) == 1)
        pg.evaluate('ir(0)'); pg.click('#cerrarIdeas')
        pg.evaluate("document.querySelector('#marcarCap').click()")
        volver(pg)
        pg.click('#ideasTodas'); pg.click('.idea blockquote'); pg.wait_for_timeout(600)
        revisa('desde la biblioteca abre el libro en la idea', pg.evaluate('libro && i') == 7, pg.evaluate('libro && i'))
        volver(pg)
        subir(pg, archivo('ctl.txt', 'Versión corta. Fin.'))
        abrir(pg, 'ctl'); pg.wait_for_timeout(200)
        revisa('reemplazar por una versión más corta abre sin error', not pg.errores and 'Versión corta' in pg.inner_text('#texto'), pg.errores)
        volver(pg)

        print('Ajustes')
        subir(pg, archivo('aj.txt', "Cuesta C++ (mucho) [1] hoy.\n\n(Todo esto va entre paréntesis.)"))
        abrir(pg, 'aj')
        pg.click('#verPanel'); pg.click('#abrirAjustes'); pg.fill('#pron', 'c++ = ce más más\nsin signo igual\n= vacío\nhoy =\n.* = x')
        pg.check('#sinParentesis'); pg.check('#sinCitas'); pg.click('#ajustes button[value=guardar]')
        pg.click('#play'); pg.wait_for_timeout(80); d = pg.evaluate('said.at(-1).text')
        revisa('reglas con símbolos y líneas inválidas', 'ce más más' in d and 'mucho' not in d and '[1]' not in d and 'x' not in d, d)
        pg.evaluate('fin()'); pg.wait_for_timeout(100)
        revisa('última frase omitida por completo detiene la lectura', not pg.evaluate('sonando'), pg.evaluate('said.at(-1).text'))
        pg.click('#verPanel'); pg.click('#abrirAjustes'); pg.fill('#pron', 'zzz=1'); pg.keyboard.press('Escape')
        revisa('Escape no guarda', 'zzz' not in pg.evaluate('ajustes.pron'))
        volver(pg)
        subir(pg, archivo('voz.txt', 'The new guide is here.'))
        abrir(pg, 'voz'); pg.click('#verPanel'); pg.select_option('#voz', 'English'); pg.click('#cerrarPanel'); pg.click('#play'); pg.wait_for_timeout(80)
        revisa('con voz en inglés no se aplica el diccionario', pg.evaluate('said.at(-1).text').startswith('The new'))
        pg.click('#play'); volver(pg)
        revisa('sin errores de JavaScript', not pg.errores, pg.errores)
        c.close()

        print('Navegadores limitados')
        c, pg = pagina(b, extra='window.VOCES=[];')
        subir(pg, archivo('v.txt', 'Sin voces.')); abrir(pg, 'v'); pg.click('#play'); pg.wait_for_timeout(100)
        revisa('sin lista de voces igual intenta leer', pg.evaluate('said.length') == 1 and not pg.errores, pg.errores); c.close()
        c, pg = pagina(b, extra="Object.defineProperty(window,'localStorage',{get(){throw new Error('bloqueado')}});")
        subir(pg, archivo('s.txt', 'Sin almacenamiento. Dos.')); abrir(pg, 's'); pg.click('#play'); pg.wait_for_timeout(100)
        revisa('con localStorage bloqueado se puede leer', pg.evaluate('said.length') >= 1, pg.errores); c.close()

        print('Libros grandes')
        c, pg = pagina(b)
        grande = pdf('grande.pdf', [[f'Página {n}, línea {k}: una frase de relleno para medir.' for k in range(35)] for n in range(400)])
        t0 = time.time(); subir(pg, grande); t = time.time() - t0
        revisa(f'PDF de 400 páginas ({t:.0f} s en esta máquina)', titulos(pg) == ['grande'], pg.inner_text('#estado'))
        t0 = time.time(); abrir(pg, 'grande'); revisa(f'abrirlo tarda {time.time() - t0:.1f} s', time.time() - t0 < 15)
        c.close()


if __name__ == '__main__':
    correr(); raise SystemExit(resumen())
