# API Design Guidelines — Competitor Intelligence Platform

**Status:** Living document, reconciled against the actual codebase on 2026-07-12.
**Scope:** `competitor-intel/backend` (FastAPI service). Companion documents:
[`API_SPEC.yaml`](./API_SPEC.yaml) (OpenAPI contract) and
[`ENDPOINT_INVENTORY.md`](./ENDPOINT_INVENTORY.md) (implementation status).

This revises the AIH-16 draft (`COMPETITOR_INTEL_API_SPEC.md`) in two places
where the shipped code diverged from the original design — those
divergences are called out explicitly below rather than silently
overwritten, so implementers know which convention is authoritative.

## 1. Versioning

- All routes live under a single version prefix, `settings.API_V1_PREFIX`
  (`/api/v1`), applied once in `app/main.py` via `include_router(..., prefix=...)`.
- Do not embed version numbers in individual route files — routers stay
  version-agnostic and get the prefix from the mount point. This keeps a
  future `/api/v2` a matter of mounting a second router, not rewriting paths.
- Breaking changes require a new version prefix. Additive changes (new
  optional fields, new endpoints) land in the current version.

## 2. Resource naming and routing

- Plural nouns for collections (`/reports`, `/competitors`), singular
  path parameter for a member (`/reports/{report_id}`).
- Sub-resources under a parent id express relationship or action, not a
  second noun chain: `/reports/{report_id}/status`,
  `/reports/{report_id}/versions`, `/reports/{report_id}/cache`. Prefer
  this over query-string flags when the sub-resource has its own
  response shape.
- Actions that don't fit CRUD (e.g. forcing regeneration) are modeled as
  `POST` on a sub-path (`/reports/{report_id}/refresh`), not a verb in
  the collection path.

## 3. Authentication

- OAuth2 password grant at `POST /auth/login` (form-encoded
  `username`/`password`, per `OAuth2PasswordRequestForm`), returning a
  bearer JWT. `POST /auth/register` returns the same `TokenResponse`
  shape so a client can treat register+login as one flow.
- Every other route is expected to require `Authorization: Bearer
  <token>` (see `components.securitySchemes.bearerAuth` in
  `API_SPEC.yaml`). Token payload carries `sub` (user id) and `email`
  (`app/api/v1/auth.py`); tenant scoping for queries should key off `sub`.
- Passwords are hashed via `app/core/security.py` (`get_password_hash`/
  `verify_password`); never log or return raw passwords or the hash.

## 4. Request/response conventions

- Request and response bodies are Pydantic models (`app/schemas/*.py`),
  not hand-built dicts. Response models set
  `model_config = ConfigDict(from_attributes=True)` so ORM instances can
  be returned directly.
- List endpoints return an envelope of `{items, total, page, page_size}`
  (see `ReportListResponse`), not a bare array. Apply this shape to any
  new list endpoint for consistency, including the still-unimplemented
  `/competitors` list.
- Status-polling endpoints (`GET /reports/{id}/status`) return a
  deliberately smaller projection of the full resource — don't reuse the
  full response model just to save a schema; a poll loop should get a
  cheap payload.

## 5. Error format — divergence from the AIH-16 draft

- **Authoritative (implemented):** `app/main.py` registers exception
  handlers that return a flat `{"error": "<message>"}` body for
  `HTTPException`, `ValueError` (422), and any unhandled exception (500).
  This is what clients actually receive today.
- **Superseded (draft-only):** the AIH-16 draft spec described a nested
  `{"error": {"code", "message", "details", "request_id"}}` shape. That
  was never implemented and should not be assumed by new client code.
- If the richer nested shape is wanted later, it requires a deliberate
  change to the three handlers in `app/main.py` plus a version note here
  — don't let a new endpoint invent its own richer error body ahead of
  that decision, or the API ends up with two error formats live at once.

## 6. Pagination

- Offset-style: `page` (1-indexed) and `page_size` query params, echoed
  back in the response envelope alongside `total`. This is simpler than
  the cursor-based pagination sketched in the AIH-16 draft and matches
  what `ReportListResponse` actually implements — apply the same
  `page`/`page_size` params to `/competitors` when it's built rather than
  introducing a second pagination style.

## 7. Status codes

- `201` for successful creation (`POST /reports`, `POST /auth/register`).
- `200` for reads and for actions that return a body (`refresh`,
  `delete /cache` — the latter returns `200` with cache metadata, not
  `204`, because the caller needs the post-invalidation state).
- `404` for missing resources, `401` for auth failures, `400` for
  request-level conflicts (e.g. duplicate email on register), `422` for
  validation errors (handled generically via the `ValueError` handler).

## 8. What's still a design sketch, not a contract

`competitors.py` currently registers an empty `APIRouter()` with zero
routes — the competitor CRUD, analytics, webhooks, and account sections
in `API_SPEC.yaml` are marked `x-status: planned` and describe intent
carried over from the AIH-16 draft, not shipped behavior. Implementers
should follow the conventions above when building them out, and flip
`x-status` to `implemented` in the same PR that adds the route.
