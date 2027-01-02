"""Géneros de cada libro: poner, cambiar, quitar, filtrar y sincronizar sin pisar el avance."""
from comun import *
from sincronia import conectar, sync


def tarjeta(pg, t):
    return pg.locator('.libro').filter(has=pg.get_by_role('heading', name=t, exact=True))


def poner(pg, titulo, genero):
    tarjeta(pg, titulo).locator('button.etiqueta').click()
    pg.fill('#genNuevo', genero); pg.press('#genNuevo', 'Enter'); pg.wait_for_timeout(300)


def desmarcar(pg):
    marcados = pg.locator('#genOpciones button[aria-pressed=true]')
    while marcados.count():
        marcados.first.click()


def visibles(pg):
    return sorted(pg.locator('.libro:visible h2').all_inner_texts())


def chip(pg, texto):
    pg.locator('#generos button', has_text=texto).click()


def correr():
    with entorno() as b:
        ca, a = pagina(b, viewport={'width': 320, 'height': 700}); cb, m = pagina(b)
        a.on('dialog', lambda d: d.accept())
        print('Géneros')
        subir(a, *[archivo(n + '.txt', ' '.join(f'Frase {k} de {n}.' for k in range(20))) for n in ('uno', 'dos', 'tres')])
        revisa('sin géneros no hay filtro', not a.is_visible('#generos'))
        poner(a, 'uno', 'Filosofía'); poner(a, 'dos', 'filosofia')
        revisa('se reutiliza el género aunque cambie el acento', a.locator('#generos button').all_inner_texts() == ['Todos (3)', 'Filosofía (2)', 'Sin género (1)'], a.locator('#generos button').all_inner_texts())
        chip(a, 'Filosofía'); revisa('filtra por género', visibles(a) == ['dos', 'uno'], visibles(a))
        chip(a, 'Sin género'); revisa('filtra los que no tienen', visibles(a) == ['tres'], visibles(a))
        chip(a, 'Todos')
        tarjeta(a, 'tres').locator('button.etiqueta').click()
        a.locator('#genOpciones button', has_text='Novela').click(); a.click('#genero button[value=guardar]'); a.wait_for_timeout(300)
        revisa('se elige con un toque', 'Novela' in tarjeta(a, 'tres').inner_text())
        tarjeta(a, 'uno').locator('button.terminado').click(); a.wait_for_timeout(300)
        chip(a, 'Novela'); revisa('Terminados se oculta si no hay del género', not a.locator('.grupo').is_visible())
        chip(a, 'Filosofía'); revisa('y cuenta solo los del género', a.locator('.grupo').inner_text().strip().endswith('(1)'), a.locator('.grupo').inner_text())
        revisa('no se desborda a 320 px', a.evaluate('document.documentElement.scrollWidth<=innerWidth'))
        chip(a, 'Todos')
        tarjeta(a, 'tres').locator('button.etiqueta').click()
        a.locator('#genOpciones button', has_text='Historia').click(); a.fill('#genNuevo', 'Cuento, clásicos')
        a.click('#genero button[value=guardar]'); a.wait_for_timeout(300)
        revisa('un libro admite varios', 'Novela, Historia, Cuento, Clásicos' in tarjeta(a, 'tres').inner_text(), tarjeta(a, 'tres').inner_text())
        for g in ('Novela', 'Historia'):
            chip(a, g); revisa(f'y sale al filtrar por {g}', visibles(a) == ['tres'], visibles(a))
        chip(a, 'Todos')
        revisa('no se desborda con varios', a.evaluate('document.documentElement.scrollWidth<=innerWidth'))
        a.evaluate("""localStorage.setItem('gen:dos.txt',JSON.stringify({g:'Filosofía',f:1}));biblioteca()"""); a.wait_for_timeout(300)
        revisa('se conserva el género guardado antes', a.evaluate("generosDe('dos.txt')") == ['Filosofía'])
        tarjeta(a, 'tres').locator('button.etiqueta').click()
        desmarcar(a)
        a.click('#genero button[value=guardar]'); a.wait_for_timeout(300)
        revisa('se puede quitar', 'Novela' not in a.inner_text('#lista'))

        print('Sincronización')
        conectar(a); conectar(m); sync(a); sync(m)
        revisa('el género llega al otro dispositivo', m.evaluate("['uno','dos','tres'].map(n=>generosDe(n+'.txt'))") == [['Filosofía'], ['Filosofía'], []])
        # El teléfono avanza y la computadora, sin haberse enterado, cambia el género.
        abrir(m, 'dos'); m.evaluate('ir(7);guardarPos(0);tocado()'); sync(m); volver(m)
        poner(a, 'dos', 'Historia'); sync(a); sync(m); sync(a)
        pos = [d.evaluate("leerDato('pos:dos.txt')") for d in (a, m)]
        revisa('cambiar el género no pisa el avance', pos == [7, 7], pos)
        revisa('y el género nuevo gana en los dos', [d.evaluate("generosDe('dos.txt')") for d in (a, m)] == [['Filosofía', 'Historia']] * 2, [d.evaluate("localStorage.getItem('gen:dos.txt')") for d in (a, m)] + [a.inner_text('#sincEstado')])
        tarjeta(a, 'dos').locator('button.etiqueta').click(); desmarcar(a); a.click('#genero button[value=guardar]'); sync(a); sync(m)
        revisa('quitarlo también viaja', m.evaluate("generosDe('dos.txt')") == [])
        revisa('sin errores de JavaScript', not a.errores and not m.errores, a.errores + m.errores)


if __name__ == '__main__':
    correr(); raise SystemExit(resumen())
