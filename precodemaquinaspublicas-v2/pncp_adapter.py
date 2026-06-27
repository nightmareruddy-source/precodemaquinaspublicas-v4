from __future__ import annotations

from typing import Callable

from sources import fonte_seed, fonte_pncp, fonte_compras_gov

SourceFunc = Callable[[], list[dict]]

SOURCES: list[tuple[str, SourceFunc]] = [
    ("fonte_pncp", fonte_pncp.collect),
    ("fonte_compras_gov", fonte_compras_gov.collect),
    ("fonte_seed", fonte_seed.collect),
]


def collect_all_sources() -> dict:
    report = {
        "recebidos": 0,
        "fontes": [],
        "erros": [],
        "registros": [],
    }

    for name, func in SOURCES:
        try:
            records = func()
            report["fontes"].append({"fonte": name, "status": "ok", "recebidos": len(records)})
            report["recebidos"] += len(records)
            report["registros"].extend(records)
        except Exception as exc:  # noqa: BLE001
            report["fontes"].append({"fonte": name, "status": "falhou", "recebidos": 0})
            report["erros"].append({"fonte": name, "erro": str(exc)})

    return report
