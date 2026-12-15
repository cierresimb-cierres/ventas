"""Genera el Excel del mes en curso con los cierres de los correos (una hoja por tienda + resumen).
Uso: VENTAS_CONFIG=/ruta/config.json python3 tools/excel.py /carpeta/de/salida
El archivo se escribe FUERA del repositorio (lleva importes sin cifrar). Imprime la ruta del archivo."""
import calendar, json, os, sys, datetime as dt
sys.path.insert(0, os.path.dirname(__file__))
from cifrado import descifrar
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = ['OCM 1', 'Polo Sur', 'Tandem 1', 'Tandem 2', 'Farina', 'Peral 18']
MESES = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre']
DIAS = ['lun', 'mar', 'mié', 'jue', 'vie', 'sáb', 'dom']
EUR = '#,##0.00 "€";-#,##0.00 "€";"-"'
HEAD = PatternFill('solid', fgColor='1B1E24'); SUN = PatternFill('solid', fgColor='FFF2CC'); TOT = PatternFill('solid', fgColor='EEF1F5')
thin = Side(style='thin', color='DCDFE4')

def tipo_cobro(k):
    k = k.upper()
    if 'AMEX' in k or 'AMERICAN' in k: return 'Amex'
    if 'VISA' in k or 'MASTER' in k: return 'Visa / MC'
    return 'Otros cobros'

def main():
    out = sys.argv[1]
    cfg = json.load(open(os.environ['VENTAS_CONFIG']))
    base = descifrar(json.load(open(os.path.join(ROOT, 'data', 'base.enc'))), cfg['clave_maestra'])
    D = dt.date.fromisoformat(base['ultimo_dia']); Y, M = D.year, D.month
    ndias = calendar.monthrange(Y, M)[1]
    wb = Workbook(); res = wb.active; res.title = 'Resumen'
    resumen = []
    for s in S:
        det = base['detail'].get(s, {}); daily = base['daily'].get(s, {})
        dias = [dt.date(Y, M, d) for d in range(1, ndias + 1)]
        series, vends = [], []
        for d in dias:
            r = det.get(d.isoformat()) or {}
            for k in r.get('series', {}):
                if k not in series: series.append(k)
            for k in r.get('vend', {}):
                if k not in vends: vends.append(k)
        cols = ['Fecha', 'Día', 'Total', 'Tickets', 'Visa / MC', 'Amex', 'Otros cobros', 'Efectivo (total − cobros)', 'Entradas efectivo', 'Salidas efectivo'] + [f'Serie {x}' for x in series] + vends + ['Origen']
        ws = wb.create_sheet(s)
        ws.append([f'{s} · {MESES[M - 1]} {Y} · según los correos de cierre'])
        ws['A1'].font = Font(bold=True, size=13)
        ws.append(cols)
        for c in range(1, len(cols) + 1):
            cell = ws.cell(row=2, column=c); cell.font = Font(bold=True, color='FFFFFF'); cell.fill = HEAD
            cell.alignment = Alignment(wrap_text=True, vertical='center', horizontal='center')
        tot = [0.0] * len(cols)
        for d in dias:
            if d > D: break
            iso = d.isoformat(); r = det.get(iso) or {}
            total = daily.get(iso)
            cob = {'Visa / MC': 0.0, 'Amex': 0.0, 'Otros cobros': 0.0}
            for k, v in r.get('cobros', {}).items(): cob[tipo_cobro(k)] += v
            tiene = bool(r)
            pagos = tiene and r.get('desglose', False)
            efe = round(total - sum(cob.values()), 2) if (pagos and total is not None) else None
            fila = [d, DIAS[d.weekday()], total, r.get('tickets') if tiene else None,
                    cob['Visa / MC'] if pagos else None, cob['Amex'] if pagos else None, cob['Otros cobros'] if pagos else None, efe,
                    r.get('entradas'), r.get('salidas')] + [r.get('series', {}).get(x) for x in series] + [r.get('vend', {}).get(x) for x in vends] + \
                   ['correo con detalle' if tiene else ('total del día' if total is not None else 'sin dato')]
            ws.append(fila)
            row = ws.max_row
            for i, v in enumerate(fila):
                if isinstance(v, (int, float)) and i >= 2: tot[i] += v
            if d.weekday() == 6:
                for c in range(1, len(cols) + 1): ws.cell(row=row, column=c).fill = SUN
        ws.append(['TOTAL', ''] + [tot[i] if i < len(cols) - 1 else '' for i in range(2, len(cols))])
        row = ws.max_row
        for c in range(1, len(cols) + 1):
            cell = ws.cell(row=row, column=c); cell.font = Font(bold=True); cell.fill = TOT
        for r_ in ws.iter_rows(min_row=3, max_row=ws.max_row):
            for cell in r_:
                cell.border = Border(bottom=thin)
                if cell.column == 1 and isinstance(cell.value, dt.date): cell.number_format = 'DD/MM/YYYY'
                elif cell.column == 4: cell.number_format = '0'
                elif cell.column >= 3 and cell.column < len(cols): cell.number_format = EUR
        ws.column_dimensions['A'].width = 12; ws.column_dimensions['B'].width = 6
        for c in range(3, len(cols) + 1): ws.column_dimensions[get_column_letter(c)].width = 14
        ws.row_dimensions[2].height = 32; ws.freeze_panes = 'C3'
        resumen.append((s, tot[2], tot[3], len([d for d in dias if d <= D and det.get(d.isoformat())])))
    res.append([f'Ventas de {MESES[M - 1].lower()} {Y} · del 1 al {D.day} · según los correos de cierre'])
    res['A1'].font = Font(bold=True, size=13)
    res.append(['Tienda', 'Ventas del mes', 'Tickets (días con detalle)', 'Días con correo detallado'])
    for c in range(1, 5):
        cell = res.cell(row=2, column=c); cell.font = Font(bold=True, color='FFFFFF'); cell.fill = HEAD; cell.alignment = Alignment(wrap_text=True)
    for s, v, t, n in resumen: res.append([s, v, t, n])
    res.append(['Total 6 tiendas', sum(x[1] for x in resumen), sum(x[2] for x in resumen), ''])
    for c in range(1, 5): res.cell(row=res.max_row, column=c).font = Font(bold=True)
    for r_ in res.iter_rows(min_row=3, max_row=res.max_row, min_col=2, max_col=2):
        for cell in r_: cell.number_format = EUR
    res.append([]); res.append([f'Actualizado con los cierres hasta el {D.strftime("%d/%m/%Y")}. Efectivo = total del día menos los cobros con tarjeta y online que trae el correo. Los domingos van en amarillo. Las columnas de cobros quedan vacías en las tiendas cuyo correo aún no trae ese desglose.'])
    res.column_dimensions['A'].width = 18
    for c in 'BCD': res.column_dimensions[c].width = 20
    os.makedirs(out, exist_ok=True)
    fn = os.path.join(out, f'Ventas correos - {MESES[M - 1]} {Y}.xlsx')
    wb.save(fn); print(fn)

if __name__ == '__main__': main()
