"""Detección de capítulos con PDF que imitan los casos difíciles."""
from comun import *
from reportlab.pdfgen import canvas

RELLENO = ['Esta es una frase normal del cuerpo del libro que ocupa un renglón.'] * 24


def libro(nombre, hojas, indice=None):
    """hojas: lista de páginas; cada renglón es texto o (texto, tamaño)."""
    f = TMP / nombre
    c = canvas.Canvas(str(f))
    for n, hoja in enumerate(hojas):
        y = 760
        for r in hoja:
            t, h = r if isinstance(r, tuple) else (r, 11)
            c.setFont('Helvetica', h)
            c.drawString(72, y, t)
            y -= h * 1.8
        for nivel, titulo, pag in indice or []:
            if pag == n:
                c.bookmarkPage(titulo)
                c.addOutlineEntry(titulo, titulo, nivel)
        c.showPage()
    c.save()
    return str(f)


def cuerpo(*antes):
    return [*antes, *RELLENO]


def capitulos(pg, ruta, nombre):
    subir(pg, ruta)
    abrir(pg, nombre)
    r = pg.eval_on_selector_all('#cap option', 'o=>o.map(x=>x.textContent)')
    volver(pg)
    return [t for t in r if not t.startswith('Portada')]


NOMBRES = ['El regreso', 'La casa vacía', 'Los papeles', 'Una carta']
CASOS = {
    'mismo renglon': [cuerpo((f'CAPÍTULO {n + 1}: {t}', 14)) for n, t in enumerate(NOMBRES)],
    'en palabras': [cuerpo(f'Capítulo {p}', t.upper()) for p, t in zip(['primero', 'segundo', 'tercero', 'cuarto'], NOMBRES)],
    'con indice': [['ÍNDICE', *[f'{t} ........ {n + 2}' for n, t in enumerate(NOMBRES)]],
                   *[cuerpo(t.upper()) for t in NOMBRES]],
    'indice sin puntos': [['Contenido', *[f'{t}   {n + 2}' for n, t in enumerate(NOMBRES)]],
                          *[cuerpo(t) for t in NOMBRES]],
}


def correr():
    with entorno() as b:
        print('Capítulos')
        c, pg = pagina(b)
        for nombre, hojas in CASOS.items():
            r = capitulos(pg, libro(nombre + '.pdf', hojas), nombre)
            ok = len(r) == 4 and all(t.lower() in r[n].lower() for n, t in enumerate(NOMBRES))
            revisa(nombre, ok, r)
        basura = libro('basura.pdf', [cuerpo((f'CAPÍTULO {n + 1}', 14)) for n in range(4)],
                       [(0, f'Página {n + 1}', n) for n in range(4)])
        r = capitulos(pg, basura, 'basura')
        revisa('se ignora un índice del PDF que solo numera páginas', r and r[0].startswith('Capítulo 1'), r)
        bueno = libro('bueno.pdf', [cuerpo('x') for _ in range(4)], [(0, t, n) for n, t in enumerate(NOMBRES)])
        r = capitulos(pg, bueno, 'bueno')
        revisa('se respeta un índice del PDF con nombres', len(r) == 4 and r[0].startswith('El regreso'), r)

        sub = [cuerpo((t, 18), ('Objetivo', 18), ('Problema', 18)) for t in NOMBRES]
        r = capitulos(pg, libro('subtitulos.pdf', sub), 'subtitulos')
        revisa('los subtítulos repetidos no son capítulos', len(r) == 4 and 'El regreso' in r[0], r)
        prosa = [cuerpo(f'CAPÍTULO {n + 1}', 'x') + ['capítulo 7.', 'Capítulo 8. Lo mismo pasaba cuando él,'] for n in range(4)]
        r = capitulos(pg, libro('prosa.pdf', prosa), 'prosa')
        revisa('una frase que menciona un capítulo no cuenta', len(r) == 4 and not any('7' in t or '8' in t for t in r), r)
        sueltos = [cuerpo(p, t.lower()) for p, t in zip(['uno', 'dos', 'tres', 'cuatro'], NOMBRES)]
        r = capitulos(pg, libro('sueltos.pdf', sueltos), 'sueltos')
        revisa('número en palabras solo en su renglón', len(r) == 4 and all(t.lower() in r[n].lower() for n, t in enumerate(NOMBRES)), r)
        print('Correcciones a mano')
        abrir(pg, 'bueno')
        lista = lambda: pg.eval_on_selector_all('#cap option', 'o=>o.map(x=>x.textContent)')
        pg.evaluate('ir(libro.lista[1].i)')
        pg.click('#verPanel'); pg.click('#quitarCap')
        revisa('se puede quitar un capítulo', len(lista()) == 3 and not any('La casa' in t for t in lista()), lista())
        pg.click('#cerrarPanel'); volver(pg); abrir(pg, 'bueno')
        revisa('sigue quitado al volver a abrir', len(lista()) == 3, lista())
        pg.click('#verPanel'); pg.click('#restaurarCaps')
        revisa('se pueden recuperar', len(lista()) == 4, lista())
        pg.click('#cerrarPanel')
        pg.on('dialog', lambda d: d.accept('Nombre nuevo'))
        pg.evaluate("ir(libro.lista[2].i);document.querySelector('#marcarCap').click()")
        revisa('renombrar no duplica', len(lista()) == 4 and 'Nombre nuevo' in lista()[2], lista())
        # Un libro analizado con la versión anterior se actualiza sin perder lugar, marcadores ni nombres.
        pg.evaluate("ir(libro.lista[2].i)"); lugar = pg.evaluate('i')
        pg.evaluate("localStorage.setItem('marc:bueno.pdf',JSON.stringify([{t:'m',i:i,nota:'aquí'}]))")
        pg.evaluate("db('readwrite',s=>s.put({...libro,v:3},'libro:bueno.pdf'))")
        volver(pg); abrir(pg, 'bueno')
        d = pg.evaluate("[libro.v,i,marcadores().map(m=>m.i)]")
        revisa('al actualizar un libro guardado se conserva todo', d == [4, lugar, [lugar]] and 'Nombre nuevo' in lista()[2], (d, lista()))
        revisa('sin errores de JavaScript', not pg.errores, pg.errores)
        c.close()


correr()
raise SystemExit(resumen())
