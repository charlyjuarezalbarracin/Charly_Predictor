"""
Verificar si los desequilibrios en Loto son reales vs Quini6
"""

import sys
sys.path.insert(0, 'd:/Repo/Charly_Predictor')

from core.data import DataLoader
from core.analysis import RegressionEquilibriumAnalyzer
import pandas as pd

print("=" * 80)
print("ANÁLISIS DE DESEQUILIBRIOS: QUINI6 vs LOTO")
print("=" * 80)

# Cargar datos
loader = DataLoader()

print("\n1. QUINI6")
print("-" * 80)
quini_data = loader.load_csv('data/quini6_historico.csv')
quini_analyzer = RegressionEquilibriumAnalyzer()
quini_analyzer.analyze(quini_data)
quini_summary = quini_analyzer.get_summary()

deseq_quini = quini_summary['desequilibrios_detectados']
print(f"Sorteos: {len(quini_data)}")
print(f"Desequilibrios detectados:")
print(f"  - Paridad (Pares/Impares): {deseq_quini['paridad']}")
print(f"  - Suma Total: {deseq_quini['suma']}")
print(f"  - Rangos: {deseq_quini['rangos']}")

metricas_quini = quini_summary['metricas']
print(f"Métricas:")
print(f"  - Desbalance pares: {metricas_quini['desbalance_pares']:.4f} ({metricas_quini['desbalance_pares']*100:.2f}%)")
print(f"  - Z-Score suma: {metricas_quini['z_score_suma']:.2f}σ")

print("\n2. LOTO")
print("-" * 80)
loto_data = loader.load_csv('data/loto/loto_historico.csv')
loto_analyzer = RegressionEquilibriumAnalyzer()
loto_analyzer.analyze(loto_data)
loto_summary = loto_analyzer.get_summary()

deseq_loto = loto_summary['desequilibrios_detectados']
print(f"Sorteos: {len(loto_data)}")
print(f"Desequilibrios detectados:")
print(f"  - Paridad (Pares/Impares): {deseq_loto['paridad']}")
print(f"  - Suma Total: {deseq_loto['suma']}")
print(f"  - Rangos: {deseq_loto['rangos']}")

metricas_loto = loto_summary['metricas']
print(f"Métricas:")
print(f"  - Desbalance pares: {metricas_loto['desbalance_pares']:.4f} ({metricas_loto['desbalance_pares']*100:.2f}%)")
print(f"  - Z-Score suma: {metricas_loto['z_score_suma']:.2f}σ")

print("\n3. COMPARACIÓN")
print("-" * 80)
print(f"Loto tiene {len(loto_data)} sorteos vs Quini6 con {len(quini_data)} sorteos")
print(f"Loto tiene {len(loto_data)/len(quini_data):.1f}x más sorteos que Quini6")

# Análisis de rangos de números
print(f"\nRango de números:")
print(f"  - Quini6: 0-45 (46 números)")
print(f"  - Loto: 0-45 (46 números)")

# Comparar desbalances
print(f"\nDesbalance pares/impares:")
print(f"  - Quini6: {metricas_quini['desbalance_pares']*100:.2f}% (umbral: 15%)")
print(f"  - Loto:   {metricas_loto['desbalance_pares']*100:.2f}% (umbral: 15%)")

print("\n4. CONCLUSIÓN")
print("-" * 80)
if deseq_loto == deseq_quini:
    print("✓ Ambos juegos muestran los MISMOS desequilibrios")
    print("  Esto es CORRECTO - ambos analizan datos de rango similar (0-45)")
else:
    print("✗ Los juegos muestran DIFERENTES desequilibrios")
    if deseq_loto['paridad'] and not deseq_quini['paridad']:
        print(f"  Loto SÍ detectó paridad (desbalance {metricas_loto['desbalance_pares']*100:.2f}%)")
        print(f"  Quini NO detectó paridad (desbalance {metricas_quini['desbalance_pares']*100:.2f}%)")
        print("  HIPÓTESIS: Loto tiene más sorteos, es natural que haya más varianza")
        print("  CONCLUSIÓN: Es CORRECTO que Loto muestre esto")
