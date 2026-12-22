#!/usr/bin/env python3
"""Genera la tarjeta para compartir (1200x630, JPEG) de cada uma en og/<slug>.jpg.

Usa los mismos datos y slugs que gen_paginas.py. Si una tarjeta no existe, la página de la uma
sigue usando la imagen del personaje, así que este script es opcional: si falla (por ejemplo,
porque faltan las fuentes), el sitio funciona igual.

Uso: python3 tools/gen_og.py   (desde la carpeta del repositorio)
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_paginas import cargar, fusionar, slug, imagen_de, g1_num, PAIS, RAIZ

W, H = 1200, 630
BG, SUR, LINE = (13, 21, 17), (20, 32, 26), (42, 59, 49)
INK, MUT, TTX, TURF = (230, 238, 232), (157, 176, 163), (79, 212, 126), (47, 154, 90)
F = {
    'narrow': ['/usr/share/fonts/truetype/liberation/LiberationSansNarrow-Bold.ttf'],
    'bold': ['/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'],
    'reg': ['/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'],
    'jp': ['/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'],
}

def fuente(tipo, tam):
    for f in F[tipo]:
        if os.path.exists(f):
            return ImageFont.truetype(f, tam, index=0)
    raise SystemExit(f'Falta la fuente {tipo}: {F[tipo]}')

def ancho(dr, txt, f):
    return dr.textlength(txt, font=f)

def tarjeta(p, s, d):
    im = Image.new('RGB', (W, H), BG)
    dr = ImageDraw.Draw(im)
    # imagen del personaje a la izquierda (470 px), con desvanecido hacia el fondo
    src = imagen_de(d, p['id'])
    if src:
        foto = Image.open(os.path.join(RAIZ, src)).convert('RGB').resize((H, H), Image.LANCZOS)
        x0 = (H - 470) // 2
        im.paste(foto.crop((x0, 0, x0 + 470, H)), (0, 0))
        fade = Image.new('L', (470, H), 0)
        fd = ImageDraw.Draw(fade)
        for x in range(329, 470):
            fd.line([(x, 0), (x, H)], fill=int(255 * (x - 329) / 141))
        im.paste(Image.new('RGB', (470, H), BG), (0, 0), fade)
    L, R = 506, W - 52
    # marca
    fm = fuente('narrow', 36)
    dr.text((L, 44), 'UMADEX', font=fm, fill=TTX)
    xm = L + ancho(dr, 'UMADEX', fm) + 16
    while xm < R:
        dr.rectangle([xm, 60, min(xm + 14, R), 66], fill=TURF)
        xm += 28
    # etiqueta
    yegua = p.get('sexo') == 'hembra'
    etiqueta = ('LA YEGUA REAL' if yegua else 'EL CABALLO REAL') + ' DETRÁS DE LA UMAMUSUME'
    fe = fuente('bold', 22)
    dr.text((L, 150), etiqueta, font=fe, fill=MUT)
    # nombre (se achica hasta caber)
    nombre = p['personaje']
    tam = 112
    while tam > 54 and ancho(dr, nombre, fuente('narrow', tam)) > R - L:
        tam -= 4
    fn = fuente('narrow', tam)
    dr.text((L, 182 + (112 - tam) // 2), nombre, font=fn, fill=INK)
    # línea de datos: [caballo real ·] japonés · país, año · hijo/a de padre
    real = p.get('caballo_real') or nombre
    jp = p.get('nombre_japones') or ''
    pais = PAIS.get(p.get('pais_nacimiento'), p.get('pais_nacimiento') or '')
    anio = p.get('anio_nacimiento')
    padre = (p.get('pedigri') or {}).get('padre')
    partes = []
    if real != nombre: partes.append(('bold', real))
    if jp: partes.append(('jp', jp))
    lugar = ', '.join(str(x) for x in (pais, anio) if x)
    if lugar: partes.append(('reg', lugar))
    if padre: partes.append(('reg', ('hija de ' if yegua else 'hijo de ') + padre))
    tam = 26
    while True:
        segs = []
        for i, (t, txt) in enumerate(partes):
            if i: segs.append(('reg', ' · '))
            segs.append((t, txt))
        total = sum(ancho(dr, txt, fuente(t, tam)) for t, txt in segs)
        if total <= R - L or tam <= 18: break
        tam -= 1
    x, y = L, 318
    for t, txt in segs:
        f = fuente(t, tam)
        dr.text((x, y + 28), txt, font=f, fill=INK, anchor='ls')
        x += ancho(dr, txt, f)
    # cifras
    r = p.get('record') or {}
    cifras = [(r.get('carreras') or 0, 'carreras'), (r.get('victorias') or 0, 'victorias'), (g1_num(p), 'G1')]
    fnum, flab = fuente('narrow', 60), fuente('reg', 22)
    x = L
    for n, t in cifras:
        w = max(ancho(dr, str(n), fnum), ancho(dr, t, flab)) + 46
        dr.rounded_rectangle([x, 400, x + w, 508], radius=14, fill=SUR, outline=LINE, width=2)
        dr.text((x + 23, 410), str(n), font=fnum, fill=TTX)
        dr.text((x + 23, 474), t, font=flab, fill=MUT)
        x += w + 14
    # dirección
    dr.text((L, 566), f'umadexfan.com/uma/{s}', font=fuente('reg', 24), fill=MUT)
    return im

def main():
    d = cargar()
    pjs = fusionar(d)
    usados, hechos = set(), 0
    carpeta = os.path.join(RAIZ, 'og')
    os.makedirs(carpeta, exist_ok=True)
    validos = set()
    for p in pjs:  # mismos slugs que gen_paginas.py
        s = slug(p['personaje'])
        while s in usados: s += f'-{p["id"]}'
        usados.add(s)
        tarjeta(p, s, d).save(os.path.join(carpeta, f'{s}.jpg'), quality=86, optimize=True, progressive=True)
        validos.add(f'{s}.jpg'); hechos += 1
    for f in os.listdir(carpeta):  # borra tarjetas de umas que ya no existen
        if f.endswith(('.png', '.jpg')) and f not in validos:
            os.remove(os.path.join(carpeta, f))
    print(f'{hechos} tarjetas en og/')

if __name__ == '__main__':
    main()
