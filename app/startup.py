from app.database import create_tables
import app.earl_box


def startup() -> None:
    # this function is called before the first request
    create_tables()
    app.earl_box.create()
