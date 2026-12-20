# REST API reference

Base /api/v1; same-origin deployment. JSON request/response, Bearer JWT on private calls. Multipart uses field `file`. Request validation and errors use suitable status and an error field for domain failures. Swagger UI is available through core API when the Springdoc Maven dependencies are installed; internal routes should not be exposed via public reverse proxy.

| Method | Route | Access |
|---|---|---|
| POST | /auth/register, /auth/login | public |
| POST | /auth/refresh, /auth/logout | refresh cookie |
| POST | /auth/forgot, /auth/reset | public, rate limited; SMTP configurable |
| GET/PATCH/DELETE | /me | account owner |
| GET | /categories?q=prefix | public |
| GET | /listings?q=&type=&category=&page=0&size=30&since=0&sort=new&lat=&lon=&radius=10 | public |
| POST | /listings | signed in |
| GET | /listings/{id} | public projection |
| PATCH/DELETE | /listings/{id} | owner; active/matched edits |
| GET | /my-listings | owner |
| GET | /listings/{id}/private | owner |
| GET | /listings/{id}/verification-question | signed in |
| POST | /listings/{id}/images | owner, JPEG or PNG |
| DELETE | /listings/{id}/images/{imageId} | owner |
| GET | /images/{imageId} | public sanitized photo |
| GET | /listings/{id}/matches | owner |
| GET | /matches/{id} | owner of one item |
| POST | /listings/{id}/rematch | owner |
| POST | /listings/{id}/claims | signed in, different user |
| GET | /claims; /claims/{id} | participant |
| POST | /claims/{id}/approve, reject, cancel, complete | finder except claimant cancels |
| GET | /conversations; /conversations/{id}/messages | participant |
| POST | /conversations/{id}/messages | participant, open claims |
| GET | /notifications | account owner |
| PATCH | /notifications/{id}/read | owner |
| POST | /listings/{id}/report; /users/{id}/block | signed in |
| GET | /admin/reports | admin |
| POST | /admin/reports/{id}/resolve | admin |

Listing payload example:
```json
{"type":"LOST","title":"Canvas satchel","category":"Wallets & bags","description":"Teal with silver buckle","brand":"Studio","color":"Teal","area":"Campus library","lat":28.61,"lon":77.21,"time":1760000000000,"verification":"Private feature","verificationQuestion":""}
```
Claim payload: {"evidence":"Details only owner knows"}. Message: {"body":"Meet at a safe public place."}. WebSocket /ws accepts access token as initial text frame; sends ready and sync. Do not transmit JWT in URL.

## Community workflow expansion
- PATCH /me accepts preferences (matches, claims, messages, expiration).
- PATCH /listings/{id} with status: ACTIVE renews an expired listing for 30 days; active listings expose expiresAt.
- Claim creation accepts optional lostId belonging to the claimant. POST /claims/{id}/review marks UNDER_REVIEW.
- POST /claims/{id}/evidence uploads a sanitized JPEG/PNG; GET /evidence/{id} requires a participant access token. Maximum three photos.
- Conversations expose unread counts, messages expose read_at, GET/POST /conversations/{id}/typing expose short-lived typing state.
- PATCH /notifications/read-all marks user notifications read. GET /admin/metrics requires ADMIN.
- Matching health reports model identity; scheduled Java reindex scans incompatible ready embeddings.
