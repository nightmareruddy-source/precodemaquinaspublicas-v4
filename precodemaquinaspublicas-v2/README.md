# Preço de Máquinas Públicas V2

Sistema FastAPI + sqlite3 para consulta de preços públicos de máquinas, caminhões e equipamentos.

## Stack

- FastAPI
- sqlite3 puro
- HTML + JavaScript simples
- Sem SQLModel
- Sem ORM
- Compatível com Render

## Rotas

- `/health` — status do sistema
- `/maquinas` — lista registros do banco
- `/tabela` — interface web
- `/rodar-fetcher` — executa coletor modular

## Coletor

O coletor usa fontes modulares:

- `fonte_seed`: sempre funciona e garante dados iniciais.
- `fonte_pncp`: tentativa leve via interface pública do PNCP.
- `fonte_compras_gov`: reservada para evolução.

Se uma fonte falhar, o sistema registra o erro e continua.

## Render

Build Command:

```bash
pip install -r requirements.txt
```

Start Command:

```bash
uvicorn main:app --host 0.0.0.0 --port $PORT
```

## Teste local

```bash
pip install -r requirements.txt
uvicorn main:app --reload
```

Depois acesse:

- http://127.0.0.1:8000/health
- http://127.0.0.1:8000/rodar-fetcher
- http://127.0.0.1:8000/maquinas
- http://127.0.0.1:8000/tabela

## Observação

A fonte `seed_demo` existe para garantir funcionamento inicial. Ela deve ser substituída gradualmente por fontes oficiais reais e estáveis.
