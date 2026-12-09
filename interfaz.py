import logging
from queue import Empty, Queue
from threading import Thread

import pygame

from minimax import PROFUNDIDADES, elegir_movimiento
from motor import (ROJO, TAMANO, VERDE, copiar, crear_juego, ganador,
                   juego_terminado, mover, movimientos_validos)


VENTANA = (960, 696)
CASILLA = 64
TABLERO = pygame.Rect(48, 132, CASILLA * TAMANO, CASILLA * TAMANO)
FONDO = "#e9edda"
CREMA = "#fff9e7"
TINTA = "#203e32"
VERDE_OSCURO = "#245f48"
ORO = "#ffcd65"

# Arte original. Cada carácter representa un píxel del sprite.
PIXEL_ART = (
    ".......###......",
    "......#vvv#.....",
    ".....#vwbvv#....",
    ".....#vwbvv###..",
    ".....#vvvvvvvv#.",
    ".....#vvvwwvvv#.",
    "......#wwww###..",
    "..#..#kvww#.....",
    ".#v##vvvvww#....",
    ".#vvvvvvvww#....",
    "..##vvvvvv#.....",
    "....#vvv##o#....",
    "....#v##.###....",
    "...#oo#.........",
    "...####.........",
)


def crear_sprite(color):
    cuerpo, sombra = ("#59b75a", "#328756") if color == VERDE else ("#e76553", "#a92f3a")
    paleta = {"#": "#25362f", "v": cuerpo, "k": sombra,
              "w": "#fff6d8", "b": "#142921", "o": "#efaa47"}
    sprite = pygame.Surface((16, len(PIXEL_ART)), pygame.SRCALPHA)
    for fila, linea in enumerate(PIXEL_ART):
        for columna, pixel in enumerate(linea):
            if pixel != ".":
                sprite.set_at((columna, fila), paleta[pixel])
    return pygame.transform.scale(sprite, (48, 45))


def posicion_tablero(posicion):
    if not TABLERO.collidepoint(posicion):
        return None
    x, y = posicion
    return (y - TABLERO.top) // CASILLA, (x - TABLERO.left) // CASILLA


def calcular_jugada(resultados, partida, estado, dificultad):
    try:
        destino = elegir_movimiento(estado, dificultad)
    except Exception as error:
        logging.exception("Falló el cálculo de Minimax")
        resultados.put((partida, None, f"{type(error).__name__}: {error}"))
    else:
        resultados.put((partida, destino, None))


class Partida:
    def __init__(self):
        self.juego = None
        self.dificultad = None
        self.error = None
        self.numero = 0
        self.resultados = Queue()
        self.hilo = None

    def iniciar(self, dificultad):
        self.numero += 1
        self.juego = crear_juego()
        self.dificultad = dificultad
        self.error = None

    def volver(self):
        self.numero += 1
        self.juego = None
        self.error = None

    def destinos_rojo(self):
        if (self.juego is None or self.error or juego_terminado(self.juego)
                or self.juego["turno"] != ROJO):
            return []
        return movimientos_validos(self.juego, ROJO)

    def jugar_rojo(self, posicion):
        destino = posicion_tablero(posicion)
        if destino in self.destinos_rojo():
            mover(self.juego, ROJO, destino)

    def actualizar(self):
        try:
            partida, destino, error = self.resultados.get_nowait()
        except Empty:
            pass
        else:
            self.aplicar_resultado(partida, destino, error)

        if (self.juego is None or self.error or juego_terminado(self.juego)
                or self.juego["turno"] != VERDE or self.hilo is not None):
            return
        self.hilo = Thread(
            target=calcular_jugada,
            args=(self.resultados, self.numero, copiar(self.juego), self.dificultad),
            daemon=True,
        )
        self.hilo.start()

    def aplicar_resultado(self, partida, destino, error):
        self.hilo = None
        if (partida != self.numero or self.juego is None
                or juego_terminado(self.juego) or self.juego["turno"] != VERDE):
            return
        if error:
            self.error = error
            return
        try:
            mover(self.juego, VERDE, destino)
        except ValueError:
            self.error = f"Minimax devolvió un destino inválido: {destino!r}"
            logging.error(self.error)


OPCIONES = {
    dificultad: pygame.Rect(274, 294 + 52 * indice, 412, 44)
    for indice, dificultad in enumerate(PROFUNDIDADES)
}
INICIAR = pygame.Rect(274, 471, 412, 54)
SALIR = pygame.Rect(274, 541, 412, 44)
VOLVER = pygame.Rect(623, 524, 264, 44)
NUEVA = pygame.Rect(623, 577, 264, 44)


class Interfaz:
    def __init__(self, pantalla):
        self.pantalla = pantalla
        self.partida = Partida()
        self.seleccion = next(iter(PROFUNDIDADES))
        self.sprites = {color: crear_sprite(color) for color in (VERDE, ROJO)}
        self.fuentes = {}
        self.activa = True

    def texto(self, texto, posicion, tamano=22, color=TINTA, centrado=False):
        if tamano not in self.fuentes:
            self.fuentes[tamano] = pygame.font.Font(None, tamano)
        imagen = self.fuentes[tamano].render(texto, True, color)
        rect = imagen.get_rect()
        if centrado:
            rect.center = posicion
        else:
            rect.topleft = posicion
        self.pantalla.blit(imagen, rect)

    def boton(self, rect, etiqueta, seleccionado=False):
        fondo = VERDE_OSCURO if seleccionado else CREMA
        if rect.collidepoint(pygame.mouse.get_pos()):
            fondo = "#32785d" if seleccionado else "#eee7cb"
        pygame.draw.rect(self.pantalla, fondo, rect, border_radius=8)
        pygame.draw.rect(self.pantalla, VERDE_OSCURO, rect, 2, border_radius=8)
        self.texto(etiqueta, rect.center, 25, CREMA if seleccionado else TINTA, True)

    def clic(self, posicion):
        juego = self.partida.juego
        if juego is None:
            for dificultad, rect in OPCIONES.items():
                if rect.collidepoint(posicion):
                    self.seleccion = dificultad
                    return
            if INICIAR.collidepoint(posicion):
                self.partida.iniciar(self.seleccion)
            elif SALIR.collidepoint(posicion):
                self.activa = False
        elif VOLVER.collidepoint(posicion):
            self.partida.volver()
        elif NUEVA.collidepoint(posicion):
            self.partida.iniciar(self.partida.dificultad)
        else:
            self.partida.jugar_rojo(posicion)

    def dibujar_menu(self):
        pygame.draw.rect(self.pantalla, CREMA, (235, 79, 490, 553), border_radius=22)
        pygame.draw.rect(self.pantalla, VERDE_OSCURO, (235, 79, 490, 553), 3, border_radius=22)
        self.pantalla.blit(self.sprites[VERDE], (412, 116))
        self.pantalla.blit(self.sprites[ROJO], (500, 116))
        self.texto("Yoshi's Battle", (480, 204), 64, centrado=True)
        self.texto("Elige una dificultad", (480, 261), 26, centrado=True)
        for dificultad, rect in OPCIONES.items():
            etiqueta = f"{dificultad.capitalize()}  ·  Profundidad {PROFUNDIDADES[dificultad]}"
            self.boton(rect, etiqueta, dificultad == self.seleccion)
        self.boton(INICIAR, "Iniciar partida", True)
        self.boton(SALIR, "Salir")

    def dibujar_tablero(self, juego):
        pygame.draw.rect(self.pantalla, TINTA, TABLERO.inflate(12, 12), border_radius=8)
        destinos = self.partida.destinos_rojo()
        for fila in range(TAMANO):
            for columna in range(TAMANO):
                posicion = fila, columna
                rect = pygame.Rect(TABLERO.x + columna * CASILLA,
                                   TABLERO.y + fila * CASILLA, CASILLA, CASILLA)
                fondo = "#dce9b9" if (fila + columna) % 2 == 0 else "#a6c27c"
                pygame.draw.rect(self.pantalla, fondo, rect)
                if posicion in destinos:
                    pygame.draw.rect(self.pantalla, VERDE_OSCURO, rect.inflate(-8, -8),
                                     3, border_radius=6)
                    if posicion not in juego["monedas"]:
                        pygame.draw.circle(self.pantalla, VERDE_OSCURO, rect.center, 5)
                valor = juego["monedas"].get(posicion)
                if valor:
                    color = ORO if valor == 1 else "#f08351"
                    pygame.draw.circle(self.pantalla, "#79502c", rect.center, 15)
                    pygame.draw.circle(self.pantalla, color, rect.center, 12)
                    self.texto(str(valor), rect.center, 22, "#442d21", True)
                for color, casilla in juego["pos"].items():
                    if posicion == casilla:
                        sprite = self.sprites[color]
                        self.pantalla.blit(sprite, sprite.get_rect(center=rect.center))

    def dibujar_partida(self):
        juego = self.partida.juego
        self.texto("Yoshi's Battle", (48, 47), 53)
        self.dibujar_tablero(juego)
        pygame.draw.rect(self.pantalla, CREMA, (598, 126, 314, 524), border_radius=16)
        dificultad = self.partida.dificultad
        self.texto(dificultad.capitalize(), (623, 151), 34)
        self.texto(f"Profundidad {PROFUNDIDADES[dificultad]}", (624, 187), 23)
        for color, nombre, y in ((VERDE, "Máquina", 224), (ROJO, "Jugador", 297)):
            pygame.draw.rect(self.pantalla, "#edf0dd", (623, y, 264, 58), border_radius=8)
            self.pantalla.blit(self.sprites[color], (632, y + 6))
            self.texto(nombre, (693, y + 18), 27)
            self.texto(str(juego["puntos"][color]), (851, y + 29), 33, centrado=True)

        if juego_terminado(juego):
            mensaje = {VERDE: "Ganó la máquina", ROJO: "¡Ganaste!", "empate": "Empate"}
            estado = mensaje[ganador(juego)]
            detalle = "Partida finalizada"
        elif self.partida.error:
            estado = "Turno de la máquina"
            detalle = "Error de Minimax. Consulta la consola."
        elif juego["turno"] == VERDE:
            estado = "Turno de la máquina"
            detalle = "La máquina está pensando…"
        else:
            estado = "Tu turno"
            detalle = "Elige una casilla resaltada."

        pygame.draw.rect(self.pantalla, VERDE_OSCURO, (623, 383, 264, 108), border_radius=8)
        self.texto(estado, (755, 417), 30, CREMA, True)
        self.texto(detalle, (755, 455), 18, CREMA, True)
        self.boton(VOLVER, "Volver al menú")
        self.boton(NUEVA, "Nueva partida")

    def ejecutar(self):
        reloj = pygame.time.Clock()
        while self.activa:
            for evento in pygame.event.get():
                if evento.type == pygame.QUIT:
                    self.activa = False
                    break
                if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                    self.clic(evento.pos)
            if not self.activa:
                break

            self.pantalla.fill(FONDO)
            if self.partida.juego is None:
                self.dibujar_menu()
            else:
                self.dibujar_partida()
            pygame.display.flip()
            self.partida.actualizar()
            reloj.tick(60)
