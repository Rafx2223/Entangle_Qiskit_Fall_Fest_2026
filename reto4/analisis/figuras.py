"""Genera las 6 figuras de la presentación y imprime los valores finales.
Uso (desde reto4/):  .venv/bin/python analisis/figuras.py
No usa qiskit ni hardware: solo lee reto4/resultados/."""
import sys, math, os, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from datos import *
import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

GRIS, GRIS2, AZUL, NAR, VERDE, ROJO, TINTA = '#9aa0a6', '#5f6368', '#1a73e8', '#e8710a', '#188038', '#d93025', '#202124'
plt.rcParams.update({'font.size': 13, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.titlesize': 16,
                     'axes.titleweight': 'bold', 'axes.titlelocation': 'left', 'figure.dpi': 100, 'savefig.dpi': 200,
                     'axes.edgecolor': GRIS2, 'xtick.color': GRIS2, 'ytick.color': GRIS2})
OUT = str(pathlib.Path(__file__).resolve().parent / 'figuras') + '/'
os.makedirs(OUT, exist_ok=True)
from matplotlib.ticker import FuncFormatter
FMT = FuncFormatter(lambda v, _: (f'{v:.3f}'.rstrip('0').rstrip('.') if abs(v) < 10 else f'{v:.0f}').replace('.', ',').replace('-', '−'))
def comas(ax, x=False):
    ax.yaxis.set_major_formatter(FMT)
    if x: ax.xaxis.set_major_formatter(FMT)
slc, pna = slc_runs(), pna_runs()
def coma(x, d=3): return f'{x:.{d}f}'.replace('.', ',')
def exacto_linea(ax, xmax, txt=True):
    ax.axhline(EXACTO, color=TINTA, lw=1.2, ls='--', zorder=1)
    if txt: ax.text(xmax, EXACTO + 0.002, 'valor exacto 0,6953 (solo referencia)', ha='right', va='bottom', fontsize=11, color=TINTA)

# ---------- datos derivados
slc_pts = [(r['C']['edge_trex']['valor'], r['C']['edge_trex']['error']) for r in slc if abs(r['M']['edge_trex']['valor']-1) <= 0.05]
pna_pts = [(r['C']['node_sin_trex']['valor'], r['C']['node_sin_trex']['error']) for r in pna if abs(r['M']['node_sin_trex']['valor']-1) <= 0.05]
s_m, s_s, s_chi = wmean(slc_pts); p_m, p_s, p_chi = wmean(pna_pts)
s_s *= math.sqrt(max(1, s_chi)); p_s *= math.sqrt(max(1, p_chi))
regla_m, regla_s, _ = wmean([(s_m, s_s), (p_m, p_s)])
con_h = [r for r in slc if r['H']] + [r for r in pna if r['H']]
corr = []
for r in con_h:
    var = 'node_sin_trex' if r['nombre'].startswith('PNA') else 'edge_trex'
    b, sb, pts = interp(r['H'], var)
    c = r['C'][var]
    corr.append(dict(n=r['nombre'], var=var, C=c['valor'], sC=c['error'], b=b, sb=sb, pts=pts, cc=c['valor']-b, scc=math.hypot(c['error'], sb)))
raw_m, raw_s, raw_chi = wmean([(x['C'], x['sC']) for x in corr])
cc_m, cc_s, cc_chi = wmean([(x['cc'], x['scc']) for x in corr])
print('SLC', s_m, s_s, 'PNA', p_m, p_s, 'regla', regla_m, regla_s, 'raw chi', raw_chi, 'corr', cc_m, cc_s, cc_chi)

# ---------- F1 · el viaje del valor
fig, ax = plt.subplots(figsize=(12, 6.2))
crudos = [(r['nombre'], r['C']['sin_mitigar']['valor']) for r in slc if 'sin_mitigar' in r['C']] + [(r['nombre'], r['C']['sin_mitigar']['valor']) for r in pna]
xs = np.linspace(-0.25, 0.25, len(crudos))
for x, (_, v) in zip(xs, crudos): ax.plot(0 + x, v, 'o', color=GRIS, ms=8)
xs = np.linspace(-0.32, 0.32, len(slc))
for x, r in zip(xs, slc):
    c = r['C']['edge_trex']; ax.errorbar(1 + x, c['valor'], c['error'], fmt='o', color=GRIS2, ms=7, capsize=3, lw=1.2)
xs = np.linspace(-0.15, 0.15, len(pna))
for x, r in zip(xs, pna):
    c = r['C']['node_sin_trex']; ax.errorbar(2 + x, c['valor'], c['error'], fmt='s', color=GRIS2, ms=7, capsize=3, lw=1.2)
ax.errorbar(3, regla_m, regla_s, fmt='D', color=GRIS2, ms=10, capsize=5, lw=2)
ax.errorbar(4, cc_m, cc_s, fmt='D', color=AZUL, ms=12, capsize=6, lw=2.5)
exacto_linea(ax, 3.62)
ax.annotate(coma(regla_m), (3, regla_m), xytext=(14, -4), textcoords='offset points', fontsize=12, color=GRIS2)
ax.annotate(f'{coma(cc_m)} ± {coma(cc_s)}', (4, cc_m), xytext=(14, -22), textcoords='offset points', fontsize=13, color=AZUL, fontweight='bold')
ax.set_xticks(range(5), ['Hardware\nsin mitigar', f'SLC\n{len(slc)} ejecuciones', f'PNA\n{len(pna)} ejecuciones', 'Regla fijada\n(SLC + PNA)', 'Corrección\npor ejecución'])
ax.set_xlim(-0.6, 4.6); ax.set_ylim(0.52, 0.745); comas(ax)
ax.set_ylabel('⟨Z₆Z₇⟩ estimado')
ax.set_title('La mitigación lleva ⟨Z₆Z₇⟩ de 0,55 a 0,694 ± 0,004 (exacto 0,695)')
fig.text(0.01, 0.01, 'Fuente: 12 ejecuciones en ibm_kingston / ibm_fez (28–29/11/2026). Barras: error estadístico (1σ).', fontsize=10, color=GRIS2)
fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(OUT + 'f1_viaje_del_valor.png'); plt.close(fig)

# ---------- F2 · notas del grader
fig, ax = plt.subplots(figsize=(12, 5.6))
tipo = []
for e in ENVIOS:
    q = e['que']
    if 'POSTERIORI' in q or 'POR EJECUCIÓN' in q: tipo.append(('a posteriori', NAR))
    elif 'solo' in q.lower() or q.startswith('ejecución 1'): tipo.append(('una sola ejecución', GRIS))
    else: tipo.append(('valor del equipo (regla fijada)', AZUL))
etiquetas = ['Fez\nnode', 'Fez\nedge', '2 ejec.', 'miguel_1', '3 ejec.', 'miguel_3', 'Regla\nhermanos', 'Corrección\nglobal', 'Corrección\npor ejec.']
for i, (e, (t, col)) in enumerate(zip(ENVIOS, tipo)):
    ax.bar(i, e['nota'], color=col, width=0.7)
    ax.text(i, e['nota'] + 1.5, f"{coma(e['nota'],1)}", ha='center', fontsize=12, fontweight='bold', color=TINTA)
    ax.text(i, 4, e['fecha'][11:16], ha='center', fontsize=10, color='white')
ax.set_xticks(range(len(ENVIOS)), etiquetas, fontsize=11)
ax.set_ylim(0, 108); ax.set_ylabel('Nota del grader (0–100)')
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=c, label=l) for l, c in [('valor del equipo (regla fijada)', AZUL), ('una sola ejecución (informativo)', GRIS), ('corrección a posteriori', NAR)]],
          loc='upper left', frameon=False, fontsize=11)
ax.set_title('La nota sube de 29,6 a 91,7; el 100 vino de una corrección que no se reprodujo')
fig.text(0.01, 0.01, 'Fuente: resultados/qpu/envios_grader.json. Hora de cada envío en la base de la barra.', fontsize=10, color=GRIS2)
fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(OUT + 'f2_notas_grader.png'); plt.close(fig)

# ---------- F3 · el espejo no predice el circuito
fig, ax = plt.subplots(figsize=(9.5, 6.2))
M = np.array([r['M']['edge_trex']['valor'] for r in slc]); C = np.array([r['C']['edge_trex']['valor'] for r in slc])
sM = np.array([r['M']['edge_trex']['error'] for r in slc]); sC = np.array([r['C']['edge_trex']['error'] for r in slc])
ax.errorbar(M, C, yerr=sC, xerr=sM, fmt='o', color=GRIS2, ms=8, capsize=3, lw=1)
rr = np.corrcoef(M, C)[0, 1]
# pendiente esperada si el espejo siguiera el error de escala del modelo (comprobación 3: s = 0,8 → 1,2)
pend = (0.7174 - 0.6415) / (1.0291 - 0.9761)
xm, ym = M.mean(), C.mean(); xx = np.linspace(0.955, 1.015, 10)
ax.plot(xx, ym + pend * (xx - xm), color=AZUL, lw=2, ls='--')
ax.text(1.016, 0.652, f'lo esperado si el espejo siguiera\nal circuito (pendiente {coma(pend,1)}, simulación)', color=AZUL, fontsize=11, ha='right', va='bottom')
ax.axvline(1, color=GRIS, lw=1, ls=':'); ax.text(1.0005, 0.735, 'espejo ideal = 1', color=GRIS2, fontsize=10); comas(ax, x=True)
exacto_linea(ax, 0.957 + 0.001, txt=False); ax.text(0.9565, EXACTO + 0.0015, 'exacto 0,6953', fontsize=10, color=TINTA)
ax.set_xlabel('Espejo corto mitigado M (ideal = 1)'); ax.set_ylabel('Circuito mitigado C')
ax.set_title(f'El espejo no predice el circuito (correlación r = {coma(rr,2)})')
fig.text(0.01, 0.01, f'SLC edge+TREX, {len(slc)} ejecuciones en hardware. El filtro «|M−1| ≤ 2σ» descartaba ejecuciones buenas.', fontsize=10, color=GRIS2)
fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(OUT + 'f3_espejo_vs_circuito.png'); plt.close(fig)
print('r', rr)

# ---------- F4 · sesgo por variante (hermanos con respuesta conocida)
variantes = [('sin_ps_sin_trex', 'sin post-sel., sin TREX'), ('sin_ps_trex', 'sin post-sel. + TREX'), ('edge_sin_trex', 'edge, sin TREX'),
             ('edge_trex', 'edge + TREX'), ('node_sin_trex', 'node, sin TREX'), ('node_trex', 'node + TREX')]
h1 = next(r for r in slc if r['nombre'] == 'hermanos_1'); p3 = next(r for r in pna if r['H'])
def sesgo_medio(herm, v):
    b = [h['variantes'][v]['valor'] - h['exacto'] for h in herm.values() if v in h['variantes']]
    s = [h['variantes'][v]['error'] for h in herm.values() if v in h['variantes']]
    return sum(b) / len(b), math.sqrt(sum(x * x for x in s)) / len(s)
fig, ax = plt.subplots(figsize=(11.5, 6.2))
y = np.arange(len(variantes)); hgt = 0.36
for j, (r, nombre, elegida, mk) in enumerate([(h1, 'SLC', 'edge_trex', 'o'), (p3, 'PNA', 'node_sin_trex', 's')]):
    for i, (v, et) in enumerate(variantes):
        b, s = sesgo_medio(r['H'], v)
        col = AZUL if v == elegida else (ROJO if (nombre == 'PNA' and v == 'node_trex') else GRIS)
        ax.barh(i + (hgt / 2 if j == 0 else -hgt / 2), b, height=hgt, color=col, alpha=0.9 if col != GRIS else 0.55, xerr=s, capsize=3, error_kw=dict(lw=1, ecolor=GRIS2))
        ax.text(b + (0.003 if b >= 0 else -0.003) + (s if b >= 0 else -s), i + (hgt / 2 if j == 0 else -hgt / 2), f'{nombre} {coma(b)}', va='center', ha='left' if b >= 0 else 'right', fontsize=10, color=TINTA)
ax.axvline(0, color=TINTA, lw=1)
ax.set_yticks(y, [et for _, et in variantes]); ax.set_xlabel('Sesgo medio en los hermanos (valor − exacto conocido)')
ax.set_xlim(-0.085, 0.05)
ax.set_title('Los hermanos eligen la variante: TREX infla PNA (+0,031)')
ax.legend(handles=[Patch(color=AZUL, label='variante elegida por los hermanos'), Patch(color=ROJO, label='PNA node+TREX: la que el espejo había elegido'), Patch(color=GRIS, alpha=0.55, label='resto')], loc='upper left', frameon=False, fontsize=10.5); ax.xaxis.set_major_formatter(FMT)
fig.text(0.01, 0.01, 'Hermanos: el mismo circuito con rx = 3π/16 y 5π/16 (exacto calculable). SLC: hermanos_1; PNA: v3. Misma cadena y modelo.', fontsize=10, color=GRIS2)
fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(OUT + 'f4_variantes_hermanos.png'); plt.close(fig)

# ---------- F5 · el sesgo depende de la cadena
fig, ax = plt.subplots(figsize=(11, 6.2))
estilos = {'hermanos_1': (GRIS2, 'o', 'SLC hermanos_1 · cadena [28…46]'), 'PNA v3': (GRIS, 's', 'PNA v3 · cadena [28…46]'),
           'confirmacion_1': (AZUL, 'o', 'SLC confirmación 1 · cadena nueva [57…128]'), 'confirmacion_2': (NAR, 'o', 'SLC confirmación 2 · cadena nueva [38…39]')}
for x in corr:
    col, mk, lab = estilos[x['n']]
    th = [p[0] for p in x['pts']]; bb = [p[1] for p in x['pts']]; ss = [p[2] for p in x['pts']]
    ax.errorbar(th, bb, ss, fmt=mk + '-', color=col, ms=8, capsize=3, lw=1.8, label=lab)
ax.axhline(-0.0104, color=ROJO, lw=2, ls='--'); ax.axhspan(-0.0104 - 0.0025, -0.0104 + 0.0025, color=ROJO, alpha=0.08)
ax.text(0.316, -0.0104 - 0.004, 'corrección global de las 00:15\n(−0,010 ± 0,003): NO se reproduce', color=ROJO, fontsize=11, ha='right', va='top')
ax.axhline(0, color=TINTA, lw=0.8)
ax.axvline(0.25, color=TINTA, lw=1, ls=':'); ax.text(0.2515, 0.026, 'objetivo π/4', fontsize=11)
ax.set_xticks([3/16, 7/32, 1/4, 9/32, 5/16], ['3π/16', '7π/32', 'π/4', '9π/32', '5π/16'])
ax.set_xlabel('Ángulo de rx del hermano'); ax.set_ylabel('Sesgo (valor − exacto)')
ax.set_title('El sesgo cambia de una cadena a otra: se mide en cada ejecución')
ax.legend(loc='upper right', frameon=False, fontsize=10.5); ax.set_ylim(-0.035, 0.034); comas(ax)
fig.text(0.01, 0.01, 'Confirmación fijada antes de los datos (REGLA_HERMANOS.md, 00:45): C1 (reproducible) NO, C2 (negativo y significativo) NO.', fontsize=10, color=GRIS2)
fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(OUT + 'f5_sesgo_por_cadena.png'); plt.close(fig)

# ---------- F6 · corrección por ejecución
fig, ax = plt.subplots(figsize=(11, 6))
orden = ['hermanos_1', 'PNA v3', 'confirmacion_1', 'confirmacion_2']
nom = {'hermanos_1': 'SLC\nhermanos_1', 'PNA v3': 'PNA v3', 'confirmacion_1': 'SLC\nconfirmación 1', 'confirmacion_2': 'SLC\nconfirmación 2'}
for i, n in enumerate(orden):
    x = next(c for c in corr if c['n'] == n)
    ax.errorbar(i - 0.12, x['C'], x['sC'], fmt='o', color=GRIS, ms=8, capsize=3)
    ax.errorbar(i + 0.12, x['cc'], x['scc'], fmt='D', color=AZUL, ms=8, capsize=3)
    ax.annotate('', xy=(i + 0.1, x['cc']), xytext=(i - 0.1, x['C']), arrowprops=dict(arrowstyle='->', color=GRIS2, lw=1))
ax.axhspan(cc_m - cc_s, cc_m + cc_s, color=AZUL, alpha=0.12)
ax.text(-0.45, 0.7003, f'media corregida {coma(cc_m)} ± {coma(cc_s)} (banda azul)', ha='left', fontsize=11.5, color=AZUL, fontweight='bold'); comas(ax)
exacto_linea(ax, 3.45, txt=False); ax.text(-0.45, EXACTO + 0.0015, 'exacto 0,6953', fontsize=10.5, color=TINTA)
ax.set_xticks(range(4), [nom[n] for n in orden]); ax.set_xlim(-0.5, 3.5)
ax.set_ylabel('⟨Z₆Z₇⟩')
ax.plot([], [], 'o', color=GRIS, label=f'sin corregir · dispersión χ²/gl = {coma(raw_chi,1)}')
ax.plot([], [], 'D', color=AZUL, label=f'corregido con sus hermanos · χ²/gl = {coma(cc_chi,2)}')
ax.legend(loc='lower right', frameon=False, fontsize=11)
ax.set_title('Corregir cada ejecución con sus hermanos hace que concuerden')
fig.text(0.01, 0.01, 'La bajada de la dispersión (χ²/gl 2,0 → 0,9) no usa el valor exacto. Decidido a posteriori (01:15).', fontsize=10, color=GRIS2)
fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(OUT + 'f6_correccion_por_ejecucion.png'); plt.close(fig)
