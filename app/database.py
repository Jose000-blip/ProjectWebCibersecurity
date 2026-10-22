from sqlmodel import create_engine, Session

# Archivo local de base de datos para la versión Alpha
sqlite_file_name = "ciberseguridad.db"
sqlite_url = f"sqlite:///{sqlite_file_name}"

# check_same_thread es necesario en SQLite con FastAPI
connect_args = {"check_same_thread": False}
engine = create_engine(sqlite_url, echo=True, connect_args=connect_args)

def get_session():
    with Session(engine) as session:
        yield session