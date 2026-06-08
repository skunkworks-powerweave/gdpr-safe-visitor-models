# API reference

```python
from gdpr_safe_visitor_models import (
    AnonymousVisitorEvent, IdentifiedVisitorEvent, VisitorProviderConfig,
    hash_ip,
    InvalidVisitorEvent, JurisdictionAcknowledgementRequired,
    VALID_SCOPES, VALID_UNCERTAINTY,
    VALID_PROVIDER_KINDS, VALID_AUTH_METHODS, VALID_JURISDICTIONS,
)
```

## `hash_ip(raw_ip, *, salt="") -> str`

Salted SHA-256 of `salt + raw_ip` (UTF-8), returned as a hex digest. Call it at the ingestion edge and store **only** the result on `AnonymousVisitorEvent.visitor_ip_address_hash` so the raw IP never enters the model. Supply a per-deployment `salt` to defeat rainbow-table reversal of the IPv4 space. Raises `InvalidVisitorEvent` if `raw_ip` is not a non-empty string. Pure stdlib.

## `AnonymousVisitorEvent`

A page visit before any entity identification. Stores a hashed IP, never a raw one.

| Field | Type | Notes |
|-------|------|-------|
| `event_id` | `str` | required |
| `tenant_id` | `str` | required |
| `visitor_ip_address_hash` | `str` | **required, non-empty** — a hash (e.g. from `hash_ip`), not a raw IP |
| `visited_url` | `str` | required |
| `page_visited_path` | `str` | required |
| `observed_at` | `datetime` | required |
| `user_agent` | `Optional[str]` | default `None` |
| `referrer` | `Optional[str]` | default `None` |
| `scope` | `str` | default `"tenant"`; must be in `VALID_SCOPES` |
| `signal_type` | `str` | default `"anonymous_visitor"` |
| `attribution` | `str` | default `""` |
| `uncertainty` | `str` | default `"high"`; must be in `VALID_UNCERTAINTY` |

**Invariant** — construction raises `InvalidVisitorEvent` if `visitor_ip_address_hash` is absent/empty (or if `scope`/`uncertainty` are out of vocabulary).

## `IdentifiedVisitorEvent`

A visit after the visitor has been resolved to a known entity. Standalone; back-links the anonymous event.

| Field | Type | Notes |
|-------|------|-------|
| `event_id` | `str` | required |
| `tenant_id` | `str` | required |
| `identified_entity_id` | `str` | required — the resolved identity |
| `observed_at` | `datetime` | required |
| `identification_confidence` | `float` | default `0.5`; must be in `[0, 1]` |
| `page_visited_path` | `str` | default `""`; must be a string |
| `anonymous_event_id` | `Optional[str]` | default `None` — back-link to the triggering `AnonymousVisitorEvent` |
| `scope` | `str` | default `"tenant"`; must be in `VALID_SCOPES` |
| `signal_type` | `str` | default `"identified_visitor"` |
| `attribution` | `str` | default `""` |
| `uncertainty` | `str` | default `"medium"`; must be in `VALID_UNCERTAINTY` |

**Invariant** — construction raises `InvalidVisitorEvent` if `identification_confidence` is outside `[0, 1]`, `page_visited_path` is not a string, or `scope`/`uncertainty` are out of vocabulary.

## `VisitorProviderConfig`

A visitor-identification tracker configuration. **Activation is gated.**

| Field | Type | Notes |
|-------|------|-------|
| `provider_id` | `str` | required |
| `tenant_id` | `str` | required |
| `provider_kind` | `str` | required; must be in `VALID_PROVIDER_KINDS` |
| `auth_method` | `str` | required; must be in `VALID_AUTH_METHODS` |
| `pixel_snippet` | `Optional[str]` | default `None` |
| `is_active` | `bool` | default `False` |
| `acknowledged_jurisdiction` | `bool` | default `False` — **the activation gate** |
| `jurisdiction_acknowledgement_text` | `Optional[str]` | default `None` — operator's verbatim attestation; required (non-empty) when active |
| `acknowledged_jurisdictions` | `Tuple[str, ...]` | default `()`; each entry must be in `VALID_JURISDICTIONS` (lists are coerced to tuple) |
| `scope` | `str` | default `"tenant"`; must be in `VALID_SCOPES` |
| `signal_type` | `str` | default `"visitor_id_provider"` |
| `attribution` | `str` | default `""` |
| `uncertainty` | `str` | default `"medium"`; must be in `VALID_UNCERTAINTY` |
| `verbatim_response` | `Optional[str]` | default `None` |

**Consent-gated activation invariant** — if `is_active` is `True`, construction raises `JurisdictionAcknowledgementRequired` unless `acknowledged_jurisdiction is True` **and** `jurisdiction_acknowledgement_text` is a non-empty string. An inactive config requires neither. Field/enum violations raise `InvalidVisitorEvent`.

## Exceptions

- `InvalidVisitorEvent` — a field, bound, or vocabulary check failed (on any of the three dataclasses or `hash_ip`).
- `JurisdictionAcknowledgementRequired` — activation (`is_active=True`) was requested without a valid jurisdiction acknowledgement.

## Vocabularies (caller-overridable module-level tuples)

- `VALID_PROVIDER_KINDS == ("example_pixel", "custom")`
- `VALID_AUTH_METHODS == ("oauth", "api_key", "pixel_only")`
- `VALID_JURISDICTIONS == ("GDPR", "CCPA", "PECR", "LGPD")`
- `VALID_SCOPES == ("subject", "cohort", "tenant")`
- `VALID_UNCERTAINTY == ("low", "medium", "high")`
