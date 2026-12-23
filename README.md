# Beauty Meta Analytics

Projeto de Engenharia e Análise de Dados em Python que une o mercado de beleza/skincare (foco em inteligência competitiva e ingredientes ativos) com conceitos e estética gamer (**Tier List**, **Build Comparator** e **Patch Notes** de Buff/Nerf).

Os dados tratados alimentam tanto um dashboard interativo em **Streamlit** quanto um relatório executivo no **Power BI** (`.pbix`).

---

## Arquitetura & Stack

- **Linguagem:** Python 3.x
- **Bibliotecas:** `requests`, `pandas`, `pytrends`, `streamlit`, `plotly`
- **Fontes de Dados (APIs públicas sem necessidade de API key):**
  1. **Open Beauty Facts API** — Produtos reais de skincare, marcas, categorias e lista de ingredientes (INCI), com mapeamento booleano de 8 ativos-chave (*niacinamide*, *retinol*, *hyaluronic*, *vitamin c*, *salicylic*, *glycolic*, *ceramide*, *peptide*).
  2. **Google Trends (`pytrends`)** — Interesse de busca no Brasil (`geo="BR"`, últimos 3 meses) para termos de skincare, com lógica de **Patch Notes** comparando os últimos 14 dias vs. os 14 dias anteriores (`BUFF` ≥ +10%, `NERF` ≤ -10%, `STABLE`).
  3. **AwesomeAPI** — Histórico diário de cotação `USD-BRL` (últimos 90 dias) para análise de pressão cambial sobre insumos importados.

---

## Estrutura do Projeto

```text
beauty-meta-analytics/
├── data/
│   ├── products_clean.csv      # Produtos limpos + flags booleanas de ativos
│   ├── trends_patch_notes.csv  # Série temporal (formato longo) + status Buff/Nerf
│   └── exchange_rates.csv      # Série temporal USD/BRL (90 dias)
├── src/
│   ├── extract_beauty.py       # ETL da Open Beauty Facts API
│   ├── extract_trends.py       # ETL do Pytrends + AwesomeAPI
│   └── app.py                  # Dashboard interativo no Streamlit
├── powerbi/
│   └── beauty_meta_report.pbix # Painel executivo (Power BI Desktop)
├── requirements.txt
└── README.md
```

---

## Como Executar (Sem Terminal / 1 Clique)

No Windows, basta dar **dois cliques** no arquivo:

```text
Iniciar_Dashboard.bat
```

Ele cria o ambiente virtual (se necessário), instala as dependências e abre o dashboard automaticamente no navegador. Na primeira abertura, o app também coleta os dados iniciais das APIs de forma autônoma e oferece uma aba **Central de Dados** com botões para personalizar buscas e atualizar tudo sem usar o terminal.

---

## Como Executar Manualmente (Opcional)

### 1. Criar ambiente virtual e instalar dependências

No Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Executar os scripts de ETL

```powershell
python src/extract_beauty.py
python src/extract_trends.py
```

Os arquivos CSV serão gerados automaticamente na pasta `data/` com `encoding="utf-8-sig"` e datas no padrão `YYYY-MM-DD`.

### 3. Iniciar o Dashboard Web (Frutiger Aero / PSP XMB)

```powershell
python src/server.py
```

O servidor inicia em `http://127.0.0.1:8000` e abre o navegador automaticamente com 4 abas:
1. **Matriz de Mercado:** Classificação por maturidade (**Líder de Mercado**, **Consolidado**, **Em Expansão**, **Nicho**) dividida em 4 segmentos (**Público Geral**, **Dermatológico**, **Profissional**, **Luxo**).
2. **Tendências & Câmbio:** Indicadores de crescimento/retração (14d vs. 14d anteriores) e gráfico comparando interesse de busca vs. `USD/BRL`.
3. **Comparador de Fórmulas:** Comparação lado a lado de 2 produtos (marca, categorias, ativos mapeados e composição INCI).
4. **Central de Dados:** Atualização autônoma e customização de termos via interface gráfica, sem terminal.

---

## Conectando os Dados no Power BI

1. Abra o **Power BI Desktop** e selecione **Obter Dados > Texto/CSV**.
2. Importe os três arquivos da pasta `data/`:
   - `products_clean.csv`
   - `trends_patch_notes.csv`
   - `exchange_rates.csv`
3. Confirme que a origem do arquivo está como **Unicode (UTF-8)** (já garantido pelo `utf-8-sig`).
4. Na guia **Modelagem**, crie uma tabela calendário (`dCalendario`) ou relacione diretamente `trends_patch_notes[date]` e `exchange_rates[date]` pela coluna `date` (formato `YYYY-MM-DD`, tipo Data) para cruzar tendências de busca com a variação do dólar.
5. Salve o arquivo final em `powerbi/beauty_meta_report.pbix`.
