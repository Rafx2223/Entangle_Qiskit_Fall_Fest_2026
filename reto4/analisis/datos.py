"""Extrae del repositorio todos los datos que usan las figuras (sin qiskit)."""
import json, glob, math, os, pathlib
# Carpeta reto4/ del repositorio (por defecto, la que contiene esta carpeta analisis/).
R = os.environ.get('RETO4_DIR') or str(pathlib.Path(__file__).resolve().parents[1])
R = R.rstrip('/') + '/'
EXACTO = 0.6953125

def slc_runs():
    seen = {}
    for f in sorted(glob.glob(R+'resultados/qpu/posprocesado_*.json')) + sorted(glob.glob(R+'resultados/qpu/lote/*/posprocesado_*.json')):
        d = json.load(open(f)); ex = d['jobs'].get('executor', {})
        jid = ex.get('job_id', '') if isinstance(ex, dict) else ''
        if not jid or jid.startswith('local'): continue
        if jid in seen and d['fecha'] <= seen[jid][1]['fecha']: continue
        seen[jid] = (f, d)
    out = []
    for jid, (f, d) in sorted(seen.items(), key=lambda kv: kv[1][1]['fecha']):
        v = d['resultados']['SLC']['variantes']
        # Las figuras F1–F6 usan las ejecuciones del 28/11; las del 29/11 (inyección y deriva) no llevan
        # espejo y tienen sus propias figuras (F7, F8).
        if 'espejo_corto' not in v: continue
        nombre = f.split('/')[-2] if '/lote/' in f else 'ejecución 1'
        out.append(dict(nombre=nombre, id=jid, backend=d['jobs']['executor']['backend'], fecha=d['jobs']['executor']['fecha'],
                        layout=d['jobs'].get('aprendizaje', {}).get('layout'), C=v['circuit'], M=v['espejo_corto'],
                        H=d['resultados'].get('HERMANOS')))
    return out

def pna_runs():
    por = {}
    for f in sorted(glob.glob(R+'resultados/pna/qpu/posprocesado_*.json')):
        d = json.load(open(f)); jid = d['jobs']['executor']['job_id']
        if jid not in por or d['fecha'] > por[jid]['fecha']: por[jid] = d
    out = []
    for i, (jid, d) in enumerate(sorted(por.items(), key=lambda kv: kv[1]['fecha'])):
        C, M = {}, {}
        for modo in ('sin_trex', 'con_trex'):
            r = d['resultado'].get(modo)
            if r:
                C.update({k: v for k, v in r['variantes']['circuit'].items() if isinstance(v, dict) and 'valor' in v})
                M.update({k: v for k, v in r['variantes']['espejo_corto'].items() if isinstance(v, dict) and 'valor' in v})
        out.append(dict(nombre=f'PNA v{i+1}', id=jid, C=C, M=M, H=d['resultado'].get('HERMANOS'),
                        layout=d['jobs'].get('aprendizaje', {}).get('layout')))
    return out

def interp(herm, var):
    pts = sorted((h['rx_en_pi'], h['variantes'][var]['valor'] - h['exacto'], h['variantes'][var]['error']) for h in herm.values() if var in h['variantes'])
    x = [p[0]-0.25 for p in pts]; w = [1/p[2]**2 for p in pts]; y = [p[1] for p in pts]
    sw=sum(w); sx=sum(a*b for a,b in zip(w,x)); sxx=sum(a*b*b for a,b in zip(w,x)); sy=sum(a*b for a,b in zip(w,y)); sxy=sum(a*b*c for a,b,c in zip(w,x,y))
    det=sw*sxx-sx*sx; return (sxx*sy-sx*sxy)/det, math.sqrt(sxx/det), pts

def wmean(pts):
    w=[1/s**2 for _,s in pts]; m=sum(a*v for a,(v,_) in zip(w,pts))/sum(w); s=1/math.sqrt(sum(w))
    gl=len(pts)-1; chi=sum(a*(v-m)**2 for a,(v,_) in zip(w,pts))/gl if gl else float('nan')
    return m, s, chi

ENVIOS = json.load(open(R+'resultados/qpu/envios_grader.json'))
