"""La web se publica antes de que se actualice la app: el puente de un APK anterior debe seguir leyendo."""
import subprocess
from comun import *

# Puente de la versión 1.1, sin avisar() ni progreso().
NATIVO = """
window.dichos=[];
window.AtrilNativo={hablar:(id,t)=>dichos.push(t),callar(){},estado(){},listo(){},compartido:()=>null,compartir(){}};
"""
PUENTE = """
(()=>{const cola=new Map();let serie=0;
Object.defineProperty(window,'speechSynthesis',{configurable:true,value:{getVoices:()=>[{name:'Prueba',lang:'es-MX'}],cancel(){cola.clear()},
 speak(u){cola.set(++serie,u);AtrilNativo.hablar(serie,u.text)}}});
window.SpeechSynthesisUtterance=function(t){this.text=t};
window.__atril={voces(){},voz(){},recibir(){},accion(){}};})();
"""


def correr():
    with entorno() as b:
        c, pg = pagina(b, extra=NATIVO + PUENTE)
        subir(pg, archivo('vieja.txt', 'Se debe escuchar esta frase. Y esta otra.'))
        abrir(pg, 'vieja'); pg.click('#play'); pg.wait_for_timeout(300)
        d = pg.evaluate('dichos')
        revisa('un APK anterior sigue leyendo', d and 'Se debe escuchar' in d[0], (d, pg.errores))
        revisa('sin errores de JavaScript', not pg.errores, pg.errores)


correr()
raise SystemExit(resumen())
