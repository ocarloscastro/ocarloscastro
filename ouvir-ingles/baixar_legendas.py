"""
Ouvir Inglês: baixa as legendas dos canais em canais.csv e monta o índice do site.

Uso (no terminal, dentro desta pasta):
    python baixar_legendas.py                 baixa o que falta e monta o índice
    python baixar_legendas.py --por-canal 50  quantos vídeos por canal (padrão 40)
    python baixar_legendas.py --so-indice     só remonta o índice com o que já foi baixado
    python baixar_legendas.py --servir        abre o site no seu computador

Pode interromper com Ctrl+C a qualquer momento: na próxima vez ele continua de onde parou.
"""
import argparse
import csv
import hashlib
import html
import json
import random
import re
import socket
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent
CACHE = BASE / "cache"
CACHE_CANAIS = CACHE / "canais"
CACHE_LEG = CACHE / "legendas"
SITE = BASE / "site"
DADOS = SITE / "dados"

IDIOMAS = ["en", "en-US", "en-GB", "en-AU", "en-CA", "en-IN", "en-IE", "en-NZ", "en-ZA", "en-SG"]
DURACAO_MIN = 60          # ignora vídeos com menos de 1 minuto (Shorts, trailers)
DURACAO_MAX = 2 * 60 * 60  # e com mais de 2 horas (transmissões ao vivo)
TAMANHO_PARTE = 6_000_000  # bytes por arquivo do índice
PAUSA = (40, 90)           # segundos de espera entre um vídeo e outro (sorteado a cada vez)
CAFE_A_CADA = (15, 30)     # de quantas em quantas legendas faz um intervalo maior
CAFE = (5, 10)             # minutos desse intervalo maior
METODO_INICIAL = 1         # 1 = youtube-transcript-api, 2 = yt-dlp
DIAS_LISTA = 7             # a lista de vídeos de cada canal é atualizada a cada 7 dias


def precisa(modulo, pacote):
    try:
        return __import__(modulo)
    except ImportError:
        print(f"\nFalta instalar o pacote '{pacote}'. Rode:\n\n    python -m pip install -U \"yt-dlp[default]\" youtube-transcript-api\n")
        sys.exit(1)


def ler_canais():
    with open(BASE / "canais.csv", encoding="utf-8") as f:
        linhas = [l for l in csv.DictReader(f) if (l.get("handle") or "").strip()]
    for l in linhas:
        l["handle"] = l["handle"].strip().lstrip("@")
    return linhas


def listar_videos(canal, n, atualizar):
    """Lista os vídeos mais recentes do canal (usa o cache se for recente)."""
    arq = CACHE_CANAIS / f"{canal['handle']}.json"
    if arq.exists() and not atualizar:
        dados = json.loads(arq.read_text(encoding="utf-8"))
        if time.time() - dados["quando"] < DIAS_LISTA * 86400 and dados.get("pedidos", 0) >= n:
            return dados["videos"][:n]

    yt_dlp = precisa("yt_dlp", "yt-dlp")
    opcoes = {"extract_flat": "in_playlist", "playlistend": n * 3, "quiet": True, "no_warnings": True}
    url = f"https://www.youtube.com/@{canal['handle']}/videos"
    try:
        with yt_dlp.YoutubeDL(opcoes) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as e:
        print(f"  ! não consegui listar @{canal['handle']}: {str(e)[:120]}")
        return json.loads(arq.read_text(encoding="utf-8"))["videos"][:n] if arq.exists() else []

    videos = []
    for v in info.get("entries") or []:
        d = v.get("duration")
        if not v.get("id") or d is None or d < DURACAO_MIN or d > DURACAO_MAX:
            continue
        videos.append({"id": v["id"], "titulo": v.get("title") or ""})
        if len(videos) >= n:
            break
    arq.write_text(json.dumps({"quando": time.time(), "pedidos": n, "videos": videos}, ensure_ascii=False), encoding="utf-8")
    return videos


LIMPA_TAG = re.compile(r"\[[^\]]*\]|\([^)]*(?:music|applause|laughter|laughs|cheering)[^)]*\)", re.I)


def limpar(texto):
    t = html.unescape(texto or "")
    t = LIMPA_TAG.sub(" ", t)
    t = t.replace(">>", " ").replace("♪", " ")
    return re.sub(r"\s+", " ", t).strip()


class Bloqueado(Exception):
    pass


class Falhou(Exception):
    """Erro passageiro: o vídeo fica para a próxima rodada."""


def baixar_legenda(api, video_id):
    from xml.etree.ElementTree import ParseError
    from youtube_transcript_api import _errors as err

    sem = (err.NoTranscriptFound, err.TranscriptsDisabled, err.VideoUnavailable,
           err.AgeRestricted, err.VideoUnplayable, err.InvalidVideoId)
    bloqueio = (err.RequestBlocked, err.IpBlocked, err.PoTokenRequired, err.YouTubeRequestFailed)
    try:
        lista = api.list(video_id)
        t = lista.find_transcript(IDIOMAS)
        itens = t.fetch()
    except sem:
        return {"sem_legenda": True, "quando": time.time()}
    except bloqueio as e:
        raise Bloqueado(type(e).__name__)
    except err.CouldNotRetrieveTranscript:
        return {"sem_legenda": True, "quando": time.time()}
    except ParseError:
        raise Falhou("o YouTube devolveu a legenda vazia")
    except Exception as e:
        raise Falhou(type(e).__name__)

    frases = []
    for s in itens:
        txt = limpar(s.text)
        if txt:
            frases.append([round(s.start, 1), txt])
    return {"auto": bool(t.is_generated), "idioma": t.language_code, "frases": frases}


COOKIES = {}  # preenchido por --cookies / --cookies-navegador


class _Mudo:
    def debug(self, msg): pass
    def info(self, msg): pass
    def warning(self, msg): pass
    def error(self, msg): pass


def opcoes_ytdlp():
    o = {"quiet": True, "no_warnings": True, "skip_download": True, "logger": _Mudo(),
         "js_runtimes": {"deno": {}, "node": {}}, "remote_components": ["ejs:github"]}
    o.update(COOKIES)
    return o


def frases_json3(dados):
    """Converte a legenda no formato json3 do YouTube em [[segundos, texto], ...]."""
    frases = []
    for ev in dados.get("events") or []:
        if "segs" not in ev or ev.get("aAppend"):
            continue
        txt = limpar("".join(s.get("utf8", "") for s in ev["segs"]))
        if txt:
            frases.append([round(ev.get("tStartMs", 0) / 1000, 1), txt])
    return frases


def escolher_trilha(info):
    """Prefere legenda feita por pessoas; senão, a automática original em inglês."""
    def json3(lista):
        return next((f["url"] for f in lista or [] if f.get("ext") == "json3" and f.get("url")), None)

    manuais = info.get("subtitles") or {}
    for lang in IDIOMAS + sorted(k for k in manuais if k.startswith("en")):
        if json3(manuais.get(lang)):
            return json3(manuais[lang]), False, lang
    autos = info.get("automatic_captions") or {}
    for lang in ["en-orig"] + IDIOMAS:
        if json3(autos.get(lang)):
            return json3(autos[lang]), True, lang
    return None, None, None


def baixar_legenda_ytdlp(video_id):
    yt_dlp = precisa("yt_dlp", "yt-dlp")
    from yt_dlp.utils import DownloadError

    try:
        with yt_dlp.YoutubeDL(opcoes_ytdlp()) as ydl:
            info = ydl.extract_info(f"https://www.youtube.com/watch?v={video_id}", download=False)
            url, auto, lang = escolher_trilha(info)
            if not url:
                return {"sem_legenda": True, "quando": time.time()}
            corpo = ydl.urlopen(url).read()
    except DownloadError as e:
        msg = str(e).lower()
        if any(x in msg for x in ("not a bot", "sign in to confirm", "429", "too many requests", "rate-limit", "rate limit")):
            raise Bloqueado("yt-dlp")
        if any(x in msg for x in ("private", "unavailable", "removed", "members-only", "age", "premieres", "live event")):
            return {"sem_legenda": True, "quando": time.time()}
        raise Falhou(str(e).replace("ERROR: ", "")[:80])
    except Exception as e:
        if "429" in str(e):
            raise Bloqueado("yt-dlp")
        raise Falhou(type(e).__name__)
    if not corpo.strip():
        raise Falhou("o YouTube devolveu a legenda vazia")
    try:
        frases = frases_json3(json.loads(corpo))
    except ValueError:
        raise Falhou("legenda em formato inesperado")
    return {"auto": auto, "idioma": lang, "frases": frases}


def falta(video_id):
    """Ainda não baixado, ou marcado 'sem legenda' há mais de 7 dias (tenta de novo)."""
    arq = CACHE_LEG / f"{video_id}.json"
    if not arq.exists():
        return True
    try:
        r = json.loads(arq.read_text(encoding="utf-8"))
    except Exception:
        return True
    return bool(r.get("sem_legenda")) and time.time() - r.get("quando", 0) > DIAS_LISTA * 86400


BUSCA = {"handle": "_busca", "nome": "Busca no YouTube", "sotaque": "Vários", "categoria": "Palavras buscadas"}


def buscar_videos(palavra, n):
    """Procura no YouTube vídeos sobre a palavra (para palavras que faltaram no índice)."""
    yt_dlp = precisa("yt_dlp", "yt-dlp")
    o = opcoes_ytdlp()
    o.update({"extract_flat": "in_playlist", "skip_download": True})
    try:
        with yt_dlp.YoutubeDL(o) as ydl:
            info = ydl.extract_info(f"ytsearch{n * 3}:{palavra} meaning example english", download=False)
    except Exception as e:
        print(f"  ! não consegui buscar \"{palavra}\": {str(e)[:100]}")
        return []
    videos = []
    for v in info.get("entries") or []:
        d = v.get("duration")
        if v.get("id") and d and DURACAO_MIN <= d <= DURACAO_MAX:
            videos.append({"id": v["id"], "titulo": v.get("title") or ""})
        if len(videos) >= n:
            break
    return videos


def baixar(canais, por_canal, atualizar, ao_progresso=None, fila=None):
    yta = precisa("youtube_transcript_api", "youtube-transcript-api")
    api = yta.YouTubeTranscriptApi()
    CACHE_CANAIS.mkdir(parents=True, exist_ok=True)
    CACHE_LEG.mkdir(parents=True, exist_ok=True)

    if fila is None:
        print(f"\n1) Listando vídeos de {len(canais)} canais…")
        fila = []
        for c in canais:
            vids = listar_videos(c, por_canal, atualizar)
            novos = [v for v in vids if falta(v["id"])]
            print(f"  {c['nome']:<32} {len(vids):>3} vídeos, {len(novos):>3} para baixar")
            fila += [(c, v) for v in novos]
        # intercala os canais, para que uma interrupção não deixe só um canal pronto
        random.Random(42).shuffle(fila)

    if not fila:
        print("\nNada novo para baixar.")
        return

    print(f"\n2) Baixando legendas de {len(fila)} vídeos (dá para parar com Ctrl+C e continuar depois)…")
    ESPERAS = [5, 15, 30, 60, 60, 60]  # minutos
    esperas = list(ESPERAS)
    pausa = PAUSA
    proximo_cafe = random.randint(*CAFE_A_CADA)
    media = (PAUSA[0] + PAUSA[1]) / 2 + (sum(CAFE) / 2 * 60) / (sum(CAFE_A_CADA) / 2)
    horas = len(fila) * (media + 3) / 3600
    print(f"  Ritmo: uma legenda a cada {PAUSA[0]:.0f} a {PAUSA[1]:.0f} s, com intervalos de vez em quando.")
    print(f"  Estimativa: cerca de {horas:.0f} h se o YouTube não bloquear.\n")
    feitos = 0
    falhas = 0          # erros passageiros seguidos
    seguidos = 0        # vídeos baixados desde o último bloqueio
    ultimo_sem = None   # último vídeo marcado "sem legenda"
    metodos = [("caminho 1", lambda vid: baixar_legenda(api, vid)), ("caminho 2 (yt-dlp)", baixar_legenda_ytdlp)]
    if METODO_INICIAL == 2:
        metodos.reverse()
    m = 0               # caminho em uso
    trocas = 0          # trocas de caminho desde a última pausa
    i = 0

    def esperar():
        nonlocal esperas, pausa, ultimo_sem, trocas
        trocas = 0
        # um "sem legenda" logo antes do bloqueio provavelmente já era o bloqueio
        if ultimo_sem is not None:
            ultimo_sem.unlink(missing_ok=True)
            ultimo_sem = None
        if feitos and ao_progresso:
            ao_progresso()  # deixa o site pronto com o que já foi baixado
        if not esperas:
            print("\n  O YouTube continua bloqueando. Tente de novo daqui a algumas horas:")
            print("  o script continua de onde parou.")
            return False
        espera = esperas.pop(0)
        pausa = (min(pausa[0] * 1.5, PAUSA[0] * 3), min(pausa[1] * 1.5, PAUSA[1] * 3))  # e vai mais devagar depois
        volta = time.strftime("%H:%M", time.localtime(time.time() + espera * 60))
        print(f"\n  O YouTube pediu uma pausa (bloqueio temporário). Esperando {espera} min, até {volta}…")
        print("  Pode deixar a janela aberta: ele continua sozinho.\n")
        time.sleep(espera * 60)
        return True

    while i < len(fila):
        canal, v = fila[i]
        try:
            r = metodos[m][1](v["id"])
        except Bloqueado:
            seguidos = 0
            if trocas < len(metodos) - 1:  # antes de esperar, tenta pelo outro caminho
                trocas += 1
                m = (m + 1) % len(metodos)
                print(f"\n  Bloqueado. Tentando pelo {metodos[m][0]}…\n")
                continue
            if not esperar():
                break
            continue
        except Falhou as e:
            i += 1
            falhas += 1
            print(f"  [{i}/{len(fila)}] {canal['nome'][:20]:<20} {v['titulo'][:50]:<50} pulei ({e})")
            if falhas >= 3:
                falhas = 0
                seguidos = 0
                if trocas < len(metodos) - 1:
                    trocas += 1
                    m = (m + 1) % len(metodos)
                    print(f"\n  Muitas falhas seguidas. Tentando pelo {metodos[m][0]}…\n")
                elif not esperar():
                    break
            else:
                time.sleep(random.uniform(*pausa))
            continue
        r.update({"id": v["id"], "titulo": v["titulo"], "canal": canal["handle"]})
        arq = CACHE_LEG / f"{v['id']}.json"
        arq.write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8")
        ultimo_sem = arq if r.get("sem_legenda") else None
        feitos += 1
        falhas = 0
        trocas = 0
        seguidos += 1
        if seguidos >= 50:  # tudo tranquilo de novo: renova a paciência
            esperas = list(ESPERAS)
        i += 1
        marca = "sem legenda" if r.get("sem_legenda") else f"{len(r['frases'])} frases"
        print(f"  [{i}/{len(fila)}] {canal['nome'][:20]:<20} {v['titulo'][:50]:<50} {marca}")
        if ao_progresso and feitos % 25 == 0:
            ao_progresso()
        if feitos >= proximo_cafe:
            minutos = random.uniform(*CAFE)
            volta = time.strftime("%H:%M", time.localtime(time.time() + minutos * 60))
            print(f"\n  Intervalo para não parecer um robô: {minutos:.0f} min, até {volta}…\n")
            time.sleep(minutos * 60)
            proximo_cafe = feitos + random.randint(*CAFE_A_CADA)
        else:
            time.sleep(random.uniform(*pausa))
    print(f"\n  {feitos} vídeos baixados nesta rodada.")


def montar_indice(canais, silencioso=False):
    if not silencioso:
        print("\n3) Montando o índice do site…")
    canais = list(canais) + [BUSCA]
    pos = {c["handle"].lower(): i for i, c in enumerate(canais)}
    lista_canais = [[c["nome"], c["sotaque"], c["categoria"]] for c in canais]
    videos = []
    for arq in sorted(CACHE_LEG.glob("*.json")):
        try:
            r = json.loads(arq.read_text(encoding="utf-8"))
        except Exception:
            continue
        ci = pos.get(str(r.get("canal", "")).lower())
        if r.get("sem_legenda") or ci is None or not r.get("frases"):
            continue
        frases = [[int(round(s * 10)), t] for s, t in r["frases"]]
        videos.append([r["id"], r["titulo"], ci, 1 if r.get("auto") else 0, frases])

    if not videos:
        print("  Ainda não há legendas baixadas.")
        return
    if not any(v[2] == len(canais) - 1 for v in videos):
        lista_canais.pop()  # nenhuma palavra buscada ainda: não mostra essa categoria

    DADOS.mkdir(parents=True, exist_ok=True)
    for velho in DADOS.glob("parte-*.json"):
        velho.unlink()

    partes, atual, tamanho = [], [], 0
    for v in videos:
        t = len(json.dumps(v, ensure_ascii=False).encode("utf-8"))
        if atual and tamanho + t > TAMANHO_PARTE:
            partes.append(atual)
            atual, tamanho = [], 0
        atual.append(v)
        tamanho += t
    partes.append(atual)

    nomes = []
    for p in partes:
        corpo = json.dumps({"videos": p}, ensure_ascii=False, separators=(",", ":"))
        h = hashlib.sha1(corpo.encode("utf-8")).hexdigest()[:10]
        nome = f"parte-{h}.json"
        (DADOS / nome).write_text(corpo, encoding="utf-8")
        nomes.append(nome)

    total_frases = sum(len(v[4]) for v in videos)
    manifesto = {
        "gerado": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "canais": lista_canais,
        "partes": nomes,
        "videos": len(videos),
        "frases": total_frases,
    }
    (DADOS / "indice.json").write_text(json.dumps(manifesto, ensure_ascii=False, indent=1), encoding="utf-8")
    mb = sum((DADOS / n).stat().st_size for n in nomes) / 1e6
    if silencioso:
        print(f"  (site atualizado: {len(videos)} vídeos prontos para busca)")
        return
    n_frases = f"{total_frases:,}".replace(",", ".")
    print(f"  Pronto: {len(videos)} vídeos, {n_frases} frases, {mb:.1f} MB em {len(nomes)} arquivo(s).".replace(".0 MB", " MB"))
    print(f"  Pasta do site: {SITE}")


def servir(porta):
    import http.server
    import functools

    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
    except Exception:
        ip = None
    class SemCache(http.server.SimpleHTTPRequestHandler):
        def end_headers(self):
            # sempre a versão mais nova da página (os dados têm nome novo a cada índice)
            if not self.path.startswith("/dados/parte-"):
                self.send_header("Cache-Control", "no-cache")
            super().end_headers()

    handler = functools.partial(SemCache, directory=str(SITE))
    print(f"\nSite aberto em  http://localhost:{porta}")
    if ip:
        print(f"No celular ou tablet (mesma rede Wi-Fi):  http://{ip}:{porta}")
    print("Para fechar: Ctrl+C\n")
    http.server.ThreadingHTTPServer(("0.0.0.0", porta), handler).serve_forever()


def main():
    try:  # acentos corretos no terminal do Windows
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    p = argparse.ArgumentParser(description="Baixa legendas do YouTube e monta o índice do Ouvir Inglês.")
    p.add_argument("--por-canal", type=int, default=40, help="vídeos por canal (padrão 40)")
    p.add_argument("--so-indice", action="store_true", help="só remonta o índice")
    p.add_argument("--atualizar", action="store_true", help="busca vídeos novos mesmo com lista recente")
    p.add_argument("--palavras", help='procura vídeos com estas palavras, separadas por vírgula (ex.: "frenemy, kind of")')
    p.add_argument("--por-palavra", type=int, default=12, help="vídeos por palavra buscada (padrão 12)")
    p.add_argument("--canal", help="baixa só este canal (handle, ex.: TaskMaster)")
    p.add_argument("--pausa", nargs=2, type=float, metavar=("MIN", "MAX"), help="segundos entre legendas (padrão 40 90)")
    p.add_argument("--metodo", type=int, choices=[1, 2], default=1, help="começa pelo caminho 1 ou 2 (yt-dlp)")
    p.add_argument("--cookies-navegador", metavar="NAVEGADOR", help="usa o login do YouTube deste navegador (firefox, chrome, edge)")
    p.add_argument("--cookies", metavar="ARQUIVO", help="usa um arquivo cookies.txt exportado do navegador")
    p.add_argument("--servir", action="store_true", help="abre o site no computador")
    p.add_argument("--porta", type=int, default=8000)
    a = p.parse_args()

    if a.servir:
        servir(a.porta)
        return
    global METODO_INICIAL, PAUSA
    if a.pausa:
        PAUSA = (min(a.pausa), max(a.pausa))
    METODO_INICIAL = a.metodo
    if a.cookies_navegador:
        COOKIES["cookiesfrombrowser"] = (a.cookies_navegador.lower(),)
        METODO_INICIAL = 2
    if a.cookies:
        COOKIES["cookiefile"] = a.cookies
        METODO_INICIAL = 2
    canais = ler_canais()
    if a.palavras and not a.so_indice:
        palavras = [w.strip() for w in a.palavras.split(",") if w.strip()]
        print(f"\n1) Procurando no YouTube vídeos com: {', '.join(palavras)}")
        fila = []
        for w in palavras:
            vids = [v for v in buscar_videos(w, a.por_palavra) if falta(v["id"]) and v["id"] not in {x[1]["id"] for x in fila}]
            print(f"  {w:<32} {len(vids):>3} vídeos para baixar")
            fila += [(BUSCA, v) for v in vids]
        try:
            baixar(canais, 0, False, lambda: montar_indice(canais, silencioso=True), fila=fila)
        except KeyboardInterrupt:
            print("\n\nInterrompido. O que já foi baixado está guardado.")
        except Exception as e:
            print(f"\n\nParei por um erro inesperado ({type(e).__name__}: {str(e)[:150]}).")
        montar_indice(canais)
        return
    if not a.so_indice:
        alvo = [c for c in canais if not a.canal or c["handle"].lower() == a.canal.lower().lstrip("@")]
        if not alvo:
            print(f"Canal '{a.canal}' não está no canais.csv.")
            return
        try:
            baixar(alvo, a.por_canal, a.atualizar, lambda: montar_indice(canais, silencioso=True))
        except KeyboardInterrupt:
            print("\n\nInterrompido. O que já foi baixado está guardado.")
        except Exception as e:
            print(f"\n\nParei por um erro inesperado ({type(e).__name__}: {str(e)[:150]}).")
            print("O que já foi baixado está guardado: rode de novo para continuar.")
    montar_indice(canais)


if __name__ == "__main__":
    main()
