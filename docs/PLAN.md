# Plan: Atril frente a ElevenReader

Criterio: sin IA. Atril es para leer libros con las voces del teléfono.
Estado al 31 de diciembre de 2026.

## Ya está

PDF, EPUB, DOCX, TXT, Markdown, HTML y texto pegado · resaltado por palabra · velocidad hasta 4x ·
temporizador · marcadores con nota · sincronización · sin conexión · pronunciación propia y diccionario de inglés ·
omitir citas, enlaces y paréntesis · biblioteca.

## Falta y es realista

| # | Función | Tamaño | Notas |
|---|---|---|---|
| 0 | **Comprobar en el KingKong ES si la voz sigue con la pantalla apagada** | Prueba manual | Decide el punto 6. |
| 1 | Compartir a Atril desde otras apps (archivo o texto) | Chico | `share_target` en el manifest y el service worker. |
| 2 | Importar un artículo desde un enlace | Mediano | El Worker descarga la página (con contraseña y límites) y [Readability](https://github.com/mozilla/readability) extrae el texto. |
| 3 | Buscar, ordenar y agrupar en colecciones; borrar varios | Chico a mediano | Útil con muchos libros. |
| 4 | Temporizador de 15 min y "al terminar el capítulo"; atenuar la pantalla mientras suena | Chico | |
| 5 | Cambiar de voz según el idioma de la frase | Chico a mediano | Reutiliza la detección del diccionario. Probar cortes entre voces. |
| 6 | Audio en segundo plano y controles en la pantalla de bloqueo | Grande | Ver abajo. |
| 7 | Escanear páginas con la cámara | Mediano a grande | [Tesseract.js](https://github.com/naptha/tesseract.js). Corre en el teléfono, pero usa una red neuronal pequeña: decidir si eso cuenta como IA. |

Orden sugerido: 0 → 1 → 3 y 4 → 2 → 5. El 6 solo si la prueba 0 falla y de verdad te molesta.

### Sobre el segundo plano (punto 6)

Los navegadores móviles suelen cortar la voz al bloquear la pantalla. Atril pide mantenerla encendida mientras lee,
pero eso no ayuda si la bloqueas tú o cambias de app. Desde la web no hay una solución confiable.
La salida sería empaquetar Atril como app de Android (por ejemplo con [Capacitor](https://capacitorjs.com)),
con voz nativa y un servicio en primer plano. Falta verificar qué plugins cubren eso.

## No se va a hacer

Voces de IA, voces personalizadas o clonadas, podcasts generados, chat sobre el libro, catálogo de audiolibros,
importar de Kindle y ambientación sonora.

## Deuda técnica

- `public/index.html` concentra casi todo; conviene separarlo en módulos antes de los puntos 2 o 7.
- En horizontal muy bajo (568×320) los controles ocupan 78 % de la pantalla: ocultarlos mientras suena.
- Las pruebas usan voz simulada.
