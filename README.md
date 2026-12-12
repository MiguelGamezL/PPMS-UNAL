# PPMS · Análisis de datos
**Universidad Nacional de Colombia · Sede Bogotá**  
Laboratorio de Mediciones Electro-Magnetotérmicas · Departamento de Física

Material de trabajo para revisión científica. Los cuadernos incluyen las rutinas de lectura y no requieren montar Drive para iniciarse. El repositorio es privado. Use una cuenta con acceso o descargue el archivo .ipynb y ábralo desde Archivo → Subir cuaderno en Colab.

| Cuaderno | Acceso para colaboradores |
|---|---|
| [Utilidades y limpieza](PPMS_Colab0_Utils.ipynb) | [Abrir en Colab](https://colab.research.google.com/github/MiguelGamezL/PPMS-UNAL/blob/main/PPMS_Colab0_Utils.ipynb) |
| [Transporte eléctrico](PPMS_Colab1_Resistivity.ipynb) | [Abrir en Colab](https://colab.research.google.com/github/MiguelGamezL/PPMS-UNAL/blob/main/PPMS_Colab1_Resistivity.ipynb) |
| [MPMS3 · análisis avanzado](PPMS_Colab2_Magnetometry.ipynb) | [Abrir en Colab](https://colab.research.google.com/github/MiguelGamezL/PPMS-UNAL/blob/main/PPMS_Colab2_Magnetometry.ipynb) |
| [Magnetometría · PPMS VSM y MPMS3](PPMS_Colab2_VSM.ipynb) | [Abrir en Colab](https://colab.research.google.com/github/MiguelGamezL/PPMS-UNAL/blob/main/PPMS_Colab2_VSM.ipynb) |
| [Capacidad calorífica](PPMS_Colab3_HeatCapacity.ipynb) | [Abrir en Colab](https://colab.research.google.com/github/MiguelGamezL/PPMS-UNAL/blob/main/PPMS_Colab3_HeatCapacity.ipynb) |
| [Efecto Hall](PPMS_Colab4_Hall.ipynb) | [Abrir en Colab](https://colab.research.google.com/github/MiguelGamezL/PPMS-UNAL/blob/main/PPMS_Colab4_Hall.ipynb) |
| [Termopotencia y transporte térmico](PPMS_Colab5_Thermopower.ipynb) | [Abrir en Colab](https://colab.research.google.com/github/MiguelGamezL/PPMS-UNAL/blob/main/PPMS_Colab5_Thermopower.ipynb) |

## Primera ejecución

1. En Hall, VSM o termopotencia, ejecute todas las celdas con RUTA = 'DEMO'. Los datos se generan en memoria.
2. Seleccione RUTA = 'SUBIR' para un archivo de Quantum Design. Verifique encabezados, unidades y parámetros. En Hall copie el nombre del canal transversal según el montaje.
3. Ejecute las celdas de análisis y active DESCARGAR para obtener los CSV, figuras y parámetros en un ZIP.

Los cuadernos anteriores conservan sus modelos y requieren ajustar la ruta y los parámetros de muestra. Los nombres de entrada sugeridos son ETO.dat, HC.dat, M_H.dat y M_T.dat dentro de /content/. Revise las celdas de ajuste antes de aplicarlas. ppms_utils.py se incluye para quienes importen la biblioteca desde Python.

## Alcance de las pruebas

| Técnica | Comprobación | Alcance |
|---|---|---|
| Hall | 90 pares simétricos, pendiente −0,025 Ω/T, densidad 2,497 × 10¹⁸ cm⁻³ y movilidad 250 cm²/(V s) | Simulación monobanda de 100 µm y ρ = 10⁻⁴ Ω m. Cinco archivos ETO de transporte se rechazaron como barridos Hall. |
| Magnetometría | Lazo de semiancho 0,05 T, conversión SI y dos archivos MPMS3 con 250 y 199 lecturas | Formato VSM documentado, pendiente el contraste con equipo local. La identificación de ZFC/FC requiere el protocolo. |
| TTO | 49, 28 y 31 filas aceptadas en tres archivos reales. ZT calculable en 59 filas. | Criterio conservador con S finito, T positiva y código de error cero. El filtro no certifica la calidad física del resultado. |

No se han incorporado archivos experimentales ni salidas de los usuarios. Guarde sus mediciones fuera del repositorio. Para repetir las pruebas sintéticas en Python con NumPy, pandas, Matplotlib y SciPy use `python verificar.py`. Los cuadernos anteriores se revisaron sintácticamente, sin revalidar sus modelos.

## Documentación de formatos

- [Quantum Design, VSM Option User’s Manual, §6.10](https://www.nanophys.kth.se/nanolab/ppms/4307-004%20Dynacool%20Digital%20User%20Manual%20Set/09%201096-100%20Rev%20B0%20VSM%20Option%20User%27s%20Manual.pdf#page=90)
- [Quantum Design, Electrical Transport, formato ETO](https://www.mrl.ucsb.edu/sites/default/files/documents/transport%20part%20III%20data%20interpretation.pdf#page=7)
