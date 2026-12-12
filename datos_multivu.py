"""Archivos sintéticos con el formato completo de MultiVu (Quantum Design).

Reproducen lo que traen los archivos reales del PPMS: encabezado [Header] con
líneas INFO, columna Comment, filas de comentario sin datos, columnas vacías,
codificación latin-1 y fin de línea CRLF. Los valores físicos son conocidos, así
que verificar.py puede comprobar que los cuadernos los recuperan.

Uso:  python datos_multivu.py carpeta/      (escribe los archivos en la carpeta)
"""
from pathlib import Path
import sys
import numpy as np

T0 = 3933394000.0
ESPERADO = dict(
    vsm_masa_mg=2.15, vsm_Ms_emu_g=85.0, vsm_Hc_T=0.015,
    mpms_masa_mg=5.3, mpms_Ms_emu_g=50.0, mpms_Hc_T=0.030,
    hall_n_cm3=5e18, hall_mu_cm2_Vs=624.2,
    hc_masa_mg=5.2, hc_campos_mT=(0, 20),
)


def _escribir(ruta, cab, cols, filas):
    out = [cab.strip('\n'), '[Data]', ','.join(cols)]
    for f in filas:
        out.append(','.join('' if v is None or (isinstance(v, float) and np.isnan(v))
                            else (f'{v:.10g}' if isinstance(v, float) else str(v))
                            for v in (f.get(c) for c in cols)))
    Path(ruta).write_bytes(('\r\n'.join(out) + '\r\n').encode('latin-1'))


# ── VSM del PPMS ──────────────────────────────────────────────────────────────
VSM_COLS = ['Comment', 'Time Stamp (sec)', 'Temperature (K)', 'Magnetic Field (Oe)', 'Moment (emu)',
    'M. Std. Err. (emu)', 'Transport Action', 'Averaging Time (sec)', 'Frequency (Hz)',
    'Peak Amplitude (mm)', 'Center Position (mm)', 'Coil Signal (mV)', 'Coil Range (mV)',
    "Coil Signal' (mV)", 'Coil Signal" (mV)', 'Range', 'Min. Temperature (K)', 'Max. Temperature (K)',
    'Min. Field (Oe)', 'Max. Field (Oe)', 'Mass (grams)', 'Motor Lag (deg)', 'Pressure (Torr)',
    'Measure Status']


def _cab_vsm(titulo, masa_mg):
    return f"""[Header]
;Copyright 2010, Quantum Design, Inc. All rights reserved.
FILEOPENTIME, {T0:.0f}, 8/22/2024, 10:15 AM
BYAPP, VSM, 1.5.6 Build 0
INFO, VSM, 1.5.6 Build 0, APPNAME
TITLE, {titulo}
INFO, Magnetita sintética, SAMPLE_MATERIAL
INFO, {masa_mg}, SAMPLE_MASS
INFO, , SAMPLE_VOLUME
INFO, , SAMPLE_MOLECULAR_WEIGHT
INFO, Prueba PPMS-UNAL, SAMPLE_COMMENT
DATATYPE, COMMENT,1
DATATYPE, TIME,2
FIELDGROUP, VSM, 2,3,4,5,6,7,8
STARTUPAXIS, X, 4
STARTUPAXIS, Y1, 5
"""


def _fila_vsm(rng, t, T, H, m, masa_mg):
    return {'Time Stamp (sec)': T0 + t, 'Temperature (K)': T, 'Magnetic Field (Oe)': H,
            'Moment (emu)': m, 'M. Std. Err. (emu)': abs(2e-7 + 1e-3 * abs(m) * rng.random()),
            'Transport Action': 1, 'Averaging Time (sec)': 1.0, 'Frequency (Hz)': 40.0,
            'Peak Amplitude (mm)': 2.0, 'Center Position (mm)': 35.1, 'Coil Signal (mV)': m * 1e3,
            'Coil Range (mV)': 10.0, 'Range': 2, 'Min. Temperature (K)': T - 0.02,
            'Max. Temperature (K)': T + 0.02, 'Min. Field (Oe)': H - 0.3, 'Max. Field (Oe)': H + 0.3,
            'Mass (grams)': masa_mg / 1000, 'Motor Lag (deg)': 0.4, 'Pressure (Torr)': 6.1,
            'Measure Status': 1}


def _ciclo(Hmax, n):
    """Curva virgen 0 → +Hmax, luego +Hmax → −Hmax → +Hmax (en Oe)."""
    H = np.r_[np.linspace(0, Hmax, n), np.linspace(Hmax, -Hmax, 2*n - 1)[1:], np.linspace(-Hmax, Hmax, 2*n - 1)[1:]]
    rama = np.r_[np.zeros(n), np.ones(2*n - 2), 2 * np.ones(2*n - 2)]
    return H, rama


def vsm(carpeta, rng):
    masa = ESPERADO['vsm_masa_mg']; Ms = ESPERADO['vsm_Ms_emu_g'] * masa * 1e-3; Hc = 150.
    H, rama = _ciclo(90000, 91)
    filas = []
    for i, (h, r) in enumerate(zip(H, rama)):
        if i == 1:
            filas.append({'Comment': 'Centrado automático', 'Time Stamp (sec)': T0 + 5})
        m = Ms * np.tanh((h + (0 if r == 0 else (Hc if r == 1 else -Hc))) / 2500) - 2e-9 * h
        filas.append(_fila_vsm(rng, 10*i, 300 + 0.01*rng.standard_normal(),
                               h + 0.2*rng.standard_normal(), m + 3e-6*rng.standard_normal(), masa))
    _escribir(Path(carpeta) / 'VSM_MH_300K.dat', _cab_vsm('M(H) 300 K', masa), VSM_COLS, filas)

    # ZFC y luego FC, ambas al calentar (FCW), a 10 mT
    T = np.linspace(5, 350, 139); TB = 160.
    fc = 4.6e-3 * masa * np.where(T < TB, 1 - 0.25*(T/TB)**2, 0.75*TB/T)
    zfc = np.where(T < TB, fc * (T/TB)**1.5, fc)
    filas = [_fila_vsm(rng, 30*i, t, 100 + 0.1*rng.standard_normal(), zfc[i] + 2e-6*rng.standard_normal(), masa)
             for i, t in enumerate(T)]
    filas.append({'Comment': 'FC: enfriado en 10 mT', 'Time Stamp (sec)': T0 + 5000})
    filas += [_fila_vsm(rng, 6000 + 30*i, t, 100 + 0.1*rng.standard_normal(), fc[i] + 2e-6*rng.standard_normal(), masa)
              for i, t in enumerate(T)]
    _escribir(Path(carpeta) / 'VSM_MT_ZFC_FCW.dat', _cab_vsm('ZFC-FC 10 mT', masa), VSM_COLS, filas)


# ── MPMS3 en modo DC (la columna Moment (emu) queda vacía) ───────────────────
MPMS_COLS = ['Comment', 'Time Stamp (sec)', 'Temperature (K)', 'Magnetic Field (Oe)', 'Moment (emu)',
    'M. Std. Err. (emu)', 'Transport Action', 'Averaging Time (sec)', 'Frequency (Hz)',
    'Peak Amplitude (mm)', 'Center Position (mm)', "Lockin Signal' (V)", 'Lockin Signal" (V)', 'Range',
    'Min. Temperature (K)', 'Max. Temperature (K)', 'Min. Field (Oe)', 'Max. Field (Oe)', 'Mass (grams)',
    'Motor Lag (deg)', 'Pressure (Torr)', 'Measure Status', 'Measure Count', 'Measurement Number',
    'SQUID Status (code)', 'Motor Status (code)', 'Measure Status (code)', 'Temp. Status (code)',
    'Field Status (code)', 'Chamber Status (code)', 'Chamber Temp (K)', 'Average Temp (K)',
    'DC Moment Fixed Ctr (emu)', 'DC Moment Err Fixed Ctr (emu)', 'DC Moment Free Ctr (emu)',
    'DC Moment Err Free Ctr (emu)', 'DC Fixed Fit', 'DC Free Fit', 'DC Calculated Center (mm)',
    'DC Scan Length (mm)', 'DC Scan Time (s)', 'DC Number of Points', 'DC Squid Drift', 'DC Min V (V)',
    'DC Max V (V)', 'DC Scans per Measure']


def _cab_mpms(titulo, masa_mg):
    return f"""[Header]
;Copyright 2011, Quantum Design, Inc. All rights reserved.
FILEOPENTIME,5,8/23/2024,9:02 AM
BYAPP, MPMS3, 1.1.13 Build 0
INFO, MPMS3, 1.1.13 Build 0, APPNAME
TITLE,{titulo}
INFO,Ferrita sintética,SAMPLE_MATERIAL
INFO,{masa_mg},SAMPLE_MASS
INFO,,SAMPLE_VOLUME
INFO,,SAMPLE_MOLECULAR_WEIGHT
INFO,Prueba PPMS-UNAL,SAMPLE_COMMENT
INFO,Quartz,SAMPLE_HOLDER
DATATYPE,COMMENT,1
DATATYPE,TIME,2
STARTUPAXIS,X,4
STARTUPAXIS,Y1,33
"""


def _fila_mpms(t, T, H, m, masa_mg):
    return {'Time Stamp (sec)': T0 + t, 'Temperature (K)': T, 'Magnetic Field (Oe)': H,
            'Transport Action': 1, 'Averaging Time (sec)': 0., 'Range': 1,
            'Min. Temperature (K)': T - 0.01, 'Max. Temperature (K)': T + 0.01,
            'Min. Field (Oe)': H - 0.1, 'Max. Field (Oe)': H + 0.1, 'Mass (grams)': masa_mg / 1000,
            'Pressure (Torr)': 7.2, 'Measure Status': 1, 'Measure Count': 1, 'Measurement Number': 1,
            'SQUID Status (code)': 0, 'Motor Status (code)': 0, 'Measure Status (code)': 0,
            'Temp. Status (code)': 1, 'Field Status (code)': 4, 'Chamber Status (code)': 2,
            'Chamber Temp (K)': T, 'Average Temp (K)': T, 'DC Moment Fixed Ctr (emu)': m,
            'DC Moment Err Fixed Ctr (emu)': abs(m)*2e-3 + 1e-8, 'DC Moment Free Ctr (emu)': m*1.002,
            'DC Moment Err Free Ctr (emu)': abs(m)*3e-3 + 1e-8, 'DC Fixed Fit': 0.998, 'DC Free Fit': 0.999,
            'DC Calculated Center (mm)': 0.05, 'DC Scan Length (mm)': 30., 'DC Scan Time (s)': 4.,
            'DC Number of Points': 400, 'DC Squid Drift': 1e-5, 'DC Min V (V)': -m*50,
            'DC Max V (V)': m*50, 'DC Scans per Measure': 1}


def mpms3(carpeta, rng):
    masa = ESPERADO['mpms_masa_mg']; Ms = ESPERADO['mpms_Ms_emu_g'] * masa * 1e-3; Hc = 300.
    H, rama = _ciclo(70000, 71)
    filas = [_fila_mpms(8*i, 10 + 0.005*rng.standard_normal(), h,
                        Ms*np.tanh((h + (0 if r == 0 else (Hc if r == 1 else -Hc))) / 4000)
                        + 5e-9*h + 1e-6*rng.standard_normal(), masa)
             for i, (h, r) in enumerate(zip(H, rama))]
    _escribir(Path(carpeta) / 'MPMS3_MH_10K.dat', _cab_mpms('M(H) 10 K', masa), MPMS_COLS, filas)

    # ZFC al calentar y FC al enfriar (FCC), a 10 mT; paramagneto de Curie sobre T_B
    TB = 90.; T = np.linspace(2, 300, 150)
    fc = 2e-3 * masa * np.where(T < TB, 1 - 0.2*(T/TB)**2, 0.8*TB/T)
    zfc = np.where(T < TB, fc*(T/TB)**2, fc)
    filas = [_fila_mpms(20*i, t, 100., zfc[i] + 1e-7*rng.standard_normal(), masa) for i, t in enumerate(T)]
    filas += [_fila_mpms(4000 + 20*i, t, 100., fc[::-1][i] + 1e-7*rng.standard_normal(), masa)
              for i, t in enumerate(T[::-1])]
    _escribir(Path(carpeta) / 'MPMS3_MT_ZFC_FCC.dat', _cab_mpms('ZFC-FC 10 mT', masa), MPMS_COLS, filas)


# ── ETO: Hall (canal 2) y resistencia sin campo registrado (canal 1) ─────────
CAB_ETO = """[Header]
;Copyright 2015, Quantum Design, Inc. All rights reserved.
FILEOPENTIME, 0.0, ,9/2/2024 3:10:05 PM
BYAPP, Electrical Transport Option, Release 1.2.0 Build 0
INFO, APPNAME, ETOption, Release 1.2.0 Build 0
TITLE, Electrical Transport Option (CAN)
STARTUPAXIS, X, 2, LINEAR, AUTO
STARTUPAXIS, Y1, 7, LINEAR, AUTO
STARTUPAXIS, Y2, 9, LINEAR, AUTO
STARTUPAXIS, Y3, 27, LINEAR, AUTO
STARTUPAXIS, Y4, 29, LINEAR, AUTO
TIMEMODE, SECONDS, RELATIVE
PLOT_APPEARANCE, ALL, HORZ_GRID_ON, VERT_GRID_ON,,AUTO_LINES
RECORDS, ALL_RECORDS
DATATYPE, COMMENT, 1
"""

ETO_COLS = [
    'Comment', 'Time Stamp (s)', 'Temperature (K)', 'Field (Oe)', 'Sample Position (deg)',
    'Chamber Pressure (Torr)', 'Resistance Ch1 (Ohms)', 'Resistance Std. Dev. Ch1 (Ohms)',
    'Phase Angle Ch1 (deg)', 'I-V Current Ch1 (mA)', 'I-V Voltage Ch1 (V)',
    'Frequency Ch1 (Hz)', 'Averaging Time Ch1 (s)', 'AC Current Ch1 (mA)',
    'DC Current Ch1 (mA)', 'Voltage Ampl Ch1 (V)', 'In Phase Voltage Ampl Ch1 (V)',
    'Quadrature Voltage Ch1 (V)', 'AC Voltage Ch1 (V)', 'DC Voltage Ch1 (V)',
    'Current Ampl Ch1 (mA)', 'In Phase Current Ch1 (mA)', 'Quadrature Current Ch1 (mA)',
    'Gain Ch1', '2nd Harmonic Ch1 (dB)', '3rd Harmonic Ch1 (dB)', 'Resistance Ch2 (Ohms)',
    'Resistance Std. Dev. Ch2 (Ohms)', 'Phase Angle Ch2 (deg)', 'I-V Current Ch2 (mA)',
    'I-V Voltage Ch2 (V)', 'Frequency Ch2 (Hz)', 'Averaging Time Ch2 (s)',
    'AC Current Ch2 (mA)', 'DC Current Ch2 (mA)', 'Voltage Ampl Ch2 (V)',
    'In Phase Voltage Ampl Ch2 (V)', 'Quadrature Voltage Ch2 (V)', 'AC Voltage Ch2 (V)',
    'DC Voltage Ch2 (V)', 'Current Ampl Ch2 (mA)', 'In Phase Current Ch2 (mA)',
    'Quadrature Current Ch2 (mA)', 'Gain Ch2', '2nd Harmonic Ch2 (dB)',
    '3rd Harmonic Ch2 (dB)', 'ETO Status Code', 'ETO Measurement Mode',
    'Temperature Status (code)', 'Field Status (code)', 'Chamber Status (code)',
    'ETO Channel 1', 'ETO Channel 2', 'ETO Channel 3', 'ETO Channel 4', 'ETO Channel 5',
    'ETO Channel 6', 'ETO Channel 7', 'ETO Channel 8', 'ETO Channel 9', 'ETO Channel 10',
    'ETO Channel 11', 'ETO Channel 12', 'ETO Channel 13', 'ETO Channel 14', 'ETO Channel 15',
    'ETO Channel 16']


def _fila_eto(t, T, B_T, **canales):
    f = {'Time Stamp (s)': T0 + t, 'Temperature (K)': T, 'Field (Oe)': B_T * 1e4 if B_T is not None else 'NaN',
         'Sample Position (deg)': 0, 'Chamber Pressure (Torr)': 5.9, 'ETO Status Code': 33983360,
         'ETO Measurement Mode': 0, 'Temperature Status (code)': 1, 'Field Status (code)': 4,
         'Chamber Status (code)': 1}
    for ch, R in canales.items():
        f.update({f'Resistance {ch} (Ohms)': R, f'Resistance Std. Dev. {ch} (Ohms)': abs(R)*1e-4 + 1e-4,
                  f'Phase Angle {ch} (deg)': 0.02, f'Frequency {ch} (Hz)': 18.31055,
                  f'Averaging Time {ch} (s)': 4.58752, f'AC Current {ch} (mA)': 0.1, f'DC Current {ch} (mA)': 0})
    return f


def eto(carpeta, rng):
    # Película de 0,5 µm con n = 5e24 m⁻³ (huecos), ρxx = 2e-5 Ω·m y magnetorresistencia parabólica
    n, t, e, rho, L = 5e24, 0.5e-6, 1.602176634e-19, 2e-5, 4.0
    B = np.r_[np.linspace(0, 9, 46), np.linspace(9, -9, 91)[1:], np.linspace(-9, 9, 91)[1:]]
    filas = []
    for k, b in enumerate(B):
        Rxx = rho*L/t * (1 + 0.004*b**2) * (1 + 2e-4*rng.standard_normal())
        Rxy = b/(n*e*t) + 0.03*Rxx/(rho*L/t) + 5e-4*rng.standard_normal()   # desalineación de contactos
        filas.append(_fila_eto(20*k, 10 + 0.003*rng.standard_normal(), b, Ch1=Rxx, Ch2=Rxy))
    _escribir(Path(carpeta) / 'ETO_Hall_10K.dat', CAB_ETO, ETO_COLS, filas)

    # R(T) metálica sin campo registrado (Field = NaN en todas las filas, como en archivos reales)
    T = np.linspace(390, 5, 128)
    R = 0.38 + 2.5e-3*T + 1e-9*T**4
    filas = [_fila_eto(200*k, tt, None, Ch1=r*(1 + 1e-4*rng.standard_normal())) for k, (tt, r) in enumerate(zip(T, R))]
    _escribir(Path(carpeta) / 'ETO_RT_sin_campo.dat', CAB_ETO, ETO_COLS, filas)


def iv_simple(carpeta, rng):
    """Exportación simplificada de MultiVu: separada por espacios, encabezados entre comillas, sin [Data]."""
    lineas = ['"Temperature (K)" "Field (Oe)" "I-V Current Ch1 (mA)" "I-V Voltage Ch1 (V)" "AC Current Ch1 (mA)"']
    I = np.r_[np.linspace(0, 0.1, 51), np.linspace(0.1, -0.1, 101)[1:], np.linspace(-0.1, 0, 51)[1:]]
    for T in (10., 100., 200., 300.):
        R = 2e4 * np.exp(300/T - 1)            # semiconductor: R crece al enfriar
        V = np.clip(I*1e-3*R*(1 + 0.05*(I/0.1)**2), -4.496, 4.496) + 1e-5*rng.standard_normal(I.size)
        lineas += [f'{T + 0.001*rng.standard_normal():.6f} {-0.18:.5f} {i:.7g} {v:.7g} 0' for i, v in zip(I, V)]
    Path(carpeta, 'IV_simple.dat').write_text('\n'.join(lineas) + '\n', encoding='latin-1')


def hc_microJ(carpeta, rng):
    """Capacidad calorífica en µJ/K sin peso molecular, con corridas a 0 mT y 20 mT."""
    cols = ['Time Stamp (Seconds)', 'Comment ()', 'System Status (Code)', 'Puck Temp (Kelvin)',
            'System Temp (Kelvin)', 'Field (Oersted)', 'Pressure (Torr)', 'Sample Temp (Kelvin)',
            'Temp Rise (Kelvin)', 'Samp HC (µJ/K)', 'Samp HC Err (µJ/K)', 'Addenda HC (µJ/K)',
            'Addenda HC Err (µJ/K)', 'Total HC (µJ/K)', 'Total HC Err (µJ/K)', 'Fit Deviation (ChiSquare)',
            'Time Const tau1 (seconds)', 'Time Const tau2 (seconds)', 'Sample Coupling (Percent)',
            'Debye Temp (Kelvin)', 'Debye Temp Err (Kelvin)', 'Cal Correction (Factor)', 'Therm Resist (Ohms)',
            'Htr Resist (Ohms)', 'Puck Resist (Ohms)', 'Wire Cond (W/K)', 'Meas Time (seconds)',
            'Temp Squared (K^2)', 'Samp HC/Temp (µJ/K/K)', 'Addenda Offset HC (µJ/K)']
    masa = ESPERADO['hc_masa_mg']
    cab = f"""[Header]
TITLE,HC sintética
BYAPP,HeatCapacity,3.9.11,1.7
INFO,{masa},MASS:Sample Mass (mg)
INFO,0.1,MASSERR:Sample Mass Error (mg)
INFO,,MOLWGHT:Formula Weight (g/mole)
INFO,,ATOMS:Atoms per Formula Unit
INFO,PPMS Heat Capacity Option 3.9.11 Build 2,APPNAME
"""
    T = np.r_[np.linspace(300, 50, 26), np.geomspace(45, 2, 30)]
    Cp_g = 0.45 * (T/280)**3 / (1 + (T/280)**3) * 4 / (1 + 3*(T/280)**3) + 1.5e-3*T   # J/g·K
    filas = []
    for H in (0., 200.):
        for k, t in enumerate(T if H == 0 else T[::-1]):
            c = np.interp(t, T[::-1], Cp_g[::-1]) * masa * 1e-3 * 1e6 * (1 + 3e-3*rng.standard_normal())
            filas.append({'Time Stamp (Seconds)': T0 + 300*k, 'Field (Oersted)': H + 0.2*rng.standard_normal(),
                          'Sample Temp (Kelvin)': t, 'Samp HC (µJ/K)': c, 'Samp HC Err (µJ/K)': 3e-3*c,
                          'Addenda HC (µJ/K)': 0.8*c, 'Total HC (µJ/K)': 1.8*c, 'Fit Deviation (ChiSquare)': 1.2,
                          'Sample Coupling (Percent)': 99.0, 'Temp Squared (K^2)': t*t,
                          'Samp HC/Temp (µJ/K/K)': c/t, 'System Status (Code)': 0})
        filas.append({'Comment ()': 'Cambio de campo'})
    _escribir(Path(carpeta) / 'HC_microJ_dos_campos.dat', cab, cols, filas)


def escribir_todos(carpeta, semilla=42):
    carpeta = Path(carpeta); carpeta.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(semilla)
    for f in (vsm, mpms3, eto, iv_simple, hc_microJ):
        f(carpeta, rng)
    return sorted(p.name for p in carpeta.iterdir())


if __name__ == '__main__':
    print(escribir_todos(sys.argv[1] if len(sys.argv) > 1 else 'datos_sinteticos'))
