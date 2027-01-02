# Atril

Lector de libros en voz alta: PDF, EPUB, DOCX, TXT, Markdown y HTML.

## Cómo funciona

Puedes añadir varios archivos a la vez: aparecen en la biblioteca y abres el que quieras. Atril analiza su texto y sus capítulos, crea una biblioteca local y conserva el avance de lectura. Puedes cambiar la velocidad y la voz, saltar adelante o atrás y marcar el inicio real del libro.

Los libros guardados permanecen en este navegador mediante almacenamiento local y, si activas la sincronización, también en tu propio Worker. Un PDF debe tener texto seleccionable. De EPUB, DOCX y HTML se lee solo el texto, sin imágenes. No abre EPUB con DRM ni MOBI/AZW.

También puedes pegar un texto para escucharlo. La velocidad llega a 4x, aunque algunas voces del navegador la limitan por su cuenta.

En **Ajustes** puedes definir cómo se pronuncian palabras concretas y pedir que la voz omita citas, direcciones web o paréntesis. El texto en pantalla no cambia.

### Géneros

En la biblioteca, el botón de etiqueta de cada libro le pone uno o varios géneros (de la lista o propios, separados por comas). Cuando hay alguno, aparecen arriba los filtros por género, que se combinan con la búsqueda.

### Idiomas

Atril cuenta las palabras de cada libro y muestra su idioma (español, inglés, francés, alemán, italiano o portugués). Si un segundo idioma reúne al menos la cuarta parte, muestra los dos. Con libros en más de un idioma aparecen filtros arriba. Es una estimación a partir de las palabras más comunes.

### Mis ideas

El marcador de arriba guarda lo que acaba de sonar (la frase actual y las dos anteriores) sin pausar; en la app de Android también está en la notificación. Al tocar una frase puedes guardar solo esa. En **Mis ideas** las vuelves a escuchar, les pones nota, ajustas dónde empiezan, las compartes o las borras.

### Zoom

Pellizca sobre el libro (o usa Ctrl + rueda): solo se amplía el libro, no los controles. En PDF la página crece y se desplaza de lado; en texto crece la letra y se reacomoda. El botón con el porcentaje lo regresa a 100 %.

### Diccionario de inglés

Con una voz en español, Atril escribe “a la española” las palabras inglesas más comunes antes de leerlas (`the` → `de`). Las que también existen en español (`me`, `he`, `come`) solo se cambian en frases que parecen estar en inglés. Tus reglas tienen prioridad y se puede apagar en Ajustes. Es una aproximación: para un libro entero en inglés suena mejor una voz en inglés.

El archivo `public/dic-en.json` se genera con `tools/generar-dic.py` a partir del [CMU Pronouncing Dictionary](https://github.com/cmusphinx/cmudict) (BSD, © Carnegie Mellon University), las frecuencias de [wordfreq](https://github.com/rspeer/wordfreq) y [an-array-of-spanish-words](https://github.com/words/an-array-of-spanish-words) (MIT).

## Sincronizar dispositivos

Pensado para una sola persona. Comparte libros, avance, marcadores, capítulos propios, géneros y ajustes de voz.

1. Define una contraseña larga como secreto del Worker: en el panel de Cloudflare, **Workers & Pages → atril → Settings → Variables and Secrets** (tipo *Secret*, nombre `ATRIL_CLAVE`), o con `npx wrangler secret put ATRIL_CLAVE`.
2. En cada dispositivo abre **Sincronizar dispositivos** en la biblioteca y escribe la contraseña.

Si dos dispositivos cambian el mismo libro, gana el cambio más reciente (las ideas guardadas se juntan, no se pisan). Cada archivo puede pesar hasta 40 MB. En local, pon `ATRIL_CLAVE="..."` en un archivo `.dev.vars`.

## Segundo plano y notificaciones

Mientras lee, Atril reproduce un audio casi mudo para que el teléfono muestre los controles en las notificaciones y en la pantalla bloqueada: pausa, ±10 segundos y capítulo anterior o siguiente (cuáles se ven depende del teléfono). La barra muestra el avance del capítulo actual, con tiempos estimados. Al volver a la app, la vista salta a lo que está sonando.

Que la voz siga con la pantalla apagada depende del navegador y del sistema: la voz del navegador no está pensada para eso y algunos teléfonos la cortan. En ese caso, al volver a Atril retoma donde iba.

## Instalar y usar sin conexión

Atril se puede instalar desde el navegador (“Instalar app” o “Añadir a pantalla de inicio”). Después de la primera visita abre sin internet. Para escuchar sin conexión elige una voz instalada en tu dispositivo: algunas voces del navegador son remotas, necesitan internet y envían el texto a su proveedor.

## OCR gratuito para libros escaneados

Para libros que son solo imágenes, usa [OCRmyPDF](https://github.com/ocrmypdf/OCRmyPDF), una herramienta gratuita y de código abierto que aplica OCR y conserva el PDF como resultado.

Ejemplo en español:

```bash
ocrmypdf -l spa --skip-text --output-type pdf libro.pdf libro-ocr.pdf
```

Abre `libro-ocr.pdf` en Atril para escuchar su texto.

## Probar en local

```bash
npx wrangler dev
```

## Subir a Cloudflare Workers

```bash
npx wrangler login
npx wrangler deploy
```

## App de Android

`android/` contiene una app que abre tu Atril publicada y lee con la voz del teléfono desde un servicio en primer plano. El APK se compila en GitHub: **Actions → APK de Android → atril-apk**.

## Licencia

MIT (ver `LICENSE`). El material de terceros conserva su propia licencia (ver `TERCEROS.md`).
