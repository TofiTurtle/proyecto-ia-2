import unittest

from minimax import construir_arbol, elegir_movimiento, evaluar, propagar_utilidades
from motor import ROJO, VERDE
from test_minimax import juego_de_prueba


class PruebasHeuristica(unittest.TestCase):
    def test_posiciones_con_marcador_empatado_y_con_ventaja(self):
        for posicion, puntos, esperado in (
            ((1, 2), (10, 10), 0),
            ((2, 1), (10, 10), 0.25),
            ((2, 1), (9, 11), -7.75),
        ):
            with self.subTest(posicion=posicion, puntos=puntos):
                juego = juego_de_prueba({(0, 2): 1}, *puntos)
                juego["pos"].update({VERDE: posicion, ROJO: (5, 6)})
                self.assertEqual(evaluar(juego), esperado)

    def test_valor_de_moneda_especial_y_perspectiva_del_verde(self):
        juego = juego_de_prueba({(3, 3): 3, (2, 2): 1}, 9, 8)
        juego["pos"].update({VERDE: (1, 2), ROJO: (4, 3)})
        # Verde está a un salto de la especial y rojo, a un salto de la normal.
        self.assertAlmostEqual(evaluar(juego), 4 + 3 / 2 - 3 / 4)
        juego["pos"][VERDE], juego["pos"][ROJO] = (
            juego["pos"][ROJO], juego["pos"][VERDE]
        )
        juego["puntos"] = {VERDE: 8, ROJO: 9}
        self.assertAlmostEqual(evaluar(juego), -(4 + 3 / 2 - 3 / 4))

    def test_minimax_prefiere_acercarse_a_la_moneda_con_marcador_empatado(self):
        juego = juego_de_prueba({(0, 2): 1}, 10, 10)

        def solo_puntaje(estado):
            return estado["puntos"][VERDE] - estado["puntos"][ROJO]

        for heuristica, valores, destino in (
            (solo_puntaje, [0, 0], (1, 2)),
            (evaluar, [0, 0.25], (2, 1)),
        ):
            with self.subTest(heuristica=heuristica.__name__):
                niveles = construir_arbol(juego, 2, heuristica)
                propagar_utilidades(niveles)
                self.assertEqual([nodo.utilidad for nodo in niveles[1]], valores)
                self.assertEqual(
                    elegir_movimiento(juego, "principiante", heuristica), destino
                )
        self.assertEqual(elegir_movimiento(juego, "principiante"), (2, 1))


if __name__ == "__main__":
    unittest.main()
