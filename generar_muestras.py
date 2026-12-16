import random
import subprocess
from pathlib import Path

ORIGEN = Path("videos/completos")
DESTINO = Path("videos/muestras")
DURACION = 25

DESTINO.mkdir(parents=True, exist_ok=True)

for video in ORIGEN.iterdir():
    if video.suffix.lower() not in [".mp4", ".mkv", ".mov", ".avi"]:
        continue

    try:
        resultado = subprocess.check_output([
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(video)
        ], text=True)

        duracion_total = float(resultado.strip())

        if duracion_total < DURACION:
            print(f"Video demasiado corto: {video.name}")
            continue

        inicio = random.uniform(0, duracion_total - DURACION)
        salida = DESTINO / f"{video.stem}.mp4"

        subprocess.run([
            "ffmpeg", "-y",
            "-ss", str(inicio),
            "-i", str(video),
            "-t", str(DURACION),
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "23",
            "-c:a", "aac",
            str(salida)
        ], check=True)

        print(f"Muestra creada: {salida.name}")

    except Exception as e:
        print(f"Error con {video.name}: {e}")

print("PROCESO TERMINADO")