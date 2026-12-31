import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

load_dotenv()


def get_engine():
    if os.getenv("DB_URL"):                       # optional override
        return create_engine(os.environ["DB_URL"])
    url = URL.create(
        "mysql+pymysql",
        username=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        database=os.getenv("DB_NAME", "dental_db"),
    )
    args = {"ssl": {"ssl": True}} if os.getenv("DB_SSL") == "true" else {}
    return create_engine(url, pool_pre_ping=True, connect_args=args)


engine = get_engine()
