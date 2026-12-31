#!/usr/bin/env python3
"""Genera public/dic-en.json: cómo debe leer una voz en español las palabras inglesas más comunes.

Requisitos:  pip install cmudict wordfreq  &&  npm i an-array-of-spanish-words
Uso:         python3 tools/generar-dic.py <ruta a node_modules/an-array-of-spanish-words/index.json>

Fuentes: CMU Pronouncing Dictionary (BSD), frecuencias de wordfreq y lista de an-array-of-spanish-words (MIT).
"""
import json, pathlib, re, sys, unicodedata
import cmudict
from wordfreq import top_n_list, zipf_frequency

CUANTAS = 20000
sin_acentos = lambda t: ''.join(c for c in unicodedata.normalize('NFD', t) if not unicodedata.combining(c))
espanol = {sin_acentos(w.lower()) for w in json.load(open(sys.argv[1], encoding='utf-8'))}
cmu = cmudict.dict()

VOCALES = {'AA': 'a', 'AE': 'a', 'AH': 'a', 'AO': 'o', 'AW': 'au', 'AY': 'ai', 'EH': 'e', 'ER': 'er',
           'EY': 'ei', 'IH': 'i', 'IY': 'i', 'OW': 'ou', 'OY': 'oi', 'UH': 'u', 'UW': 'u'}
CONSONANTES = {'B': 'b', 'CH': 'ch', 'D': 'd', 'DH': 'd', 'F': 'f', 'G': 'g', 'HH': 'j', 'JH': 'y', 'K': 'k',
               'L': 'l', 'M': 'm', 'N': 'n', 'NG': 'ng', 'P': 'p', 'R': 'r', 'S': 's', 'SH': 'sh', 'T': 't',
               'TH': 't', 'V': 'v', 'W': 'u', 'Y': 'i', 'Z': 's', 'ZH': 'y'}
TILDE = str.maketrans('aeiou', 'áéíóú')


def escribir(palabra, fonos):
    partes, nucleos, tonica = [], [], None
    for k, f in enumerate(fonos):
        base, acento = f.rstrip('012'), f[-1] if f[-1] in '012' else None
        if base in VOCALES:
            s = VOCALES[base]
            if base == 'AA' and 'o' in palabra:
                s = 'o'  # not, job, stop
            if base == 'AH' and acento == '0' and k:
                s = 'e'  # vocal neutra
            if base == 'AH' and acento == '0' and re.search(r'ions?$', palabra) and k >= len(fonos) - 3:
                s = 'o'  # -tion, -sion
            if acento == '1':
                tonica = len(nucleos)
            nucleos.append(len(partes))
        else:
            s = CONSONANTES[base]
            sig = fonos[k + 1].rstrip('012') if k + 1 < len(fonos) else ''
            if base == 'G' and sig in ('EH', 'ER', 'EY', 'IH', 'IY'):
                s = 'gu'
            if base in ('JH', 'ZH') and k == len(fonos) - 1:
                s = 'ch'  # al final, una "y" se leería como "i"
            if base == 'NG' and sig in ('G', 'K'):
                s = 'n'
        partes.append(s)
    # Tilde solo si la voz pondría el golpe en otra sílaba.
    if tonica is not None and len(nucleos) > 1:
        normal = len(nucleos) - (2 if ''.join(partes)[-1] in 'aeiouns' else 1)
        if tonica != normal:
            p = nucleos[tonica]
            partes[p] = partes[p][0].translate(TILDE) + partes[p][1:]
    return ''.join(partes)


# Correcciones a mano, donde la regla se oye peor.
FIJAS = {'the': 'de', 'new': 'niu', 'guide': 'gaid', 'joy': 'yoi', 'me': 'mi', 'dirty': 'derti',
         'intimate': 'íntimeit', "man's": 'mens', 'you': 'iu', 'your': 'ior', 'of': 'of', 'a': 'a'}

seguras, solo_ingles = {}, {}
for w in top_n_list('en', CUANTAS) + list(FIJAS):
    if not re.fullmatch(r"[a-z]+(?:'[a-z]+)?", w) or w not in cmu:
        continue
    s = FIJAS.get(w) or escribir(w, cmu[w][0])
    if s == w:
        continue
    # Si también es palabra o nombre común en español, solo se cambia dentro de frases en inglés.
    ambigua = sin_acentos(w) in espanol or zipf_frequency(w, 'es') >= zipf_frequency(w, 'en') - 0.3 or len(w) < 3
    (solo_ingles if ambigua else seguras)[w] = s

salida = pathlib.Path(__file__).resolve().parent.parent / 'public' / 'dic-en.json'
salida.write_text(json.dumps({'seguras': seguras, 'soloIngles': solo_ingles}, ensure_ascii=False, separators=(',', ':')))
print(len(seguras), 'seguras,', len(solo_ingles), 'solo en frases en inglés,', salida.stat().st_size // 1024, 'KB')
