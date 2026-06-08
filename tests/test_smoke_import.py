"""Smoke test: the package and every public symbol import cleanly."""


def test_package_imports():
    import gdpr_safe_visitor_models  # noqa: F401

    assert gdpr_safe_visitor_models.__version__


def test_public_symbols_present():
    import gdpr_safe_visitor_models as gsvm

    for name in (
        "AnonymousVisitorEvent",
        "IdentifiedVisitorEvent",
        "VisitorProviderConfig",
        "hash_ip",
        "InvalidVisitorEvent",
        "JurisdictionAcknowledgementRequired",
        "VALID_SCOPES",
        "VALID_UNCERTAINTY",
        "VALID_PROVIDER_KINDS",
        "VALID_AUTH_METHODS",
        "VALID_JURISDICTIONS",
    ):
        assert hasattr(gsvm, name), f"missing public symbol: {name}"
        assert name in gsvm.__all__, f"{name} not exported in __all__"
