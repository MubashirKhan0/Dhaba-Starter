"""Read the menu, place orders and change their status."""
import logging
import sqlite3
from collections.abc import Iterator

from dhaba.database import connect
from dhaba.errors import BadOrder
from dhaba.models import Dish, Order, User

logger = logging.getLogger(__name__)

ORDER_COLUMNS = "id, user_id, dish, quantity, total, status"


def _row_to_order(row: sqlite3.Row) -> Order:
    return Order(**dict(row))


def get_menu() -> dict[str, Dish]:
    with connect() as db:
        rows = db.execute("SELECT name, price, cook_seconds FROM menu").fetchall()
    return {
        row["name"]: Dish(row["name"], row["price"], row["cook_seconds"])
        for row in rows
    }


def place_order(user: User, dish_name: str, quantity: int = 1) -> Order:
    menu = get_menu()
    if dish_name not in menu:
        raise BadOrder(f"We do not serve {dish_name}")
    if not 1 <= quantity <= 20:
        raise BadOrder("Quantity must be between 1 and 20")
    total = menu[dish_name].price * quantity
    with connect() as db:
        cursor = db.execute(
            "INSERT INTO orders (user_id, dish, quantity, total, status)"
            " VALUES (?, ?, ?, ?, ?)",
            (user.id, dish_name, quantity, total, "placed"),
        )
        order_id = cursor.lastrowid
    logger.info(
        "Order %d placed by %s: %d x %s = Rs %d",
        order_id, user.username, quantity, dish_name, total,
    )
    return Order(order_id, user.id, dish_name, quantity, total, "placed")


def orders_of(user: User) -> list[Order]:
    """Only this user's orders. Never show someone else's."""
    with connect() as db:
        rows = db.execute(
            f"SELECT {ORDER_COLUMNS} FROM orders WHERE user_id = ? ORDER BY id",
            (user.id,),
        ).fetchall()
    return [_row_to_order(row) for row in rows]


def orders_with_status(status: str) -> list[Order]:
    with connect() as db:
        rows = db.execute(
            f"SELECT {ORDER_COLUMNS} FROM orders WHERE status = ? ORDER BY id",
            (status,),
        ).fetchall()
    return [_row_to_order(row) for row in rows]


def set_status(order: Order, status: str) -> None:
    with connect() as db:
        db.execute(
            "UPDATE orders SET status = ? WHERE id = ?",
            (status, order.id),
        )
    order.status = status
    logger.info("Order %d is now %s", order.id, status)


def all_orders() -> Iterator[Order]:
    """Give one order at a time, so a big table does not fill the memory."""
    with connect() as db:
        # Iterating the cursor reads rows one by one instead of loading
        # the whole table into a list.
        for row in db.execute(f"SELECT {ORDER_COLUMNS} FROM orders ORDER BY id"):
            yield _row_to_order(row)
