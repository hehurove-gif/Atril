"""Idioma de cada libro según sus palabras, filtro por idioma y sincronización."""
from comun import *
from sincronia import conectar, sync

ES = 'El hombre que camina por la calle no sabe lo que busca en los libros de su casa.'
EN = 'The man who walks in the street does not know what he is looking for at home.'
DE = 'Der Mann geht auf die Straße und er ist nicht mit dem Hund von zu Hause.'


def texto(*partes):
    return '\n\n'.join(' '.join([f] * n) for f, n in partes)


def correr():
    with entorno() as b:
        ca, a = pagina(b, viewport={'width': 320, 'height': 700}); cb, m = pagina(b)
        print('Idiomas')
        subir(a, archivo('español.txt', texto((ES, 100), (EN, 5))), archivo('ingles.txt', texto((EN, 40))),
              archivo('mezcla.txt', texto((ES, 30), (DE, 25))), archivo('números.txt', '1 2 3. 4 5 6.'))
        tarjetas = dict(zip(titulos(a), a.locator('.libro p').all_inner_texts()))
        revisa('pocas palabras en inglés no cuentan', tarjetas['español'].endswith('· Español'), tarjetas)
        revisa('inglés', tarjetas['ingles'].endswith('· Inglés'), tarjetas)
        revisa('parte grande de dos idiomas muestra ambos', tarjetas['mezcla'].endswith('· Español y Alemán'), tarjetas)
        revisa('sin palabras reconocidas no inventa', not any(x in tarjetas['números'] for x in ('Español', 'Inglés')), tarjetas)
        marcas = a.locator('.idi1, .idi2').evaluate_all('l=>l.map(e=>[e.textContent,e.className])')
        revisa('se resalta el que tiene más palabras', marcas == [['Español', 'idi1'], ['Alemán', 'idi2']], marcas)
        a.locator('#idiomas button', has_text='Alemán').click()
        revisa('filtra por idioma', a.locator('.libro:visible h2').all_inner_texts() == ['mezcla'])
        a.locator('#idiomas button', has_text='Español').click()
        revisa('un libro con dos sale en ambos', sorted(a.locator('.libro:visible h2').all_inner_texts()) == ['español', 'mezcla'])
        revisa('no se desborda a 320 px', a.evaluate('document.documentElement.scrollWidth<=innerWidth'))

        # Libro guardado por una versión anterior, sin idioma.
        a.evaluate("db('readonly',s=>s.get('meta:ingles.txt')).then(x=>{delete x.idioma;return db('readwrite',s=>s.put(x,'meta:ingles.txt'))}).then(biblioteca)")
        a.wait_for_timeout(300)
        revisa('los libros anteriores se analizan solos', 'Inglés' in ''.join(a.locator('.libro p').all_inner_texts()))

        print('Sincronización')
        conectar(a); sync(a); conectar(m); sync(m)
        revisa('llega al otro sin descargar el libro', 'Español y Alemán' in m.inner_text('#lista'), m.inner_text('#lista'))
        revisa('sin errores de JavaScript', not a.errores and not m.errores, a.errores + m.errores)


if __name__ == '__main__':
    correr(); raise SystemExit(resumen())
