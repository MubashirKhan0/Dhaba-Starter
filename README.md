# Dhaba Express

An order system for a small restaurant: accounts, menu, orders, payments, a
kitchen with a limited number of stoves, delivery time from live weather, and
a sales report.

## Run it

```
uv sync
cp .env.example .env      # Windows: copy .env.example .env
uv run main.py
```

## Test it

```
uv run pytest                              # everything
uv run pytest tests/test_1_database.py     # one milestone
```

Needs Python 3.11 or newer. Weather data: Open-Meteo.com (CC BY 4.0), free for
non-commercial use. The payment company is pretend: no real money moves.

## Web API (optional)

The same system is also a JSON API (FastAPI), so it can be deployed on Vercel.

```
uv run uvicorn dhaba.api:app --reload     # open http://127.0.0.1:8000/
```

Open `/` in a browser for the **test console**: a small page with buttons for
register, login, menu, placing an order, my orders, cooking and the report. Every
request and its response (status code included) shows up in the request log, so
error cases are easy to try too (wrong password, unknown dish, bad quantity).

| Method | Path | Login | What it does |
|---|---|---|---|
| GET | `/` | no | test console (HTML) |
| GET | `/api` | no | API info (`ui`, `docs`, `health`) |
| GET | `/health` | no | `{"status": "ok"}` |
| POST | `/register` | no | body `{"username", "password"}` creates a user |
| GET | `/menu` | no | dishes with price and cook time |
| POST | `/orders` | Basic | body `{"dish", "quantity"}` places an order |
| GET | `/my-orders` | Basic | your own orders |
| POST | `/cook` | Basic | cooks every placed order, returns them with delivery minutes |
| GET | `/report` | Basic | orders, revenue and best seller |

Protected routes use HTTP Basic auth (the username and password of a registered
account). Interactive docs live at `/docs`.

On Vercel the function entrypoint is `main.py` (`app` is exported there). Because
Vercel's filesystem is read-only except for `/tmp`, `DB_PATH` defaults to
`/tmp/dhaba.db` when the `VERCEL` variable is set. Data on Vercel is therefore
temporary and may reset when the function restarts; a hosted database would be
needed for permanent data. Locally nothing changes: `uv run main.py` still starts
the terminal app.
