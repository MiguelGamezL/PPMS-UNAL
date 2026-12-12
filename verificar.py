"""Pruebas sintéticas de los cuadernos.

1. Hall, VSM, termopotencia y comparación multimódulo: modo DEMO y ZIP exportado.
2. Cuadernos anteriores (utilidades, resistividad, MPMS3 y capacidad calorífica):
   archivos sintéticos con valores conocidos, incluida la normalización por masa.
3. Archivos con el formato completo de MultiVu (datos_multivu.py): encabezado con
   INFO, filas de comentario, MPMS3 en modo DC, curva virgen, ZFC/FC, Hall con la
   ETO, campo sin registrar, exportación I-V simplificada y HC en µJ/K a dos campos.

Uso: python verificar.py
"""
import builtins, json, os, tempfile, zipfile
from pathlib import Path

import numpy as np
import pandas as pd

repo = Path(__file__).parent.resolve()
os.environ['MPLBACKEND'] = 'Agg'
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

builtins.input = lambda *a, **k: '0'   # algunas celdas preguntan en Colab


def ejecutar(p, datos=None, cambios=()):
    """Ejecuta las celdas de código de un cuaderno y devuelve su espacio de nombres.

    cambios: pares (texto, reemplazo) aplicados a cada celda antes de ejecutarla.
    """
    ns = {'__name__': '__main__'}
    for i, c in enumerate(json.loads(p.read_text(encoding='utf8'))['cells']):
        if c['cell_type'] != 'code':
            continue
        src = ''.join(c['source'])
        src = '\n'.join(l for l in src.splitlines() if not l.lstrip().startswith(('!', '%')))
        if datos is not None:
            src = src.replace('/content/', str(datos) + '/')
        for a, b in cambios:
            src = src.replace(a, b)
        exec(compile(src, f'{p.name}:{i}', 'exec'), ns)
        plt.close('all')
    return ns


def escribir(ruta, encabezado, df):
    ruta.write_text(encabezado + '[Data]\n' + df.to_csv(index=False), encoding='latin-1')


def datos_sinteticos(d):
    """ETO, M(H), M(T) y HC con parámetros conocidos."""
    rng = np.random.default_rng(0)
    cab = lambda app, extra='': f'[Header]\nTITLE,Prueba\nBYAPP,{app}, 1.0\n{extra}'

    T = np.linspace(300, 2, 300)
    R = 0.5 + 2e-3 * T + 1e-9 * T**4
    escribir(d / 'ETO.dat', cab('Electrical Transport Option'), pd.DataFrame({
        'Comment': '', 'Time Stamp (sec)': np.arange(T.size) * 10., 'Temperature (K)': T,
        'Field (Oe)': 0., 'Resistance Ch1 (Ohms)': R * (1 + 1e-4 * rng.standard_normal(T.size)),
        'Resistance Std. Dev. Ch1 (Ohms)': 1e-4 * R}))

    # Lazo ferromagnético: Ms = 2e-3 emu con 10 mg → 0,2 emu/g
    h = np.linspace(50000, -50000, 201)
    H = np.r_[h, -h[1:]]
    rama = np.r_[np.full(201, 300.), np.full(200, -300.)]
    m = 2e-3 * np.tanh((H + rama) / 800) + 2e-7 * rng.standard_normal(H.size)
    escribir(d / 'M_H.dat', cab('VSM', 'INFO,10.0,SAMPLE_MASS\n'), pd.DataFrame({
        'Comment': '', 'Time Stamp (sec)': np.arange(H.size) * 2., 'Temperature (K)': 300.,
        'Magnetic Field (Oe)': H, 'Moment (emu)': m, 'M. Std. Err. (emu)': 2e-7}))

    T = np.linspace(2, 300, 200)
    escribir(d / 'M_T.dat', cab('VSM'), pd.DataFrame({
        'Comment': '', 'Time Stamp (sec)': np.arange(T.size) * 5., 'Temperature (K)': T,
        'Magnetic Field (Oe)': 100., 'Moment (emu)': 1e-4 / (T + 5) + 1e-8 * rng.standard_normal(T.size),
        'M. Std. Err. (emu)': 1e-8}))

    # Sin la columna Cp/T: el cuaderno debe reconstruirla
    T = np.linspace(2, 30, 80)
    C = 5e-3 * T + 1.44e-4 * T**3
    escribir(d / 'HC.dat', cab('Heat Capacity'), pd.DataFrame({
        'Comment': '', 'Time Stamp (sec)': np.arange(T.size) * 60., 'Sample Temp (Kelvin)': T,
        'Field (Oersted)': 0., 'Samp HC (J/mole-K)': C * (1 + 2e-3 * rng.standard_normal(T.size)),
        'Samp HC Err (J/mole-K)': 2e-3 * C, 'Sample Coupling (Percent)': 99.}))


tmp = tempfile.TemporaryDirectory()
os.chdir(tmp.name)

for name in ['*4_Hall*ipynb', '*2_VSM*ipynb', '*5_Thermo*ipynb', '*6_Comparacion*ipynb']:
    p = next(repo.glob(name))
    ns = ejecutar(p)
    with zipfile.ZipFile(ns['paquete']) as z:
        assert z.testzip() is None and len(z.namelist()) >= 5
    print(p.name, 'OK')

datos = Path(tmp.name) / 'datos'
datos.mkdir()
datos_sinteticos(datos)

ns = ejecutar(repo / 'PPMS_Colab0_Utils.ipynb', datos)
assert len(ns['df']) > 10
print('PPMS_Colab0_Utils.ipynb OK')

ejecutar(repo / 'PPMS_Colab1_Resistivity.ipynb', datos)
print('PPMS_Colab1_Resistivity.ipynb OK')

ns = ejecutar(repo / 'PPMS_Colab2_Magnetometry.ipynb', datos)
assert ns['meta_mh']['sample_mass_mg'] == 10.0 and abs(ns['meta_mh']['sample_mass_g'] - 0.01) < 1e-12
assert ns['mh']['units'] == 'emu/g'
Ms = ns['params_mh']['Ms']
assert abs(Ms - 0.2) / 0.2 < 0.02, f'Ms = {Ms} emu/g, se esperaba 0,2 (masa del encabezado en mg)'
print(f'PPMS_Colab2_Magnetometry.ipynb OK  (Ms = {Ms:.4f} emu/g con 10 mg)')

ns = ejecutar(repo / 'PPMS_Colab3_HeatCapacity.ipynb', datos)
assert ns['hc']['CpT'].notna().all()
# Cp = 5 mJ/mol·K² · T + 1,44e-4 J/mol·K⁴ · T³  →  θ_D = (12π⁴nR/5β)^(1/3) ≈ 238 K con n = 1
th1 = (12 * np.pi**4 * 8.314462 / (5 * 1.44e-4)) ** (1 / 3)
assert abs(ns['somm']['gamma'] - 5e-3) / 5e-3 < 0.05, ns['somm']['gamma']
assert abs(ns['somm']['thetaD'] - th1) / th1 < 0.02, ns['somm']['thetaD']
# Modelo de Debye: 3nR a alta T y βT³ a baja T
dc = ns['debye_Cp']
assert abs(dc(np.array([5000.]), 300, 2)[0] / (6 * 8.314462) - 1) < 1e-3
b = 12 * np.pi**4 * 8.314462 / (5 * 300**3)
assert abs(dc(np.array([3.]), 300, 1)[0] / (b * 27) - 1) < 1e-3
print(f'PPMS_Colab3_HeatCapacity.ipynb OK  (γ = 5,0 mJ/mol·K², θ_D = {th1:.0f} K; modelo de Debye en sus límites)')

ns = ejecutar(repo / 'PPMS_Colab3_HeatCapacity.ipynb', datos, cambios=[('N_ATOMS = None', 'N_ATOMS = 2')])
assert abs(ns['somm']['thetaD'] / th1 - 2 ** (1 / 3)) < 0.02
print('PPMS_Colab3_HeatCapacity.ipynb OK  (θ_D escala con N_ATOMS)')

# ── 3. Formato completo de MultiVu ───────────────────────────────────────────
import sys
sys.path.insert(0, str(repo))
import datos_multivu as dm
mv = Path(tmp.name) / 'multivu'
dm.escribir_todos(mv)
E = dm.ESPERADO
cerca = lambda a, b, tol: abs(a - b) <= tol * abs(b)

vsm = repo / 'PPMS_Colab2_VSM.ipynb'
for archivo, Hc, masa, Ms in [('VSM_MH_300K.dat', E['vsm_Hc_T'], E['vsm_masa_mg'], E['vsm_Ms_emu_g']),
                              ('MPMS3_MH_10K.dat', E['mpms_Hc_T'], E['mpms_masa_mg'], E['mpms_Ms_emu_g'])]:
    ns = ejecutar(vsm, cambios=[("RUTA = 'DEMO'", f"RUTA = r'{mv / archivo}'")])
    r = ns['resumen']
    assert cerca(r.semiancho_T.iloc[0], Hc, 0.05), (archivo, r.semiancho_T.iloc[0])
    assert cerca(ns['x'].M_emu_g.max(), Ms, 0.02), 'masa del encabezado no usada'
    print(f'{vsm.name} OK  ({archivo}: semiancho = {r.semiancho_T.iloc[0]*1e3:.1f} mT, masa {masa} mg)')
for archivo in ('VSM_MT_ZFC_FCW.dat', 'MPMS3_MT_ZFC_FCC.dat'):
    ns = ejecutar(vsm, cambios=[("RUTA = 'DEMO'", f"RUTA = r'{mv / archivo}'"), ("modo='MH'", "modo='MT'")])
    assert len(ns['resumen']) == 2, ns['resumen']
    print(f'{vsm.name} OK  ({archivo}: dos ramas)')

mag = repo / 'PPMS_Colab2_Magnetometry.ipynb'
for mh, mt, Hc, Ms, modo in [('MPMS3_MH_10K.dat', 'MPMS3_MT_ZFC_FCC.dat', E['mpms_Hc_T'], E['mpms_Ms_emu_g'], 'FCC'),
                             ('VSM_MH_300K.dat', 'VSM_MT_ZFC_FCW.dat', E['vsm_Hc_T'], E['vsm_Ms_emu_g'], 'FCW')]:
    ns = ejecutar(mag, cambios=[('/content/M_H.dat', str(mv / mh)), ('/content/M_T.dat', str(mv / mt))])
    p = ns['params_mh']
    assert ns['mh']['virgin'] and cerca(p['Hc'], Hc, 0.05), p['Hc']
    assert cerca(p['Ms'], Ms, 0.02), p['Ms']
    assert ns['mt']['FC_modo'] == modo and len(ns['mt']['ZFC']) == len(ns['mt']['FC'])
    print(f'{mag.name} OK  ({mh}: Hc = {p["Hc"]*1e3:.1f} mT, Ms = {p["Ms"]:.1f} emu/g; {mt}: {modo})')

ns = ejecutar(repo / 'PPMS_Colab4_Hall.ipynb', cambios=[
    ("RUTA = 'DEMO'", f"RUTA = r'{mv / 'ETO_Hall_10K.dat'}'"),
    ("transversal='Resistance Ch2 (Ohms)' if demo else None", "transversal='Resistance Ch2 (Ohms)'"),
    ("espesor_um=100. if demo else None", "espesor_um=0.5"),
    ("rho_xx_ohm_m=1e-4 if demo else None", "rho_xx_ohm_m=2e-5"),
    ("monobanda=demo", "monobanda=True")])
r = ns['resumen']
assert all(cerca(v, E['hall_n_cm3'], 0.01) for v in r['n_cm-3']), r['n_cm-3']
assert all(cerca(v, E['hall_mu_cm2_Vs'], 0.01) for v in r['movilidad_cm2_Vs'])
print(f'PPMS_Colab4_Hall.ipynb OK  (ETO_Hall_10K.dat: n = {r["n_cm-3"].mean():.3g} cm⁻³)')

ns = ejecutar(repo / 'PPMS_Colab1_Resistivity.ipynb', cambios=[
    ('/content/ETO.dat', str(mv / 'ETO_RT_sin_campo.dat')), ("FILE_IV = ''", f"FILE_IV = r'{mv / 'IV_simple.dat'}'")])
tiv = ns['tabla_IV']
R = tiv['R (Ω)']
assert len(tiv) == 4 and np.isnan(R.iloc[0]) and R.dropna().is_monotonic_decreasing, tiv
assert cerca(R.iloc[3], 2e4, 0.02), R      # R(300 K) = 20 kΩ en datos_multivu.iv_simple
print('PPMS_Colab1_Resistivity.ipynb OK  (campo sin registrar; 4 barridos I-V)')

for campo in (None, 20):
    ns = ejecutar(repo / 'PPMS_Colab3_HeatCapacity.ipynb', cambios=[
        ('/content/HC.dat', str(mv / 'HC_microJ_dos_campos.dat')), ('CAMPO_mT = None', f'CAMPO_mT = {campo}')])
    assert ns['meta']['cp_basis'] == 'g' and ns['CAMPO_SEL'] == (campo or 0) and len(ns['hc']) == 56
print('PPMS_Colab3_HeatCapacity.ipynb OK  (µJ/K → J/g·K; corridas a 0 y 20 mT separadas)')

ns = ejecutar(repo / 'PPMS_Colab6_Comparacion.ipynb', cambios=[
    ("RUTA = 'DEMO'", f"RUTA = [r'{mv / 'ETO_RT_sin_campo.dat'}', r'{mv / 'HC_microJ_dos_campos.dat'}', r'{mv / 'VSM_MT_ZFC_FCW.dat'}']")])
print('PPMS_Colab6_Comparacion.ipynb OK  (campo sin registrar y HC a dos campos)')

os.chdir(repo)
tmp.cleanup()
