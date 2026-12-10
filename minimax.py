from collections import deque
from functools import lru_cache

from motor import (ROJO, SALTOS_YOSHI, TAMANO, VERDE, copiar, ganador,
                   juego_terminado, mover, movimientos_validos)


PROFUNDIDADES = {"principiante": 2, "intermedio": 4, "experto": 6}
INFINITO = float("inf")


@lru_cache(maxsize=TAMANO * TAMANO)
def _distancias_desde(origen):
    distancias = {origen: 0}
    pendientes = deque([origen])

    while pendientes:
        fila, columna = pendientes.popleft()
        for cambio_fila, cambio_columna in SALTOS_YOSHI:
            nueva_fila = fila + cambio_fila
            nueva_columna = columna + cambio_columna
            if 0 <= nueva_fila < TAMANO and 0 <= nueva_columna < TAMANO:
                destino = (nueva_fila, nueva_columna)
                if destino not in distancias:
                    distancias[destino] = distancias[(fila, columna)] + 1
                    pendientes.append(destino)

    return distancias


def _mejor_oportunidad(juego, jugador):
    distancias = _distancias_desde(juego["pos"][jugador])
    mejor = 0

    for casilla, valor in juego["monedas"].items():
        oportunidad = valor / (distancias[casilla] + 1)
        mejor = max(mejor, oportunidad)

    return mejor


def _utilidad_terminal(juego):
    resultado = ganador(juego)
    if resultado == VERDE:
        return INFINITO
    if resultado == ROJO:
        return -INFINITO
    return 0


def evaluar(juego):
    diferencia = juego["puntos"][VERDE] - juego["puntos"][ROJO]
    oportunidad_verde = _mejor_oportunidad(juego, VERDE)
    oportunidad_rojo = _mejor_oportunidad(juego, ROJO)
    return 4 * diferencia + oportunidad_verde - oportunidad_rojo


def _distancia_a_moneda(posicion, monedas):
    distancias = _distancias_desde(posicion)
    return min(distancias[casilla] for casilla in monedas)


def _evaluar_recoleccion(juego):
    distancia = _distancia_a_moneda(juego["pos"][VERDE], juego["monedas"])
    return -len(juego["monedas"]) - distancia / (TAMANO * TAMANO)


class Nodo:
    def __init__(self, jugador, profundidad, padre=None, movimiento=None):
        self.tipo = "MAX" if jugador == VERDE else "MIN"
        self.profundidad = profundidad
        self.utilidad = -INFINITO if self.tipo == "MAX" else INFINITO
        self.padre = padre
        self.movimiento = movimiento


def construir_arbol(juego, profundidad_maxima, heuristica=evaluar, *, cerrar_partida=False):
    if type(profundidad_maxima) is not int or profundidad_maxima < 0:
        raise ValueError("La profundidad debe ser un entero no negativo")

    raiz = Nodo(juego["turno"], 0)
    niveles = [[raiz]] + [[] for _ in range(profundidad_maxima)]
    pendientes = [(raiz, juego)]
    evaluar_hoja = _evaluar_recoleccion if cerrar_partida else heuristica

    while pendientes:
        nodo, estado = pendientes.pop()
        if juego_terminado(estado):
            nodo.utilidad = (
                profundidad_maxima - nodo.profundidad if cerrar_partida
                else _utilidad_terminal(estado)
            )
            continue
        if nodo.profundidad == profundidad_maxima:
            nodo.utilidad = evaluar_hoja(estado)
            continue

        jugador = estado["turno"]
        for destino in movimientos_validos(estado, jugador):
            siguiente = copiar(estado)
            mover(siguiente, jugador, destino)
            hijo = Nodo(siguiente["turno"], nodo.profundidad + 1, nodo, destino)
            niveles[hijo.profundidad].append(hijo)
            pendientes.append((hijo, siguiente))

    return niveles


def propagar_utilidades(niveles):
    for nivel in reversed(niveles[1:]):
        for nodo in nivel:
            padre = nodo.padre
            if padre.tipo == "MAX":
                padre.utilidad = max(padre.utilidad, nodo.utilidad)
            else:
                padre.utilidad = min(padre.utilidad, nodo.utilidad)


def elegir_movimiento(juego, dificultad, heuristica=evaluar):
    if not isinstance(dificultad, str) or dificultad not in PROFUNDIDADES:
        raise ValueError("Dificultad invalida")
    if juego_terminado(juego):
        return None
    if juego["turno"] != VERDE:
        raise ValueError("No es el turno del Yoshi verde")

    monedas = juego["monedas"]
    diferencia = juego["puntos"][VERDE] - juego["puntos"][ROJO]
    cerrar_partida = heuristica is evaluar and abs(diferencia) > sum(monedas.values())
    niveles = construir_arbol(juego, PROFUNDIDADES[dificultad], heuristica,
                              cerrar_partida=cerrar_partida)
    propagar_utilidades(niveles)

    if cerrar_partida:
        mejor_nodo = max(niveles[1], key=lambda nodo: (
            nodo.utilidad, -_distancia_a_moneda(nodo.movimiento, monedas)
        ))
        return mejor_nodo.movimiento

    mejor_nodo = max(niveles[1], key=lambda nodo: nodo.utilidad)
    return mejor_nodo.movimiento
