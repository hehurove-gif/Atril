# Atril

Lector de PDF en voz alta.

## Cómo funciona

Atril abre archivos PDF desde el navegador, analiza su texto y sus capítulos, crea una biblioteca local y conserva el avance de lectura. Puedes cambiar la velocidad y la voz, saltar adelante o atrás y marcar el inicio real del libro.

Los libros guardados permanecen en este navegador mediante almacenamiento local. Atril requiere que el PDF ya contenga texto seleccionable.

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
