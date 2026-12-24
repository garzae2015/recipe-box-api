# REFACTOR PLAN

## 1. Current responsibilities in app.py

app.py is currently doing:

1. Reading secrets / config (e.g. load_dotenv, JWT_SECRET)
2. Choosing the DB file (DATABASE = "recipes.db")
3. Defining routes for clients (all endpoints)
4. Auth / authz (login, checking tokens, permissions)
5. Validation (making sure data is filled out correctly)
6. Error + status-code handling (sending proper error responses)
7. Direct DB operations (reads/writes with SQL / cursor)

Total responsibilities: 7

---

## 2. Target layout (planned, not implemented yet)

Planned package structure:

```text
recipe_box/
  auth_routes.py      # login/logout HTTP endpoints
  recipes_routes.py   # list/create/update/delete recipe HTTP endpoints
  db.py               # opens DB and runs user/recipe queries
  config.py           # secrets, DB filename, env stuff
```

## 3.Public contract(what must not change)

## Run it

```
python init_db.py
python app.py
```

Requires Python 3.10+ and Flask (`pip install -r requirements.txt`).

## Try it

```
curl http://127.0.0.1:5000/recipes
curl http://127.0.0.1:5000/recipes/1
curl -X POST http://127.0.0.1:5000/recipes -H "Content-Type: application/json" \
     -d '{"title": "Toast", "ingredients": "bread"}'
curl -X DELETE http://127.0.0.1:5000/recipes/1
```

## Endpoints

| Method | Path                | Success | Errors                             |
| ------ | ------------------- | ------- | ---------------------------------- |
| GET    | /recipes            | 200     |                                    |
| GET    | /recipes/&lt;id&gt; | 200     | 404                                |
| POST   | /recipes            | 201     | 400 bad body · 409 duplicate title |
| PATCH  | /recipes/&lt;id&gt; | 200     | 400 · 404 · 409                    |
| DELETE | /recipes/&lt;id&gt; | 204     | 404                                |

---

## 4. Acceptance list (requests + expected outcomes)

1. `GET /recipes` with valid token → 200 and JSON list of recipes.
2. `GET /recipes/1` with valid token and existing id → 200 and single recipe object.
3. `GET /recipes/99999` with valid token and missing id → 404.
4. `POST /recipes` with valid token and valid body → 201 and created recipe.
5. `POST /recipes` with valid token and bad body → 400.
6. `POST /recipes` with valid token and duplicate title → 409.
7. `PATCH /recipes/<id>` with valid token and valid body → 200 and updated recipe.
8. `PATCH /recipes/<id>` with valid token and bad body → 400.
9. `PATCH /recipes/<missing-id>` with valid token → 404.
10. `PATCH /recipes/<id>` with valid token and duplicate title → 409.
11. `DELETE /recipes/<id>` with valid token and existing id → 204.
12. `DELETE /recipes/<missing-id>` with valid token → 404.
13. `GET /recipes` without token (if your API requires auth) → 401 or 403 (match your real code).

Total acceptance items: 13
