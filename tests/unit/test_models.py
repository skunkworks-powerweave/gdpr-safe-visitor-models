"""Unit tests for the privacy-safe visitor models.

Two governance invariants, both pure-stdlib (``hashlib`` only) so they run on
Python 3.9 with no third-party dependency:

* a visitor event stores a *hashed* IP and rejects a record built without one;
* a provider config cannot be activated (``is_active=True``) without an explicit
  jurisdiction acknowledgement (the consent-gated activation contract), while an
  inactive config needs none.
"""
import hashlib
from datetime import datetime, timezone

import pytest

from gdpr_safe_visitor_models import (
    VALID_AUTH_METHODS,
    VALID_JURISDICTIONS,
    VALID_PROVIDER_KINDS,
    VALID_SCOPES,
    VALID_UNCERTAINTY,
    AnonymousVisitorEvent,
    IdentifiedVisitorEvent,
    InvalidVisitorEvent,
    JurisdictionAcknowledgementRequired,
    VisitorProviderConfig,
    hash_ip,
)

NOW = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)

#: A substantive operator attestation that a regime applies.
GOOD_ACK = (
    "Reviewed with counsel; GDPR and PECR apply to EU visitors and we have a "
    "lawful basis and a published privacy notice covering this tracker."
)


def _anon(**overrides):
    kwargs = dict(
        event_id="e1",
        tenant_id="t1",
        visitor_ip_address_hash=hash_ip("203.0.113.7"),
        visited_url="https://site.example/pricing",
        page_visited_path="/pricing",
        observed_at=NOW,
    )
    kwargs.update(overrides)
    return AnonymousVisitorEvent(**kwargs)


def _provider(**overrides):
    kwargs = dict(
        provider_id="p1",
        tenant_id="t1",
        provider_kind="example_pixel",
        auth_method="pixel_only",
    )
    kwargs.update(overrides)
    return VisitorProviderConfig(**kwargs)


# ── Vocabularies / exports ────────────────────────────────────────


def test_vocabularies_are_generic_and_unbranded():
    assert VALID_PROVIDER_KINDS == ("example_pixel", "custom")
    assert VALID_AUTH_METHODS == ("oauth", "api_key", "pixel_only")
    assert VALID_JURISDICTIONS == ("GDPR", "CCPA", "PECR", "LGPD")
    assert VALID_SCOPES == ("subject", "cohort", "tenant")
    assert VALID_UNCERTAINTY == ("low", "medium", "high")


# ── hash_ip helper ────────────────────────────────────────────────


def test_hash_ip_matches_sha256_and_is_deterministic():
    raw = "198.51.100.23"
    assert hash_ip(raw) == hashlib.sha256(raw.encode("utf-8")).hexdigest()
    assert hash_ip(raw) == hash_ip(raw)


def test_hash_ip_salt_changes_digest():
    raw = "198.51.100.23"
    assert hash_ip(raw, salt="a") != hash_ip(raw, salt="b")
    assert hash_ip(raw, salt="a") != hash_ip(raw)


def test_hash_ip_rejects_empty():
    with pytest.raises(InvalidVisitorEvent):
        hash_ip("")
    with pytest.raises(InvalidVisitorEvent):
        hash_ip("   ")


# ── AnonymousVisitorEvent: hash-only, rejects a raw IP ────────────


def test_anonymous_event_stores_hash_not_raw_ip():
    raw = "203.0.113.7"
    evt = _anon(visitor_ip_address_hash=hash_ip(raw))
    # The stored value is a 64-char hex digest, NOT the raw dotted-quad.
    assert evt.visitor_ip_address_hash != raw
    assert len(evt.visitor_ip_address_hash) == 64
    assert evt.visitor_ip_address_hash == hashlib.sha256(raw.encode("utf-8")).hexdigest()


def test_anonymous_event_rejects_missing_hash():
    """A record built without a hash is refused (the privacy guarantee)."""
    with pytest.raises(InvalidVisitorEvent):
        _anon(visitor_ip_address_hash="")


def test_anonymous_event_rejects_none_hash():
    with pytest.raises(InvalidVisitorEvent):
        _anon(visitor_ip_address_hash=None)


def test_anonymous_event_rejects_bad_scope():
    with pytest.raises(InvalidVisitorEvent):
        _anon(scope="galaxy")


def test_anonymous_event_rejects_bad_uncertainty():
    with pytest.raises(InvalidVisitorEvent):
        _anon(uncertainty="extreme")


def test_anonymous_event_defaults():
    evt = _anon()
    assert evt.scope == "tenant"
    assert evt.signal_type == "anonymous_visitor"
    assert evt.uncertainty == "high"
    assert evt.user_agent is None


# ── IdentifiedVisitorEvent: standalone, bounded confidence ────────


def test_identified_event_constructs_and_backlinks():
    evt = IdentifiedVisitorEvent(
        event_id="i1",
        tenant_id="t1",
        identified_entity_id="entity-9",
        observed_at=NOW,
        identification_confidence=0.8,
        page_visited_path="/pricing",
        anonymous_event_id="e1",
    )
    assert evt.identified_entity_id == "entity-9"
    assert evt.anonymous_event_id == "e1"
    assert evt.identification_confidence == 0.8


@pytest.mark.parametrize("bad", [-0.1, 1.1, 2.0, -5])
def test_identified_event_rejects_out_of_range_confidence(bad):
    with pytest.raises(InvalidVisitorEvent):
        IdentifiedVisitorEvent(
            event_id="i1",
            tenant_id="t1",
            identified_entity_id="entity-9",
            observed_at=NOW,
            identification_confidence=bad,
        )


def test_identified_event_carries_no_raw_ip_field():
    """The identified record has no IP attribute at all — identity only."""
    evt = IdentifiedVisitorEvent(
        event_id="i1", tenant_id="t1", identified_entity_id="x", observed_at=NOW,
    )
    assert not hasattr(evt, "visitor_ip_address")
    assert not hasattr(evt, "visitor_ip_address_hash")


# ── VisitorProviderConfig: consent-gated activation ───────────────


def test_inactive_config_needs_no_acknowledgement():
    """An inactive config (the default) requires no jurisdiction ack."""
    cfg = _provider(is_active=False)
    assert cfg.is_active is False
    assert cfg.acknowledged_jurisdiction is False
    assert cfg.jurisdiction_acknowledgement_text is None


def test_activating_without_acknowledgement_raises():
    """is_active=True with no acknowledgement at all is refused."""
    with pytest.raises(JurisdictionAcknowledgementRequired):
        _provider(is_active=True)


def test_activating_with_flag_but_no_text_raises():
    """The boolean alone is not enough — the verbatim text is required."""
    with pytest.raises(JurisdictionAcknowledgementRequired):
        _provider(is_active=True, acknowledged_jurisdiction=True)


def test_activating_with_blank_text_raises():
    with pytest.raises(JurisdictionAcknowledgementRequired):
        _provider(
            is_active=True,
            acknowledged_jurisdiction=True,
            jurisdiction_acknowledgement_text="   ",
        )


def test_activating_with_text_but_flag_false_raises():
    """Supplying text without setting the flag is still refused."""
    with pytest.raises(JurisdictionAcknowledgementRequired):
        _provider(
            is_active=True,
            acknowledged_jurisdiction=False,
            jurisdiction_acknowledgement_text=GOOD_ACK,
        )


def test_activating_with_full_acknowledgement_is_allowed():
    """is_active=True with flag + non-empty text constructs cleanly."""
    cfg = _provider(
        is_active=True,
        acknowledged_jurisdiction=True,
        jurisdiction_acknowledgement_text=GOOD_ACK,
        acknowledged_jurisdictions=("GDPR", "PECR"),
    )
    assert cfg.is_active is True
    assert cfg.acknowledged_jurisdictions == ("GDPR", "PECR")


def test_named_jurisdictions_coerce_list_to_tuple():
    cfg = _provider(acknowledged_jurisdictions=["GDPR"])
    assert cfg.acknowledged_jurisdictions == ("GDPR",)


def test_named_jurisdictions_reject_unknown_regime():
    with pytest.raises(InvalidVisitorEvent):
        _provider(acknowledged_jurisdictions=("GDPR", "ATLANTIS"))


def test_config_rejects_bad_provider_kind():
    with pytest.raises(InvalidVisitorEvent):
        _provider(provider_kind="acme_tracker")


def test_config_rejects_bad_auth_method():
    with pytest.raises(InvalidVisitorEvent):
        _provider(auth_method="telepathy")
