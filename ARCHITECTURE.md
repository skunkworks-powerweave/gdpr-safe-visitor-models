# Architecture

`gdpr-safe-visitor-models` is a single-module, zero-dependency library of value objects. There is no I/O: every type is a `@dataclass` whose privacy invariants are enforced in `__post_init__` using only the standard library (`hashlib`, `datetime`).

## Module map

| Module | Responsibility |
|--------|----------------|
| `gdpr_safe_visitor_models/models.py` | The three dataclasses (`AnonymousVisitorEvent`, `IdentifiedVisitorEvent`, `VisitorProviderConfig`), the `hash_ip()` helper, the two exceptions (`InvalidVisitorEvent`, `JurisdictionAcknowledgementRequired`), and the caller-overridable `VALID_*` vocabularies. No I/O, no domain. |
| `gdpr_safe_visitor_models/__init__.py` | Re-exports the public API and `__version__`. |

## The two invariants (where they live)

```
hash_ip(raw_ip, salt) ──► sha256 hexdigest ──┐
                                              │  (raw IP never reaches the model)
AnonymousVisitorEvent(visitor_ip_address_hash=…)
        └─ __post_init__: hash field required + non-empty  ──► InvalidVisitorEvent if absent


VisitorProviderConfig(is_active=…, acknowledged_jurisdiction=…, jurisdiction_acknowledgement_text=…)
        └─ __post_init__:
              is_active is False ───────────────────────────► OK (no acknowledgement needed)
              is_active is True  ──► acknowledged_jurisdiction is True
                                     AND text is a non-empty string ──► OK
                                     else ──► JurisdictionAcknowledgementRequired
```

Both checks run at construction, so a record that exists is a record that satisfied the invariant — there is no "build it, then fix it" path.

## Seams (injection points)

| Seam | How to use it |
|------|----------------|
| **IP hashing** | `hash_ip(raw_ip, *, salt=…)` is the default (salted SHA-256). To use a different scheme (HMAC, a KMS-derived key, truncation), compute the hash yourself and pass the result to `visitor_ip_address_hash`. The model only ever sees the hash. |
| **Provider vocabulary** | Override `VALID_PROVIDER_KINDS` / `VALID_AUTH_METHODS` for your own provider abstractions. The shipped values are the unbranded `example_pixel` / `custom` and generic auth methods. |
| **Acknowledgeable jurisdictions** | Override `VALID_JURISDICTIONS` to add regimes (e.g. `"PDPA"`). Named regimes are validated against this set; the boolean + verbatim text remain the activation gate. |
| **Governance tags** | The optional `scope` / `signal_type` / `attribution` / `uncertainty` fields carry a 4-dimension tag block; `scope`/`uncertainty` are validated against `VALID_SCOPES` / `VALID_UNCERTAINTY` (override those tuples to use your own vocabulary). |
| **Persistence** | None built in. Store the dataclasses however you like (asdict → JSON/DB). Keep the field contract so consumers don't change. |
| Runtime dependencies | **None.** |

## Design invariants

- **Hashed-by-construction** — there is no raw-IP field; the only IP-bearing attribute is `visitor_ip_address_hash`, required and non-empty.
- **Activation is the gated moment** — the jurisdiction acknowledgement guards `is_active=True`, not individual data rows; an inactive config is free to construct.
- **Domain-neutral** — no vendor name, industry term, or fixed jurisdiction list is hard-coded into behaviour; the vocabularies are data the caller can replace.
- **Offline-exercisable** — pure stdlib; every invariant runs in-process with no third-party deps (see the tests).
