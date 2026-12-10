import random

TAMANO = 8
CASILLAS_CENTRALES = [(3, 3), (3, 4), (4, 3), (4, 4)]
SALTOS_YOSHI = [(-2, -1), (-2, 1), (-1, -2), (-1, 2),
                  (1, -2), (1, 2), (2, -1), (2, 1)]
NUM_MONEDAS_NORMALES = 9
VALOR_ESPECIAL = 3
VALOR_NORMAL = 1

VERDE = "verde"
ROJO = "rojo"


#============================ el tablero inicial =========================

def crear_juego():
    # monedas: fila,columna -> valor
    monedas = {}
    for casilla in CASILLAS_CENTRALES:
        monedas[casilla] = VALOR_ESPECIAL

    libres = []
    for fila in range(TAMANO):
        for columna in range(TAMANO):
            if (fila, columna) not in monedas:
                libres.append((fila, columna))

    # sample lo q hace es sacar casillas sin repetir. Las especiales ya quedaron por fuera de libres
    for casilla in random.sample(libres, NUM_MONEDAS_NORMALES):
        monedas[casilla] = VALOR_NORMAL

    libres = []
    for fila in range(TAMANO):
        for columna in range(TAMANO):
            if (fila, columna) not in monedas:
                libres.append((fila, columna))

    # Volvimos a sacar las libres con TODAS las monedas puestas. De ahi salen los ioshis
    pos_verde, pos_rojo = random.sample(libres, 2)

    juego = {
        "monedas": monedas,
        "pos": {VERDE: pos_verde, ROJO: pos_rojo},
        "puntos": {VERDE: 0, ROJO: 0},
        "turno": VERDE,   # la maquina VERDE siempre emieza
    }
    return juego


#========================= movimientos y puntuacion =====================================

def oponente(jugador):
    if jugador == VERDE:
        return ROJO
    return VERDE


def movimientos_validos(juego, jugador):
    fila, columna = juego["pos"][jugador]
    casilla_oponente = juego["pos"][oponente(jugador)]
    movimientos = []

    for cambio_fila, cambio_columna in SALTOS_YOSHI:
        nueva_fila = fila + cambio_fila
        nueva_columna = columna + cambio_columna
        # aca se valida o revisa donde cae el papulince. OJO VIVO esto es para evitar salirse o caerle encima al otro
        if nueva_fila < 0 or nueva_fila >= TAMANO:
            continue
        if nueva_columna < 0 or nueva_columna >= TAMANO:
            continue
        if (nueva_fila, nueva_columna) == casilla_oponente:
            continue
        movimientos.append((nueva_fila, nueva_columna))

    return movimientos


def mover(juego, jugador, destino):
    #validamos todo antes de tocar el estado. Esto lo usan la interfaz y miimax
    if juego_terminado(juego):
        raise ValueError("El juego ya termino")
    if jugador != juego["turno"]:
        raise ValueError("No es el turno del jugador " + jugador)
    if destino not in movimientos_validos(juego, jugador):
        raise ValueError("Movimiento invalido: " + str(destino))

    juego["pos"][jugador] = destino

    if destino in juego["monedas"]:
        juego["puntos"][jugador] += juego["monedas"][destino]
        del juego["monedas"][destino]  # ya se la llevo este yoshi, se saca del tablero

    juego["turno"] = oponente(jugador)


def juego_terminado(juego):
    # anque el marcador ya tenga ganador asegurado, seguimos hasta la ultima moneda
    return len(juego["monedas"]) == 0


def ganador(juego):
    if not juego_terminado(juego):
        return None
    if juego["puntos"][VERDE] > juego["puntos"][ROJO]:
        return VERDE
    if juego["puntos"][ROJO] > juego["puntos"][VERDE]:
        return ROJO
    return "empate"


def copiar(juego):
    # copiamos tambien los diccionarios de adentro. Con solo copiar el de afuera
    # minimax se pone a recoger monedas de la partida real xd.
    return {
        "monedas": dict(juego["monedas"]),
        "pos": dict(juego["pos"]),
        "puntos": dict(juego["puntos"]),
        "turno": juego["turno"],
    }


def mostrar(juego):
    for fila in range(TAMANO):
        linea = ""
        for columna in range(TAMANO):
            if juego["pos"][VERDE] == (fila, columna):
                linea += " V "
            elif juego["pos"][ROJO] == (fila, columna):
                linea += " R "
            elif (fila, columna) in juego["monedas"]:
                linea += " " + str(juego["monedas"][(fila, columna)]) + " "
            else:
                linea += " . "
        print(linea)
    print("Verde:", juego["puntos"][VERDE], " Rojo:", juego["puntos"][ROJO],
          " Turno:", juego["turno"])


if __name__ == "__main__":
    #esto es pa revisar un tablero en consola corriendo motor.py directo
    juego = crear_juego()
    mostrar(juego)
