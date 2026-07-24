"""
Teste obrigatorio: roda o app com dado SINTETICO mockado (nunca dado real).
Mocka requests.post com side_effect que gera dado coerente com o ANO pedido
no corpo da requisicao, e simula um ANO PARCIAL (2026 com dados so ate maio)
para validar a logica de YTD/ano incompleto.
"""
import sys
from datetime import date
from unittest.mock import MagicMock, patch

from streamlit.testing.v1 import AppTest

NCM_POR_PRODUTO = {
    "Soja em Grão": "12019000",
    "Farelo de Soja": "23040090",
    "Óleo de Soja": "15071000",
    "Milho em Grão": "10059010",
    "Trigo em Grão": "10019900",
    "Farinha de Trigo": "11010010",
    "Farelo de Trigo": "23023010",
}
PAISES = ["China", "Índia", "Vietnã", "Irã", "Indonésia"]
ESTADOS = ["Mato Grosso", "Paraná", "Goiás", "Mato Grosso do Sul", "Rio Grande do Sul"]

ANO_ATUAL = date.today().year
ULTIMO_MES_ANO_ATUAL = 5  # simula publicação parcial (até maio) no ano corrente


def gerar_registros_para_ano(ano: int) -> list[dict]:
    registros = []
    ultimo_mes = ULTIMO_MES_ANO_ATUAL if ano == ANO_ATUAL else 12
    for mes in range(1, ultimo_mes + 1):
        for produto, ncm in NCM_POR_PRODUTO.items():
            for pais, estado in zip(PAISES, ESTADOS):
                registros.append({
                    "coNcm": ncm,
                    "year": ano,
                    "monthNumber": mes,
                    "ncm": produto,
                    "country": pais,
                    "state": estado,
                    "metricFOB": 1_000_000 + mes * 1000 + ano + (hash(pais) % 500),
                    "metricKG": 2_000_000 + mes * 2000 + ano,
                })
    return registros


def _fake_post(url, json=None, **kwargs):
    ano = int(json["period"]["from"][:4]) if json and "period" in json else ANO_ATUAL
    resp = MagicMock()
    resp.status_code = 200
    resp.json.return_value = {"data": gerar_registros_para_ano(ano)}
    return resp


def main():
    with patch("requests.post", side_effect=_fake_post):
        at = AppTest.from_file("app_comercio_exterior_graos.py")
        at.run(timeout=90)

        assert not at.exception, f"Excecao no carregamento inicial: {at.exception}"
        graficos = at.get("plotly_chart")
        print(f"OK - carregamento inicial sem excecao. {len(graficos)} gráficos, "
              f"{len(at.tabs)} abas, {len(at.dataframe)} tabela(s).")
        assert len(graficos) >= 1, "Nenhum gráfico Plotly renderizado"
        assert len(at.tabs) == 6, f"Esperava 6 abas, veio {len(at.tabs)}"

        # Valida texto de status "Dados disponíveis até Mai/ANO_ATUAL" (ano parcial)
        status_ok = any(f"Mai/{ANO_ATUAL}" in str(md.value) for md in at.markdown)
        assert status_ok, "Texto de status do ano parcial não encontrado (esperava 'Dados disponíveis até Mai/ANO')"
        print(f"OK - status de ano parcial ('até Mai/{ANO_ATUAL}') exibido corretamente.")

        # Troca metrica para R$ estimado -> deve mostrar campo de taxa de cambio
        metrica_box = next((sb for sb in at.selectbox if sb.label == "Métrica"), None)
        assert metrica_box is not None, "Selectbox de Métrica não encontrado"
        metrica_box.set_value("R$ estimado").run(timeout=60)
        assert not at.exception, f"Excecao ao trocar para R$ estimado: {at.exception}"
        assert any(ni.label == "Taxa de câmbio (R$/US$)" for ni in at.number_input), "Campo de taxa de câmbio não apareceu"
        print("OK - troca para R$ estimado sem excecao, campo de taxa de câmbio presente.")

        # Troca produto para "Todos os produtos do complexo"
        produto_box = next((sb for sb in at.selectbox if sb.label == "Produto"), None)
        produto_box.set_value("Todos os produtos do complexo").run(timeout=60)
        assert not at.exception, f"Excecao ao selecionar todos os produtos do complexo: {at.exception}"
        print("OK - 'Todos os produtos do complexo' sem excecao.")

        # Troca fluxo export -> import (garante isolamento de dado por fluxo)
        fluxo_box = next((sb for sb in at.selectbox if sb.label == "Fluxo"), None)
        fluxo_box.set_value("Importação").run(timeout=60)
        assert not at.exception, f"Excecao ao trocar fluxo: {at.exception}"
        print("OK - troca de fluxo (Importação) sem excecao.")

        # Modo apresentação (gráficos maiores)
        toggle_apresentacao = next((tg for tg in at.toggle if tg.label == "Modo apresentação"), None)
        if toggle_apresentacao is not None:
            toggle_apresentacao.set_value(True).run(timeout=60)
            assert not at.exception, f"Excecao ao ativar modo apresentação: {at.exception}"
            print("OK - modo apresentação ativado sem excecao.")

        # Historico sob demanda
        botao_historico = next((b for b in at.button if "histórico" in b.label.lower()), None)
        if botao_historico is not None:
            botao_historico.click().run(timeout=90)
            assert not at.exception, f"Excecao ao carregar histórico completo: {at.exception}"
            print("OK - histórico sob demanda sem excecao.")

        # Limpar filtros
        botao_limpar = next((b for b in at.button if "limpar" in b.label.lower()), None)
        if botao_limpar is not None:
            botao_limpar.click().run(timeout=60)
            assert not at.exception, f"Excecao ao limpar filtros: {at.exception}"
            print("OK - limpar filtros sem excecao.")

    print("\nTODOS OS TESTES PASSARAM.")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as e:
        print(f"FALHA: {e}")
        sys.exit(1)
