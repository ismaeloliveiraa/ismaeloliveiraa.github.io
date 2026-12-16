#!/usr/bin/env python3
"""Wizard para criar um novo benchmark em data/runs/<id>.json.

Interativo (padrao):
    uv run python scripts/new_benchmark.py

Nao-interativo (util se um script seu gerar os numeros):
    uv run python scripts/new_benchmark.py --model "Qwen3 8B" --runtime "llama.cpp" ...
"""
import argparse
import json
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "data" / "runs"
INTERACTIVE = sys.stdin.isatty()


def slugify(text):
    text = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text or "run"


def ask(label, default="", required=False, cast=str):
    if not INTERACTIVE:
        return default
    while True:
        suffix = f" [{default}]" if default != "" else ""
        try:
            raw = input(f"{label}{suffix}: ").strip()
        except EOFError:
            if default not in ("", None):
                try:
                    return cast(default)
                except (ValueError, TypeError):
                    return default
            if required:
                sys.exit("Entrada interativa nao disponivel: passe os campos obrigatorios via flags (veja --help).")
            return None
        value = raw if raw else default
        if required and (value == "" or value is None):
            print("  (obrigatorio)")
            continue
        if value in ("", None):
            return None
        try:
            return cast(value)
        except ValueError:
            print(f"  valor invalido, esperado {cast.__name__}")
            continue


def pick(value, label, **kw):
    return value if value is not None else ask(label, **kw)


def main():
    p = argparse.ArgumentParser(description="Criar um novo benchmark (JSON em data/runs/)")
    p.add_argument("--date", default=None, help="AAAA-MM-DD (padrao: hoje)")
    p.add_argument("--title", default=None)
    p.add_argument("--model", default=None)
    p.add_argument("--params-b", type=float, default=None)
    p.add_argument("--quantization", default=None, help="ex.: Q4_K_M")
    p.add_argument("--context-length", type=int, default=None)
    p.add_argument("--model-file", default=None)
    p.add_argument("--source", default=None)
    p.add_argument("--runtime", default=None, help="llama.cpp, Polystrata, ...")
    p.add_argument("--runtime-version", default=None)
    p.add_argument("--backend", default=None, help="CUDA, Vulkan, Metal, CPU...")
    p.add_argument("--command", default=None, help="comando exato usado (reprodutibilidade)")
    p.add_argument("--gpu", default=None)
    p.add_argument("--vram-gb", type=float, default=None)
    p.add_argument("--cpu", default=None)
    p.add_argument("--ram-gb", type=float, default=None)
    p.add_argument("--os", default=None)
    p.add_argument("--driver", default=None)
    p.add_argument("--eval-set", default=None, help="dataset ou descricao do prompt")
    p.add_argument("--max-tokens", type=int, default=None)
    p.add_argument("--temperature", type=float, default=None)
    p.add_argument("--repetitions", type=int, default=None)
    p.add_argument("--generation-tok-s", type=float, default=None)
    p.add_argument("--prompt-tok-s", type=float, default=None)
    p.add_argument("--ttft-ms", type=float, default=None)
    p.add_argument("--latency-ms", type=float, default=None)
    p.add_argument("--total-time-s", type=float, default=None)
    p.add_argument("--output-tokens", type=int, default=None)
    p.add_argument("--vram-used-mb", type=float, default=None)
    p.add_argument("--ram-used-mb", type=float, default=None)
    p.add_argument("--score", type=float, default=None, help="qualidade subjetiva 1-5")
    p.add_argument("--verdict", default=None)
    p.add_argument("--notes", default=None, help="notas da avaliacao")
    p.add_argument("--quality-notes", default=None)
    p.add_argument("--raw-json", default=None, help='JSON bruto extra, ex.: \'{"chave": 1}\'')
    p.add_argument("--output-dir", default=None, help="padrao: data/runs")
    a = p.parse_args()

    if INTERACTIVE:
        print("Novo benchmark - Enter aceita o valor entre [ ] ou deixa vazio.\n")
    run_date = pick(a.date, "Data (AAAA-MM-DD)", default=date.today().isoformat(), required=True)
    model_name = pick(a.model, "Modelo", required=True)
    quantization = pick(a.quantization, "Quantizacao (ex.: Q4_K_M)")
    runtime_name = pick(a.runtime, "Runtime (llama.cpp / Polystrata / outro)", required=True)
    title = a.title or ask("Titulo", default=model_name) or model_name

    run_id = "-".join(x for x in [run_date, slugify(model_name), slugify(quantization or ""), slugify(runtime_name)] if x)
    out_dir = Path(a.output_dir) if a.output_dir else DEFAULT_OUT
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / f"{run_id}.json"
    n = 2
    while target.exists():
        target = out_dir / f"{run_id}-{n}.json"
        n += 1

    raw = {}
    if a.raw_json:
        try:
            raw = json.loads(a.raw_json)
        except json.JSONDecodeError as e:
            sys.exit(f"--raw-json nao e JSON valido: {e}")

    run = {
        "id": target.stem,
        "date": run_date,
        "title": title,
        "model": {
            "name": model_name,
            "params_b": pick(a.params_b, "Parametros (bilhoes)", cast=float),
            "quantization": quantization,
            "context_length": pick(a.context_length, "Contexto (tokens)", cast=int),
            "file": pick(a.model_file, "Arquivo do modelo (.gguf/.safetensors)"),
            "source": pick(a.source, "Fonte (URL Hugging Face etc.)"),
        },
        "runtime": {
            "name": runtime_name,
            "version": pick(a.runtime_version, "Versao do runtime"),
            "backend": pick(a.backend, "Backend (CUDA/Vulkan/CPU...)"),
            "command": pick(a.command, "Comando usado"),
        },
        "hardware": {
            "gpu": pick(a.gpu, "GPU"),
            "vram_gb": pick(a.vram_gb, "VRAM (GB)", cast=float),
            "cpu": pick(a.cpu, "CPU"),
            "ram_gb": pick(a.ram_gb, "RAM (GB)", cast=float),
            "os": pick(a.os, "Sistema operacional"),
            "driver": pick(a.driver, "Versao do driver"),
        },
        "eval": {
            "dataset_or_prompt": pick(a.eval_set, "Dataset/prompt usado"),
            "max_tokens": pick(a.max_tokens, "Max tokens", cast=int),
            "temperature": pick(a.temperature, "Temperatura", cast=float),
            "repetitions": pick(a.repetitions, "Repeticoes", cast=int),
            "notes": pick(a.notes, "Notas da avaliacao"),
        },
        "metrics": {
            "generation_tokens_per_sec": pick(a.generation_tok_s, "Geracao (tok/s)", cast=float),
            "prompt_tokens_per_sec": pick(a.prompt_tok_s, "Prompt (tok/s)", cast=float),
            "ttft_ms": pick(a.ttft_ms, "TTFT (ms)", cast=float),
            "latency_ms": pick(a.latency_ms, "Latencia total (ms)", cast=float),
            "total_time_s": pick(a.total_time_s, "Tempo total (s)", cast=float),
            "output_tokens": pick(a.output_tokens, "Tokens gerados", cast=int),
            "vram_used_mb": pick(a.vram_used_mb, "VRAM usada (MB)", cast=float),
            "ram_used_mb": pick(a.ram_used_mb, "RAM usada (MB)", cast=float),
        },
        "quality": {
            "score_1_to_5": pick(a.score, "Nota de qualidade 1-5", cast=float),
            "verdict": pick(a.verdict, "Veredito curto (ruim/ok/bom/excelente)"),
            "notes": pick(a.quality_notes, "Notas de qualidade"),
        },
        "raw": raw,
        "links": {},
    }
    target.write_text(json.dumps(run, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Criado: {target}")
    print("Proximo: uv run python scripts/build.py  (gera o site em site/; preview: uv run mkdocs serve)")


if __name__ == "__main__":
    main()
