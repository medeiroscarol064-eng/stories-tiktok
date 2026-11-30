"""Junta os stories de novos/ em vídeos verticais de até 3 stories, em saida/."""
import pathlib
import subprocess

POR_VIDEO = 3
FOTO_SEG = 5
ENTRADA = pathlib.Path("novos")
SAIDA = pathlib.Path("saida")
TEMP = pathlib.Path("temp")
SAIDA.mkdir(exist_ok=True)
TEMP.mkdir(exist_ok=True)

VF = ("scale=1080:1920:force_original_aspect_ratio=decrease,"
      "pad=1080:1920:(ow-iw)/2:(oh-ih)/2,fps=30,format=yuv420p")
COD = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
       "-c:a", "aac", "-ar", "44100", "-ac", "2"]
MUDO = ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]


def tem_audio(arq):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a",
                        "-show_entries", "stream=index", "-of", "csv=p=0", str(arq)],
                       capture_output=True, text=True)
    return bool(r.stdout.strip())


def padronizar(arq, destino):
    if arq.suffix == ".jpg":
        cmd = ["ffmpeg", "-y", "-loop", "1", "-t", str(FOTO_SEG), "-i", str(arq), *MUDO,
               "-t", str(FOTO_SEG), "-vf", VF, *COD, "-shortest", str(destino)]
    elif tem_audio(arq):
        cmd = ["ffmpeg", "-y", "-i", str(arq), "-vf", VF, *COD, str(destino)]
    else:
        cmd = ["ffmpeg", "-y", "-i", str(arq), *MUDO, "-map", "0:v", "-map", "1:a",
               "-vf", VF, *COD, "-shortest", str(destino)]
    subprocess.run(cmd, check=True, capture_output=True)


arquivos = sorted(ENTRADA.glob("*"))
for g in range(0, len(arquivos), POR_VIDEO):
    grupo = arquivos[g:g + POR_VIDEO]
    partes = []
    for i, arq in enumerate(grupo):
        destino = TEMP / f"{g}_{i}.mp4"
        padronizar(arq, destino)
        partes.append(destino)
    lista = TEMP / "lista.txt"
    lista.write_text("".join(f"file '{p.resolve()}'\n" for p in partes))
    final = SAIDA / f"tiktok_{grupo[0].stem}.mp4"
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lista),
                    "-c", "copy", str(final)], check=True, capture_output=True)
    print("pronto:", final)
