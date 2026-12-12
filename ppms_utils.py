"""
ppms_utils.py
=============
Módulo de utilidades compartidas para la suite de análisis PPMS.
Quantum Design — Physical Property Measurement System

Uso en Google Colab:
--------------------
    from google.colab import drive
    drive.mount('/content/drive')

    import sys
    sys.path.append('/content/drive/MyDrive/COLABS_ANALISIS/')
    from ppms_utils import *

Contenido:
----------
- parse_ppms_dat()       : Parser universal de archivos .dat
- load_ppms_file()       : Carga con soporte Drive / upload / local
- load_multiple_files()  : Carga múltiple para comparación
- detect_module()        : Detección automática del módulo PPMS
- clean_data()           : Limpieza y preprocesamiento
- get_column()           : Búsqueda flexible de columnas
- smooth_data()          : Suavizado Savitzky-Golay / spline
- normalize()            : Normalización de arrays
- set_ppms_style()       : Estilo visual para matplotlib
- quick_plot()           : Gráfico rápido de dos columnas
- compare_plot()         : Superposición de múltiples muestras
- save_figure()          : Guardar figuras PNG/PDF/SVG
- export_data()          : Exportar datos a CSV/Excel
- download_file()        : Descargar archivo desde Colab
- SAMPLE_COLORS          : Paleta de colores estándar
"""

# ── Imports ───────────────────────────────────────────────────────────────────
import os
import re
import warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
from scipy.interpolate import UnivariateSpline
from scipy.signal import savgol_filter

try:
    from lmfit import Model, Parameters
    LMFIT_AVAILABLE = True
except ImportError:
    LMFIT_AVAILABLE = False

try:
    import plotly.graph_objects as go
    import plotly.express as px
    from plotly.subplots import make_subplots
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False

warnings.filterwarnings('ignore')

# ── Estilo visual ─────────────────────────────────────────────────────────────
PPMS_STYLE = {
    'figure.figsize'      : (8, 5),
    'figure.dpi'          : 120,
    'axes.linewidth'      : 1.2,
    'axes.labelsize'      : 13,
    'axes.titlesize'      : 13,
    'xtick.labelsize'     : 11,
    'ytick.labelsize'     : 11,
    'xtick.direction'     : 'in',
    'ytick.direction'     : 'in',
    'xtick.top'           : True,
    'ytick.right'         : True,
    'xtick.minor.visible' : True,
    'ytick.minor.visible' : True,
    'legend.fontsize'     : 10,
    'legend.framealpha'   : 0.85,
    'lines.linewidth'     : 1.8,
    'lines.markersize'    : 5,
    'font.family'         : 'serif',
}

SAMPLE_COLORS = [
    '#1f77b4', '#d62728', '#2ca02c', '#ff7f0e',
    '#9467bd', '#8c564b', '#e377c2', '#7f7f7f'
]


def set_ppms_style():
    """Aplica el estilo visual estándar de la suite PPMS."""
    plt.rcParams.update(PPMS_STYLE)


set_ppms_style()


# ── Parser universal ──────────────────────────────────────────────────────────
def parse_ppms_dat(filepath, encoding='latin-1', verbose=True):
    """
    Parser universal para archivos .dat de Quantum Design PPMS.

    Parámetros
    ----------
    filepath : str o Path
    encoding : str  (por defecto 'latin-1')
    verbose  : bool

    Retorna
    -------
    metadata : dict
    df       : pd.DataFrame
    """
    filepath = Path(filepath)
    if not filepath.exists():
        raise FileNotFoundError(f'Archivo no encontrado: {filepath}')

    with open(filepath, 'rb') as f:
        raw = f.read()
    text = raw.decode(encoding, errors='replace')
    lines = text.splitlines()

    metadata = {
        'filename' : filepath.name,
        'filepath' : str(filepath),
        'info'     : {},
        'raw_header': []
    }

    col_line   = None
    data_start = None

    for i, line in enumerate(lines):
        s = line.strip()

        # Saltar líneas de comentario con ;
        if s.startswith(';'):
            metadata['raw_header'].append(s)
            continue

        if s == '[Header]':
            continue

        if s == '[Data]':
            col_line   = i + 1
            data_start = i + 2
            break

        if not s:
            continue

        metadata['raw_header'].append(s)
        parts = s.split(',', 2)
        tag   = parts[0].strip().upper()

        if tag == 'TITLE' and len(parts) > 1:
            metadata['title'] = parts[1].strip()

        elif tag == 'BYAPP' and len(parts) > 1:
            metadata['module']  = parts[1].strip()
            metadata['version'] = parts[2].strip() if len(parts) > 2 else ''

        elif tag == 'FILEOPENTIME' and len(parts) > 2:
            # formato: FILEOPENTIME, 0.0, , fecha
            sub = s.split(',')
            metadata['date'] = sub[3].strip() if len(sub) > 3 else ''

        elif tag == 'INFO' and len(parts) >= 3:
            value    = parts[1].strip()
            key_desc = parts[2].strip()
            if ':' in key_desc:
                key, desc = key_desc.split(':', 1)
            else:
                key  = key_desc
                desc = ''
            metadata['info'][key.strip()] = {
                'value'      : value if value else None,
                'description': desc.strip()
            }

    if col_line is None or col_line >= len(lines):
        raise ValueError('No se encontró la sección [Data] en el archivo.')

    # Columnas
    col_names = [c.strip() for c in lines[col_line].split(',')]
    metadata['columns']   = col_names
    metadata['n_columns'] = len(col_names)

    col_short, col_units = [], []
    for col in col_names:
        m = re.match(r'^(.+?)\s*\((.+?)\)\s*$', col)
        if m:
            col_short.append(m.group(1).strip())
            col_units.append(m.group(2).strip())
        else:
            col_short.append(col)
            col_units.append('')
    metadata['col_short'] = col_short
    metadata['col_units'] = col_units

    # Datos
    n_cols = len(col_names)
    parsed_rows = []
    for line in lines[data_start:]:
        s = line.strip()
        if not s:
            continue
        # En MultiVu la 1.ª columna es "Comment" y casi siempre va vacía: la fila
        # es de datos si algún campo después del primero es numérico.
        es_dato = False
        for v in s.split(',')[1:]:
            try:
                float(v)
                es_dato = True
                break
            except ValueError:
                pass
        if not es_dato:
            metadata.setdefault('comments', []).append(s)
            continue

        cells = s.split(',')
        if len(cells) < n_cols:
            cells += [''] * (n_cols - len(cells))
        else:
            cells = cells[:n_cols]

        row = []
        for val in cells:
            v = val.strip()
            if v in ('', 'nan', 'NaN'):
                row.append(np.nan)
            else:
                try:
                    row.append(float(v))
                except ValueError:
                    row.append(np.nan)
        parsed_rows.append(row)

    df = pd.DataFrame(parsed_rows, columns=col_names)
    metadata['n_rows'] = len(df)

    if verbose:
        print('=' * 60)
        print(f'📄 Archivo : {metadata["filename"]}')
        print(f'🔬 Módulo  : {metadata.get("module", "N/A")}')
        print(f'📝 Título  : {metadata.get("title", "N/A")}')
        if metadata.get('date'):
            print(f'📅 Fecha   : {metadata["date"]}')
        print(f'📊 Datos   : {metadata["n_rows"]} filas × {metadata["n_columns"]} columnas')
        if 'MASS' in metadata['info']:
            m = metadata['info']['MASS']
            print(f'⚖️  Masa    : {m["value"]} mg')
        print('-' * 60)
        print('📋 Columnas disponibles:')
        for i, (name, unit) in enumerate(zip(col_short, col_units)):
            unit_str = f'[{unit}]' if unit else ''
            print(f'   {i:2d}. {name} {unit_str}')
        print('=' * 60)

    return metadata, df


# ── Carga de archivos ─────────────────────────────────────────────────────────
def mount_drive(drive_folder=None):
    """
    Monta Google Drive en Colab.

    Parámetros
    ----------
    drive_folder : str, opcional — subcarpeta dentro de MyDrive

    Retorna
    -------
    str : ruta base de trabajo
    """
    try:
        from google.colab import drive
        drive.mount('/content/drive')
        base = '/content/drive/MyDrive'
        if drive_folder:
            base = os.path.join(base, drive_folder)
            os.makedirs(base, exist_ok=True)
        print(f'✅ Drive montado. Ruta base: {base}')
        return base
    except ImportError:
        print('⚠️  No estás en Google Colab. Usando directorio actual.')
        return os.getcwd()


def upload_files():
    """
    Sube archivos directamente en Google Colab.

    Retorna
    -------
    list : rutas de los archivos subidos
    """
    try:
        from google.colab import files
        uploaded = files.upload()
        paths = list(uploaded.keys())
        print(f'✅ {len(paths)} archivo(s) subido(s):')
        for p in paths:
            print(f'   📄 {p}')
        return paths
    except ImportError:
        print('⚠️  No estás en Google Colab.')
        return []


def load_ppms_file(filepath=None, from_drive=False, drive_folder=None, verbose=True):
    """
    Función de carga integrada: soporta path directo, Drive o upload.

    Parámetros
    ----------
    filepath     : str, opcional
    from_drive   : bool
    drive_folder : str, opcional
    verbose      : bool

    Retorna
    -------
    metadata, df
    """
    if from_drive:
        base = mount_drive(drive_folder)
        if filepath is None:
            dat_files = (list(Path(base).glob('**/*.dat')) +
                         list(Path(base).glob('**/*.Dat')))
            if not dat_files:
                print(f'⚠️  No se encontraron archivos .dat en {base}')
                return None, None
            print(f'📁 Archivos .dat encontrados:')
            for i, f in enumerate(dat_files):
                print(f'   [{i}] {f.name}')
            idx      = int(input('Selecciona el índice del archivo: '))
            filepath = str(dat_files[idx])
        else:
            filepath = os.path.join(base, filepath)

    elif filepath is None:
        paths = upload_files()
        if not paths:
            return None, None
        filepath = paths[0]

    return parse_ppms_dat(filepath, verbose=verbose)


def load_multiple_files(filepaths, verbose=False):
    """
    Carga múltiples archivos .dat para comparación entre muestras.

    Parámetros
    ----------
    filepaths : list of str
    verbose   : bool

    Retorna
    -------
    list of (metadata, df) tuples
    """
    results = []
    for fp in filepaths:
        try:
            meta, df = parse_ppms_dat(fp, verbose=verbose)
            results.append((meta, df))
            if not verbose:
                print(f'✅ Cargado: {Path(fp).name}  ({len(df)} puntos)')
        except Exception as e:
            print(f'❌ Error cargando {fp}: {e}')
    print(f'\n📦 Total: {len(results)} archivo(s) cargados')
    return results


# ── Detección de módulo ───────────────────────────────────────────────────────
MODULE_MAP = {
    'heatcapacity'  : 'Heat Capacity (HC)',
    'resistivity'   : 'Resistivity / Electrical Transport',
    'electrical transport' : 'Resistivity / Electrical Transport (ETO)',
    'etoption'      : 'Resistivity / Electrical Transport (ETO)',
    'acms'          : 'Magnetometry (ACMS)',
    'vsm'           : 'Magnetometry (VSM)',
    'dc magnetiz'   : 'Magnetometry (DC)',
    'hall'          : 'Hall Effect',
    'thermoelectric': 'Thermal Transport (TTO)',
    'tto'           : 'Thermal Transport (TTO)',
    'transport'     : 'Electrical Transport',
}


def detect_module(metadata):
    """
    Detecta el módulo PPMS a partir del metadata del archivo.

    Parámetros
    ----------
    metadata : dict — salida de parse_ppms_dat

    Retorna
    -------
    str : nombre del módulo detectado
    """
    module_raw = metadata.get('module', '').lower()
    appname    = ''
    info       = metadata.get('info', {})
    if 'APPNAME' in info:
        appname = str(info['APPNAME'].get('value', '') or '').lower()
    if 'APPNAME' in info and isinstance(info['APPNAME'], str):
        appname = info['APPNAME'].lower()

    search_str = module_raw + ' ' + appname

    for key, name in MODULE_MAP.items():
        if key in search_str:
            return name

    # Fallback por columnas
    cols = ' '.join(metadata.get('col_short', [])).lower()
    if 'samp hc' in cols or 'heat capacity' in cols:
        return 'Heat Capacity (HC)'
    if 'moment' in cols or 'magnetiz' in cols:
        return 'Magnetometry'
    if 'seebeck' in cols or 'thermal conduct' in cols:
        return 'Thermal Transport (TTO)'
    if 'resistance' in cols or 'resistivity' in cols:
        return 'Resistivity / ETO'
    if 'hall' in cols:
        return 'Hall Effect'

    return 'Unknown'


# ── Limpieza y preprocesamiento ───────────────────────────────────────────────
def clean_data(df, drop_nan_cols_threshold=0.95, verbose=True):
    """
    Limpieza básica del DataFrame del PPMS.

    Parámetros
    ----------
    df                        : pd.DataFrame
    drop_nan_cols_threshold   : float (default 0.95)
    verbose                   : bool

    Retorna
    -------
    pd.DataFrame
    """
    df_clean   = df.copy()
    n_orig     = len(df_clean)
    n_cols_orig = len(df_clean.columns)

    nan_frac     = df_clean.isna().mean()
    cols_to_drop = nan_frac[nan_frac > drop_nan_cols_threshold].index.tolist()
    df_clean     = df_clean.drop(columns=cols_to_drop)
    df_clean     = df_clean.dropna(how='all')

    temp_cols = [c for c in df_clean.columns
                 if 'Sample Temp' in c or 'System Temp' in c or 'Temperature' in c]
    if temp_cols:
        df_clean = df_clean.sort_values(temp_cols[0]).reset_index(drop=True)

    if verbose:
        print(f'🧹 Limpieza completada:')
        print(f'   Filas   : {n_orig} → {len(df_clean)}')
        print(f'   Columnas: {n_cols_orig} → {len(df_clean.columns)}')
        if cols_to_drop:
            print(f'   Columnas eliminadas (>{drop_nan_cols_threshold*100:.0f}% NaN):')
            for c in cols_to_drop:
                print(f'      - {c}')

    return df_clean


def get_column(df, keyword, exact=False):
    """
    Busca una columna por palabra clave (búsqueda flexible).

    Parámetros
    ----------
    df      : pd.DataFrame
    keyword : str
    exact   : bool

    Retorna
    -------
    pd.Series
    """
    if exact:
        if keyword in df.columns:
            return df[keyword]
        raise KeyError(f'Columna exacta "{keyword}" no encontrada.')

    keyword_lower = keyword.lower()
    matches = [c for c in df.columns if keyword_lower in c.lower()]
    if not matches:
        available = ', '.join(df.columns.tolist())
        raise KeyError(
            f'No se encontró columna con "{keyword}".\n'
            f'Columnas disponibles: {available}'
        )
    if len(matches) > 1:
        print(f'⚠️  Múltiples coincidencias para "{keyword}": {matches}. '
              f'Se usa: "{matches[0]}"')
    return df[matches[0]]


def smooth_data(y, method='savgol', window=11, poly=3):
    """
    Suavizado de datos experimentales.

    Parámetros
    ----------
    y      : array-like
    method : 'savgol' o 'spline'
    window : int (debe ser impar para savgol)
    poly   : int

    Retorna
    -------
    np.ndarray
    """
    y    = np.array(y)
    mask = ~np.isnan(y)
    if mask.sum() < window:
        return y

    if method == 'savgol':
        window   = window if window % 2 == 1 else window + 1
        y_smooth = y.copy()
        y_smooth[mask] = savgol_filter(y[mask], window_length=window, polyorder=poly)
        return y_smooth

    elif method == 'spline':
        x   = np.arange(len(y))
        spl = UnivariateSpline(x[mask], y[mask], s=len(y[mask]))
        return spl(x)

    else:
        raise ValueError(f'Método desconocido: {method}. Usa "savgol" o "spline".')


def normalize(y, method='minmax'):
    """
    Normaliza un array de datos.

    Parámetros
    ----------
    y      : array-like
    method : 'minmax', 'zscore' o 'max'

    Retorna
    -------
    np.ndarray
    """
    y = np.array(y, dtype=float)
    if method == 'minmax':
        ymin, ymax = np.nanmin(y), np.nanmax(y)
        return (y - ymin) / (ymax - ymin)
    elif method == 'zscore':
        return (y - np.nanmean(y)) / np.nanstd(y)
    elif method == 'max':
        return y / np.nanmax(y)
    else:
        raise ValueError(f'Método desconocido: {method}.')


# ── Visualización ─────────────────────────────────────────────────────────────
def quick_plot(df, xcol, ycol, yerr_col=None, label=None, title=None,
               xlabel=None, ylabel=None, color=None, marker='o',
               linestyle='-', ax=None, figsize=(8, 5)):
    """
    Gráfico rápido de dos columnas del DataFrame PPMS.

    Retorna
    -------
    fig, ax
    """
    set_ppms_style()
    x = get_column(df, xcol)
    y = get_column(df, ycol)

    if ax is None:
        fig, ax = plt.subplots(figsize=figsize)
    else:
        fig = ax.get_figure()

    kwargs = dict(color=color, marker=marker, linestyle=linestyle,
                  markersize=4, label=label)

    if yerr_col is not None:
        yerr = get_column(df, yerr_col)
        ax.errorbar(x, y, yerr=yerr, capsize=3, **kwargs)
    else:
        ax.plot(x, y, **kwargs)

    ax.set_xlabel(xlabel or xcol)
    ax.set_ylabel(ylabel or ycol)
    if title:
        ax.set_title(title)
    if label:
        ax.legend()
    ax.grid(True, alpha=0.3, linestyle='--')
    plt.tight_layout()
    return fig, ax


def compare_plot(datasets, xcol, ycol, labels=None, title=None,
                 xlabel=None, ylabel=None, figsize=(9, 5)):
    """
    Superpone múltiples datasets en un mismo gráfico.

    Parámetros
    ----------
    datasets : list of pd.DataFrame
    xcol, ycol : str
    labels     : list of str, opcional

    Retorna
    -------
    fig, ax
    """
    set_ppms_style()
    fig, ax = plt.subplots(figsize=figsize)

    for i, df in enumerate(datasets):
        lbl = labels[i] if labels and i < len(labels) else f'Muestra {i+1}'
        x   = get_column(df, xcol)
        y   = get_column(df, ycol)
        ax.plot(x, y, color=SAMPLE_COLORS[i % len(SAMPLE_COLORS)],
                label=lbl, marker='o', markersize=3)

    ax.set_xlabel(xlabel or xcol)
    ax.set_ylabel(ylabel or ycol)
    if title:
        ax.set_title(title)
    ax.legend()
    ax.grid(True, alpha=0.3, linestyle='--')
    plt.tight_layout()
    return fig, ax


# ── Exportación ───────────────────────────────────────────────────────────────
def save_figure(fig, filename, output_dir='.', dpi=300, formats=('png', 'pdf')):
    """
    Guarda una figura en uno o varios formatos.

    Parámetros
    ----------
    fig        : matplotlib Figure
    filename   : str — nombre base sin extensión
    output_dir : str
    dpi        : int
    formats    : tuple de str
    """
    os.makedirs(output_dir, exist_ok=True)
    saved = []
    for fmt in formats:
        path = os.path.join(output_dir, f'{filename}.{fmt}')
        fig.savefig(path, dpi=dpi, bbox_inches='tight')
        saved.append(path)
        print(f'  💾 Guardado: {path}')
    return saved


def export_data(df, filename, output_dir='.', formats=('csv', 'xlsx')):
    """
    Exporta el DataFrame a CSV y/o Excel.

    Parámetros
    ----------
    df         : pd.DataFrame
    filename   : str
    output_dir : str
    formats    : tuple de str
    """
    os.makedirs(output_dir, exist_ok=True)
    saved = []
    for fmt in formats:
        path = os.path.join(output_dir, f'{filename}.{fmt}')
        if fmt == 'csv':
            df.to_csv(path, index=False)
        elif fmt == 'xlsx':
            df.to_excel(path, index=False)
        saved.append(path)
        print(f'  💾 Exportado: {path}')
    return saved


def download_file(filepath):
    """
    Descarga un archivo desde Google Colab al equipo local.
    """
    try:
        from google.colab import files
        files.download(filepath)
        print(f'⬇️  Descargando: {filepath}')
    except ImportError:
        print(f'⚠️  No estás en Colab. El archivo está en: {filepath}')


# ── Mensaje de carga ──────────────────────────────────────────────────────────
print('✅ ppms_utils cargado correctamente')
print(f'   Plotly  : {"disponible" if PLOTLY_AVAILABLE else "no disponible"}')
print(f'   lmfit   : {"disponible" if LMFIT_AVAILABLE else "no disponible"}')
