"""CSS: desbordes, controles aplastados, áreas táctiles y contraste en varios tamaños, claro y oscuro."""
import sys
from comun import *

TAMANOS = [(280, 653), (320, 568), (360, 700), (360, 806), (412, 915), (600, 960), (806, 360), (568, 320), (1280, 800)]
MIDE = """(()=>{const W=document.documentElement.clientWidth,f=document.querySelector('footer');
 const ver=[...document.querySelectorAll('button,select,input,textarea,summary,.velo,h1,h2,#estado')].filter(e=>e.checkVisibility()&&!e.closest('.velo select')&&e.id!=='vel');
 const lum=c=>{const [r,g,b]=c.match(/[\\d.]+/g).map(Number).slice(0,3).map(v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4});return .2126*r+.7152*g+.0722*b};
 const fondo=e=>{for(;e;e=e.parentElement){const c=getComputedStyle(e).backgroundColor;if(!/rgba\\(.*, 0\\)/.test(c))return c}return 'rgb(255,255,255)'};
 const nom=e=>e.id||e.textContent.trim().slice(0,20);
 return {
  scroll:document.documentElement.scrollWidth-W,
  fuera:ver.filter(e=>{const r=e.getBoundingClientRect();return r.right>W+1||r.left<-1}).map(nom),
  aplastados:ver.filter(e=>e.tagName==='SELECT'&&!e.closest('.sueno')&&e.getBoundingClientRect().width<90).map(nom),
  chicos:ver.filter(e=>/BUTTON|SELECT/.test(e.tagName)&&Math.min(e.getBoundingClientRect().width,e.getBoundingClientRect().height)<24).map(nom),
  contraste:[...document.querySelectorAll('#estado,.ocr,.libro p,#resta,h1,button,select')].filter(e=>e.checkVisibility()).map(e=>{const a=lum(getComputedStyle(e).color),b=lum(fondo(e));return [nom(e),+((Math.max(a,b)+.05)/(Math.min(a,b)+.05)).toFixed(2)]}).filter(x=>x[1]<4.5),
  pie:f.checkVisibility()?Math.round(f.offsetHeight/innerHeight*100):0,
  tapaFinal:f.checkVisibility()&&parseFloat(getComputedStyle(document.querySelector('main')).paddingBottom)<f.offsetHeight}})()"""


def correr(fotos=None):
    largo = 'Un título larguísimo de libro con muchas palabras ' * 2
    with entorno() as b:
        print('Diseño')
        for esquema in ('light', 'dark'):
            for w, h in TAMANOS:
                c, pg = pagina(b, viewport={'width': w, 'height': h}, color_scheme=esquema,
                               extra="window.VOCES=[{name:'Microsoft Dalia Online (Natural) - Spanish (Mexico)',lang:'es-MX'}];")
                pg.on('dialog', lambda d: d.accept('Una nota de marcador bastante larga para probar el ancho'))
                subir(pg, archivo(largo + '.txt', '# ' + 'Capítulo con nombre muy largo ' * 3 + '\n\n' + 'Frase de prueba. ' * 80),
                      archivo('x' * 90 + '.txt', 'Sin espacios.'))
                pg.click('summary:has-text("Sincronizar")'); pg.click('summary:has-text("Pegar texto")')
                vistas = {'biblioteca': pg.evaluate(MIDE)}
                if fotos: pg.screenshot(path=f'{fotos}/{esquema}-{w}x{h}-biblio.png')
                abrir(pg, largo.strip() if largo.strip() in titulos(pg) else largo)
                pg.evaluate("document.querySelector('#marcar').click();document.querySelector('#volver').hidden=false;document.querySelector('#actual').hidden=false")
                pg.wait_for_timeout(150)
                vistas['lector'] = pg.evaluate(MIDE)
                if fotos: pg.screenshot(path=f'{fotos}/{esquema}-{w}x{h}-lector.png')
                pg.click('#verPanel')
                vistas['panel'] = pg.evaluate(MIDE)
                if fotos: pg.screenshot(path=f'{fotos}/{esquema}-{w}x{h}-panel.png')
                pg.click('#abrirAjustes')
                d = pg.evaluate("(()=>{const r=document.querySelector('#ajustes').getBoundingClientRect(),e=document.querySelector('#ajustes');return {cabe:r.left>=0&&r.right<=innerWidth&&r.top>=0&&r.bottom<=innerHeight,desplaza:e.scrollHeight<=e.clientHeight||getComputedStyle(e).overflowY!=='visible'}})()")
                if fotos: pg.screenshot(path=f'{fotos}/{esquema}-{w}x{h}-ajustes.png')
                donde = f'{esquema} {w}x{h}'
                for v, r in vistas.items():
                    mal = {k: r[k] for k in ('scroll', 'fuera', 'aplastados', 'chicos', 'contraste', 'tapaFinal') if r[k]}
                    revisa(f'{donde} {v}' + (f' (pie {r["pie"]}%)' if v == 'lector' else ''), not mal, mal)
                revisa(f'{donde} ajustes cabe', d['cabe'] and d['desplaza'], d)
                c.close()


if __name__ == '__main__':
    correr(sys.argv[1] if len(sys.argv) > 1 else None); raise SystemExit(resumen())
