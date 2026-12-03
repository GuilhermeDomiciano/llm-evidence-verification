from evidence_governance.domains.base import DomainPack, SafetyRule

DEFAULT_DOMAIN = "internacoes"


class UnknownDomainError(ValueError):
    """Raised when a corpus names a domain no pack is registered for."""


def get_pack(name: str) -> DomainPack:
    """The pack registered under `name`; never a silent fallback."""
    from evidence_governance.domains import internacoes, internacoes_v2, siconfi

    packs = (internacoes.PACK, internacoes_v2.PACK, siconfi.PACK)
    registry = {pack.name: pack for pack in packs}
    if name not in registry:
        raise UnknownDomainError(f"domínio desconhecido: {name}")
    return registry[name]


__all__ = ["DEFAULT_DOMAIN", "DomainPack", "SafetyRule", "UnknownDomainError", "get_pack"]
