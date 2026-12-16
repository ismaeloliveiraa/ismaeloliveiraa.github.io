# ismaeloliveiraa.github.io — Benchmarks de LLMs locais

Site pessoal (GitHub Pages) para registrar os benchmarks que eu faço com
LLMs locais usando **llama.cpp** e **Polystrata**.

A fonte de verdade é um JSON por benchmark em `data/runs/`. Um script Python
(rodando com [uv](https://docs.astral.sh/uv/), só com a biblioteca padrão —
nada para instalar além do uv) transforma esses JSONs no site em `_site/`,
que o GitHub Actions publica automaticamente a cada push.

## Estrutura

```
.
├── data/runs/                  # 1 JSON por benchmark (a fonte de verdade)
├── scripts/
│   ├── new_benchmark.py        # wizard interativo p/ criar um run
│   └── build.py                # gera _site/ (index + pagina por run)
├── .github/workflows/pages.yml # build + deploy no GitHub Pages (uv)
├── pyproject.toml              # projeto uv (sem dependencias extras)
├── .python-version             # 3.12
└── uv.lock                     # lockfile gerado pelo uv (commitar!)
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
   uv sync                              # cria .venv na 1ª vez
   uv run python scripts/build.py       # gera _site/
   uv run python -m http.server --directory _site 8000
   # abra http://localhost:8000
   ```

   (Também dá para só abrir `_site/index.html` no navegador.)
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
| `metrics.vram_used_mb` / `ram_used_mb` | `visit` | consumo de memória |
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
  anote `repetitions` e use a mediana/ média entre elas.

## Publicar no GitHub Pages (uma única vez)

1. Crie no GitHub o repositório **vazio** `ismaeloliveiraa.github.io`
   (o nome precisa ser exatamente `<seu-usuario>.github.io`).
2. No repo: **Settings → Pages → Build and deployment → Source: GitHub Actions**.
3. Envie o código:

   ```powershell
   git init -b main
   git add .
   git commit -m "Estrutura inicial de benchmarks (Python + uv)"
   git remote add origin https://github.com/ismaeloliveiraa/ismaeloliveiraa.github.io.git
   git push -u origin main
   ```

4. Espere o workflow “Publicar benchmarks no GitHub Pages” terminar
   (aba **Actions**) e acesse `https://ismaeloliveiraa.github.io`.

A partir daí, todo `git push` na `main` reconstrói e publica o site.

## Uso do uv neste repo

- `uv sync` — cria/atualiza `.venv` e respeita o `uv.lock` (commitado).
- `uv run python scripts/build.py` — roda qualquer script no ambiente do projeto.
- `uv run python scripts/new_benchmark.py --model "Qwen3 8B" ...` — modo
  não-interativo (útil para plugar uma saída automática dos seus testes;
  `uv run python scripts/new_benchmark.py --help` lista todas as flags).
- Sem dependências de terceiros por enquanto (só biblioteca padrão). Se um
  dia precisarmos de gráficos etc.: `uv add <pacote>` e fim.

## Próximos passos (quando houver runs de verdade)

- Importador automático da saída (JSON/texto) do llama.cpp e do Polystrata.
- Página de comparação entre modelos/quantizações (gráfico de tok/s × VRAM).
- Migrar para MkDocs/Material (também Python) se quiser busca/tema prontos —
  os JSONs em `data/runs/` continuam sendo a fonte, nada se perde.
