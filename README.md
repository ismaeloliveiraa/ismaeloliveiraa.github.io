# ismaeloliveiraa.github.io — site pessoal + benchmarks de LLMs locais

Site pessoal (GitHub Pages, [MkDocs Material](https://squidfunk.github.io/mkdocs-material/))
para registrar os benchmarks que eu faço com LLMs locais usando
**llama.cpp** e **Polystrata** — e o que mais eu quiser publicar por aqui
(notas, projetos, textos).

A fonte de verdade dos benchmarks é um JSON por run em `data/runs/`. Um
script Python gera as páginas Markdown desses runs em `docs/benchmarks/`
e o MkDocs monta o site (tema, busca, navegação), que o GitHub Actions
publica automaticamente a cada push.

## Estrutura

```
.
├── data/runs/                    # 1 JSON por benchmark (a fonte de verdade)
├── docs/                         # conteudo do site (MkDocs)
│   ├── index.md                  # pagina inicial
│   ├── sobre.md                  # "sobre mim" (editar!)
│   ├── blog/                     # blog (plugin blog do Material)
│   │   ├── index.md              # entrada do blog
│   │   ├── .authors.yml          # autores dos posts
│   │   └── posts/                # 1 .md por post
│   └── benchmarks/               # GERADO por build_benchmarks.py (nao versionado)
├── scripts/
│   ├── new_benchmark.py          # wizard interativo p/ criar um run (JSON)
│   ├── build_benchmarks.py       # data/runs/*.json -> docs/benchmarks/*.md
│   └── build.py                  # build_benchmarks.py + `mkdocs build` -> site/
├── mkdocs.yml                    # config do site/tema/navegacao
├── .github/workflows/pages.yml   # build + deploy no GitHub Pages (uv)
├── pyproject.toml                # projeto uv (mkdocs-material)
├── .python-version               # 3.12
└── uv.lock                       # lockfile gerado pelo uv (commitar!)
```

> O arquivo `data/runs/2026-12-16-exemplo-*.json` é fictício, só para
> demonstrar o formato. Apague ou substitua quando for adicionar o 1º run real.

## Pré-requisitos

- [uv](https://docs.astral.sh/uv/getting-started/installation/) (`uv --version`)
- git

## Como registrar um benchmark (dia a dia)

1. Rode o benchmark no llama.cpp ou no Polystrata e anote os números
   (tok/s de geração, TTFT, tempo total, VRAM usada etc.).
2. Crie o registro — wizard interativo:

   ```powershell
   uv run python scripts/new_benchmark.py
   ```

   Ou copie/edite um JSON em `data/runs/` à mão (use o exemplo como molde).
3. Gere e confira o site localmente:

   ```powershell
   uv sync                              # cria .venv na 1ª vez (instala o MkDocs)
   uv run python scripts/build.py       # gera docs/benchmarks/*.md e site/
   uv run mkdocs serve                  # preview com reload em http://127.0.0.1:8000
   ```

   Observação: rode o `build.py` antes do `mkdocs serve` sempre que
   adicionar/editar um JSON — é ele que (re)gera as páginas em
   `docs/benchmarks/` a partir de `data/runs/`.
4. Commite e envie — o site atualiza sozinho via GitHub Actions:

   ```powershell
   git add .
   git commit -m "Benchmark: <modelo> <quantizacao> no llama.cpp"
   git push
   ```

### Campos de um run (`data/runs/*.json`)

Obrigatórios: `id`, `date`, `title`, `model.name`, `runtime.name`.

| Campo | Exemplo | Observação |
|---|---|---|
| `model.name` / `params_b` | `Qwen3 8B` / `8.0` | nome e tamanho do modelo |
| `model.quantization` | `Q4_K_M` | crucial p/ comparar velocidade × qualidade |
| `model.context_length` | `8192` | contexto usado **no teste** |
| `runtime.name` / `version` / `backend` | `llama.cpp` · `b5000` · `CUDA` | ou `Polystrata` |
| `runtime.command` | `llama-cli -m ... -c 8192 -ngl 99` | comando exato = reprodutibilidade |
| `hardware.*` | GPU, VRAM GB, CPU, RAM, SO, driver | tire uma “foto” da máquina do run |
| `eval.*` | dataset/prompt, max_tokens, temperatura, repetições | como foi medido |
| `metrics.generation_tokens_per_sec` | `42.5` | tok/s de geração (a métrica principal) |
| `metrics.prompt_tokens_per_sec` | `310` | tok/s de processamento do prompt |
| `metrics.ttft_ms` | `850` | tempo até o 1º token |
| `metrics.vram_used_mb` / `ram_used_mb` | `6500` (MB) | consumo de memória |
| `quality.score_1_to_5` / `verdict` / `notes` | `4` · `bom` | avaliação subjetiva da resposta |
| `raw` | `{...}` | saída bruta do llama.cpp/Polystrata, livre |

Dicas:

- **llama.cpp:** do log do `llama-cli`/`llama-bench` dá para tirar tokens
  gerados e tempo de avaliação → `tok/s = tokens / segundos`. Guarde o
  comando inteiro em `runtime.command`.
- **Polystrata:** não há um formato único assumido aqui — ponha as métricas
  conhecidas nos campos padrão e o resto em `metrics` (chaves extras são
  exibidas na página do run) ou em `raw`. Se você me mostrar uma saída real
  do Polystrata, eu adapto um importador para gerar o JSON automaticamente.
- Sempre rode com **temperatura 0** e o mesmo prompt ao comparar modelos;
  anote `repetitions` e use a mediana/média entre elas.

## Blog (notas e textos)

O plugin `blog` do MkDocs Material está ativado (`mkdocs.yml`, aba **Blog**).
Para escrever um post, crie `docs/blog/posts/AAAA-MM-DD-slug.md`:

```markdown
---
date: 2026-12-20
authors:
  - ismael
categories:
  - Notas
slug: meu-post
draft: true
---

# Título do post

Primeiro parágrafo (vira o resumo na listagem).

<!-- more -->

Resto do texto...
```

- `date` é obrigatório; `slug` define a URL (`/blog/AAAA/MM/DD/meu-post/`).
- `draft: true` deixa o post **fora do site publicado** e visível só no
  `uv run mkdocs serve` — bom para rascunhar. Para publicar, apague a linha
  (ou ponha `draft: false`).
- O plugin gera sozinho a listagem do blog, o arquivo por ano e as páginas
  de categoria. O autor `ismael` está em `docs/blog/.authors.yml`.
- Há um post de exemplo em rascunho: `docs/blog/posts/2026-12-18-primeiro-post.md`.

## Publicar no GitHub Pages (uma única vez)

1. Crie no GitHub o repositório **vazio** `ismaeloliveiraa.github.io`
   (o nome precisa ser exatamente `<seu-usuario>.github.io`).
2. No repo: **Settings → Pages → Build and deployment → Source: GitHub Actions**.
3. Envie o código:

   ```powershell
   git remote add origin https://github.com/ismaeloliveiraa/ismaeloliveiraa.github.io.git
   git push -u origin main
   ```

4. Espere o workflow “Publicar site no GitHub Pages” terminar
   (aba **Actions**) e acesse `https://ismaeloliveiraa.github.io`.

A partir daí, todo `git push` na `main` reconstrói e publica o site.
Em repo público, o GitHub Actions (runner Linux) é gratuito — nosso build
leva <1 min por push.

## Uso do uv neste repo

- `uv sync` — cria/atualiza `.venv` e respeita o `uv.lock` (commitado).
- `uv run python scripts/build.py` — gera as páginas de benchmark + site completo.
- `uv run mkdocs serve` — preview local com reload (rode o build antes).
- `uv run python scripts/new_benchmark.py --model "Qwen3 8B" ...` — modo
  não-interativo (útil para plugar uma saída automática dos seus testes;
  `uv run python scripts/new_benchmark.py --help` lista todas as flags).
- Dependência principal: `mkdocs-material` (via `uv add mkdocs-material`).
  Outros pacotes (ex.: `matplotlib` p/ gráficos): `uv add <pacote>` e fim.

## Por que MkDocs (e não Jekyll/Hugo)?

- **Jekyll** é o padrão nativo do GitHub Pages (sem Actions), mas é Ruby —
  ambiente local chato no Windows e build lento conforme o site cresce.
- **Hugo** é o mais rápido (binário Go único), mas usa templates Go e não
  conversa com o fluxo Python/uv deste repo.
- **MkDocs + Material** é Python (roda com `uv run`), tem tema/busca/nav
  prontos e escala bem pra um site pessoal com seções além dos benchmarks.
  O custo é 1 etapa extra no build (o Actions roda antes de publicar) —
  grátis em repo público.

## Próximos passos (quando houver runs de verdade)

- Importador automático da saída (JSON/texto) do llama.cpp e do Polystrata.
- Página de comparação entre modelos/quantizações (gráfico de tok/s × VRAM).
- Escrever os textos do blog a partir do modelo em `docs/blog/posts/`.
