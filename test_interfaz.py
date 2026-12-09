import os
from threading import Event
import unittest
from unittest.mock import patch

import pygame

from interfaz import (CASILLA, INICIAR, NUEVA, OPCIONES, TABLERO, VENTANA,
                      VOLVER, Interfaz, Partida, posicion_tablero)
from motor import ROJO, VERDE, copiar, juego_terminado


def centro(fila, columna):
    return TABLERO.x + columna * CASILLA + CASILLA // 2, TABLERO.y + fila * CASILLA + CASILLA // 2


def estado_controlado(turno=VERDE):
    return {
        "monedas": {(1, 2): 3, (5, 6): 1},
        "pos": {VERDE: (0, 0), ROJO: (7, 7)},
        "puntos": {VERDE: 0, ROJO: 0},
        "turno": turno,
    }


class PruebasPartida(unittest.TestCase):
    def test_convierte_coordenadas_y_excluye_bordes_exteriores(self):
        self.assertEqual(posicion_tablero(TABLERO.topleft), (0, 0))
        self.assertEqual(posicion_tablero(centro(2, 6)), (2, 6))
        self.assertEqual(posicion_tablero((TABLERO.right - 1, TABLERO.bottom - 1)), (7, 7))
        for punto in ((TABLERO.left - 1, TABLERO.top), (TABLERO.left, TABLERO.top - 1),
                      (TABLERO.right, TABLERO.top), (TABLERO.left, TABLERO.bottom)):
            with self.subTest(punto=punto):
                self.assertIsNone(posicion_tablero(punto))

    def test_inicio_bloquea_rojo_hasta_aplicar_jugada_verde(self):
        partida = Partida()
        with patch("interfaz.crear_juego", return_value=estado_controlado()):
            partida.iniciar("experto")
        self.assertEqual(partida.juego["turno"], VERDE)
        antes = copiar(partida.juego)
        partida.jugar_rojo(centro(5, 6))
        self.assertEqual(partida.juego, antes)

        with patch("interfaz.elegir_movimiento", return_value=(1, 2)) as elegir:
            partida.actualizar()
            partida.hilo.join(timeout=2)
            self.assertFalse(partida.hilo.is_alive())
            self.assertEqual(partida.juego, antes)
            partida.actualizar()

        copia, dificultad = elegir.call_args.args
        self.assertEqual(dificultad, "experto")
        self.assertEqual(copia, antes)
        self.assertIsNot(copia, partida.juego)
        self.assertEqual(partida.juego["puntos"][VERDE], 3)
        self.assertEqual(partida.juego["turno"], ROJO)

    def test_clicks_invalidos_y_movimiento_rojo_terminal(self):
        partida = Partida()
        partida.juego = estado_controlado(ROJO)
        del partida.juego["monedas"][(1, 2)]
        antes = copiar(partida.juego)
        partida.jugar_rojo((0, 0))
        partida.jugar_rojo(centro(6, 6))
        self.assertEqual(partida.juego, antes)
        partida.jugar_rojo(centro(5, 6))
        self.assertEqual(partida.juego["pos"][ROJO], (5, 6))
        self.assertEqual(partida.juego["puntos"][ROJO], 1)
        self.assertTrue(juego_terminado(partida.juego))
        final = copiar(partida.juego)
        with patch("interfaz.elegir_movimiento") as elegir:
            partida.actualizar()
            partida.jugar_rojo(centro(7, 7))
        elegir.assert_not_called()
        self.assertEqual(partida.juego, final)
        self.assertEqual(partida.destinos_rojo(), [])

    def test_reinicio_descarta_calculo_anterior_sin_encolar_otro_en_paralelo(self):
        partida = Partida()
        liberar = Event()
        def elegir(estado, dificultad):
            if dificultad == "principiante":
                liberar.wait(timeout=2)
            return (1, 2)

        with patch("interfaz.crear_juego", side_effect=estado_controlado), \
                patch("interfaz.elegir_movimiento", side_effect=elegir) as modelo:
            partida.iniciar("principiante")
            partida.actualizar()
            anterior = partida.hilo
            try:
                partida.volver()
                partida.iniciar("intermedio")
                partida.actualizar()
                self.assertIs(partida.hilo, anterior)
                self.assertEqual(partida.juego, estado_controlado())
            finally:
                liberar.set()
                anterior.join(timeout=2)
            partida.actualizar()
            self.assertEqual(partida.juego, estado_controlado())
            partida.hilo.join(timeout=2)
            partida.actualizar()
        self.assertEqual([llamada.args[1] for llamada in modelo.call_args_list],
                         ["principiante", "intermedio"])
        self.assertEqual(partida.juego["puntos"][VERDE], 3)

    def test_registra_resultado_invalido_o_error_del_calculo(self):
        for destino, error in ((None, None), ((2, 2), None), (None, "Test: error")):
            with self.subTest(destino=destino, error=error):
                partida = Partida()
                partida.juego = estado_controlado()
                with patch("interfaz.logging.error"):
                    partida.aplicar_resultado(partida.numero, destino, error)
                self.assertTrue(partida.error)
                self.assertEqual(partida.juego, estado_controlado())


class PruebasInterfazSDL(unittest.TestCase):
    def test_menu_tablero_empate_reinicio_y_retorno(self):
        with patch.dict(os.environ, {"SDL_VIDEODRIVER": "dummy"}):
            pygame.display.init()
            pygame.font.init()
            self.addCleanup(pygame.quit)
            interfaz = Interfaz(pygame.display.set_mode(VENTANA))
            interfaz.dibujar_menu()
            interfaz.clic(OPCIONES["intermedio"].center)
            interfaz.clic(INICIAR.center)
            self.assertEqual(interfaz.partida.dificultad, "intermedio")
            interfaz.dibujar_partida()
            interfaz.partida.juego["monedas"].clear()
            with patch.object(interfaz, "texto", wraps=interfaz.texto) as texto:
                interfaz.dibujar_partida()
            self.assertIn("Empate", [llamada.args[0] for llamada in texto.call_args_list])
            pygame.display.flip()
            interfaz.clic(NUEVA.center)
            self.assertEqual(interfaz.partida.juego["turno"], VERDE)
            self.assertEqual(interfaz.partida.juego["puntos"], {VERDE: 0, ROJO: 0})
            self.assertEqual(len(interfaz.partida.juego["monedas"]), 13)
            interfaz.clic(VOLVER.center)
            self.assertIsNone(interfaz.partida.juego)


    def test_bucle_atiende_cierre_mientras_minimax_calcula(self):
        with patch.dict(os.environ, {"SDL_VIDEODRIVER": "dummy"}):
            pygame.display.init()
            pygame.font.init()
            self.addCleanup(pygame.quit)
            interfaz = Interfaz(pygame.display.set_mode(VENTANA))
            interfaz.clic(INICIAR.center)
            calculando = Event()
            liberar = Event()

            def elegir(estado, dificultad):
                calculando.set()
                liberar.wait(timeout=2)
                return (1, 2)

            with patch("interfaz.elegir_movimiento", side_effect=elegir):
                interfaz.partida.actualizar()
                hilo = interfaz.partida.hilo
                try:
                    self.assertTrue(calculando.wait(timeout=1))
                    pygame.event.post(pygame.event.Event(pygame.QUIT))
                    interfaz.ejecutar()
                    self.assertFalse(interfaz.activa)
                    self.assertTrue(hilo.is_alive())
                finally:
                    liberar.set()
                    hilo.join(timeout=2)
