# PPMS · Análisis de datos
**Universidad Nacional de Colombia · Sede Bogotá**  
Laboratorio de Mediciones Electro-Magnetotérmicas · Departamento de Física

Los ocho cuadernos son públicos. Seleccione **Abrir en Colab** junto a la técnica de interés. También puede descargar el archivo `.ipynb` y abrirlo en Colab desde **Archivo → Subir cuaderno**. Las rutinas de lectura están incluidas y puede comenzar sin montar Google Drive.

| Cuaderno | Acceso público |
|---|---|
| [Utilidades y limpieza](PPMS_Colab0_Utils.ipynb) | [Abrir en Colab](https://colab.research.google.com/github/MiguelGamezL/PPMS-UNAL/blob/main/PPMS_Colab0_Utils.ipynb) |
| [Transporte eléctrico](PPMS_Colab1_Resistivity.ipynb) | [Abrir en Colab](https://colab.research.google.com/github/MiguelGamezL/PPMS-UNAL/blob/main/PPMS_Colab1_Resistivity.ipynb) |
| [MPMS3 · análisis avanzado](PPMS_Colab2_Magnetometry.ipynb) | [Abrir en Colab](https://colab.research.google.com/github/MiguelGamezL/PPMS-UNAL/blob/main/PPMS_Colab2_Magnetometry.ipynb) |
| [Magnetometría · PPMS VSM y MPMS3](PPMS_Colab2_VSM.ipynb) | [Abrir en Colab](https://colab.research.google.com/github/MiguelGamezL/PPMS-UNAL/blob/main/PPMS_Colab2_VSM.ipynb) |
| [Capacidad calorífica](PPMS_Colab3_HeatCapacity.ipynb) | [Abrir en Colab](https://colab.research.google.com/github/MiguelGamezL/PPMS-UNAL/blob/main/PPMS_Colab3_HeatCapacity.ipynb) |
| [Efecto Hall](PPMS_Colab4_Hall.ipynb) | [Abrir en Colab](https://colab.research.google.com/github/MiguelGamezL/PPMS-UNAL/blob/main/PPMS_Colab4_Hall.ipynb) |
| [Termopotencia y transporte térmico](PPMS_Colab5_Thermopower.ipynb) | [Abrir en Colab](https://colab.research.google.com/github/MiguelGamezL/PPMS-UNAL/blob/main/PPMS_Colab5_Thermopower.ipynb) |
| [Comparación multimódulo (borrador)](PPMS_Colab6_Comparacion.ipynb) | [Abrir en Colab](https://colab.research.google.com/github/MiguelGamezL/PPMS-UNAL/blob/main/PPMS_Colab6_Comparacion.ipynb) |

## Primera ejecución

1. En Hall, VSM, termopotencia o comparación multimódulo, ejecute todas las celdas con RUTA = 'DEMO'. Los datos se generan en memoria.
2. Seleccione RUTA = 'SUBIR' para un archivo de Quantum Design. Verifique encabezados, unidades y parámetros. En Hall copie el nombre del canal transversal según el montaje.
3. Ejecute las celdas de análisis y active DESCARGAR para obtener los CSV, figuras y parámetros en un ZIP.

Los cuadernos anteriores conservan sus modelos y requieren ajustar la ruta y los parámetros de muestra. Los nombres de entrada sugeridos son ETO.dat, HC.dat, M_H.dat y M_T.dat dentro de /content/. Revise las celdas de ajuste antes de aplicarlas. En el cuaderno MPMS3, la masa del encabezado (`INFO,<valor>,SAMPLE_MASS`) se lee en mg, como la guarda MultiVu, y se convierte a g; si escribe la masa a mano en `SAMPLE_MASS_G`, va en gramos y tiene prioridad. ppms_utils.py se incluye para quienes importen la biblioteca desde Python.

## Alcance de las pruebas

| Técnica | Comprobación | Alcance |
|---|---|---|
| Hall | 90 pares simétricos, pendiente −0,025 Ω/T, densidad 2,497 × 10¹⁸ cm⁻³ y movilidad 250 cm²/(V s) | Simulación monobanda de 100 µm y ρ = 10⁻⁴ Ω m. Cinco archivos ETO de transporte se rechazaron como barridos Hall. |
| Magnetometría | Lazo de semiancho 0,05 T, conversión SI y dos archivos MPMS3 con 250 y 199 lecturas | Formato VSM documentado, pendiente el contraste con equipo local. La identificación de ZFC/FC requiere el protocolo. |
| TTO | 49, 28 y 31 filas aceptadas en tres archivos reales. ZT calculable en 59 filas. | Criterio conservador con S finito, T positiva y código de error cero. El filtro no certifica la calidad física del resultado. |
| MPMS3 (cuaderno anterior) | Lazo sintético de 2 × 10⁻³ emu con 10 mg en el encabezado: Ms = 0,2 emu/g | Comprueba la lectura de la masa en mg y su conversión a g. |
| Comparación multimódulo | Transición simulada a 120 K detectada en ETO, VSM, HC y TTO (dispersión 4 K) | Borrador. Solo eje de temperatura; los criterios de anomalía deben contrastarse con datos reales. |
| Formato MultiVu completo (`datos_multivu.py`) | VSM y MPMS3 con curva virgen: Hc = 15 y 30 mT, masa del encabezado; ZFC/FC al enfriar (FCC) y al calentar (FCW); Hall con el encabezado de la ETO: n = 5 × 10¹⁸ cm⁻³; R(T) sin campo registrado; I-V en exportación simplificada; HC en µJ/K a 0 y 20 mT | Archivos sintéticos que copian los encabezados, filas de comentario y columnas vacías de los archivos reales. |

En diciembre de 2026 los cuadernos de resistividad (ETO e I-V), capacidad calorífica, termopotencia y comparación se corrieron además con archivos reales del laboratorio; esos archivos no están en el repositorio. No se han incorporado archivos experimentales ni salidas de los usuarios. Guarde sus mediciones fuera del repositorio. Para repetir las pruebas sintéticas en Python con NumPy, pandas, Matplotlib y SciPy use `python verificar.py`. Los cuadernos anteriores (utilidades, resistividad, MPMS3 y capacidad calorífica) se ejecutan de principio a fin con archivos sintéticos, sin revalidar todos sus modelos con datos reales.

## Documentación de formatos

- [Quantum Design, VSM Option User’s Manual, §6.10](https://www.nanophys.kth.se/nanolab/ppms/4307-004%20Dynacool%20Digital%20User%20Manual%20Set/09%201096-100%20Rev%20B0%20VSM%20Option%20User%27s%20Manual.pdf#page=90)
- [Quantum Design, Electrical Transport, formato ETO](https://www.mrl.ucsb.edu/sites/default/files/documents/transport%20part%20III%20data%20interpretation.pdf#page=7)
