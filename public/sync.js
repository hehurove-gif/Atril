// Sincronización entre dispositivos. Comparte las funciones del script principal de index.html.
const MAX_SUBIDA = 40 * 1024 * 1024;
const PARTES = ['pos', 'off', 'pct', 'ini', 'caps', 'marc', 'fin', 'gen'];
const leer = k => { try { return localStorage.getItem(k) } catch (e) { return null } };
const quitarDato = k => { try { localStorage.removeItem(k) } catch (e) {} };
const jsonDe = (t, porDefecto) => { try { return JSON.parse(t) ?? porDefecto } catch (e) { return porDefecto } };
let clave = leer('clave'), cola = Promise.resolve(), pendiente = null;

// Une dos listas de ideas: por cada una gana su cambio más reciente, así ningún dispositivo pisa al otro.
const unirIdeas = (a, b) => {
  const todas = new Map();
  for (const m of [...jsonDe(a, []), ...jsonDe(b, [])]) {
    const k = m.k || 'i' + m.i, previa = todas.get(k);
    if (!previa || (m.f || 0) >= (previa.f || 0)) todas.set(k, { ...m, k });
  }
  return todas.size ? JSON.stringify([...todas.values()].sort((x, y) => x.i - y.i || (x.k < y.k ? -1 : 1))) : null;
};
// Del género gana el cambio más reciente, aparte del avance de lectura.
const unirGenero = (a, b) => (jsonDe(b, null)?.f || 0) >= (jsonDe(a, null)?.f || 0) ? b ?? a ?? null : a;
const aviso = t => { $('sincEstado').textContent = t };
async function api(ruta, opciones = {}) {
  const r = await fetch('api/' + ruta, { ...opciones, headers: { authorization: 'Bearer ' + encodeURIComponent(clave) } });
  if (!r.ok) throw Object.assign(new Error('api ' + r.status), { status: r.status });
  return r;
}
const estadoDe = n => {
  const e = { t: +leer('t:' + n) || 0 };
  for (const p of PARTES) e[p] = leer(p + ':' + n);
  return e;
};
function aplicar(n, e) {
  // Copia: "e" también es lo que tiene el servidor, y se compara después para saber qué falta subir.
  e = { ...e, marc: unirIdeas(leer('marc:' + n), e.marc) };
  e.gen = unirGenero(leer('gen:' + n), e.gen);
  for (const p of PARTES) e[p] == null ? quitarDato(p + ':' + n) : poner(p + ':' + n, e[p]);
  poner('t:' + n, e.t);
  // Si es el libro abierto y no está sonando, se salta al lugar nuevo.
  if (libro?.nombre !== n || sonando) return;
  i = Math.min(+e.pos || 0, libro.frases.length - 1);
  desde = Math.min(+e.off || 0, libro.frases[i].length - 1);
  libro.inicio = e.ini == null ? libro.inicio : +e.ini;
  listarCaps(); listarMarcas(); soltar(false); marcar();
}
const ficha = m => ({ portada: m.portada, largo: m.largo, abierto: m.abierto, agregado: m.agregado || 0, tipo: m.tipo, huella: m.huella, idioma: m.idioma });
// Si "a" es una versión más nueva y con otro contenido que "b".
const reemplaza = (a, b) => !!a?.huella && a.huella !== b?.huella && (a.agregado || 0) > (b?.agregado || 0);
const subirLibro = (nombre, meta, estado, extra) =>
  api('libro', { method: 'PUT', body: JSON.stringify({ nombre, meta, estado }), ...extra });

async function vuelta() {
  let faltan = '';
  const borrados = jsonDe(leer('borrados'), {});
  for (const [n, t] of Object.entries(borrados)) {
    await api(`libro?t=${t}&nombre=${encodeURIComponent(n)}`, { method: 'DELETE' });
    const quedan = jsonDe(leer('borrados'), {}); delete quedan[n]; poner('borrados', JSON.stringify(quedan));
  }
  const remoto = await (await api('estado')).json();

  if (remoto.ajustes && remoto.ajustes.t > (ajustes.t || 0)) {
    ajustes = { ...ajustes, ...remoto.ajustes }; poner('ajustes', JSON.stringify(ajustes)); compilar(); cargarDic();
  } else if (ajustes.t && ajustes.t > (remoto.ajustes?.t || 0)) {
    await api('ajustes', { method: 'PUT', body: JSON.stringify(ajustes) });
  }

  const metas = await db('readonly', s => s.getAll(IDBKeyRange.bound('meta:', 'meta:\uffff')));
  const locales = new Map(metas.map(m => [m.nombre, m]));
  const remotos = new Map(remoto.libros.map(r => [r.nombre, r]));

  for (const r of remoto.libros) {
    const l = locales.get(r.nombre);
    if (r.borrado) {
      if (l && (l.agregado || 0) <= r.borrado) {
        await db('readwrite', s => s.delete('libro:' + r.nombre));
        await db('readwrite', s => s.delete('meta:' + r.nombre));
        for (const p of [...PARTES, 't']) quitarDato(p + ':' + r.nombre);
        locales.delete(r.nombre);
      }
      continue;
    }
    // El archivo se reemplazó en otro dispositivo: se tira la copia vieja y se volverá a descargar.
    if (l && reemplaza(r.meta, l)) {
      locales.delete(r.nombre);
      if (!r.tieneArchivo) continue; // todavía se está subiendo
      await db('readwrite', s => s.delete('libro:' + r.nombre));
      const meta = { ...r.meta, nombre: r.nombre, nube: true };
      await db('readwrite', s => s.put(meta, 'meta:' + r.nombre));
      locales.set(r.nombre, meta);
    }
    // Un libro que aún no se descarga recibe el idioma que detectó otro dispositivo.
    if (l && !l.idioma && r.meta?.idioma) {
      l.idioma = r.meta.idioma;
      await db('readwrite', s => s.put(l, 'meta:' + r.nombre));
    }
    if (!l && r.tieneArchivo) await db('readwrite', s => s.put({ ...r.meta, nombre: r.nombre, nube: true }, 'meta:' + r.nombre));
    if (r.estado && r.estado.t > (+leer('t:' + r.nombre) || 0)) aplicar(r.nombre, r.estado);
    else {
      if (r.estado?.marc) {
        poner('marc:' + r.nombre, unirIdeas(r.estado.marc, leer('marc:' + r.nombre)));
        if (libro?.nombre === r.nombre) listarMarcas();
      }
      const genero = unirGenero(leer('gen:' + r.nombre), r.estado?.gen);
      if (genero) poner('gen:' + r.nombre, genero);
    }
  }

  for (const [nombre, l] of locales) {
    const r = remotos.get(nombre), estado = estadoDe(nombre);
    if (r?.borrado && r.borrado >= (l.agregado || 0)) continue;
    const nueva = !!r && !r.borrado && reemplaza(l, r.meta);
    const ideasNuevas = !!estado.marc && estado.marc !== unirIdeas(r?.estado?.marc, null);
    const generoNuevo = !!estado.gen && estado.gen !== r?.estado?.gen;
    if (nueva || !r || r.borrado || ideasNuevas || generoNuevo || (l.idioma && !r.meta?.idioma) || estado.t > (r.estado?.t || 0)) await subirLibro(nombre, ficha(l), estado);
    if (l.nube || (r?.tieneArchivo && !nueva)) continue;
    const reg = await db('readonly', s => s.get('libro:' + nombre));
    if (!reg) continue;
    const cuerpo = new Blob([reg.tipo === 'texto' ? JSON.stringify(reg) : reg.data]);
    if (cuerpo.size > MAX_SUBIDA) { faltan = ` "${nombre}" pesa más de 40 MB y no se sube.`; continue }
    await subirLibro(nombre, { ...ficha(l), tipo: reg.tipo }, estado);
    aviso(`Subiendo ${nombre}…`);
    await api('archivo?nombre=' + encodeURIComponent(nombre), { method: 'PUT', body: cuerpo });
  }
  if (!libro) await biblioteca();
  aviso('Sincronizado a las ' + new Date().toLocaleTimeString('es-MX', { hour: '2-digit', minute: '2-digit' }) + faltan);
}

const MENSAJES = { 401: 'Contraseña incorrecta.', 429: 'Demasiados intentos. Espera 15 minutos.', 503: 'El servidor todavía no tiene contraseña (secreto ATRIL_CLAVE).' };
// Las vueltas nunca se enciman: cada una espera a la anterior.
function sincronizar() {
  if (!clave) return Promise.resolve();
  return cola = cola.then(vuelta).catch(e => {
    console.warn(e);
    aviso(MENSAJES[e.status] || 'No se pudo sincronizar. Tus cambios siguen en este dispositivo.');
  });
}
function programarSync(ms = 2000) { clearTimeout(pendiente); pendiente = setTimeout(sincronizar, ms) }

// Descarga un libro que solo está en la nube.
async function traer(nombre) {
  $('estado').textContent = 'Descargando el libro…';
  const r = await api('archivo?nombre=' + encodeURIComponent(nombre));
  const meta = await db('readonly', s => s.get('meta:' + nombre));
  let reg;
  if (meta.tipo === 'texto') reg = await r.json();
  else {
    const data = await r.arrayBuffer(), pdf = await abrirPdf(data);
    reg = { nombre, data, ...await analizar(pdf, t => $('estado').textContent = t) };
  }
  await db('readwrite', s => s.put(reg, 'libro:' + nombre));
  await db('readwrite', s => s.put({ ...meta, nube: false }, 'meta:' + nombre));
  return reg;
}

function pintarSinc() {
  $('sincForm').hidden = !!clave; $('sincSalir').hidden = !clave;
  if (!clave) aviso('');
}
$('sincForm').onsubmit = async e => {
  e.preventDefault();
  clave = $('clave').value; if (!clave) return;
  aviso('Conectando…');
  try {
    await api('estado');
    poner('clave', clave); $('clave').value = ''; pintarSinc(); await sincronizar();
  } catch (err) {
    clave = null; aviso(MENSAJES[err.status] || 'No se pudo conectar.');
  }
};
$('sincSalir').onclick = () => { clave = null; quitarDato('clave'); pintarSinc() };

document.addEventListener('visibilitychange', () => {
  if (document.visibilityState === 'visible') return sincronizar();
  // Al salir se manda solo el avance, que es pequeño y alcanza a enviarse.
  if (clave && libro) subirLibro(libro.nombre, null, estadoDe(libro.nombre), { keepalive: true }).catch(() => {});
});
addEventListener('online', () => sincronizar());
setInterval(() => { if (sonando) sincronizar() }, 60000);
pintarSinc();
sincronizar();
