import unittest

from minimax import PROFUNDIDADES, construir_arbol, elegir_movimiento, propagar_utilidades
from motor import (ROJO, VERDE, copiar, ganador, juego_terminado, mover,
                   movimientos_validos)


def juego_de_prueba(monedas, puntos_verde=0, puntos_rojo=0):
    return {
        "monedas": monedas,
        "pos": {VERDE: (0, 0), ROJO: (7, 7)},
        "puntos": {VERDE: puntos_verde, ROJO: puntos_rojo},
        "turno": VERDE,
    }


class PruebasMinimax(unittest.TestCase):
    def test_propaga_min_y_max_en_arbol_manual(self):
        juego = juego_de_prueba({(3, 3): 3})
        valores = {
            ((1, 2), (5, 6)): 3,
            ((1, 2), (6, 5)): 12,
            ((2, 1), (5, 6)): 8,
            ((2, 1), (6, 5)): 5,
        }

        def heuristica(estado):
            posiciones = estado["pos"]
            return valores[(posiciones[VERDE], posiciones[ROJO])]

        niveles = construir_arbol(juego, 2, heuristica)
        self.assertEqual([len(nivel) for nivel in niveles], [1, 2, 4])
        self.assertEqual(niveles[0][0].tipo, "MAX")
        self.assertEqual([nodo.tipo for nodo in niveles[1]], ["MIN", "MIN"])

        propagar_utilidades(niveles)
        self.assertEqual([nodo.utilidad for nodo in niveles[1]], [3, 5])
        self.assertEqual(niveles[0][0].utilidad, 5)
        self.assertEqual(elegir_movimiento(juego, "principiante", heuristica), (2, 1))

    def test_cierra_rama_terminal_antes_del_limite_y_en_el_limite(self):
        juego = juego_de_prueba({(1, 2): 1}, puntos_verde=10, puntos_rojo=10)

        def heuristica(estado):
            self.assertTrue(estado["monedas"])
            return 7

        niveles = construir_arbol(juego, 2, heuristica)
        terminal, pendiente = niveles[1]
        self.assertEqual(terminal.movimiento, (1, 2))
        self.assertEqual(terminal.utilidad, float("inf"))
        self.assertEqual(len(niveles[2]), 2)
        for nodo in niveles[2]:
            self.assertIs(nodo.padre, pendiente)
            self.assertEqual(nodo.utilidad, 7)

        niveles = construir_arbol(juego, 1, heuristica)
        self.assertEqual([nodo.utilidad for nodo in niveles[1]], [float("inf"), 7])
        self.assertEqual(elegir_movimiento(juego, "principiante", heuristica), (1, 2))

    def test_dificultades_respetan_el_limite_sin_modificar_el_juego(self):
        juego = juego_de_prueba({(3, 3): 3})
        original = copiar(juego)
        for dificultad, limite in (("principiante", 2), ("intermedio", 4), ("experto", 6)):
            with self.subTest(dificultad=dificultad):
                self.assertEqual(PROFUNDIDADES[dificultad], limite)
                turnos_evaluados = []

                def heuristica(estado):
                    turnos_evaluados.append(estado["turno"])
                    return 0

                niveles = construir_arbol(juego, limite, heuristica)
                self.assertEqual(len(niveles), limite + 1)
                self.assertTrue(niveles[limite])
                self.assertEqual(len(turnos_evaluados), len(niveles[limite]))
                self.assertTrue(all(turno == VERDE for turno in turnos_evaluados))
                destino = elegir_movimiento(juego, dificultad)
                self.assertIn(destino, movimientos_validos(juego, VERDE))
                self.assertEqual(juego, original)

    def test_juego_terminado_e_entradas_invalidas(self):
        for verde, rojo, utilidad in ((11, 10, float("inf")),
                                      (10, 11, -float("inf")), (10, 10, 0)):
            with self.subTest(puntos=(verde, rojo)):
                juego = juego_de_prueba({}, verde, rojo)
                niveles = construir_arbol(juego, 0)
                self.assertEqual(niveles[0][0].utilidad, utilidad)
                self.assertIsNone(elegir_movimiento(juego, "principiante"))

        juego = juego_de_prueba({(3, 3): 3})
        with self.assertRaises(ValueError):
            construir_arbol(juego, -1)
        with self.assertRaises(ValueError):
            elegir_movimiento(juego, "avanzado")
        juego["turno"] = ROJO
        with self.assertRaises(ValueError):
            elegir_movimiento(juego, "principiante")

    def test_recoge_la_ultima_moneda_aunque_el_verde_ya_no_pueda_ganar(self):
        juego = juego_de_prueba({(6, 0): 1}, 9, 11)
        juego["pos"].update({VERDE: (2, 0), ROJO: (2, 2)})

        mover(juego, VERDE, elegir_movimiento(juego, "intermedio"))
        self.assertEqual(juego["pos"][VERDE], (4, 1))
        mover(juego, ROJO, (0, 1))
        mover(juego, VERDE, elegir_movimiento(juego, "intermedio"))

        self.assertTrue(juego_terminado(juego))
        self.assertEqual(juego["puntos"], {VERDE: 10, ROJO: 11})
        self.assertEqual(ganador(juego), ROJO)

    def test_recoge_la_ultima_moneda_cuando_hay_varias_jugadas_ganadoras(self):
        for dificultad in PROFUNDIDADES:
            with self.subTest(dificultad=dificultad):
                juego = juego_de_prueba({(6, 0): 1}, 11, 9)
                juego["pos"].update({VERDE: (4, 1), ROJO: (0, 1)})

                mover(juego, VERDE, elegir_movimiento(juego, dificultad))

                self.assertTrue(juego_terminado(juego))
                self.assertEqual(juego["puntos"], {VERDE: 12, ROJO: 9})
                self.assertEqual(ganador(juego), VERDE)
