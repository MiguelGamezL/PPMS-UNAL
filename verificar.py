"""Pruebas sintéticas de los cuadernos.

1. Hall, VSM, termopotencia y comparación multimódulo: modo DEMO y ZIP exportado.
2. Cuadernos anteriores (utilidades, resistividad, MPMS3 y capacidad calorífica):
   archivos sintéticos con valores conocidos, incluida la normalización por masa.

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


def ejecutar(p, datos=None):
    """Ejecuta las celdas de código de un cuaderno y devuelve su espacio de nombres."""
    ns = {'__name__': '__main__'}
    for i, c in enumerate(json.loads(p.read_text(encoding='utf8'))['cells']):
        if c['cell_type'] != 'code':
            continue
        src = ''.join(c['source'])
        src = '\n'.join(l for l in src.splitlines() if not l.lstrip().startswith(('!', '%')))
        if datos is not None:
            src = src.replace('/content/', str(datos) + '/')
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
print('PPMS_Colab3_HeatCapacity.ipynb OK')

os.chdir(repo)
tmp.cleanup()
