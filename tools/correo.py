"""Genera el correo diario (HTML) con los cuadros de ventas del día de las 6 tiendas.
Uso: VENTAS_CONFIG=/ruta/config.json python3 tools/correo.py /home/claude/privado/email.html
Escribe el HTML FUERA del repositorio (lleva importes) e imprime el asunto en la primera línea y la ruta en la segunda."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from cifrado import descifrar, nombre_archivo

def eur(v):
    s = f'{abs(v):,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
    return ('−' if v < 0 else '') + s + ' €'
def pc(x):
    if x is None: return '—'
    return ('+' if x >= 0 else '−') + f'{abs(x):.1f}'.replace('.', ',') + ' %'

def main():
    out = sys.argv[1]
    cfg = json.load(open(os.environ['VENTAS_CONFIG']))
    u = cfg.get('usuario_orly', 'orly')
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    d = descifrar(json.load(open(os.path.join(root, 'data', nombre_archivo(u)))), cfg['claves'][u])
    f = d['fecha']; y1 = f['anio'] - 1
    font = "font-family:Arial,Helvetica,sans-serif;"
    celdas = []
    for t in d['tiles']:
        up = t['mes'] is not None and t['mes'] >= 0
        bg, bd, col = ('#E3F4EC', '#1D9E75', '#067647') if up else ('#FBE4E4', '#C62828', '#B42318')
        imp = eur(t['v']) if t['recibido'] else 'sin cierre'
        tk = '—' if t['tk'] is None else f"{t['tk']} ticket{'' if t['tk'] == 1 else 's'}"
        celdas.append(f'''<td width="33%" valign="top" style="padding:4px">
<table width="100%" cellpadding="0" cellspacing="0" style="background:{bg};border:1px solid {bd};border-radius:10px"><tr><td style="padding:10px 10px;{font}">
<div style="font-size:13px;font-weight:bold;color:#3A404B">{t['t']}</div>
<div style="font-size:18px;font-weight:bold;color:#1B1E24;padding:4px 0;white-space:nowrap">{imp}</div>
<div style="font-size:12px;color:#5B6270">{tk}</div>
<div style="font-size:12px;font-weight:bold;color:{col};padding-top:4px">Mes: {pc(t['mes'])} vs {y1}{' (ref.)' if t['ref'] else ''}</div>
</td></tr></table></td>''')
    filas = ''.join('<tr>' + ''.join(celdas[i:i + 3]) + '</tr>' for i in range(0, len(celdas), 3))
    k = d['kpi']
    def vs(a, b):
        c = lambda x: '#5B6270' if x is None else ('#067647' if x >= 0 else '#B42318')
        return f'<b style="color:{c(a)}">{pc(a)}</b> vs {y1} · <b style="color:{c(b)}">{pc(b)}</b> vs {y1 - 1}'
    avisos = ''.join(f'<div style="font-size:13px;color:#5C3A00;padding:2px 0">{a}</div>' for a in d['avisos'])
    html = f'''<!doctype html><html><body style="margin:0;background:#F4F5F7">
<table width="100%" cellpadding="0" cellspacing="0" style="background:#F4F5F7"><tr><td align="center" style="padding:20px 10px">
<table width="640" cellpadding="0" cellspacing="0" style="max-width:640px;width:100%;background:#FFFFFF;border-radius:12px"><tr><td style="padding:22px 20px;{font}">
<div style="font-size:12px;font-weight:bold;color:#5B6270;letter-spacing:1px">VENTAS DEL DÍA</div>
<div style="font-size:22px;font-weight:bold;color:#1B1E24;padding:4px 0 2px">{f['dsem'].capitalize()} {f['dia']} de {f['mes_l']} de {f['anio']}</div>
<div style="font-size:14px;color:#1B1E24;padding-bottom:12px">Total de las 6 tiendas: <b style="font-size:17px">{eur(d['total_dia'])}</b> · {d['tk_dia']} tickets
<span style="font-size:12px;color:#5B6270">(sin Peral 18: {eur(d['total_dia_sinperal'])})</span></div>
<table width="100%" cellpadding="0" cellspacing="0">{filas}</table>
<div style="font-size:12px;color:#5B6270;padding:8px 5px 0"><b style="color:#067647">Verde</b>: el mes va por encima de {y1} · <b style="color:#B42318">rojo</b>: por debajo. Peral 18 se compara con Tandem 2.</div>
<div style="font-size:13px;color:#1B1E24;padding:14px 5px 0">Mes (1–{f['dia']}) cadena sin Peral 18: {vs(k['mes_p1'], k['mes_p2'])}</div>
<div style="background:#FFF7E6;border:1px solid #F2D49B;border-radius:10px;padding:10px 14px;margin-top:14px">{avisos}</div>
<div style="padding:18px 5px 0"><a href="https://cierresimb-cierres.github.io/ventas/" style="background:#1B1E24;color:#FFFFFF;text-decoration:none;font-size:14px;font-weight:bold;padding:10px 18px;border-radius:8px;display:inline-block">Abrir el portal</a></div>
</td></tr></table></td></tr></table></body></html>'''
    open(out, 'w').write(html)
    print(f"Ventas {f['dia']:02d}/{f['mes']:02d} · {eur(d['total_dia'])} · {len([t for t in d['tiles'] if t['recibido']])} de 6 tiendas")
    print(out)

if __name__ == '__main__': main()
