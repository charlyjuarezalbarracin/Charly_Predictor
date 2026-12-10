import builtins
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import pandas as pd
from streamlit.testing.v1 import AppTest

import app


RAIZ = Path(__file__).resolve().parents[1]


class TestMetodoCharly(unittest.TestCase):
    def test_copia_plus_loto_modo_individual_y_portfolio(self):
        abrir = builtins.open
        top3 = app.predecir_numero_plus(str(RAIZ / "data" / "loto" / "loto_historico.csv"))["top3"]
        linea = f"Número plus: {top3[0]} ( {top3[1]} - {top3[2]} )"
        with tempfile.TemporaryDirectory() as carpeta:
            historial_temporal = Path(carpeta) / "historial.json"
            parametros_temporales = Path(carpeta) / "parametros.json"
            historial_temporal.write_text("[]", encoding="utf-8")

            def abrir_aislado(ruta, mode="r", *args, **kwargs):
                nombre = str(ruta).replace("\\", "/")
                if nombre == "data/historial_predicciones.json":
                    ruta = historial_temporal
                elif nombre == "data/parametros_inversiones.json" and "w" in mode:
                    ruta = parametros_temporales
                return abrir(ruta, mode, *args, **kwargs)

            with patch("builtins.open", side_effect=abrir_aislado):
                for portfolio in (False, True):
                    with self.subTest(portfolio=portfolio):
                        pantalla = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=120).run()
                        pantalla.radio[0].set_value("Loto").run()
                        if portfolio:
                            next(c for c in pantalla.checkbox if c.label == "Generar múltiples combinaciones").check().run()
                        else:
                            next(r for r in pantalla.radio if r.label == "Selecciona el método:").set_value("Estándar (Rápido)").run()
                        next(b for b in pantalla.button if b.label.startswith("GENERAR PREDICCI")).click().run()
                        self.assertFalse(pantalla.exception)
                        copias = [c.value for c in pantalla.code if c.value.startswith("Loto:\n")]
                        self.assertEqual(len(copias), 2 if portfolio else 1)
                        for copia in copias:
                            self.assertIn(linea, copia)

    def test_comparacion_menor_excluye_charly_y_mejor_lo_incluye(self):
        historial = [
            {"juego": "Quini 6", "metodo": "Estándar + Optimizer", "aciertos": [1, 1, 1, 1]},
            {"juego": "Quini 6", "metodo": "Condicional", "aciertos": [0, 0, 0, 0]},
            {"juego": "Quini 6", "metodo": "Análisis Rápido", "aciertos": [1, 0, 1, 0]},
            {"juego": "Quini 6", "metodo": "Charly", "aciertos": [6, 6, 6, 6]},
            {"juego": "Loto", "metodo": "Condicional", "aciertos": [6, 6, 6, 6]},
            {"juego": "Quini 6", "metodo": "Condicional", "pendiente": True},
        ]

        def evaluar(entry, _):
            if entry.get("pendiente"):
                return {"estado": "pendiente"}
            return {
                "estado": "ok",
                "resultados_modalidad": [{"aciertos": n} for n in entry["aciertos"]],
            }

        with patch.object(app.st, "session_state", {"historial": historial, "juego_actual": "quini6"}), \
             patch.object(app, "cargar_resultados_reales_historial", return_value=pd.DataFrame({"x": [1]})), \
             patch.object(app, "evaluar_entry_historial_con_real", side_effect=evaluar):
            stats = app.calcular_estadisticas_metodos_historial()

        self.assertEqual(stats["Condicional"], [0, 24])
        self.assertEqual(app.calcular_mejor_metodo_historial(stats), ("Charly", 100.0))
        self.assertEqual(app.calcular_menores_metodos_historial(stats), ([("Condicional", 0.0)], []))
        stats["Charly"] = [0, 24]
        self.assertEqual(app.calcular_menores_metodos_historial(stats), ([("Condicional", 0.0)], []))

    def test_menores_empate_y_resultados_faltantes(self):
        stats = {"Estándar": [1, 24], "Condicional": [2, 48], "Rápido": [4, 24]}
        menores, faltantes = app.calcular_menores_metodos_historial(stats)
        self.assertEqual([nombre for nombre, _ in menores], ["Estándar", "Condicional"])
        self.assertEqual(faltantes, [])
        del stats["Rápido"]
        self.assertEqual(app.calcular_menores_metodos_historial(stats), ([], ["Rápido"]))
        self.assertEqual(
            app.calcular_menores_metodos_historial({}),
            ([], ["Estándar", "Condicional", "Rápido"]),
        )

    def test_votos_priorizan_consenso_y_frecuencia_desempata(self):
        series = [
            [1, 4, 7, 9, 12, 20],
            [1, 4, 8, 9, 15, 21],
            [1, 7, 8, 10, 14, 22],
        ]
        frecuencia = {numero: 0 for serie in series for numero in serie}
        frecuencia.update({12: 8, 20: 7, 15: 100})

        self.assertEqual(
            app.generar_prediccion_charly(series, frecuencia, frecuencia, frecuencia),
            [1, 4, 7, 8, 9, 15],
        )

    def test_desempate_final_por_numero_y_sin_candidatos_externos(self):
        series = [
            [1, 2, 3, 4, 5, 6],
            [7, 8, 9, 10, 11, 12],
            [13, 14, 15, 16, 17, 18],
        ]
        frecuencia = {numero: 5 for numero in range(46)}
        frecuencia[45] = 100
        self.assertEqual(
            app.generar_prediccion_charly(series, frecuencia, frecuencia, frecuencia),
            [1, 2, 3, 4, 5, 6],
        )

    def test_desempates_por_20_50_y_frecuencia_historica(self):
        series = [
            [1, 2, 3, 4, 5, 6],
            [1, 2, 3, 4, 5, 7],
            [1, 2, 3, 4, 5, 8],
        ]
        frecuencia_50 = {numero: 5 for numero in range(9)}
        frecuencia_20 = {numero: 0 for numero in range(9)}
        historica = {numero: 0 for numero in range(9)}
        frecuencia_20.update({6: 1, 7: 3, 8: 2})
        frecuencia_50[6] = 7
        historica[6] = 100
        self.assertEqual(
            app.generar_prediccion_charly(series, frecuencia_50, frecuencia_20, historica),
            [1, 2, 3, 4, 5, 7],
        )

        frecuencia_20.update({6: 3, 8: 3})
        frecuencia_50.update({6: 5, 7: 8, 8: 6})
        self.assertEqual(
            app.generar_prediccion_charly(series, frecuencia_50, frecuencia_20, historica),
            [1, 2, 3, 4, 5, 7],
        )

        frecuencia_50.update({6: 5, 7: 5, 8: 5})
        historica.update({6: 2, 7: 4, 8: 5})
        self.assertEqual(
            app.generar_prediccion_charly(series, frecuencia_50, frecuencia_20, historica),
            [1, 2, 3, 4, 5, 8],
        )

    def test_rechaza_series_incompletas_o_con_repetidos(self):
        for series in (
            [[1, 2, 3, 4, 5, 6]] * 2,
            [[1, 2, 3, 4, 5, 6]] * 2 + [[1, 1, 2, 3, 4, 5]],
        ):
            with self.subTest(series=series), self.assertRaises(ValueError):
                frecuencia = {n: 0 for n in range(46)}
                app.generar_prediccion_charly(series, frecuencia, frecuencia, frecuencia)

    def test_prediccion_historial_y_copia_para_ambos_juegos(self):
        abrir = builtins.open
        with tempfile.TemporaryDirectory() as carpeta:
            historial_temporal = Path(carpeta) / "historial.json"
            parametros_temporales = Path(carpeta) / "parametros.json"
            historial_temporal.write_text("[]", encoding="utf-8")

            def abrir_aislado(ruta, mode="r", *args, **kwargs):
                nombre = str(ruta).replace("\\", "/")
                if nombre == "data/historial_predicciones.json":
                    ruta = historial_temporal
                elif nombre == "data/parametros_inversiones.json" and "w" in mode:
                    ruta = parametros_temporales
                return abrir(ruta, mode, *args, **kwargs)

            with patch("builtins.open", side_effect=abrir_aislado):
                for juego, optimizer in (("Quini 6", False), ("Loto", False), ("Quini 6", True)):
                    with self.subTest(juego=juego, optimizer=optimizer):
                        clave_juego = "loto" if juego == "Loto" else "quini6"
                        reales = app.cargar_resultados_reales_historial(clave_juego)
                        ultima_fecha = reales["fecha"].max()
                        sorteos = reales[reales["fecha"] == ultima_fecha]
                        previas = [
                            {
                                "juego": juego,
                                "metodo": metodo,
                                "timestamp": f"{ultima_fecha} 00:00:00",
                                "prediccion": list(range(inicio, inicio + 6)),
                            }
                            for metodo, inicio in (
                                ("Estándar", 0), ("Condicional", 10), ("Análisis Rápido", 20),
                            )
                        ]
                        historial_temporal.write_text(json.dumps(previas), encoding="utf-8")
                        pantalla = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=120).run()
                        if juego == "Loto":
                            pantalla.radio[0].set_value(juego).run()
                        if optimizer:
                            next(c for c in pantalla.checkbox if c.label.startswith("Optimizer")).check().run()
                        boton = next(b for b in pantalla.button if b.label == "GENERAR PREDICCIÓN")
                        boton.click().run()

                        self.assertFalse(pantalla.exception)
                        entradas = json.loads(historial_temporal.read_text(encoding="utf-8"))
                        self.assertEqual(
                            {app.normalizar_metodo_base(e["metodo"]) for e in entradas},
                            {"Estándar", "Condicional", "Rápido", "Charly"},
                        )
                        por_metodo = {app.normalizar_metodo_base(e["metodo"]): e for e in entradas[:4]}
                        charly = por_metodo["Charly"]
                        self.assertEqual(charly["juego"], juego)
                        series = [
                            por_metodo[nombre]["prediccion"]
                            for nombre in ("Estándar", "Condicional", "Rápido")
                        ]
                        frecuencia = app.FrequencyAnalyzer()
                        frecuencia.analyze(pantalla.session_state.current_data)
                        self.assertEqual(
                            charly["prediccion"],
                            app.generar_prediccion_charly(
                                series,
                                frecuencia.results["frecuencia_reciente"],
                                Counter(
                                    n for numeros in frecuencia.data.tail(20)["numeros"]
                                    for n in numeros
                                ),
                                frecuencia.results["frecuencia_absoluta"],
                            ),
                        )
                        plus = por_metodo["Estándar"]["numero_plus"]
                        self.assertEqual(charly["numero_plus"], plus)
                        self.assertEqual(plus is None, juego == "Quini 6")
                        copia = next(c.value for c in pantalla.code if "Charly:" in c.value)
                        numeros = ", ".join(f"{n:02d}" for n in charly["prediccion"])
                        self.assertIn(f"Charly: {numeros}", copia)
                        stats = {}
                        for entrada in entradas:
                            evaluacion = app.evaluar_entry_historial_con_real(entrada, reales)
                            if evaluacion and evaluacion["estado"] == "ok":
                                nombre = app.normalizar_metodo_base(entrada["metodo"])
                                aciertos = sum(r["aciertos"] for r in evaluacion["resultados_modalidad"])
                                total = 6 * len(evaluacion["resultados_modalidad"])
                                acumulado = stats.setdefault(nombre, [0, 0])
                                acumulado[0] += aciertos
                                acumulado[1] += total
                        menores, faltantes = app.calcular_menores_metodos_historial(stats)
                        self.assertFalse(faltantes)
                        nombres = ", ".join(nombre for nombre, _ in menores)
                        self.assertIn(
                            f"Menor acierto: {nombres} ({menores[0][1]:.1f}% aciertos)",
                            copia,
                        )
                        if juego == "Loto":
                            top3 = app.predecir_numero_plus(str(RAIZ / "data" / "loto" / "loto_historico.csv"))["top3"]
                            self.assertIn(f"Número plus: {plus} ( {top3[1]} - {top3[2]} )", copia)
                        else:
                            self.assertNotIn("Número plus:", copia)
                        self.assertTrue(any("Método Charly" in m.value for m in pantalla.markdown))
                        modalidad = "Loto Tradicional" if juego == "Loto" else "Tradicional"
                        self.assertTrue(any(
                            f"{juego} - Charly - {modalidad}" in m.value
                            for m in pantalla.markdown
                        ))

                        tradicional = sorteos[sorteos["modalidad"] == modalidad].iloc[0]
                        numeros_reales = set(tradicional["numeros_real"])
                        prediccion_premiada = sorted(numeros_reales)[:4] + [
                            n for n in range(46) if n not in numeros_reales
                        ][:2]
                        entrada_evaluada = dict(
                            charly,
                            timestamp=f"{ultima_fecha} 00:00:00",
                            prediccion=prediccion_premiada,
                        )
                        evaluacion = app.evaluar_entry_historial_con_real(entrada_evaluada, reales)
                        self.assertEqual(evaluacion["estado"], "ok")
                        self.assertEqual(len(evaluacion["resultados_modalidad"]), 4)
                        resultado = next(
                            r for r in evaluacion["resultados_modalidad"]
                            if r["modalidad"] == modalidad
                        )
                        self.assertEqual(resultado["coincidencias"], sorted(numeros_reales)[:4])
                        self.assertEqual(resultado["aciertos"], 4)
                        self.assertTrue(resultado["tiene_premio"])
                        if juego == "Loto":
                            self.assertEqual(
                                evaluacion["acierto_plus"],
                                int(plus == int(tradicional["numero_plus_real"])),
                            )


if __name__ == "__main__":
    unittest.main()
