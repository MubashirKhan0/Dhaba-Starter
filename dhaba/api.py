"""Web API: the same order system, served over HTTP with FastAPI.

Run locally:  uv run uvicorn dhaba.api:app --reload
On Vercel:    main.py exports this ``app``; see the README.
"""
import asyncio
from contextlib import asynccontextmanager
from dataclasses import asdict
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.responses import FileResponse, JSONResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel

from dhaba import accounts, config, kitchen, orders
from dhaba.database import create_tables
from dhaba.errors import DhabaError, LoginFailed, UsernameTaken
from dhaba.models import User
from dhaba.report import build_report

_ready_databases: set[str] = set()


def ensure_tables() -> None:
    """Create the tables once per database file (serverless has no startup hook
    we can rely on for every request)."""
    if config.DB_PATH not in _ready_databases:
        create_tables()
        _ready_databases.add(config.DB_PATH)


@asynccontextmanager
async def lifespan(_: FastAPI):
    ensure_tables()
    yield


app = FastAPI(
    title="Dhaba Express API",
    description="Accounts, menu, orders, kitchen and sales report for a small restaurant.",
    version="0.1.0",
    lifespan=lifespan,
)


@app.exception_handler(DhabaError)
async def dhaba_error_handler(_: Request, error: DhabaError) -> JSONResponse:
    """Turn our own errors into the right HTTP status code."""
    if isinstance(error, LoginFailed):
        code, headers = status.HTTP_401_UNAUTHORIZED, {"WWW-Authenticate": "Basic"}
    elif isinstance(error, UsernameTaken):
        code, headers = status.HTTP_409_CONFLICT, None
    else:
        code, headers = status.HTTP_400_BAD_REQUEST, None
    return JSONResponse(status_code=code, content={"detail": str(error)}, headers=headers)


security = HTTPBasic()


async def current_user(
    credentials: Annotated[HTTPBasicCredentials, Depends(security)],
) -> User:
    """Check the HTTP Basic username and password against the accounts table."""
    ensure_tables()
    try:
        return await asyncio.to_thread(
            accounts.login, credentials.username, credentials.password
        )
    except LoginFailed as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(error),
            headers={"WWW-Authenticate": "Basic"},
        ) from error


CurrentUser = Annotated[User, Depends(current_user)]


class RegisterBody(BaseModel):
    username: str
    password: str


class OrderBody(BaseModel):
    dish: str
    quantity: int = 1


UI_FILE = Path(__file__).resolve().parent / "static" / "index.html"


@app.get("/", include_in_schema=False)
async def ui() -> FileResponse:
    """The test console: a small HTML page that calls this API."""
    return FileResponse(UI_FILE, media_type="text/html")


@app.get("/api", tags=["info"])
async def api_info() -> dict:
    return {"name": "Dhaba Express API", "ui": "/", "docs": "/docs", "health": "/health"}


@app.get("/health", tags=["info"])
async def health() -> dict:
    return {"status": "ok"}


@app.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    tags=["accounts"],
    dependencies=[Depends(ensure_tables)],
)
async def register(body: RegisterBody) -> dict:
    user = await asyncio.to_thread(accounts.register, body.username, body.password)
    return asdict(user)


@app.get("/menu", tags=["menu"], dependencies=[Depends(ensure_tables)])
async def menu() -> list[dict]:
    dishes = await asyncio.to_thread(orders.get_menu)
    return [asdict(dish) for dish in dishes.values()]


@app.post(
    "/orders",
    status_code=status.HTTP_201_CREATED,
    tags=["orders"],
    dependencies=[Depends(ensure_tables)],
)
async def place_order(body: OrderBody, user: CurrentUser) -> dict:
    order = await asyncio.to_thread(
        orders.place_order, user, body.dish, body.quantity
    )
    return asdict(order)


@app.get("/my-orders", tags=["orders"], dependencies=[Depends(ensure_tables)])
async def my_orders(user: CurrentUser) -> list[dict]:
    mine = await asyncio.to_thread(orders.orders_of, user)
    return [asdict(order) for order in mine]


@app.post("/cook", tags=["kitchen"], dependencies=[Depends(ensure_tables)])
async def cook(user: CurrentUser) -> dict:
    done, minutes = await kitchen.process_all()
    return {
        "orders": [asdict(order) for order in done],
        "delivery_minutes": minutes,
    }


@app.get("/report", tags=["report"], dependencies=[Depends(ensure_tables)])
async def report(user: CurrentUser) -> dict:
    return await asyncio.to_thread(lambda: build_report(orders.all_orders()))
