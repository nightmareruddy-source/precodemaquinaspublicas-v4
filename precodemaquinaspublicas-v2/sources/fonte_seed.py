from __future__ import annotations

CATEGORIES = [
    ("escavadeira hidráulica", "Escavadeira hidráulica 20 toneladas", "Município demonstrativo A", 780000.00),
    ("pá carregadeira", "Pá carregadeira 2,5 m³", "Município demonstrativo B", 620000.00),
    ("motoniveladora", "Motoniveladora articulada", "Município demonstrativo C", 910000.00),
    ("retroescavadeira", "Retroescavadeira 4x4", "Município demonstrativo D", 390000.00),
    ("rolo compactador", "Rolo compactador vibratório", "Município demonstrativo E", 430000.00),
    ("caminhão caçamba", "Caminhão caçamba basculante", "Município demonstrativo F", 480000.00),
    ("caminhão pipa", "Caminhão pipa 10.000 litros", "Município demonstrativo G", 510000.00),
    ("caminhão coletor de lixo", "Caminhão coletor compactador de lixo", "Município demonstrativo H", 690000.00),
    ("caminhão chassi", "Caminhão chassi 6x2", "Município demonstrativo I", 420000.00),
    ("caminhão carroceria", "Caminhão carroceria aberta", "Município demonstrativo J", 360000.00),
    ("caminhão toco", "Caminhão toco operacional", "Município demonstrativo K", 330000.00),
]


def collect() -> list[dict]:
    records = []
    for index, (category, item_name, municipality, amount) in enumerate(CATEGORIES, start=1):
        records.append({
            "source": "seed_demo",
            "source_url": f"seed://demo/{index}",
            "source_document_url": None,
            "item_category": category,
            "item_name": item_name,
            "organ_name": "Base demonstrativa do sistema",
            "municipality": municipality,
            "supplier_name": None,
            "contract_type": "demo",
            "process_number": f"DEMO-{index:03d}",
            "ata_number": None,
            "purchase_year": 2026,
            "amount_brl": amount,
            "validity_start": None,
            "validity_end": None,
            "status": "demo",
            "raw_excerpt": "Registro demonstrativo criado para validar o funcionamento do sistema.",
        })
    return records
