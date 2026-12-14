# Security Audit – recipe-box-api

## 1. Password storage

- [x] Check users table for hashes, not plaintext

Evidence:

- Query: `SELECT id, email, password_hash FROM users LIMIT 5;`
- Result: `password_hash` uses `scrypt:...` format, no readable passwords.

Conclusion:

- Passwords are stored as scrypt hashes in `password_hash`. ✅

## 2. Authentication (identity required)

### 2.1 Anonymous write to protected route

Request:

- `POST /recipes` with JSON body, **no Authorization header**

Response:

- Status: `401 UNAUTHORIZED`
- Body: `{"error":"Missing or invalid token"}`

Conclusion:

- Anonymous users cannot create recipes; authentication middleware correctly returns `401` when no token is provided. ✅

### 2.2 Invalid token

Request:

- `POST /recipes` with JSON body
- Header: `Authorization: Bearer YOUR_TOKEN_HERE` (nonsense)

Response:

- Status: `401 UNAUTHORIZED`
- Body: `{"error":"Invalid token"}`

Conclusion:

- Authentication middleware detects malformed/invalid tokens and denies access with `401`. ✅

### 2.3 Valid token

Request:

- `POST /recipes` with JSON body (missing `ingredients`)
- Header: `Authorization: Bearer <valid admin token>`

Response:

- Status: `400 BAD REQUEST`
- Body: `{"error":"title and ingredients are required"}`

Conclusion:

- JWT was accepted; request passed authentication and reached route validation, which returned `400`. ✅

## 3. Authorization (ownership and roles)

### 3.1 Non-owner cannot modify recipe

Setup:

- Recipe `id=1` created by admin user (`ernesto`).
- Non-owner user: `joanna` (role `user`).

Request:

- `PATCH /recipes/1`
- Header: `Authorization: Bearer <joanna token>`
- Body: update all fields (title, description, ingredients, instructions)

Response:

- Status: `403 FORBIDDEN`
- Body: `{"error":"forbidden: you do not own this recipe"}`

Conclusion:

- Token was valid, but owner check in authorization middleware correctly denied modification by non-owner. ✅

### 3.2 Owner can modify own recipe

Request:

- `PATCH /recipes/1`
- Header: `Authorization: Bearer <admin/owner token>`
- Body: updates title, description, ingredients, instructions

Response:

- Status: `200 OK`
- Body: updated recipe JSON:
  - `title`: "Owner Updated Recipe"
  - `ingredients`: "eggs, flour, sugar"
  - etc.

Conclusion:

- Owner of the recipe is allowed to modify it; authorization correctly distinguishes owner vs non-owner. ✅

### 3.3 Non-owner cannot delete recipe

Request:

- `DELETE /recipes/1`
- Header: `Authorization: Bearer <joanna (non-owner) token>`

Response:

- Status: `403 FORBIDDEN`
- Body: `{"error":"forbidden: you do not own this recipe"}`

Conclusion:

- Non-owner is blocked from deleting someone else’s recipe; authorization check runs before delete logic. ✅

### 3.4 Owner/admin can delete recipe

Request:

- `DELETE /recipes/1`
- Header: `Authorization: Bearer <admin/owner token>`

Response:

- Status: `204 NO CONTENT`

Follow-up verification:

- `GET /recipes/1` (no auth needed or with any token)
- Response: `404 NOT FOUND`, body: `{"error":"recipe not found"}`

Conclusion:

- Owner/admin can delete recipes successfully, and deleted recipes are no longer accessible. ✅

## 4. Summary

- Passwords are stored as scrypt hashes; no plaintext credentials in the database.
- Auth middleware enforces identity with `401` on missing/invalid tokens.
- Ownership and roles are enforced with `403` for non-owners and success for owners/admins.
- Delete operations are protected by the same owner/admin checks and verified via `404` after deletion.
- No previously known anonymous-write or cross-user modification exploits are still functional.
