"""Puente de Android simulado: lo compartido entra a la biblioteca y la frase se puede compartir."""
import base64, json
from comun import *

NATIVO = """
window.compartidos=[];window.pedidos=[];window.porCompartir=[];
window.AtrilNativo={hablar(){},callar(){},estado(){},listo(){window.__atril.voces([
 {name:'es-us-x-sfb-local',lang:'es-US',localService:true},{name:'es-us-x-esd-network',lang:'es-US',localService:false}])},
 compartido:()=>porCompartir.shift()||null,compartir:t=>compartidos.push(t),instalarVoces:()=>pedidos.push('voces')};
"""


def correr():
    puente = (RAIZ / 'android/app/src/main/assets/puente.js').read_text()
    dato = lambda n, t: json.dumps({'nombre': n, 'datos': base64.b64encode(t.encode()).decode()})
    with entorno() as b:
        print('Compartir (app de Android)')
        c, pg = pagina(b, extra=NATIVO + f"porCompartir.push({json.dumps(dato('Nota ñ.txt', 'Año nuevo. Segunda frase.'))});" + puente)
        pg.wait_for_selector('.libro')
        revisa('lo compartido entra a la biblioteca', titulos(pg) == ['Nota ñ'], titulos(pg))
        pg.evaluate(f"porCompartir.push({json.dumps(dato('x.txt', 'https://ejemplo.com/a'))});window.__atril.recibir()")
        pg.wait_for_timeout(300)
        revisa('un enlace suelto se explica y no se guarda', 'enlaces' in pg.inner_text('#estado') and len(titulos(pg)) == 1)
        abrir(pg, 'Nota ñ')
        pg.click('.hoja [data-i="0"]'); pg.click('#compartir')
        revisa('comparte la frase tocada', pg.evaluate('compartidos') == ['Año nuevo.'], pg.evaluate('compartidos'))
        pg.click('#verPanel')
        nombres = pg.eval_on_selector_all('#voz option', 'o=>o.map(x=>x.textContent)')
        revisa('las voces tienen nombre legible', all('voz ' in n and 'x-' not in n for n in nombres) and any('internet' in n for n in nombres), nombres)
        pg.click('#masVoces'); revisa('pide instalar voces', pg.evaluate('pedidos') == ['voces'])
        revisa('sin errores de JavaScript', not pg.errores, pg.errores)
        c.close()


correr()
raise SystemExit(resumen())
