// Se carga antes que la página: la voz del navegador se sustituye por la nativa de Android.
(() => {
  const N = window.AtrilNativo;
  if (!N) return;
  const cola = new Map();
  let serie = 0, voces = [];
  const tts = {
    onvoiceschanged: null,
    get speaking() { return cola.size > 0 },
    get pending() { return cola.size > 1 },
    getVoices: () => [...voces],
    speak(u) { const id = String(++serie); cola.set(id, u); N.hablar(id, u.text, u.rate || 1, u.voice?.name || '') },
    cancel() { cola.clear(); N.callar() },
  };
  Object.defineProperty(window, 'speechSynthesis', { value: tts, configurable: true });
  window.SpeechSynthesisUtterance = function (texto) { this.text = texto; this.rate = 1; this.lang = 'es-MX'; this.voice = null };

  // El audio casi mudo de la versión web aquí estorba: la notificación es nativa.
  HTMLMediaElement.prototype.play = () => Promise.resolve();

  const $ = id => document.getElementById(id);
  const sonando = () => !!$('play')?.classList.contains('on');
  const avisar = () => {
    const cap = $('cap'), p = window.progresoCapitulo?.();
    if (p) N.progreso?.(Math.round(p.pos * 1000), Math.round(p.dur * 1000));
    N.estado(sonando(), $('titulo')?.textContent || 'Atril', cap?.selectedOptions[0]?.textContent || '');
  };

  window.__atril = {
    avisar,
    voces(lista) { voces = lista; tts.onvoiceschanged?.() },
    voz(id, evento, indice) {
      const u = cola.get(id);
      if (!u) return;
      if (evento === 'start') { u.onstart?.(); avisar() }
      else if (evento === 'word') u.onboundary?.({ name: 'word', charIndex: indice });
      else { cola.delete(id); (evento === 'end' ? u.onend : u.onerror)?.() }
    },
    // Archivo o texto que otra app compartió con Atril.
    async recibir() {
      const dato = N.compartido();
      if (!dato) return;
      const { nombre, datos, error } = JSON.parse(dato);
      const decir = t => { $('estado').textContent = t };
      if (error) return decir(error);
      const bytes = Uint8Array.from(atob(datos), c => c.charCodeAt(0));
      if (/^\s*https?:\/\/\S+\s*$/.test(new TextDecoder().decode(bytes.slice(0, 2000))) && bytes.length < 2000)
        return decir('Por ahora Atril no importa enlaces. Comparte el texto o el archivo.');
      await window.biblioteca();
      await window.agregar([new File([bytes], nombre)]);
    },
    accion(a) {
      if (a === 'play' && !sonando()) $('play').click();
      else if (a === 'pause' && sonando()) $('play').click();
      else if (a === 'atras' || a === 'adelante') $(a).click();
      else if (a === 'idea') $('guardar').click();
      else if (a.startsWith('ir:')) window.irEnCapitulo?.(a.slice(3) / 1000);
      else if (a === 'capAnterior') window.otroCapitulo?.(-1);
      else if (a === 'capSiguiente') window.otroCapitulo?.(1);
    },
  };

  addEventListener('DOMContentLoaded', () => {
    if ($('play')) new MutationObserver(avisar).observe($('play'), { attributes: true, attributeFilter: ['class'] });
    N.listo();
    window.__atril.recibir();
  });
})();
