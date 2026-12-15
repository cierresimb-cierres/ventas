"""Genera los datos cifrados de cada usuario a partir de data/base.enc.
Uso: VENTAS_CONFIG=/ruta/config.json python3 tools/build.py"""
import calendar, json, os, sys, datetime as dt
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(__file__))
from cifrado import cifrar, descifrar, nombre_archivo
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = ['OCM 1', 'Polo Sur', 'Tandem 1', 'Tandem 2', 'Farina', 'Peral 18']
CAD = S[:5]
MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic']
MESES_L = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
DIAS = ['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado', 'domingo']
D_ = dt.date

def main():
    cfg = json.load(open(os.environ['VENTAS_CONFIG']))
    base = descifrar(json.load(open(os.path.join(ROOT, 'data', 'base.enc'))), cfg['clave_maestra'])
    daily, detail = base['daily'], base['detail']
    D = D_.fromisoformat(base['ultimo_dia']); Y, M = D.year, D.month

    def rng(s, a, b):
        t, n, d = 0.0, 0, a
        dd = daily.get(s, {})
        while d <= b:
            v = dd.get(d.isoformat())
            if v is not None: t += v; n += 1
            d += dt.timedelta(days=1)
        return t if n else None
    def src(s, a, b):
        """tienda con datos en ese periodo; Peral 18 usa Tandem 2 si no tiene"""
        if rng(s, a, b) is not None: return s
        return 'Tandem 2' if s == 'Peral 18' else None
    def same(d, y):
        return D_(y, d.month, min(d.day, calendar.monthrange(y, d.month)[1]))
    def cmp(s, a, b, y):
        a2, b2 = same(a, y), same(b, y)
        x = src(s, D_(y, a.month, 1), D_(y, a.month, calendar.monthrange(y, a.month)[1]))
        return (rng(x, a2, b2), x != s) if x else (None, False)
    pct = lambda a, b: None if (a is None or not b) else round((a / b - 1) * 100, 1)
    r2 = lambda x: None if x is None else round(x, 2)

    m1 = D_(Y, M, 1)
    mon = {}
    for s in S:
        v = rng(s, m1, D) or 0.0
        p1, ref1 = cmp(s, m1, D, Y - 1); p2, ref2 = cmp(s, m1, D, Y - 2)
        mon[s] = dict(v=v, p1=p1, p2=p2, ref=ref1 or ref2)
    cad = {k: sum((mon[s][k] or 0) for s in CAD) for k in ('v', 'p1', 'p2')}
    # semana: lunes a hoy, comparada con la misma semana (mismo día de la semana) de años anteriores
    lun = D - dt.timedelta(days=D.weekday())
    def wk(s, k):
        sh = dt.timedelta(days=364 * k)
        if k == 0: return rng(s, lun, D) or 0.0
        x = s if rng(s, lun - sh, D - sh) is not None else ('Tandem 2' if s == 'Peral 18' else None)
        return rng(x, lun - sh, D - sh) if x else None
    week = {s: [wk(s, k) for k in (0, 1, 2)] for s in S}
    wcad = [sum((week[s][k] or 0) for s in CAD) for k in range(3)]
    # año
    y1 = D_(Y, 1, 1)
    ytd6 = sum(rng(s, y1, D) or 0 for s in S)
    ytdc = sum(rng(s, y1, D) or 0 for s in CAD)
    ytd_cmp = []
    for k in (1, 2):
        yy = Y - k
        inc = [s for s in CAD if rng(s, D_(yy, 1, 1), D_(yy, 1, 31)) is not None]
        a = sum(rng(s, y1, D) or 0 for s in inc); b = sum(rng(s, D_(yy, 1, 1), same(D, yy)) or 0 for s in inc)
        ytd_cmp.append(dict(anio=yy, pct=pct(a, b), sin=[s for s in CAD if s not in inc]))
    # día
    hoy = D.isoformat()
    def det(s, d=hoy): return detail.get(s, {}).get(d)
    recibidos = [s for s in S if det(s)]
    tiles = []
    for s in S:
        de = det(s)
        tiles.append(dict(t=s, v=daily.get(s, {}).get(hoy, 0.0), tk=de['tickets'] if de else None, recibido=bool(de),
                          mes=pct(mon[s]['v'], mon[s]['p1']), ref=mon[s]['ref']))
    tk_dia = sum(x['tk'] or 0 for x in tiles)
    def tk_mes(s):
        best = None
        for d, r in detail.get(s, {}).items():
            if d[:7] == hoy[:7] and d <= hoy and r.get('tickets_mes') is not None and (best is None or d > best[0]): best = (d, r['tickets_mes'])
        return best[1] if best else None
    # objetivos
    def mes_total(s, y, m):
        a, b = D_(y, m, 1), D_(y, m, calendar.monthrange(y, m)[1])
        x = src(s, a, b)
        return (rng(x, a, b), y) if x else (None, y)
    def objetivo(s, y, m):
        c = [mes_total(s, y - k, m) for k in (1, 2)]
        c = [x for x in c if x[0]]
        return max(c) if c else (None, None)
    obj = {}
    for s in S:
        o, oy = objetivo(s, Y, M)
        hist = []
        for m in range(1, M):
            v = rng(s, D_(Y, m, 1), D_(Y, m, calendar.monthrange(Y, m)[1]))
            oo, _ = objetivo(s, Y, m)
            hist.append(None if (v is None or not oo) else round(v / oo * 100))
        pace = None
        if oy:
            x = src(s, D_(oy, M, 1), D_(oy, M, calendar.monthrange(oy, M)[1]))
            cum = rng(x, D_(oy, M, 1), same(D, oy)); pace = round(cum / o * 100, 1) if (cum is not None and o) else None
        obj[s] = dict(obj=r2(o), anio=oy, pct=None if not o else round(mon[s]['v'] / o * 100, 1), ritmo=pace, hist=hist,
                      cumplidos=sum(1 for h in hist if h is not None and h >= 100), meses=sum(1 for h in hist if h is not None))
    # vendedoras y series del mes (correos) + historial de vendedoras
    def acum(campo, mes):
        out = {s: {} for s in S}
        for s, sd in base.get(campo + '_seed', {}).get(mes, {}).items():
            for n, v in sd.items(): out[s][n] = out[s].get(n, 0) + v
        for s in S:
            for d, r in detail.get(s, {}).items():
                if d[:7] == mes and d <= hoy:
                    for n, v in r.get(campo, {}).items(): out[s][n] = out[s].get(n, 0) + v
        return out
    mes_k = hoy[:7]
    vend = acum('vend', mes_k); series = acum('series', mes_k)
    meses_v = sorted({k for k in base.get('vend_seed', {})} | {d[:7] for s in S for d, r in detail.get(s, {}).items() if r.get('vend')})
    vhist = {m: acum('vend', m) for m in meses_v}
    vend_rows = []
    for s in S:
        tot = sum(vend[s].values())
        for n, v in sorted(vend[s].items(), key=lambda x: -x[1]):
            dd = (det(s) or {}).get('vend', {}).get(n, 0.0)
            vend_rows.append(dict(n=n, t=s, dia=dd, mes=r2(v), pct=round(v / tot * 100) if tot else 0))
    vh_rows = []
    for s in S:
        names = []
        for m in meses_v:
            for n in vhist[m][s]:
                if n not in names: names.append(n)
        for n in names:
            vh_rows.append(dict(n=n, t=s, meses={m: r2(vhist[m][s].get(n)) for m in meses_v}))
    con_desglose = [s for s in S if any(r.get('desglose') or r.get('vend') for d, r in detail.get(s, {}).items() if d[:7] == mes_k)]
    # avisos
    av = []
    falta = [s for s in S if s not in recibidos]
    if falta: av.append(f'Falta el cierre del {D.day:02d}/{M:02d} de: {", ".join(falta)}. Se cuenta como 0 hasta que llegue.')
    ceros = [s for s in recibidos if daily[s].get(hoy, 0) == 0]
    if ceros: av.append(f'{" y ".join(ceros) if len(ceros) < 3 else ", ".join(ceros)} no vendi{"ó" if len(ceros) == 1 else "eron"} nada el {DIAS[D.weekday()]} {D.day:02d}/{M:02d} (cierre a 0,00 €).')
    if D.weekday() < 2: av.append('La semana acaba de empezar: las comparaciones semanales cambiarán mucho hasta el sábado.')
    if any('Sin asignar' in vend[s] for s in S): av.append('«Sin asignar» son ventas hechas con el usuario genérico del TPV (Vendedor 1), sin vendedora.')
    sin = [s for s in S if s not in con_desglose]
    if sin: av.append('Todavía sin desglose por vendedora y serie en sus correos: ' + ', '.join(sin) + '.')
    av.append(f'Cierres del {D.day:02d}/{M:02d} recibidos: {len(recibidos)} de 6.')
    for a in base.get('avisos_fijos', []): av.append(a)


    # acumulado diario sin la segunda serie: OCM 1 + Polo Sur + Peral 18 (en el año anterior, Tandem 2 en lugar de Peral 18)
    COD2 = {'OCM 1': '23', 'Polo Sur': '51', 'Peral 18': '51', 'Tandem 2': 'E2'}
    s2x = base.get('serie2_excel', {})
    sin_split = set()
    def sin2(s, d):
        k = d.isoformat(); t = daily.get(s, {}).get(k)
        if not t: return 0.0
        if k in s2x.get(s, {}): return t - s2x[s][k]
        r = detail.get(s, {}).get(k)
        if r and r.get('series') is not None and r.get('desglose', True) and (r.get('series') or r.get('total', 0) == 0):
            return t - r['series'].get(COD2[s], 0.0)
        sin_split.add(k); return t
    def curva(stores, y, hasta):
        out, tot, d = [], 0.0, D_(y, 1, 1)
        while d <= hasta:
            tot += sum(sin2(x, d) for x in stores); out.append(round(tot)); d += dt.timedelta(days=1)
        return out
    c_act = curva(['OCM 1', 'Polo Sur', 'Peral 18'], Y, D)
    c_ant = curva(['OCM 1', 'Polo Sur', 'Tandem 2'], Y - 1, D_(Y - 1, 12, 31))
    nsp = sorted(sin_split)
    acum = dict(act=c_act, ant=c_ant, anio=Y, dia=D.day, mes_l=MESES_L[M - 1],
                ant_hoy=c_ant[min(len(c_act), len(c_ant)) - 1],
                sin_desglose=([f'{int(nsp[0][8:])}/{int(nsp[0][5:7])}', f'{int(nsp[-1][8:])}/{int(nsp[-1][5:7])}'] if nsp else None))
    fecha = dict(iso=hoy, dia=D.day, mes=M, anio=Y, dsem=DIAS[D.weekday()], mes_l=MESES_L[M - 1], dias_mes=calendar.monthrange(Y, M)[1],
                 lunes=lun.day, sem_cmp=[f'{(lun - dt.timedelta(days=364 * k)).day}/{(lun - dt.timedelta(days=364 * k)).month}' for k in (1, 2)],
                 generado=dt.datetime.now(ZoneInfo('Europe/Madrid')).strftime('%d/%m/%Y %H:%M'))
    orly = dict(rol='orly', fecha=fecha, tiles=tiles, total_dia=sum(x['v'] for x in tiles), tk_dia=tk_dia,
                total_dia_sinperal=sum(x['v'] for x in tiles if x['t'] != 'Peral 18'),
                mes=[dict(t=s, v=r2(mon[s]['v']), p1=r2(mon[s]['p1']), p2=r2(mon[s]['p2']), ref=mon[s]['ref']) for s in S],
                cadena=dict(v=r2(cad['v']), p1=r2(cad['p1']), p2=r2(cad['p2'])),
                kpi=dict(mes6=r2(sum(mon[s]['v'] for s in S)), mesc=r2(cad['v']), mes_p1=pct(cad['v'], cad['p1']), mes_p2=pct(cad['v'], cad['p2']),
                         sem6=r2(sum(week[s][0] for s in S)), semc=r2(wcad[0]), sem_p1=pct(wcad[0], wcad[1]), sem_p2=pct(wcad[0], wcad[2]),
                         ytd6=r2(ytd6), ytdc=r2(ytdc), ytd_cmp=ytd_cmp),
                tabla=[dict(t=s, tk=tk_mes(s), tm=r2(mon[s]['v'] / tk_mes(s)) if tk_mes(s) else None, m1=pct(mon[s]['v'], mon[s]['p1']), m2=pct(mon[s]['v'], mon[s]['p2']),
                            w=r2(week[s][0]), w1=pct(week[s][0], week[s][1]) if (week[s][1] or 0) >= 50 else None, w2=pct(week[s][0], week[s][2]) if (week[s][2] or 0) >= 50 else None,
                            ref=mon[s]['ref']) for s in S],
                obj=[dict(t=s, **obj[s]) for s in S],
                vend=vend_rows, vhist=dict(meses=meses_v, filas=vh_rows),
                series={s: {k: r2(v) for k, v in sorted(series[s].items(), key=lambda x: -x[1])} for s in S if series[s]},
                series_dia={s: (det(s) or {}).get('series', {}) for s in S}, con_desglose=con_desglose, avisos=av,
                bloques=base.get('bloques_excel', {}), acum=acum)
    orly['tabla'].append(dict(t='Cadena (5 tiendas)', tk=sum(tk_mes(s) or 0 for s in CAD), tm=r2(cad['v'] / max(1, sum(tk_mes(s) or 0 for s in CAD))),
                              m1=pct(cad['v'], cad['p1']), m2=pct(cad['v'], cad['p2']), w=r2(wcad[0]), w1=pct(wcad[0], wcad[1]), w2=pct(wcad[0], wcad[2])))
    rel = lambda a, b: None if (a is None or not b) else round(a / b * 100)
    def vend_pct(s):
        tot = sum(vend[s].values())
        return [dict(n=n, pct=round(v / tot * 100)) for n, v in sorted(vend[s].items(), key=lambda x: -x[1])] if tot else []
    enc = dict(rol='encargada', fecha=fecha,
               mes=[dict(t=s, p26=rel(mon[s]['v'], mon[s]['p1']), p24=rel(mon[s]['p2'], mon[s]['p1']), ref=mon[s]['ref']) for s in S],
               semana=[dict(t=s, p1=None if (week[s][1] or 0) < 50 else round(pct(week[s][0], week[s][1])), p2=None if (week[s][2] or 0) < 50 else round(pct(week[s][0], week[s][2]))) for s in S],
               obj=[dict(t=s, hist=obj[s]['hist'], curso=None if obj[s]['pct'] is None else round(obj[s]['pct']), cumplidos=obj[s]['cumplidos'], meses=obj[s]['meses']) for s in S],
               vend={s: vend_pct(s) for s in S}, con_desglose=con_desglose)
    def tienda(s):
        cands = [(mon[s]['p1'], Y - 1), (mon[s]['p2'], Y - 2)]; cands = [c for c in cands if c[0]]
        bm = max(cands) if cands else (None, None)
        wc = [(week[s][1], Y - 1), (week[s][2], Y - 2)]; wc = [c for c in wc if c[0] and c[0] >= 50]
        bw = max(wc) if wc else (None, None)
        return dict(rol='tienda', tienda=s, fecha=fecha, ref=mon[s]['ref'],
                    mes=dict(ratio=None if not bm[0] else round(mon[s]['v'] / bm[0] * 100, 1), anio=bm[1]),
                    obj=dict(pct=None if obj[s]['pct'] is None else round(obj[s]['pct']), ritmo=None if obj[s]['ritmo'] is None else round(obj[s]['ritmo']), anio=obj[s]['anio']),
                    vend=vend_pct(s), desglose=s in con_desglose,
                    semana=dict(ratio=None if not bw[0] else round(week[s][0] / bw[0] * 100, 1), anio=bw[1], dias=(D - lun).days + 1))
    vistas = {cfg.get('usuario_orly', 'orly'): orly, cfg.get('usuario_encargada', 'encargada'): enc}
    for u, s in cfg['tiendas'].items(): vistas[u] = tienda(s)
    os.makedirs(os.path.join(ROOT, 'data'), exist_ok=True)
    keep = {'base.enc', 'estado.json'}
    est_p = os.path.join(ROOT, 'data', 'estado.json')
    prev = json.load(open(est_p)) if os.path.exists(est_p) else {}
    est = dict(ultimo_dia=hoy, recibidos=recibidos)
    if prev.get('correo_enviado'): est['correo_enviado'] = prev['correo_enviado']
    json.dump(est, open(est_p, 'w'), ensure_ascii=False)
    for u, vista in vistas.items():
        fn = nombre_archivo(u); keep.add(fn)
        json.dump(cifrar(vista, cfg['claves'][u]), open(os.path.join(ROOT, 'data', fn), 'w'))
    for f in os.listdir(os.path.join(ROOT, 'data')):
        if f not in keep: os.remove(os.path.join(ROOT, 'data', f))
    print('generado', hoy, 'recibidos', len(recibidos), 'de 6')
    if '--debug' in sys.argv: print(json.dumps(vistas, ensure_ascii=False, indent=1)[:6000])
if __name__ == '__main__': main()
