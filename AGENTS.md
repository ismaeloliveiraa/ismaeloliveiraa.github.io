# AGENTS.md — instruções para agentes neste repo

Site pessoal `ismaeloliveiraa.github.io` (https://ismaeloliveiraa.github.io):
MkDocs Material + Python/uv, publicado no GitHub Pages via GitHub Actions.
Além de páginas pessoais/notas, ele registra **benchmarks de LLMs locais**
(llama.cpp, Polystrata etc.) feitos pelo dono do repo.

Leia também o `README.md` (visão humana). Se este arquivo e o código
divergirem, **confie no código** (`scripts/`, `mkdocs.yml`, workflow) e
avise/corrija a divergência.

## Fonte de verdade dos benchmarks

- **1 run = 1 JSON em `data/runs/<id>.json`.** É aqui que se posta benchmark.
  Nunca edite HTML gerado para publicar um run.
- `data/runs/2026-12-16-exemplo-*.json` é **fictício**, só demonstra o
  formato. Não trate os valores dele (GPU, métricas, comando) como dados
  reais do dono.
- **Nunca invente números de benchmark, hardware, versões ou comandos.**
  O que o usuário não informou vai como `null`/vazio. Se faltar dado
  essencial para um run que ele pediu, pergunte em vez de preencher.

## Como postar um benchmark

Forma preferida — wizard (ele monta o `id`, evita colisão de arquivo e
pergunta campo a campo):

```powershell
uv run python scripts/new_benchmark.py
```

Modo não-interativo (quando o usuário já passou os números, ou automatizando):

```powershell
uv run python scripts/new_benchmark.py --model "Qwen3 8B" --quantization Q4_K_M --runtime "llama.cpp" --generation-tok-s 42.5 ...
# uv run python scripts/new_benchmark.py --help lista todas as flags
```

Também é válido criar/editar o JSON à mão copiando o formato do exemplo.

### Campos (obrigatórios: `id`, `date`, `title`, `model.name`, `runtime.name`)

- `id`: slug `AAAA-MM-DD-<modelo>-<quantizacao>-<runtime>`; nome do arquivo = `<id>.json`. O wizard gera e sufixa `-2`, `-3`… em caso de colisão.
- `model`: `name`, `params_b`, `quantization` (ex.: `Q4_K_M`), `context_length` (o usado **no teste**), `file`, `source`.
- `runtime`: `name` (`llama.cpp`, `Polystrata`, …), `version`, `backend` (CUDA/Vulkan/CPU…), `command` — comando exato usado, é a reprodutibilidade do run.
- `hardware`: GPU, VRAM (GB), CPU, RAM (GB), OS, driver — “foto” da máquina **naquele run**; se o dono não informou, deixe vazio.
- `eval`: `dataset_or_prompt`, `max_tokens`, `temperature`, `repetitions`, `notes`. Comparações devem usar temperatura 0 e o mesmo prompt; registre isso.
- `metrics` (padronizados): `generation_tokens_per_sec`, `prompt_tokens_per_sec`, `ttft_ms`, `latency_ms`, `total_time_s`, `output_tokens`, `vram_used_mb`, `ram_used_mb`. Chaves extras são permitidas e aparecem na página do run.
- `quality`: `score_1_to_5`, `verdict`, `notes` (avaliação subjetiva do dono).
- `raw`: saída bruta fiel do llama.cpp/Polystrata, em JSON livre. Para o Polystrata (formato não assumido aqui), guarde o bruto em `raw` e/ou chaves extras em `metrics` — não “traduza” chutando significado.

## Blog (notas e textos)

- Plugin `blog` do Material ativo (`mkdocs.yml`), entrada em `docs/blog/index.md` e posts em `docs/blog/posts/AAAA-MM-DD-<slug>.md`.
- Front matter do post: `date` (obrigatório), `authors: [ismael]` (definido em `docs/blog/.authors.yml`), `categories`, `slug` e `draft` (opcional).
- `draft: true` mantém o post **fora do build publicado** e visível apenas no `mkdocs serve` (o plugin mostra rascunhos em modo `serve`). Para publicar, remover a linha ou `draft: false`.
- O plugin gera listagem, arquivo por ano e páginas de categoria automaticamente — não crie essas páginas à mão.
- `docs/blog/posts/2026-12-18-primeiro-post.md` é um **modelo em rascunho**; pode ser editado/apagado.
- Posts são conteúdo autoral do dono: **não invente opiniões, experiências ou fatos** para preencher um texto. Se o usuário pedir pra redigir um post, mostre o texto para validação antes de publicar.

## Build, preview e publicação

```powershell
uv sync                              # 1ª vez: cria .venv c/ MkDocs (respeita uv.lock)
uv run python scripts/build.py       # data/runs/*.json -> docs/benchmarks/*.md -> site/
uv run mkdocs serve                  # preview com reload (rode o build antes!)
```

- `scripts/build.py` roda `scripts/build_benchmarks.py` (gera
  `docs/benchmarks/index.md` e `docs/benchmarks/runs/<id>.md`, removendo
  páginas de runs apagados) e depois `mkdocs build`.
- O `mkdocs serve` sozinho **não** regenera as páginas de benchmark —
  rode o `build.py` antes sempre que mexer em `data/runs/`.
- Publicar = commitar na `main` e dar push. O workflow
  `.github/workflows/pages.yml` (push em `main`) rebuilda e publica no
  Pages. Mensagem de commit sugerida: `Benchmark: <modelo> <quant> no <runtime>`.

## O que NÃO editar/commitar

- `site/` — saída do MkDocs (está no `.gitignore`).
- `docs/benchmarks/index.md` e `docs/benchmarks/runs/` — **gerados**.
  Edite os JSONs em `data/runs/`; o resto é regenerado no próximo build.
  (O `.gitkeep` nessa pasta deve continuar versionado.)
- `.venv/`, `__pycache__/` — ambiente local do uv.
- Não altere `pyproject.toml`/`uv.lock`, `mkdocs.yml` nem o workflow sem
  o usuário pedir. Nova dependência Python: `uv add <pacote>`.
- Não faça force-push e não apague branches remotas (ex.: a antiga
  `master`, placeholder Jekyll) sem pedido explícito.

## Editando o resto do site

- Conteúdo pessoal: `docs/index.md`, `docs/sobre.md`. Nova página:
  crie o `.md` em `docs/` e adicione a entrada em `nav:` no `mkdocs.yml`.
- Textos em pt-BR, UTF-8. Páginas de run seguem o template gerado —
  para mudar o formato delas, edite `scripts/build_benchmarks.py`
  (e rode o build para conferir), nunca o Markdown gerado.

## Checklist antes de commitar

1. `uv run python scripts/build.py` termina sem erro (confira warnings).
2. Se foi postagem de benchmark: nenhum número inventado (ver acima).
3. `git status --short` — só arquivos-fonte; nada de `site/`, `.venv/` ou
   `docs/benchmarks/index.md`/`runs/` no staged.
4. Conteúdo novo (post, Sobre, etc.): **mostre o conteúdo/diff ao usuário e aguarde a validação antes de commitar/publicar**.
5. Commit + push só quando o usuário pedir publicação (ou a tarefa for
   explicitamente publicar). Depois do push, confira o run no Actions
   (`gh run list` / `gh run watch <id>`) e, se der, o site no ar.
