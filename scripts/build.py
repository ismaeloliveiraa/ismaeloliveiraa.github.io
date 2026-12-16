#!/usr/bin/env python3
"""Gera o site estatico em _site/ a partir de data/runs/*.json.

Somente biblioteca padrao do Python, rodando via uv:
    uv run python scripts/build.py
Depois abra _site/index.html (ou sirva com: uv run python -m http.server --directory _site)
"""
import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS_DIR = ROOT / "data" / "runs"
OUT = ROOT / "_site"

# Ordem/labels das metricas padronizadas. Chaves extras vindas de um run
# (ex.: metricas proprias do Polystrata) sao exibidas ao final da tabela.
METRICS = [
    ("generation_tokens_per_sec", "Geracao", "tok/s"),
    ("prompt_tokens_per_sec", "Processamento do prompt", "tok/s"),
    ("ttft_ms", "TTFT (1o token)", "ms"),
    ("latency_ms", "Latencia total", "ms"),
    ("total_time_s", "Tempo total", "s"),
    ("output_tokens", "Tokens gerados", ""),
    ("vram_used_mb", "VRAM usada", "MB"),
    ("ram_used_mb", "RAM usada", "MB"),
]

CSS = """
:root{color-scheme:light dark}
body{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;margin:0 auto;max-width:1000px;padding:24px;line-height:1.5}
h1{margin-bottom:4px} .sub{opacity:.75;margin-top:0}
table{border-collapse:collapse;width:100%;margin:16px 0;font-size:.95rem}
th,td{border:1px solid #8884;padding:8px 10px;text-align:left;vertical-align:top}
th{background:#8882}
pre{background:#8881;padding:12px;overflow:auto;border-radius:8px}
code{font-size:.9em}
.badge{display:inline-block;border:1px solid #8888;border-radius:999px;padding:0 8px;font-size:.8em;opacity:.85}
a{color:inherit}
dl{display:grid;grid-template-columns:220px 1fr;gap:4px 16px}
dt{font-weight:600} dd{margin:0}
""".strip()


def esc(v):
    return html.escape("" if v is None else str(v))


def fmt(v, unit=""):
    if v is None or v == "":
        return "—"
    if isinstance(v, float):
        s = f"{v:.2f}".rstrip("0").rstrip(".")
    else:
        s = str(v)
    return f"{s}{(' ' + unit) if unit else ''}"


def num(v):
    return v if isinstance(v, (int, float)) else float("-inf")


def load_runs():
    if not RUNS_DIR.is_dir():
        sys.exit(f"Erro: pasta nao encontrada: {RUNS_DIR}")
    runs, seen = [], set()
    for path in sorted(RUNS_DIR.glob("*.json")):
        try:
            run = json.loads(path.read_text(encoding="utf-8"))
        except Exception as e:  # noqa: BLE001 - mensagem deve apontar o arquivo
            sys.exit(f"Erro lendo {path.name}: {e}")
        for field in ("id", "date", "title"):
            if not run.get(field):
                sys.exit(f"Erro em {path.name}: campo obrigatorio faltando: {field}")
        if not (run.get("model") or {}).get("name"):
            sys.exit(f"Erro em {path.name}: campo obrigatorio faltando: model.name")
        if not (run.get("runtime") or {}).get("name"):
            sys.exit(f"Erro em {path.name}: campo obrigatorio faltando: runtime.name")
        if run["id"] in seen:
            sys.exit(f"Erro: id duplicado '{run['id']}' (repetido em {path.name})")
        seen.add(run["id"])
        runs.append(run)
    # Mais recentes primeiro; desempate pela geracao mais rapida.
    runs.sort(
        key=lambda r: (r["date"], num((r.get("metrics") or {}).get("generation_tokens_per_sec"))),
        reverse=True,
    )
    return runs


def kv_table(pairs):
    rows = "".join(
        f"<tr><th>{esc(k)}</th><td>{esc(v) if v not in (None, '') else '—'}</td></tr>"
        for k, v in pairs
        if v not in (None, "")
    )
    return f"<table>{rows}</table>" if rows else "<p>—</p>"


def metrics_table(metrics):
    metrics = metrics or {}
    known = {k for k, _, _ in METRICS}
    rows = [
        f"<tr><th>{esc(label)}</th><td>{esc(fmt(metrics.get(key), unit))}</td></tr>"
        for key, label, unit in METRICS
    ]
    for key in sorted(metrics):
        if key not in known:
            rows.append(f"<tr><th>{esc(key)}</th><td>{esc(fmt(metrics[key]))}</td></tr>")
    return "<table>" + "".join(rows) + "</table>"


def page(title, body):
    return (
        "<!DOCTYPE html>\n<html lang=\"pt-BR\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        f"<title>{esc(title)} · Benchmarks LLM</title>\n"
        "<link rel=\"stylesheet\" href=\"../style.css\">\n</head>\n<body>\n"
        + body
        + "\n</body>\n</html>\n"
    )


def index_page(runs):
    if not runs:
        rows = '<tr><td colspan="8">Nenhum benchmark ainda. Rode: uv run python scripts/new_benchmark.py</td></tr>'
    else:
        rows = ""
        for r in runs:
            m = r.get("metrics") or {}
            model = r["model"]
            badge = ' <span class="badge">exemplo</span>' if "exemplo" in r["id"] else ""
            rows += (
                "<tr>"
                f"<td>{esc(r['date'])}</td>"
                f'<td><a href="runs/{esc(r["id"])}.html">{esc(r["title"])}</a>{badge}</td>'
                f"<td>{esc(model.get('name'))}<br><code>{esc(model.get('quantization') or '—')}</code></td>"
                f"<td>{esc(r['runtime'].get('name'))}</td>"
                f"<td>{esc(fmt(model.get('context_length')))}</td>"
                f"<td>{esc(fmt(m.get('generation_tokens_per_sec'), 'tok/s'))}</td>"
                f"<td>{esc(fmt(m.get('ttft_ms'), 'ms'))}</td>"
                f"<td>{esc(fmt(m.get('vram_used_mb'), 'MB'))}</td>"
                "</tr>"
            )
    body = f"""
<header><h1>Benchmarks de LLMs locais</h1>
<p class="sub">Registros de desempenho (llama.cpp, Polystrata etc.) — {len(runs)} run(s), do mais recente para o mais antigo.</p></header>
<table>
<tr><th>Data</th><th>Run</th><th>Modelo</th><th>Runtime</th><th>Contexto</th><th>Geracao</th><th>TTFT</th><th>VRAM</th></tr>
{rows}
</table>
<p class="sub">Gerado por <code>uv run python scripts/build.py</code> a partir de <code>data/runs/*.json</code>.</p>
"""
    return body


def detail_page(r):
    model, runtime = r.get("model") or {}, r.get("runtime") or {}
    hw, ev = r.get("hardware") or {}, r.get("eval") or {}
    q, m = r.get("quality") or {}, r.get("metrics") or {}
    raw = json.dumps(r.get("raw") or {}, indent=2, ensure_ascii=False)
    body = f"""
<p><a href="../index.html">&larr; todos os benchmarks</a></p>
<h1>{esc(r['title'])}</h1>
<p class="sub">{esc(r['date'])} · {esc(model.get('name'))} · {esc(runtime.get('name'))}</p>

<h2>Resumo</h2>
{kv_table([
    ('Veredito', q.get('verdict')),
    ('Nota de qualidade (1-5)', q.get('score_1_to_5')),
    ('Geracao', fmt(m.get('generation_tokens_per_sec'), 'tok/s')),
    ('TTFT', fmt(m.get('ttft_ms'), 'ms')),
    ('VRAM usada', fmt(m.get('vram_used_mb'), 'MB')),
])}

<h2>Modelo</h2>
{kv_table([
    ('Nome', model.get('name')), ('Parametros (B)', model.get('params_b')),
    ('Quantizacao', model.get('quantization')), ('Contexto', model.get('context_length')),
    ('Arquivo', model.get('file')), ('Fonte', model.get('source')),
])}

<h2>Runtime</h2>
{kv_table([
    ('Nome', runtime.get('name')), ('Versao', runtime.get('version')),
    ('Backend', runtime.get('backend')),
])}
{(f'<p>Comando:</p><pre>{esc(runtime["command"])}</pre>' if runtime.get('command') else '')}

<h2>Hardware</h2>
{kv_table([
    ('GPU', hw.get('gpu')), ('VRAM (GB)', hw.get('vram_gb')), ('CPU', hw.get('cpu')),
    ('RAM (GB)', hw.get('ram_gb')), ('SO', hw.get('os')), ('Driver', hw.get('driver')),
])}

<h2>Avaliacao</h2>
{kv_table([
    ('Dataset/prompt', ev.get('dataset_or_prompt')), ('Max tokens', ev.get('max_tokens')),
    ('Temperatura', ev.get('temperature')), ('Repeticoes', ev.get('repetitions')),
    ('Notas', ev.get('notes')),
])}

<h2>Metricas</h2>
{metrics_table(m)}

<h2>Qualidade / notas</h2>
{kv_table([('Nota (1-5)', q.get('score_1_to_5')), ('Veredito', q.get('verdict')), ('Notas', q.get('notes'))])}

<h2>Saida bruta</h2>
<pre>{esc(raw)}</pre>
"""
    return body


def main():
    runs = load_runs()
    (OUT / "runs").mkdir(parents=True, exist_ok=True)
    (OUT / "style.css").write_text(CSS + "\n", encoding="utf-8")
    (OUT / "index.html").write_text(
        page("Benchmarks", index_page(runs)).replace('href="../style.css"', 'href="style.css"'),
        encoding="utf-8",
    )
    for r in runs:
        (OUT / "runs" / f"{r['id']}.html").write_text(page(r["title"], detail_page(r)), encoding="utf-8")
    print(f"OK: {len(runs)} benchmark(s) -> {OUT}/index.html")


if __name__ == "__main__":
    main()
