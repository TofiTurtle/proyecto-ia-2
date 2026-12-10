# deque es la colita de dos lados que usamos pa recorrer el tablero por amplitud lolsin.
from collections import deque
from functools import lru_cache

from motor import (ROJO, SALTOS_YOSHI, TAMANO, VERDE, copiar, ganador,
                   juego_terminado, mover, movimientos_validos)


PROFUNDIDADES = {"principiante": 2, "intermedio": 4, "experto": 6}  # cada salto cuenta como un nivel
INFINITO = float("inf")


#============================ Distancias y heuristica ==========================

# Las distancias solo dependen de la casilla de salida y de los saltos del tablero
# Las guardamos porque en experto volvemos a mirar las mismas casillas un monton de veces.
@lru_cache(maxsize=TAMANO * TAMANO)
def _distancias_desde(origen):
    distancias = {origen: 0}
    pendientes = deque([origen])

    while pendientes:
        fila, columna = pendientes.popleft()  # sacamos la casilla mas vieja de la cola
        for cambio_fila, cambio_columna in SALTOS_YOSHI:
            nueva_fila = fila + cambio_fila
            nueva_columna = columna + cambio_columna
            if 0 <= nueva_fila < TAMANO and 0 <= nueva_columna < TAMANO:
                destino = (nueva_fila, nueva_columna)
                if destino not in distancias:  # la primera vez que llegamos ya usamos el minimo de saltos
                    distancias[destino] = distancias[(fila, columna)] + 1
                    pendientes.append(destino)

    return distancias


def _mejor_oportunidad(juego, jugador):
    # para estimar la distancia hacemos de cuenta que el rival no estorba
    # cuando el arbol prueba el salto de verdad, ahi si valida la casilla del otro
    distancias = _distancias_desde(juego["pos"][jugador])
    mejor = 0

    # nos quedamos con la mejor moneda. con el +1, hasta la que esta a un sato
    # aporta solo la mitad de lo que valdria recogerla de verdad
    for casilla, valor in juego["monedas"].items():
        oportunidad = valor / (distancias[casilla] + 1)
        mejor = max(mejor, oportunidad)

    return mejor


def _utilidad_terminal(juego):
    # con el tablero vacio el resultado ya se sabe. Verde gana -> +inf, rojo gana -> -inf, empate -> 0.
    resultado = ganador(juego)
    if resultado == VERDE:
        return INFINITO
    if resultado == ROJO:
        return -INFINITO
    return 0


def evaluar(juego):
    # miramos todo desde el verde, incluso cuando le toca al rojo
    # el factor 4 hace que un punto de ventaja pese mas que la cercania de las monedas
    diferencia = juego["puntos"][VERDE] - juego["puntos"][ROJO]
    oportunidad_verde = _mejor_oportunidad(juego, VERDE)
    oportunidad_rojo = _mejor_oportunidad(juego, ROJO)
    return 4 * diferencia + oportunidad_verde - oportunidad_rojo


def _distancia_a_moneda(posicion, monedas):
    distancias = _distancias_desde(posicion)
    return min(distancias[casilla] for casilla in monedas)


def _evaluar_recoleccion(juego):
    # cuando el papuganador ya esta decidido, buscamos dejar la menor cantidad de monedas
    # La distancia pesa menos de 1, asi que solo desempata si queda la misma cantidad de monedas
    distancia = _distancia_a_moneda(juego["pos"][VERDE], juego["monedas"])
    return -len(juego["monedas"]) - distancia / (TAMANO * TAMANO)


#========================= Arbol Minimax ========================================================

class Nodo:
    def __init__(self, jugador, profundidad, padre=None, movimiento=None):
        self.tipo = "MAX" if jugador == VERDE else "MIN"
        self.profundidad = profundidad
        # MAX arranca por debajo de todo y MIN por encima. ya luego lueguin los hijos les pasan valores
        self.utilidad = -INFINITO if self.tipo == "MAX" else INFINITO
        self.padre = padre
        self.movimiento = movimiento


def construir_arbol(juego, profundidad_maxima, heuristica=evaluar, *, cerrar_partida=False):
    if type(profundidad_maxima) is not int or profundidad_maxima < 0:
        raise ValueError("La profundidad debe ser un entero no negativo")

    raiz = Nodo(juego["turno"], 0)
    #la pila nos dice cual nodo expandir. La lista por niveles nos sirve despues
    # para devolvernos desde lo mas profundo hasta la raiz, sin saltarnos ningun padre
    niveles = [[raiz]] + [[] for _ in range(profundidad_maxima)]
    pendientes = [(raiz, juego)]
    evaluar_hoja = _evaluar_recoleccion if cerrar_partida else heuristica

    while pendientes:
        nodo, estado = pendientes.pop()
        #OJO VIVO, se puede acabar la partida ANTES de llegar al limite
        #en modo cierre, entre dos finales preferimos el que llega en menos jugadas
        if juego_terminado(estado):
            nodo.utilidad = (
                profundidad_maxima - nodo.profundidad if cerrar_partida
                else _utilidad_terminal(estado)
            )
            continue
        if nodo.profundidad == profundidad_maxima:
            # quedan monedas y ya no miramos mas adlante, toca estimar lo que vale esta hoja
            nodo.utilidad = evaluar_hoja(estado)
            continue

        jugador = estado["turno"]
        for destino in movimientos_validos(estado, jugador):
            # cada hijo juega en su propia copia. Si todos usaran el mismo estado
            # una rama se llevaria las monedas de las otras xd.
            siguiente = copiar(estado)
            mover(siguiente, jugador, destino)
            # mover ya cambio el turno, por eso al hijo le toca el otro tipo de nodo.
            hijo = Nodo(siguiente["turno"], nodo.profundidad + 1, nodo, destino)
            niveles[hijo.profundidad].append(hijo)
            pendientes.append((hijo, siguiente))

    return niveles


def propagar_utilidades(niveles):
    # nos devolvemos por niveles. Cada hijo le cuenta al padre cuanto vale su rama
    # y el padre se queda con el maximo o el minimo segun a quien le toque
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
    # si el que va perdiendo alcanza a empatar recogiendo TODAS, seguimos jugando por puntos
    # si ni asi le da, buscamos cerrar. Antes el verde podia dar vueltas para aplazar la derrota
    # si nos pasan una heuristica propia, dejamos que esa decida como se valora la rama
    cerrar_partida = heuristica is evaluar and abs(diferencia) > sum(monedas.values())
    niveles = construir_arbol(juego, PROFUNDIDADES[dificultad], heuristica,
                              cerrar_partida=cerrar_partida)
    propagar_utilidades(niveles)

    if cerrar_partida:
        #si dos ramas prometen lo mismo, preferimos el salto que ya nos acerca a una moneda
        mejor_nodo = max(niveles[1], key=lambda nodo: (
            nodo.utilidad, -_distancia_a_moneda(nodo.movimiento, monedas)
        ))
        return mejor_nodo.movimiento

    # cada hijo de la raiz queda con el menor valor que el rojo puede forzar tras ese salto
    # de esos valores escogemos el mayor, que es lo mejor que puede asegurar el verde en este arbol
    mejor_nodo = max(niveles[1], key=lambda nodo: nodo.utilidad)
    return mejor_nodo.movimiento
