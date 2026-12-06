import gzip, html, json, os, re, urllib.parse, urllib.request
from datetime import datetime, timezone

def get(url, headers=None):
    h = {"User-Agent": "vast-ia-coletor", "Accept-Encoding": "gzip"}
    h.update(headers or {})
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=25) as r:
            raw = r.read()
        if raw[:2] == b"\x1f\x8b":
            raw = gzip.decompress(raw)
        return json.loads(raw)
    except Exception as e:
        print("falhou:", url, e)
        return None

def limpa(s, n=300):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()[:n]

def mdn(t):
    d = get("https://developer.mozilla.org/api/v1/search?locale=pt-BR&q=" + urllib.parse.quote(t))
    for x in (d or {}).get("documents", [])[:3]:
        yield dict(titulo=x["title"], url="https://developer.mozilla.org" + x["mdn_url"],
                   resumo=limpa(x.get("summary")), fonte="MDN")

def github(t):
    h = {"Accept": "application/vnd.github+json"}
    if os.environ.get("GITHUB_TOKEN"):
        h["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    d = get("https://api.github.com/search/repositories?sort=stars&per_page=3&q=" + urllib.parse.quote(t), h)
    for x in (d or {}).get("items", []):
        yield dict(titulo=x["full_name"], url=x["html_url"],
                   resumo=limpa(x.get("description")) + " (" + str(x["stargazers_count"]) + " estrelas)", fonte="GitHub")

def stack(t):
    d = get("https://api.stackexchange.com/2.3/search/advanced?order=desc&sort=votes&pagesize=3&site=stackoverflow&q=" + urllib.parse.quote(t))
    for x in (d or {}).get("items", []):
        yield dict(titulo=limpa(x["title"], 150), url=x["link"],
                   resumo=str(x.get("score", 0)) + " votos · " + str(x.get("answer_count", 0)) + " respostas", fonte="Stack Overflow")

try:
    base = json.load(open("base.json", encoding="utf-8"))["itens"]
except Exception:
    base = []
vistos = {i["url"] for i in base}
agora = datetime.now(timezone.utc).isoformat(timespec="seconds")
novos = []
for linha in open("topicos.txt", encoding="utf-8"):
    t = linha.strip()
    if not t or t.startswith("#"):
        continue
    for fonte in (mdn, github, stack):
        for item in fonte(t):
            if item["url"] not in vistos:
                vistos.add(item["url"])
                item.update(topico=t, data=agora)
                novos.append(item)
itens = (novos + base)[:2000]
json.dump({"atualizado": agora, "itens": itens}, open("base.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(novos), "novos,", len(itens), "no total")
