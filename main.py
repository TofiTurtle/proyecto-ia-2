import pygame

from interfaz import Interfaz, VENTANA


def main():
    pygame.display.init()
    pygame.font.init()
    try:
        pantalla = pygame.display.set_mode(VENTANA)
        pygame.display.set_caption("Yoshi's Battle")
        Interfaz(pantalla).ejecutar()
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
