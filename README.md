# Yoshi’s Battle — Proyecto 2 de Inteligencia Artificial

Dos Yoshis se mueven como caballos de ajedrez en un tablero de 8 × 8 y compiten por recolectar monedas. Gana quien acumule más puntos cuando se agoten las monedas. La máquina controla al Yoshi verde y elige sus jugadas con Minimax a profundidad 2, 4 o 6, según la dificultad.

Clona el repositorio con: `git clone https://github.com/TofiTurtle/proyecto-ia-2`

## Ejecución

Necesitas Python 3.10 o superior Desde la carpeta del repositorio, ejecuta este comando para generar y mostrar un tablero inicial en la terminal:

```bash
python3 motor.py
```

Para ejecutar las pruebas de Minimax y de la heurística:

```bash
python3 -m unittest -v
```

OJO! este comando cubre todas las pruebas INCLUYENDO interfaz (asi que asegurese de antes tener pygame instalado).
Si desea probar aisladamente MINIMAX y la heuristica, el comando a ejecutar seria:

```bash
python -m unittest -v test_minimax test_heuristica
```

## Juego completo en Windows

Requiere Python 3 y Pygame. Probado con Python 3.13.7 y Pygame Community Edition 2.5.8, que se importa como `pygame`.

Desde la raíz del proyecto, crea y activa el entorno virtual e instala la dependencia:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

Si PowerShell impide ejecutar el script de activación, puedes usar directamente el intérprete del entorno:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

En el menú, selecciona **Principiante**, **Intermedio** o **Experto** y haz clic en **Iniciar partida**. La máquina (verde) juega primero. En tu turno, haz clic en una casilla resaltada para mover al Yoshi rojo. Usa **Nueva partida** para reiniciar con la misma dificultad o **Volver al menú** para elegir otra.

Para ejecutar las pruebas del motor, Minimax, la heurística y la interfaz, usa el intérprete del entorno:

```powershell
.\.venv\Scripts\python.exe -B -m unittest -v
```
