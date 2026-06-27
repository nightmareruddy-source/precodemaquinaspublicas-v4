from __future__ import annotations

from database import create_db, upsert_machine
from pncp_adapter import collect_all_sources

REQUIRED_CATEGORIES = {
    "escavadeira hidráulica",
    "pá carregadeira",
    "motoniveladora",
    "retroescavadeira",
    "rolo compactador",
    "caminhão caçamba",
    "caminhão pipa",
    "caminhão coletor de lixo",
    "caminhão chassi",
    "caminhão carroceria",
    "caminhão toco",
}


def is_valid_record(record: dict) -> bool:
    return bool(record.get("item_name")) and bool(record.get("source"))


def run_fetcher() -> dict:
    create_db()
    source_report = collect_all_sources()

    inserted = 0
    updated = 0
    categorized = 0
    skipped = 0

    for record in source_report["registros"]:
        if not is_valid_record(record):
            skipped += 1
            continue

        if record.get("item_category") in REQUIRED_CATEGORIES:
            categorized += 1

        was_inserted = upsert_machine(record)
        if was_inserted:
            inserted += 1
        else:
            updated += 1

    return {
        "ok": True,
        "recebidos": source_report["recebidos"],
        "categorizados": categorized,
        "inseridos": inserted,
        "atualizados": updated,
        "ignorados": skipped,
        "fontes": source_report["fontes"],
        "erros": source_report["erros"],
    }


def main() -> None:
    print(run_fetcher())


if __name__ == "__main__":
    main()
