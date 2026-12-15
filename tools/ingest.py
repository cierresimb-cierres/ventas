"""Añade cierres de correo a la base.
Uso: python3 tools/ingest.py correos.json   (con la variable VENTAS_CONFIG apuntando al json de claves)
correos.json = lista de {"subject": ..., "body": ..., "date": "ISO de recepción"} tal como llegan de notificaciones@imbvista.net
"""
import json, os, re, sys, datetime as dt
sys.path.insert(0, os.path.dirname(__file__))
from cifrado import cifrar, descifrar
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIENDAS = [('OCM 1', r'OCM ?1'), ('Polo Sur', r'POLO SUR'), ('Tandem 1', r'TANDEM 1'), ('Tandem 2', r'TANDEM 2'), ('Farina', r'FARINA'), ('Peral 18', r'PERAL 18')]
NOMBRES = {'VENDEDOR 1': 'Sin asignar', 'LUCIA': 'Lucía'}
def num(s): return float(s.strip().replace('.', '').replace(',', '.'))
def tienda_de(subject):
    for t, rx in TIENDAS:
        if re.search(rx, subject.upper()): return t
def nombre(n):
    n = n.strip().upper()
    return NOMBRES.get(n, n.title())
def parse(body):
    r = {'series': {}, 'vend': {}, 'cobros': {}}
    m = re.search(r'Fecha:\s*(\d{2})/(\d{2})/(\d{4})', body); r['fecha'] = f'{m[3]}-{m[2]}-{m[1]}'
    g = lambda rx: re.search(rx, body)
    r['total'] = num(g(r'Total ventas del d[ií]a:\s*([\d.,]+)')[1])
    r['tickets'] = int(g(r'tickets del d[ií]a:\s*(\d+)')[1])
    x = g(r'Total ventas del mes:\s*([\d.,]+)'); r['ventas_mes'] = num(x[1]) if x else None
    x = g(r'tickets del mes:\s*(\d+)'); r['tickets_mes'] = int(x[1]) if x else None
    for k, rx in [('entradas', r'Entradas de EFECTIVO:\s*([\d.,]+)'), ('salidas', r'Salidas de EFECTIVO:\s*([\d.,]+)')]:
        x = g(rx)
        if x: r[k] = num(x[1])
    for m in re.finditer(r'Cobros\s+([^:\n]+):\s*([\d.,]+)', body): r['cobros'][m[1].strip()] = num(m[2])
    sec = None
    for line in body.splitlines():
        L = line.strip()
        if L.upper().startswith('VENTAS POR SERIE'): sec = 'series'; continue
        if L.upper().startswith('VENTAS POR VENDEDOR'): sec = 'vend'; continue
        if L.startswith('--'): sec = None
        m = re.match(r'(.+?):\s*([\d.,]+)$', L)
        if sec and m:
            if sec == 'series': r['series'][re.sub(r'^Serie\s+', '', m[1]).strip()] = num(m[2])
            else: r['vend'][nombre(m[1])] = num(m[2])
    r['desglose'] = 'VENTAS POR SERIE' in body.upper()
    return r
def main():
    cfg = json.load(open(os.environ['VENTAS_CONFIG']))
    base = descifrar(json.load(open(os.path.join(ROOT, 'data', 'base.enc'))), cfg['clave_maestra'])
    correos = sorted(json.load(open(sys.argv[1])), key=lambda c: c.get('date', ''))
    hechos = []
    for c in correos:
        t = tienda_de(c['subject'])
        if not t: continue
        r = parse(c['body'])
        base['daily'][t][r['fecha']] = r['total']
        base['detail'].setdefault(t, {})[r['fecha']] = r
        hechos.append((t, r['fecha'], r['total']))
    fechas = sorted({f for _, f, _ in hechos})
    if fechas: base['ultimo_dia'] = max(base.get('ultimo_dia', ''), fechas[-1])
    # domingos u otros días sin cierre: se rellenan con 0 hasta el último día
    ult = dt.date.fromisoformat(base['ultimo_dia'])
    for t in base['daily']:
        d = ult - dt.timedelta(days=10)
        while d <= ult:
            base['daily'][t].setdefault(d.isoformat(), 0.0); d += dt.timedelta(days=1)
    json.dump(cifrar(base, cfg['clave_maestra']), open(os.path.join(ROOT, 'data', 'base.enc'), 'w'))
    for h in hechos: print('añadido', *h)
    print('ultimo_dia', base['ultimo_dia'])
if __name__ == '__main__': main()
