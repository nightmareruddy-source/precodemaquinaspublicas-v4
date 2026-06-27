"""
Módulo de coleta de informações do Portal Nacional de Contratações Públicas (PNCP).

Esta versão prioriza o uso da API oficial de consultas do PNCP, conforme descrito no
manual técnico【376343644326713†L167-L181】. Caso a API esteja indisponível ou as
requisições retornem código de status 403 (bloqueio de acessos automatizados),
a função levanta uma exceção para que a camada adaptadora possa registrar o
erro e recorrer à fonte_seed como fallback. A implementação anterior de
extração via HTML (`/app/atas`) foi removida para evitar scraping pesado; se
necessário, essa técnica poderá ser reintroduzida em uma futura revisão.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Any, Dict, Iterable, List, Optional
import requests

# Parâmetros globais para a API
BASE_API_URL = "https://pncp.gov.br/api/consulta"

# Configurações de requisição para simular navegação por navegador e evitar 403
API_HEADERS = {
    # User‑Agent de navegador moderno
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
    # Aceitar JSON e texto simples
    "Accept": "application/json, text/plain, */*",
    # Preferência de idioma para português brasileiro
    "Accept-Language": "pt-BR,pt;q=0.9",
    # Referer e Origin do próprio PNCP, requeridos por alguns proxies
    "Referer": "https://pncp.gov.br/app/editais",
    "Origin": "https://pncp.gov.br",
}

TIMEOUT = 30

# Palavras-chave a serem filtradas no objeto da contratação/contrato/ata
KEYWORDS: List[str] = [
    "motoniveladora",
    "retroescavadeira",
    "caminhão caçamba",
    "rolo compactador",
    "escavadeira",
    "pá carregadeira",
]

# Padrões para classificar a categoria da máquina
CATEGORY_PATTERNS: List[tuple[str, List[str]]] = [
    ("escavadeira hidráulica", [r"escavadeira"]),
    ("pá carregadeira", [r"pá\s+carregadeira", r"pa\s+carregadeira"]),
    ("motoniveladora", [r"motoniveladora"]),
    ("retroescavadeira", [r"retroescavadeira"]),
    ("rolo compactador", [r"rolo\s+compactador"]),
    ("caminhão caçamba", [r"caminh[aã]o\s+ca[cç]amba", r"basculante"]),
    ("caminhão pipa", [r"caminh[aã]o\s+pipa"]),
    ("caminhão coletor de lixo", [r"coletor\s+de\s+lixo"]),
    ("caminhão chassi", [r"caminh[aã]o\s+chassi"]),
    ("caminhão carroceria", [r"caminh[aã]o\s+carroceria"]),
    ("caminhão toco", [r"caminh[aã]o\s+toco"]),
]

def normalize_category(text: str) -> Optional[str]:
    """Retorna a categoria padronizada com base em palavras-chave encontradas no texto."""
    low = (text or "").lower()
    for category, patterns in CATEGORY_PATTERNS:
        if any(re.search(pattern, low) for pattern in patterns):
            return category
    return None


def _fetch_api(
    endpoint: str,
    params: Dict[str, Any],
    required_fields: Iterable[str],
    object_fields: Iterable[str],
    value_fields: Iterable[str],
    organ_fields: Iterable[str],
    municipality_fields: Iterable[str],
    record_type: str,
    max_pages: int = 1,
) -> List[dict]:
    """Consulta um endpoint da API do PNCP, tratando paginação e filtrando resultados.

    Parâmetros
    ----------
    endpoint: Sufixo do endpoint (ex.: '/v1/contratos')
    params: Mapa com parâmetros de consulta obrigatórios (dataInicial, dataFinal, etc.)
    required_fields: Campos que devem existir em cada registro para que ele seja considerado
    object_fields: Campos candidatos para recuperar o objeto/descrição
    value_fields: Campos candidatos para recuperar o valor (float ou int)
    organ_fields: Campos de órgãos (pode ser objeto aninhado com 'razaoSocial' ou string)
    municipality_fields: Campos de município (possivelmente aninhados)
    record_type: Identificador interno do tipo de registro (contratacao_publicacao, contratacao_proposta, contrato, ata)
    max_pages: Quantidade máxima de páginas a percorrer (para evitar bloqueios)

    Retorna
    -------
    Lista de registros internos normalizados.
    """
    records: List[dict] = []
    page = params.get("pagina", 1)
    errors: List[str] = []

    # Iterar páginas até limite máximo ou até não retornar dados
    while page <= max_pages:
        try:
            # Atualizar página nos parâmetros a cada iteração
            params_with_page = dict(params)
            params_with_page["pagina"] = page
            response = requests.get(
                f"{BASE_API_URL}{endpoint}",
                params=params_with_page,
                headers=API_HEADERS,
                timeout=TIMEOUT,
            )
            status = response.status_code
            # 403 indica bloqueio; neste caso lançamos exceção para fallback
            if status == 403:
                raise RuntimeError(f"HTTP 403 ao acessar {endpoint} com params {params_with_page}")
            if status >= 400:
                raise RuntimeError(f"HTTP {status} ao acessar {endpoint}: {response.text[:200]}")
            json_resp = response.json()
        except Exception as exc:  # noqa: BLE001
            # Registrar erro e encerrar loop; a exceção será propagada se nenhum registro for recuperado
            errors.append(str(exc))
            break

        # Extrair lista de dados; algumas respostas usam 'data'
        items = []
        if isinstance(json_resp, dict):
            # 'data' ou raiz
            if "data" in json_resp and isinstance(json_resp["data"], list):
                items = json_resp["data"]
            elif isinstance(json_resp.get("items"), list):
                items = json_resp["items"]
            elif isinstance(json_resp.get("content"), list):
                items = json_resp["content"]

        if not items:
            # Sem itens, encerrar paginação
            break

        for item in items:
            # Ignorar registros que não possuam campos obrigatórios
            if not all(k in item for k in required_fields):
                continue

            # Buscar campo de descrição
            description: Optional[str] = None
            for f in object_fields:
                val = item.get(f)
                if val:
                    description = str(val)
                    break

            if not description:
                continue

            # Filtrar palavras-chave
            text_lower = description.lower()
            if not any(keyword in text_lower for keyword in KEYWORDS):
                continue

            # Classificar categoria
            category = normalize_category(description)
            if not category:
                continue

            # Valor (primeiro campo não nulo encontrado)
            amount: Optional[float] = None
            for vf in value_fields:
                val = item.get(vf)
                if val is not None:
                    try:
                        amount = float(val)
                    except Exception:
                        amount = None
                    if amount is not None:
                        break

            # Órgão (pode ser string ou dicionário)
            organ_name: Optional[str] = None
            for of in organ_fields:
                val = item.get(of)
                if isinstance(val, dict):
                    name = val.get("razaoSocial") or val.get("nomeOrgao") or val.get("nomeOrgaoSubRogado")
                    if name:
                        organ_name = str(name)
                        break
                elif val:
                    organ_name = str(val)
                    break

            # Município (pode ser objeto aninhado ou string)
            municipality: Optional[str] = None
            for mf in municipality_fields:
                val = item.get(mf)
                if isinstance(val, dict):
                    municipality = val.get("municipioNome") or val.get("nomeMunicipio") or val.get("municipio")
                    if municipality:
                        break
                elif val:
                    municipality = str(val)
                    break

            # Processo/contrato/ata
            process_number: Optional[str] = item.get("numeroCompra") or item.get("numeroContratoEmpenho") or item.get("numeroAtaRegistroPreco") or item.get("numeroControlePNCP") or item.get("numeroControlePNCPAta")

            # Número da ata, se existir
            ata_number: Optional[str] = item.get("numeroAtaRegistroPreco")

            # Ano/aquisição
            purchase_year: Optional[int] = None
            for key in ["anoCompra", "anoContrato", "anoAta", "ano", "anoPca"]:
                if key in item and item[key]:
                    try:
                        purchase_year = int(item[key])
                        break
                    except Exception:
                        purchase_year = None

            # Vigência
            validity_start: Optional[str] = item.get("vigenciaInicio") or item.get("dataVigenciaInicio")
            validity_end: Optional[str] = item.get("vigenciaFim") or item.get("dataVigenciaFim")

            # Registrar
            record: dict = {
                "source": "pncp_api",
                "source_url": None,
                "source_document_url": None,
                "item_category": category,
                "item_name": description[:255],
                "organ_name": organ_name,
                "municipality": municipality,
                "supplier_name": None,
                "contract_type": record_type,
                "process_number": process_number,
                "ata_number": ata_number,
                "purchase_year": purchase_year,
                "amount_brl": amount,
                "validity_start": validity_start,
                "validity_end": validity_end,
                "status": None,
                "raw_excerpt": description[:1500],
            }
            records.append(record)

        # Próxima página
        page += 1

    # Se nenhum registro for coletado e houver erros, lançar a primeira exceção acumulada
    if not records and errors:
        raise RuntimeError(errors[0])

    return records


def _date_range(days: int = 365) -> tuple[str, str]:
    """Retorna tupla (dataInicial, dataFinal) no formato AAAAMMDD para os últimos dias informados."""
    hoje = datetime.now()
    data_final = hoje.strftime("%Y%m%d")
    data_inicial = (hoje - timedelta(days=days)).strftime("%Y%m%d")
    return data_inicial, data_final


def collect() -> List[dict]:
    """Coleta dados das APIs públicas do PNCP.

    Esta função consulta quatro serviços oficiais:
      * contratações por data de publicação
      * contratações com período de propostas aberto
      * contratos (e empenhos) por data de publicação
      * atas de registro de preços por vigência

    Os parâmetros de data consideram os últimos 365 dias por padrão. Cada endpoint
    é paginado, mas a coleta é limitada a uma página por endpoint (`max_pages=1`)
    para evitar sobrecarga e bloqueios. Caso todas as tentativas resultem em
    falha (ex.: HTTP 403), uma exceção é lançada para que a camada adaptadora
    utilize a fonte_seed como fallback.

    Retorna uma lista de dicionários no formato interno do sistema.
    """
    data_inicial, data_final = _date_range(365)

    # Lista de endpoints a consultar
    endpoints = [
        {
            "name": "contratacoes_publicacao",
            "path": "/v1/contratacoes/publicacao",
            # parâmetros necessários para o serviço: dataInicial, dataFinal, codigoModalidadeContratacao
            "params": {
                "dataInicial": data_inicial,
                "dataFinal": data_final,
                # Código 8 (Dispensa) é obrigatório; outro código poderá ser ajustado futuramente
                "codigoModalidadeContratacao": 8,
                "pagina": 1,
                "tamanhoPagina": 50,
            },
            "required": ["numeroControlePNCP", "objetoCompra"],
            "object_fields": ["objetoCompra"],
            "value_fields": ["valorTotalHomologado", "valorTotalEstimado"],
            "organ_fields": ["orgaoEntidade"],
            "municipality_fields": ["unidadeOrgao"],
            "record_type": "contratacao_publicacao",
            "max_pages": 1,
        },
        {
            "name": "contratacoes_proposta",
            "path": "/v1/contratacoes/proposta",
            # somente dataFinal e codigoModalidadeContratacao são obrigatórios segundo a documentação
            "params": {
                "dataFinal": data_final,
                "codigoModalidadeContratacao": 8,
                "pagina": 1,
                "tamanhoPagina": 50,
            },
            "required": ["numeroControlePNCP", "objetoCompra"],
            "object_fields": ["objetoCompra"],
            "value_fields": ["valorTotalEstimado"],
            "organ_fields": ["orgaoEntidade"],
            "municipality_fields": ["unidadeOrgao"],
            "record_type": "contratacao_proposta",
            "max_pages": 1,
        },
        {
            "name": "contratos",
            "path": "/v1/contratos",
            "params": {
                "dataInicial": data_inicial,
                "dataFinal": data_final,
                "pagina": 1,
                "tamanhoPagina": 50,
            },
            "required": ["numeroControlePNCP", "objetoContrato"],
            "object_fields": ["objetoContrato"],
            "value_fields": ["valorInicial", "valorParcela", "valorGlobalAcumulado", "valorGlobal", "valorFinal"],
            "organ_fields": ["orgaoEntidade"],
            "municipality_fields": ["unidadeOrgao"],
            "record_type": "contrato",
            "max_pages": 1,
        },
        {
            "name": "atas",
            "path": "/v1/atas",
            "params": {
                "dataInicial": data_inicial,
                "dataFinal": data_final,
                "pagina": 1,
                "tamanhoPagina": 50,
            },
            "required": ["numeroControlePNCPAta", "objetoContratacao"],
            "object_fields": ["objetoContratacao"],
            "value_fields": [],  # atas não possuem valor
            "organ_fields": ["nomeOrgao", "orgaoEntidade"],
            "municipality_fields": ["nomeUnidadeOrgao", "unidadeOrgao"],
            "record_type": "ata",
            "max_pages": 1,
        },
    ]

    all_records: List[dict] = []
    errors: List[str] = []

    for ep in endpoints:
        try:
            recs = _fetch_api(
                endpoint=ep["path"],
                params=ep["params"],
                required_fields=ep["required"],
                object_fields=ep["object_fields"],
                value_fields=ep["value_fields"],
                organ_fields=ep["organ_fields"],
                municipality_fields=ep["municipality_fields"],
                record_type=ep["record_type"],
                max_pages=ep["max_pages"],
            )
            all_records.extend(recs)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{ep['name']}: {exc}")

    # Se nenhum registro foi recuperado de nenhum endpoint, lançar exceção para
    # acionar fallback (fonte_seed). A mensagem contém o primeiro erro capturado.
    if not all_records:
        msg = "; ".join(errors) if errors else "Nenhuma API retornou dados"
        raise RuntimeError(msg)

    return all_records
