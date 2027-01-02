// Sincronización personal: una sola contraseña (secreto ATRIL_CLAVE) y una sola biblioteca.
import { DurableObject } from 'cloudflare:workers';

const MAX_ARCHIVO = 40 * 1024 * 1024, TROZO = 1024 * 1024;
const json = (datos, status = 200) => Response.json(datos, { status, headers: { 'cache-control': 'no-store' } });
// Las ideas guardadas se unen una por una: gana el cambio más reciente de cada idea.
function unirIdeas(a, b) {
  const todas = new Map();
  for (const texto of [a, b]) {
    let lista = [];
    try { lista = JSON.parse(texto) || [] } catch (e) {}
    for (const m of lista) {
      const k = m.k || 'i' + m.i, previa = todas.get(k);
      if (!previa || (m.f || 0) >= (previa.f || 0)) todas.set(k, { ...m, k });
    }
  }
  return todas.size ? JSON.stringify([...todas.values()].sort((x, y) => x.i - y.i || (x.k < y.k ? -1 : 1))) : null;
}
// El género lleva su propia fecha.
function unirGenero(a, b) {
  const f = t => { try { return JSON.parse(t).f || 0 } catch (e) { return 0 } };
  return f(b) >= f(a) ? b ?? a ?? null : a;
}
const resumen = async t => crypto.subtle.digest('SHA-256', new TextEncoder().encode(t));

export default {
  async fetch(request, env) {
    if (!new URL(request.url).pathname.startsWith('/api/')) return new Response('No encontrado', { status: 404 });
    if (!env.ATRIL_CLAVE) return json({ error: 'sin-clave' }, 503);
    const biblioteca = env.BIBLIOTECA.get(env.BIBLIOTECA.idFromName('yo'));
    const ip = request.headers.get('cf-connecting-ip') || 'local';
    if (await biblioteca.bloqueado(ip)) return json({ error: 'espera' }, 429);
    const dada = decodeURIComponent((request.headers.get('authorization') || '').replace(/^Bearer /, ''));
    if (!crypto.subtle.timingSafeEqual(await resumen(dada), await resumen(env.ATRIL_CLAVE))) {
      await biblioteca.fallo(ip);
      return json({ error: 'clave' }, 401);
    }
    return biblioteca.fetch(request);
  },
};

export class Biblioteca extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    this.fallos = new Map();
    this.sql = ctx.storage.sql;
    this.sql.exec(`CREATE TABLE IF NOT EXISTS libros(nombre TEXT PRIMARY KEY, meta TEXT, estado TEXT, borrado INTEGER NOT NULL DEFAULT 0, trozos INTEGER NOT NULL DEFAULT 0);
      CREATE TABLE IF NOT EXISTS trozos(nombre TEXT, n INTEGER, datos BLOB, PRIMARY KEY(nombre, n));
      CREATE TABLE IF NOT EXISTS varios(k TEXT PRIMARY KEY, v TEXT);`);
  }

  // Tras 10 contraseñas malas desde una dirección, se espera 15 minutos.
  bloqueado(ip) {
    const f = this.fallos.get(ip);
    if (f && Date.now() > f.hasta) this.fallos.delete(ip);
    return (this.fallos.get(ip)?.n || 0) >= 10;
  }
  fallo(ip) {
    this.fallos.set(ip, { n: (this.fallos.get(ip)?.n || 0) + 1, hasta: Date.now() + 15 * 60000 });
  }

  fila(nombre) {
    return this.sql.exec('SELECT * FROM libros WHERE nombre = ?', nombre).toArray()[0];
  }

  async fetch(request) {
    const url = new URL(request.url), ruta = `${request.method} ${url.pathname}`, nombre = url.searchParams.get('nombre');

    if (ruta === 'GET /api/estado') {
      const libros = this.sql.exec('SELECT * FROM libros').toArray().map(f => ({
        nombre: f.nombre, meta: JSON.parse(f.meta || 'null'), estado: JSON.parse(f.estado || 'null'),
        borrado: f.borrado, tieneArchivo: f.trozos > 0,
      }));
      const a = this.sql.exec("SELECT v FROM varios WHERE k = 'ajustes'").toArray()[0];
      return json({ libros, ajustes: a ? JSON.parse(a.v) : null });
    }

    // En todo lo demás gana el cambio más reciente.
    if (ruta === 'PUT /api/libro') {
      const { nombre, meta, estado } = await request.json();
      if (!nombre) return json({ error: 'nombre' }, 400);
      const f = this.fila(nombre);
      if (f?.borrado && !(meta?.agregado > f.borrado)) return json({ ok: false });
      const previo = JSON.parse(f?.estado || 'null');
      let nuevo = !previo || (estado?.t || 0) > (previo.t || 0) ? estado : previo;
      if (nuevo) nuevo = { ...nuevo, marc: unirIdeas(previo?.marc, estado?.marc), gen: unirGenero(previo?.gen, estado?.gen) };
      // La ficha de una versión anterior no pisa a la nueva. Si cambió el contenido, el archivo guardado ya no sirve.
      const antes = JSON.parse(f?.meta || 'null');
      const vigente = !meta || (antes && (meta.agregado || 0) < (antes.agregado || 0)) ? antes : meta;
      const cambio = !!antes && !!vigente?.huella && vigente.huella !== antes.huella;
      this.ctx.storage.transactionSync(() => {
        this.sql.exec(`INSERT INTO libros(nombre, meta, estado) VALUES(?, ?, ?)
          ON CONFLICT(nombre) DO UPDATE SET meta = excluded.meta, estado = excluded.estado, borrado = 0`,
          nombre, JSON.stringify(vigente), JSON.stringify(nuevo ?? null));
        if (cambio) {
          this.sql.exec('DELETE FROM trozos WHERE nombre = ?', nombre);
          this.sql.exec('UPDATE libros SET trozos = 0 WHERE nombre = ?', nombre);
        }
      });
      return json({ ok: true });
    }

    if (ruta === 'DELETE /api/libro' && nombre) {
      const t = +url.searchParams.get('t') || Date.now();
      if (JSON.parse(this.fila(nombre)?.meta || 'null')?.agregado > t) return json({ ok: false });
      this.ctx.storage.transactionSync(() => {
        this.sql.exec('DELETE FROM trozos WHERE nombre = ?', nombre);
        this.sql.exec(`INSERT INTO libros(nombre, borrado) VALUES(?, ?)
          ON CONFLICT(nombre) DO UPDATE SET borrado = excluded.borrado, meta = NULL, estado = NULL, trozos = 0`, nombre, t);
      });
      return json({ ok: true });
    }

    if (ruta === 'PUT /api/archivo' && nombre) {
      if (+request.headers.get('content-length') > MAX_ARCHIVO) return json({ error: 'grande' }, 413);
      const datos = await request.arrayBuffer();
      if (datos.byteLength > MAX_ARCHIVO) return json({ error: 'grande' }, 413);
      const f = this.fila(nombre);
      if (!f || f.borrado) return json({ error: 'sin-libro' }, 409);
      this.ctx.storage.transactionSync(() => {
        this.sql.exec('DELETE FROM trozos WHERE nombre = ?', nombre);
        let n = 0;
        for (let i = 0; i < datos.byteLength; i += TROZO, n++)
          this.sql.exec('INSERT INTO trozos VALUES(?, ?, ?)', nombre, n, datos.slice(i, i + TROZO));
        this.sql.exec('UPDATE libros SET trozos = ? WHERE nombre = ?', n, nombre);
      });
      return json({ ok: true });
    }

    if (ruta === 'GET /api/archivo' && nombre) {
      const total = this.fila(nombre)?.trozos;
      if (!total) return json({ error: 'sin-archivo' }, 404);
      let n = 0;
      const sql = this.sql;
      return new Response(new ReadableStream({
        pull(c) {
          const f = sql.exec('SELECT datos FROM trozos WHERE nombre = ? AND n = ?', nombre, n++).toArray()[0];
          if (f) c.enqueue(new Uint8Array(f.datos));
          if (!f || n >= total) c.close();
        },
      }), { headers: { 'content-type': 'application/octet-stream', 'cache-control': 'no-store' } });
    }

    if (ruta === 'PUT /api/ajustes') {
      const nuevo = await request.json();
      const a = this.sql.exec("SELECT v FROM varios WHERE k = 'ajustes'").toArray()[0];
      if (!a || nuevo.t > (JSON.parse(a.v).t || 0))
        this.sql.exec("INSERT OR REPLACE INTO varios VALUES('ajustes', ?)", JSON.stringify(nuevo));
      return json({ ok: true });
    }

    return json({ error: 'ruta' }, 404);
  }
}
