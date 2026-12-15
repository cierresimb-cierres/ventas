"""Genera el correo diario (HTML, pensado para móvil) con las ventas del día de las 6 tiendas.
Uso: VENTAS_CONFIG=/ruta/config.json python3 tools/correo.py /home/claude/privado/correo.html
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
    F = "font-family:Arial,Helvetica,sans-serif;"
    MES3 = ['ene','feb','mar','abr','may','jun','jul','ago','sep','oct','nov','dic']
    def pill(x, txt):
        up = x is not None and x >= 0
        bg, c = ('#D6F1E3', '#067647') if up else ('#FBE0E0', '#B42318')
        return f'<span style="display:inline-block;background-color:{bg};color:{c};font-size:11px;font-weight:bold;padding:2px 7px;border-radius:999px;white-space:nowrap">{txt}</span>'
    tiles = []
    for t in d['tiles']:
        up = t['mes'] is not None and t['mes'] >= 0
        bd = '#1D9E75' if up else '#C62828'; bg = '#D9F2E3' if up else '#F9DADA'
        imp = eur(t['v']) if t['recibido'] else 'sin cierre'
        tk = '—' if t['tk'] is None else f"{t['tk']} ticket{'' if t['tk']==1 else 's'}"
        tiles.append(f'''<td width="50%" valign="top" style="padding:3px"><table width="100%" cellpadding="0" cellspacing="0" bgcolor="{bg}" style="background-color:{bg};border-left:5px solid {bd};border-radius:8px"><tr><td bgcolor="{bg}" style="background-color:{bg};padding:8px 8px 9px;{F}">
    <div style="font-size:12px;font-weight:bold;color:#3A404B">{t['t']}</div>
    <div style="font-size:19px;font-weight:bold;color:#1B1E24;padding:2px 0 1px;white-space:nowrap">{imp}</div>
    <div style="font-size:12px;color:#5B6270;padding-bottom:6px">{tk}</div>
    {pill(t['mes'], f"Mes {pc(t['mes'])}{'*' if t['ref'] else ''}")}
    </td></tr></table></td>''')
    filas = ''.join('<tr>' + ''.join(tiles[i:i+2]) + '</tr>' for i in range(0, 6, 2))
    k = d['kpi']
    av = ''.join(f'<div style="font-size:13px;color:#5C3A00;padding:3px 0">• {a}</div>' for a in d['avisos'] if not a.startswith('Cierres del'))
    rec = [a for a in d['avisos'] if a.startswith('Cierres del')]
    html = f'''<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"></head><body style="margin:0;background-color:#F4F5F7" bgcolor="#F4F5F7">
    <table width="100%" cellpadding="0" cellspacing="0" bgcolor="#F4F5F7" style="background-color:#F4F5F7"><tr><td align="center" style="padding:8px 4px">
    <table width="100%" cellpadding="0" cellspacing="0" bgcolor="#FFFFFF" style="max-width:420px;background-color:#FFFFFF;border-radius:14px;overflow:hidden">
    <tr><td style="padding:12px 14px 2px;{F}"><div style="font-size:12px;font-weight:bold;color:#5B6270;letter-spacing:1px">VENTAS DEL {f['dsem'].upper()} {f['dia']} {MES3[f['mes']-1].upper()}</div></td></tr>
    <tr><td style="padding:4px 6px 2px"><table width="100%" cellpadding="0" cellspacing="0">{filas}</table></td></tr>
    <tr><td style="padding:4px 14px 0;{F}"><div style="font-size:11px;color:#5B6270">Verde / rojo: cómo va el mes frente a {y1}. *Peral 18 se compara con Tandem 2.</div></td></tr>
    <tr><td style="padding:14px 12px 0;{F}"><table width="100%" cellpadding="0" cellspacing="0" bgcolor="#1B1E24" style="background-color:#1B1E24;border-radius:10px"><tr><td bgcolor="#1B1E24" style="background-color:#1B1E24;padding:12px 14px;{F}">
    <div style="font-size:11px;font-weight:bold;color:#AEB4BE;letter-spacing:1px;padding-bottom:6px">TOTAL DEL DÍA · 6 TIENDAS</div>
    <div style="font-size:24px;font-weight:bold;color:#FFFFFF;line-height:1.1">{eur(d['total_dia'])}</div>
    <div style="font-size:13px;color:#AEB4BE;padding-top:4px">{d['tk_dia']} tickets · sin Peral 18: {eur(d['total_dia_sinperal'])}</div>
    </td></tr></table></td></tr>
    <tr><td style="padding:14px 12px 0;{F}"><table width="100%" cellpadding="0" cellspacing="0" bgcolor="#F4F5F7" style="background-color:#F4F5F7;border-radius:10px"><tr><td bgcolor="#F4F5F7" style="background-color:#F4F5F7;padding:12px;{F}">
    <div style="font-size:13px;font-weight:bold;color:#1B1E24;padding-bottom:6px">Cadena · mes del 1 al {f['dia']} <span style="font-weight:normal;color:#5B6270">(sin Peral 18)</span></div>
    {pill(k['mes_p1'], f"{pc(k['mes_p1'])} vs {y1}")} &nbsp;{pill(k['mes_p2'], f"{pc(k['mes_p2'])} vs {y1-1}")}
    </td></tr></table></td></tr>
    {f'<tr><td style="padding:12px 12px 0;{F}"><table width="100%" cellpadding="0" cellspacing="0" bgcolor="#FFF7E6" style="background-color:#FFF7E6;border:1px solid #F2D49B;border-radius:10px"><tr><td bgcolor="#FFF7E6" style="background-color:#FFF7E6;padding:10px 12px;{F}">{av}</td></tr></table></td></tr>' if av else ''}
    <tr><td style="padding:16px 12px 18px;{F}"><table width="100%" cellpadding="0" cellspacing="0"><tr><td align="center" bgcolor="#1B1E24" style="background-color:#1B1E24;border-radius:10px;padding:11px"><a href="https://cierresimb-cierres.github.io/ventas/" style="color:#FFFFFF;text-decoration:none;font-size:14px;font-weight:bold;display:block">Abrir el portal</a></td></tr></table>
    <div style="font-size:11px;color:#9AA1AC;text-align:center;padding-top:8px">{rec[0] if rec else ''}</div></td></tr>
    </table></td></tr></table></body></html>'''
    open(out, 'w').write(html)
    print(f"Resumen de ventas día {f['dia']:02d}/{f['mes']:02d}/{f['anio']}")
    print(out)

if __name__ == '__main__': main()
