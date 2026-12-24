# API guide

The backend serves interactive documentation at `/docs` and the OpenAPI schema at `/openapi.json`. This page is a short tour.

The examples use Bash and a backend on your own computer:

```bash
API=http://127.0.0.1:8000
```

## Accounts

Create an account. The response contains an access token.

```bash
curl -X POST $API/auth/register -H 'Content-Type: application/json' \
  -d '{"user_id":"ada","password":"<your password>","display_name":"Ada"}'
```

A user ID has 3 to 32 letters, numbers, dots, underscores or hyphens. A password has at least 12 characters and three of these: lowercase, uppercase, number, symbol. It must not contain the user ID.

Log in later and keep the token:

```bash
TOKEN=$(curl -s -X POST $API/auth/login -H 'Content-Type: application/json' \
  -d '{"user_id":"ada","password":"<your password>"}' \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["access_token"])')
AUTH="Authorization: Bearer $TOKEN"
```

Every route except `/health`, `/auth/register` and `/auth/login` needs this header.

## Generate from text

```bash
curl -X POST $API/generate -H "$AUTH" -H 'Content-Type: application/json' \
  -d '{"prompt":"a ceramic teapot with a curved spout","quality_preset":"balanced"}'
```

```json
{"status":"started","job_id":"8a5d4f180e","quality_preset":"balanced"}
```

`prompt` has up to 500 characters. `quality_preset` is `fast`, `balanced` (default) or `quality`.

## Generate from an image

Send the image as base64. PNG, JPEG and WebP files up to 12 MB are accepted.

```bash
printf '{"image_base64":"%s","content_type":"image/png"}' "$(base64 < teapot.png | tr -d '\n')" > request.json
curl -X POST $API/generate/image -H "$AUTH" -H 'Content-Type: application/json' --data-binary @request.json
```

One object, fully visible, on a plain background gives the best result.

## Follow a job and download the result

```bash
JOB=8a5d4f180e
curl $API/status/$JOB -H "$AUTH"
curl -o concept.png $API/image/$JOB -H "$AUTH"
curl -o model.glb $API/glb/$JOB.glb -H "$AUTH"
```

| Status | Meaning |
| --- | --- |
| `queued` | Accepted, about to start |
| `sdxl_running` | Drawing the concept image (text jobs only) |
| `converting` | Building the mesh |
| `done` | Image and GLB are ready |
| `failed` | See the `error` field |

`multiview` also exists in the schema. It is reserved for the experimental multi-view step and is not used.

## All routes

| Method | Route | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Server status, and whether a job is running |
| `POST` | `/auth/register` | Create an account |
| `POST` | `/auth/login` | Start a session |
| `GET` | `/auth/me` | Current profile |
| `POST` | `/auth/change-password` | Change the password |
| `POST` | `/auth/logout` | End the session |
| `POST` | `/generate` | Text to 3D |
| `POST` | `/generate/image` | Image to 3D |
| `GET` | `/jobs` | Your jobs |
| `GET` | `/status/{job_id}` | One job |
| `GET` | `/image/{job_id}` | Concept or uploaded image |
| `GET` | `/glb/{job_id}.glb` | Mesh |
| `GET` | `/latest-image`, `/latest.glb` | Your newest image or mesh |
| `GET` | `/admin/jobs`, `/admin/export.csv` | All jobs, for admins |
| `GET`, `POST` | `/admin/training/examples` | List or add review labels |
| `PATCH` | `/admin/training/examples/{example_id}` | Change a review label |
| `GET` | `/admin/training/examples.csv` | Export review labels |
| `GET` | `/admin/training/config` | Active LoRA and model paths |

## Errors

Errors are JSON with a `detail` field.

| Code | Reason |
| --- | --- |
| `400` | The image data could not be read |
| `401` | Missing, expired or revoked session, or a wrong password |
| `403` | The account is not an admin |
| `404` | Not found, or it belongs to another account |
| `409` | A job is already running. Try again when it has finished |
| `413`, `415` | The image is too large, or not a PNG, JPEG or WebP file |
| `422` | A field is missing or not valid |
| `429` | Too many login or registration attempts |
