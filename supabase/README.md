# Client sites Supabase schema

Migration: `migrations/20260812125948_client_sites_schema.sql`

Faithful dump of the linked Supabase project (already applied there). Use for local `supabase db reset` / greenfield clones — do not re-apply blindly on the live DB.

## Objects

| Object | Purpose |
|---|---|
| `clients` | Tenant: `business_name`, `support_slug`, `tier`, Stripe + site fields |
| `client_members` | Auth users ↔ client (`owner` \| `member`) |
| `site_leads` | Estimator / inbound leads |
| `site_events` | Analytics events |
| `review_requests` | Outbound review asks (`sent` \| `failed`) |
| `reviews_cache` | Cached reviews (PK = `client_id`) |
| `support_requests` | Portal support tickets |
| `call_events` | Telephony webhook rows |
| `client_secrets` | Metadata + `vault_secret_id` (no plaintext) |
| `rate_limits` | Append-only `(bucket, identifier_hash)` window rows |
| Storage `client-assets` | Public bucket; anon `intake/`, auth `support/` uploads |
| `create_client_secret` / `revoke_client_secret` | Vault helpers (`service_role` only) |

## Apply (local / new project)

```bash
supabase db push
# or
supabase migration up
```

## Notes

- **RLS on** for all listed tables. Member policies cover `clients` / `client_members` SELECT and `support_requests` SELECT+INSERT. Lead/event/call/secret ingest is via **Edge Functions + `service_role`**.
- **Secrets:** call `create_client_secret(client_id, label, kind, value, preview)`; never write plaintext into `client_secrets`. Revoke with `revoke_client_secret(id, client_id)`.
- **Kinds:** `domain`, `google_business`, `social`, `api_key`, `other`.
- Extensions: `pgcrypto`, `supabase_vault`.
