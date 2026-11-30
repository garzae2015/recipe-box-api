2026-11-30

- GET /recipes → 200 OK. Returned all recipes,
  including one with "is_public": false ("Secret family
  hot sauce"), to an anonymous requester (no
  authentication).
- PATCH /recipes/2 → 200 OK. Anonymous requester
  changed the title to "Hacked overnight oats".
- DELETE /recipes/2 → 204 NO CONTENT. Anonymous
  requester deleted recipe 2; follow-up GET /recipes/2
  → 404 NOT FOUND ("recipe not found").
