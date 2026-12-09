# Monta o vídeo "Resumo da semana" (vertical 1080x1920, com narração) a partir das notícias do site.
# Roda no GitHub Actions todo domingo (veja .github/workflows/semana.yml).
import json, os, re, subprocess, sys, tempfile, unicodedata
from datetime import datetime, timedelta, timezone
from PIL import Image, ImageDraw, ImageFont

TZ = timezone(timedelta(hours=-3))
AGORA = datetime.now(TZ)
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fontes")
SAIDA = os.path.join(RAIZ, "midia")
W, H = 1080, 1920
try:
    import imageio_ffmpeg
    FF = imageio_ffmpeg.get_ffmpeg_exe()
except Exception:
    FF = "ffmpeg"
CORES = {"Polícia": (198, 40, 40), "Política": (29, 79, 138), "Saúde": (15, 138, 95), "Educação": (106, 63, 181), "Esporte": (10, 125, 59),
         "Cultura": (176, 36, 122), "Economia": (154, 100, 0), "Cidade": (228, 92, 4), "Região": (11, 111, 143)}
EVITAR = ["morre", "morte", "morto", "mortos", "assassin", "homicid", "estupro", "abuso", "esfaque", "baleado", "tiro", "crianca", "corpo"]
f = lambda n, b=True: ImageFont.truetype(os.path.join(FON, "DejaVuSans-Bold.ttf" if b else "DejaVuSans.ttf"), n)


def sa(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def fundo():
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(58 - 48 * t), int(123 - 87 * t), int(224 - 125 * t)))
    for x in range(-H, W, 90):
        d.line([(x, 0), (x + H, H)], fill=(70, 135, 230), width=26)
    d.rectangle([0, H - 170, W, H], fill=(10, 22, 51))
    d.rectangle([0, H - 178, W, H - 170], fill=(245, 197, 66))
    m = f(52)
    d.text((W // 2 - (d.textlength("Noticiário Oeirense", font=m)) // 2, H - 118), "Noticiário ", font=m, fill="white")
    d.text((W // 2 - (d.textlength("Noticiário Oeirense", font=m)) // 2 + d.textlength("Noticiário ", font=m), H - 118), "Oeirense", font=m, fill=(245, 197, 66))
    return im, d


def quebra(d, txt, fonte, larg):
    linhas, l = [], ""
    for p in txt.split():
        t = (l + " " + p).strip()
        if d.textlength(t, font=fonte) > larg and l:
            linhas.append(l)
            l = p
        else:
            l = t
    linhas.append(l)
    return linhas


def texto_sombra(d, xy, t, fonte, cor="white"):
    d.text((xy[0] + 4, xy[1] + 5), t, font=fonte, fill=(5, 20, 60))
    d.text(xy, t, font=fonte, fill=cor)


def tela_abertura(ini, fim):
    im, d = fundo()
    icone = os.path.join(RAIZ, "icone-512.png")
    if os.path.exists(icone):
        ic = Image.open(icone).convert("RGBA").resize((420, 420))
        im.paste(ic, ((W - 420) // 2, 330), ic)
    for i, (t, tam) in enumerate([("RESUMO", 120), ("DA SEMANA", 96)]):
        fo = f(tam)
        texto_sombra(d, ((W - d.textlength(t, font=fo)) // 2, 830 + i * 140), t, fo)
    s = f"{ini.day:02d}/{ini.month:02d} a {fim.day:02d}/{fim.month:02d}"
    fo = f(56)
    d.rounded_rectangle([(W - d.textlength(s, font=fo)) // 2 - 40, 1130, (W + d.textlength(s, font=fo)) // 2 + 40, 1230], 24, fill=(181, 31, 20), outline="white", width=4)
    d.text(((W - d.textlength(s, font=fo)) // 2, 1148), s, font=fo, fill="white")
    return im


def tela_noticia(i, n):
    im, d = fundo()
    num = f(220)
    texto_sombra(d, (70, 150), f"{i}", num, (255, 243, 176))
    cor = CORES.get(n.get("c"), (228, 92, 4))
    tg = n.get("c", "Notícia").upper()
    fo = f(46)
    d.rounded_rectangle([70, 470, 70 + d.textlength(tg, font=fo) + 56, 550], 18, fill=cor, outline="white", width=4)
    d.text((98, 484), tg, font=fo, fill="white")
    for tam in (84, 76, 68, 60, 54):
        ft = f(tam)
        L = quebra(d, n["t"], ft, W - 150)
        if len(L) * tam * 1.2 <= 760:
            break
    y = 610
    for l in L[:8]:
        texto_sombra(d, (70, y), l, ft)
        y += int(tam * 1.2)
    d.rounded_rectangle([70, H - 330, W - 70, H - 230], 22, fill=(255, 255, 255))
    fo2 = f(38, False)
    fonte = "Fonte: " + n.get("f", "")
    d.text((100, H - 305), fonte[:48], font=fo2, fill=(36, 65, 94))
    return im


def tela_final():
    im, d = fundo()
    for i, (t, tam, cor) in enumerate([("Siga o", 80, "white"), ("@noticiariooeirense", 70, (255, 243, 176)),
                                       ("Notícias o dia todo", 60, "white"), ("🔗 link na bio", 60, "white")]):
        fo = f(tam)
        t = t.replace("🔗 ", "")
        texto_sombra(d, ((W - d.textlength(t, font=fo)) // 2, 560 + i * 190), t, fo, cor)
    return im


def falar(txt, arq):
    if os.environ.get("SEM_VOZ"):
        dur = max(2.5, len(txt.split()) / 2.6)
        subprocess.run([FF, "-loglevel", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", f"{dur:.2f}", arq], check=True)
        return
    subprocess.run(["edge-tts", "--voice", "pt-BR-AntonioNeural", "--rate=+0%", "--text", txt, "--write-media", arq], check=True, timeout=120)


def duracao(arq):
    o = subprocess.run([FF, "-i", arq], capture_output=True, text=True)
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", o.stderr)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 3.0


def main():
    d = json.load(open(os.path.join(RAIZ, "dados.json"), encoding="utf-8"))
    ini = AGORA - timedelta(days=7)
    lim = ini.strftime("%Y-%m-%d")
    N = [n for n in d.get("noticias", []) if n.get("d", "") >= lim and not any(x in sa(n["t"] + " " + n.get("s", "")) for x in EVITAR)]
    N.sort(key=lambda n: (n.get("dest", 0), n.get("lo", 0), n.get("d", ""), n.get("h") or ""), reverse=True)
    top = N[:5]
    if len(top) < 3:
        print("poucas notícias na semana; sem vídeo")
        return
    os.makedirs(SAIDA, exist_ok=True)
    tmp = tempfile.mkdtemp()
    cenas = [(tela_abertura(ini, AGORA), "Noticiário Oeirense. Este é o resumo da semana, com as notícias que mais marcaram a cidade e a região.")]
    ordem = ["Em primeiro lugar", "Em segundo", "Em terceiro", "Em quarto", "E em quinto"]
    for i, n in enumerate(top, 1):
        frase = n["t"].rstrip(".") + "."
        cenas.append((tela_noticia(i, n), f"{ordem[i-1]}: {frase}"))
    cenas.append((tela_final(), "Essas e outras notícias você acompanha no Noticiário Oeirense. Siga a gente e mande a sua notícia pelo WhatsApp."))
    partes = []
    for k, (im, fala) in enumerate(cenas):
        png, mp3, mp4 = [os.path.join(tmp, f"c{k}.{x}") for x in ("png", "mp3", "mp4")]
        im.save(png)
        falar(fala, mp3)
        dur = duracao(mp3) + 0.6
        subprocess.run([FF, "-loglevel", "error", "-y", "-loop", "1", "-framerate", "30", "-i", png, "-i", mp3,
                        "-filter_complex", f"[0:v]scale=1080:1920,zoompan=z='min(zoom+0.0006,1.06)':d={int(dur*30)}:s=1080x1920:fps=30,fade=t=in:st=0:d=0.3,fade=t=out:st={dur-0.3:.2f}:d=0.3[v];[1:a]apad[a]",
                        "-map", "[v]", "-map", "[a]", "-t", f"{dur:.2f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
                        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2", mp4], check=True)
        partes.append(mp4)
    lst = os.path.join(tmp, "l.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in partes))
    final = os.path.join(SAIDA, "resumo-semana.mp4")
    subprocess.run([FF, "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", final], check=True)
    leg = "🗞️ RESUMO DA SEMANA\n\n" + "\n".join(f"{i}️⃣ {n['t']}" for i, n in enumerate(top, 1)) + \
          "\n\n🔗 Todas as notícias no site (link na bio)\n📲 Mande sua notícia: (89) 99409-7086\n\n#Oeiras #OeirasPI #Piauí #NoticiárioOeirense #ResumoDaSemana"
    json.dump({"gerado": AGORA.strftime("%Y-%m-%dT%H:%M:00-03:00"), "video": "https://noticiariooeirense.github.io/midia/resumo-semana.mp4",
               "legenda": leg, "titulos": [n["t"] for n in top]}, open(os.path.join(SAIDA, "resumo-semana.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("vídeo pronto:", final, round(sum(duracao(p) for p in partes), 1), "s")


if __name__ == "__main__":
    main()
