#!/usr/bin/env python3
"""Converte data/runs/*.json em paginas Markdown para o MkDocs.

Saida gerada (nao versionada):
    docs/benchmarks/index.md        tabela com todos os runs
    docs/benchmarks/runs/<id>.md    pagina de detalhe de cada run

Uso (normalmente via scripts/build.py, que tambem roda o mkdocs build):
    uv run python scripts/build_benchmarks.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS_DIR = ROOT / "data" / "runs"
OUT_DIR = ROOT / "docs" / "benchmarks"
RUNS_OUT = OUT_DIR / "runs"

# Ordem/labels das metricas padronizadas. Chaves extras de um run
# (ex.: metricas proprias do Polystrata) sao exibidas ao final da tabela.
METRICS = [
    ("generation_tokens_per_sec", "Geração", "tok/s"),
    ("prompt_tokens_per_sec", "Processamento do prompt", "tok/s"),
    ("ttft_ms", "TTFT (1º token)", "ms"),
    ("latency_ms", "Latência total", "ms"),
    ("total_time_s", "Tempo total", "s"),
    ("output_tokens", "Tokens gerados", ""),
    ("vram_used_mb", "VRAM usada", "MB"),
    ("ram_used_mb", "RAM usada", "MB"),
]


def fmt(v, unit=""):
    if v is None or v == "":
        return "—"
    if isinstance(v, float):
        s = f"{v:.2f}".rstrip("0").rstrip(".")
    else:
        s = str(v)
    return f"{s}{(' ' + unit) if unit else ''}"


def cell(v, unit=""):
    """Celula de tabela Markdown: neutraliza `|` e quebras de linha do valor."""
    s = fmt(v, unit) if unit or isinstance(v, (int, float)) or v is None else str("" if v is None else v)
    return s.replace("\r\n", " ").replace("\n", " ").replace("|", "\\|")


def num(v):
    return v if isinstance(v, (int, float)) else float("-inf")


def load_runs():
    if not RUNS_DIR.is_dir():
        sys.exit(f"Erro: pasta nao encontrada: {RUNS_DIR}")
    runs, seen = [], set()
    for path in sorted(RUNS_DIR.glob("*.json")):
        try:
            run = json.loads(path.read_text(encoding="utf-8"))
        except Exception as e:  # noqa: BLE001 - a mensagem deve apontar o arquivo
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


def table(headers, rows):
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(lines) + "\n"


def kv_table(pairs):
    rows = [[cell(k), cell(v)] for k, v in pairs if v not in (None, "")]
    return table(["Campo", "Valor"], rows) if rows else "_—_\n"


def metrics_table(metrics):
    metrics = metrics or {}
    known = {k for k, _, _ in METRICS}
    rows = [[label, cell(metrics.get(key), unit)] for key, label, unit in METRICS]
    rows += [[key, cell(metrics[key])] for key in sorted(metrics) if key not in known]
    return table(["Métrica", "Valor"], rows)


def index_md(runs):
    head = (
        "# Benchmarks de LLMs locais\n\n"
        "Registros de desempenho (llama.cpp, Polystrata etc.) — "
        f"{len(runs)} run(s), do mais recente para o mais antigo. "
        "Cada linha abre a página completa do run (hardware, comando, métricas e notas).\n\n"
    )
    if not runs:
        return head + "Nenhum benchmark ainda. Rode: `uv run python scripts/new_benchmark.py`\n"
    rows = []
    for r in runs:
        m = r.get("metrics") or {}
        model = r["model"]
        badge = " *(exemplo)*" if "exemplo" in r["id"] else ""
        rows.append([
            cell(r["date"]),
            f"[{cell(r['title'])}](runs/{r['id']}.md){badge}",
            cell(model.get("name")),
            cell(model.get("quantization")),
            cell(r["runtime"].get("name")),
            cell(model.get("context_length")),
            cell(m.get("generation_tokens_per_sec"), "tok/s"),
            cell(m.get("ttft_ms"), "ms"),
            cell(m.get("vram_used_mb"), "MB"),
        ])
    return head + table(
        ["Data", "Run", "Modelo", "Quantização", "Runtime", "Contexto", "Geração", "TTFT", "VRAM"],
        rows,
    )


def detail_md(r):
    model, runtime = r.get("model") or {}, r.get("runtime") or {}
    hw, ev = r.get("hardware") or {}, r.get("eval") or {}
    q, m = r.get("quality") or {}, r.get("metrics") or {}
    links = r.get("links") or {}
    out = [
        f"# {r['title']}\n",
        f"_{r['date']} · {model.get('name')} · {runtime.get('name')}_\n",
        "## Resumo\n",
        kv_table([
            ("Veredito", q.get("verdict")),
            ("Nota de qualidade (1-5)", q.get("score_1_to_5")),
            ("Geração", fmt(m.get("generation_tokens_per_sec"), "tok/s")),
            ("TTFT", fmt(m.get("ttft_ms"), "ms")),
            ("VRAM usada", fmt(m.get("vram_used_mb"), "MB")),
        ]),
        "## Modelo\n",
        kv_table([
            ("Nome", model.get("name")),
            ("Parâmetros (B)", model.get("params_b")),
            ("Quantização", model.get("quantization")),
            ("Contexto", model.get("context_length")),
            ("Arquivo", model.get("file")),
            ("Fonte", model.get("source")),
        ]),
        "## Runtime\n",
        kv_table([
            ("Nome", runtime.get("name")),
            ("Versão", runtime.get("version")),
            ("Backend", runtime.get("backend")),
        ]),
    ]
    if runtime.get("command"):
        out.append(f"Comando usado:\n\n```powershell\n{runtime['command']}\n```\n")
    out += [
        "## Hardware\n",
        kv_table([
            ("GPU", hw.get("gpu")), ("VRAM (GB)", hw.get("vram_gb")),
            ("CPU", hw.get("cpu")), ("RAM (GB)", hw.get("ram_gb")),
            ("SO", hw.get("os")), ("Driver", hw.get("driver")),
        ]),
        "## Avaliação\n",
        kv_table([
            ("Dataset/prompt", ev.get("dataset_or_prompt")),
            ("Max tokens", ev.get("max_tokens")),
            ("Temperatura", ev.get("temperature")),
            ("Repetições", ev.get("repetitions")),
            ("Notas", ev.get("notes")),
        ]),
        "## Métricas\n",
        metrics_table(m),
        "## Qualidade / notas\n",
        kv_table([
            ("Nota (1-5)", q.get("score_1_to_5")),
            ("Veredito", q.get("verdict")),
            ("Notas", q.get("notes")),
        ]),
    ]
    if links:
        out.append("## Links\n")
        out.append(kv_table([(k, v) for k, v in links.items()]))
    out.append("## Saída bruta\n")
    out.append("```json\n" + json.dumps(r.get("raw") or {}, indent=2, ensure_ascii=False) + "\n```\n")
    out.append("[← todos os benchmarks](../index.md)\n")
    return "\n".join(out)


def generate():
    runs = load_runs()
    RUNS_OUT.mkdir(parents=True, exist_ok=True)
    current = set()
    for r in runs:
        target = RUNS_OUT / f"{r['id']}.md"
        target.write_text(detail_md(r), encoding="utf-8")
        current.add(target.name)
    # Remove paginas de runs apagados de data/runs/.
    for stale in RUNS_OUT.glob("*.md"):
        if stale.name not in current:
            stale.unlink()
    (OUT_DIR / "index.md").write_text(index_md(runs), encoding="utf-8")
    print(f"OK: {len(runs)} benchmark(s) -> {OUT_DIR}/")
    return runs


if __name__ == "__main__":
    generate()
