"""Sincronización entre dos dispositivos."""
from comun import *


def conectar(pg, clave=CLAVE):
    pg.click('summary:has-text("Sincronizar")'); pg.fill('#clave', clave); pg.click('#sincForm button'); pg.wait_for_timeout(1500)


def sync(pg):
    pg.evaluate('sincronizar()'); pg.wait_for_timeout(300)


def pdf_pesado(nombre):
    # Una imagen de ruido no se comprime: el PDF pasa de 40 MB.
    import os
    from PIL import Image
    from reportlab.pdfgen import canvas
    img = str(TMP / 'ruido.png')
    Image.frombytes('RGB', (4200, 4200), os.urandom(4200 * 4200 * 3)).save(img)
    f = TMP / nombre
    c = canvas.Canvas(str(f), pageCompression=0)
    c.drawString(72, 750, 'Un libro muy pesado.'); c.drawImage(img, 0, 0, 500, 500); c.save()
    assert f.stat().st_size > 40 * 1024 * 1024, f.stat().st_size
    return str(f)


def correr():
    with entorno() as b:
        ca, a = pagina(b); cb, m = pagina(b)
        a.on('dialog', lambda d: d.accept('n')); m.on('dialog', lambda d: d.accept())
        print('Sincronización')
        conectar(a, 'mala'); revisa('contraseña incorrecta se avisa', 'incorrecta' in a.inner_text('#sincEstado'))
        a.fill('#clave', CLAVE); a.click('#sincForm button'); a.wait_for_timeout(1500); conectar(m)
        raro = 'a&b #1 100% ñ 📚'
        subir(a, archivo(raro + '.txt', 'Uno. Dos. Tres.')); sync(a); sync(m)
        revisa('nombre con símbolos viaja', titulos(m) == [raro], titulos(m))
        abrir(m, raro); revisa('y se descarga', 'Tres' in m.inner_text('#texto'), m.inner_text('#estado')); volver(m)

        subir(a, archivo('cambia.txt', 'Versión vieja. Dos. Tres. Cuatro. Cinco.')); sync(a); sync(m); abrir(m, 'cambia'); volver(m)
        a.wait_for_timeout(50)
        subir(a, archivo('cambia.txt', 'Versión corregida y distinta.')); sync(a); sync(m)
        abrir(m, 'cambia')
        revisa('reemplazar un archivo llega al otro dispositivo', 'corregida' in m.inner_text('#texto'), m.inner_text('#texto'))
        volver(m)

        print('Ideas de dos dispositivos')
        subir(a, archivo('ideas.txt', ' '.join(f'Idea número {n}.' for n in range(20)))); sync(a); sync(m)
        abrir(a, 'ideas'); abrir(m, 'ideas')
        a.evaluate('ir(3);guardarIdea(0)'); m.evaluate('ir(9);guardarIdea(0)')
        for d in (a, m, a):
            sync(d)
        pares = [d.evaluate('marcadores().map(x=>x.i)') for d in (a, m)]
        revisa('no se pisan', pares == [[3, 9], [3, 9]], pares)
        a.evaluate("cambiarIdea(libro.nombre,{...marcadores()[0],x:1})"); sync(a); sync(m)
        revisa('borrar llega al otro', m.evaluate('marcadores().map(x=>x.i)') == [9], m.evaluate('marcadores()'))
        volver(a); volver(m)

        ca.set_offline(True)
        a.locator('.libro', has=a.locator('h2:text-is("cambia")')).locator('button.quitar').click() if 'cambia' in titulos(a) else None
        a.wait_for_timeout(500); ca.set_offline(False); sync(a); sync(m)
        revisa('borrado sin conexión se aplica al volver', 'cambia' not in titulos(m), titulos(m))

        grande = pdf_pesado('enorme.pdf')
        subir(a, grande); sync(a); a.wait_for_timeout(1500); sync(m)
        revisa('archivo de más de 40 MB: se avisa', '40 MB' in a.inner_text('#sincEstado'), a.inner_text('#sincEstado'))
        revisa('y no aparece roto en el otro', 'enorme' not in titulos(m), titulos(m))
        revisa('sin errores de JavaScript', not a.errores and not m.errores, a.errores + m.errores)
    with entorno(clave=None) as b:
        c, pg = pagina(b); conectar(pg)
        revisa('servidor sin contraseña se explica', 'ATRIL_CLAVE' in pg.inner_text('#sincEstado'), pg.inner_text('#sincEstado'))


if __name__ == '__main__':
    correr(); raise SystemExit(resumen())
