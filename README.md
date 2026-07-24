# AgroBasis — Comércio Exterior de Grãos

Dashboard de inteligência de mercado para exportação e importação brasileira de soja, milho e trigo (grão e principais derivados), com dados oficiais do [Comex Stat / MDIC](https://comexstat.mdic.gov.br/).

## O que o painel mostra

- **Visão Geral**: KPIs, leitura automática do período, sazonalidade e acumulado
- **Sazonalidade e Ritmo**: índice sazonal, desvio contra o padrão histórico (z-score), ritmo dos últimos meses
- **Rotas Comerciais**: fluxo Estado → País (Sankey), ranking por país e por estado
- **Preço e Receita**: preço médio FOB por tonelada, decomposição preço × volume
- **Base Histórica**: série anual e mensal completa, com download em CSV
- **Metodologia**: fonte dos dados, definições e limitações

Métrica alternável entre Toneladas, US$ FOB e R$ estimado (câmbio informado manualmente). Comparações entre anos sempre respeitam o último mês efetivamente publicado pelo MDIC (nunca zera mês futuro de ano em andamento).

## Rodando localmente

```bash
pip install -r requirements.txt
streamlit run app_comercio_exterior_graos.py
```

Teste automatizado (com dado sintético, não toca a API real):

```bash
python test_app.py
```

## Fonte dos dados

API oficial do Comex Stat / MDIC: `https://api-comexstat.mdic.gov.br`. Sem necessidade de chave de API.

## Deploy

Publicado via Streamlit Community Cloud. Ver `agrobasis-especificacao-modelo-dashboard.md` (documento interno) para o padrão de deploy e a página do site que embute este dashboard.

## Limitações conhecidas

- Unidade aduaneira / porto físico não incluída (dimensão não confirmada nesta versão da API)
- "Outros Grãos" (arroz, sorgo, cevada, aveia) estruturalmente previsto mas não ativado
- R$ estimado usa taxa de câmbio informada manualmente, não a série histórica do Banco Central

---
Elaboração: AgroBasis
