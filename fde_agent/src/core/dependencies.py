import psycopg
from daytona_sdk import DaytonaConfig, Daytona
from .config import settings

class Dependencies:
    def __init__(self):
        self._pg_conn = None
        self._daytona_client = None

    @property
    def pg_conn(self):
        if self._pg_conn is None:
            print("[Deps] Connecting to Postgres/Supabase...")
            try:
                self._pg_conn = psycopg.connect(settings.POSTGRES_CONNECTION_STRING, autocommit=True)
                # Enable vector extension if not exists
                self._pg_conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
            except Exception as e:
                print(f"[Deps] Postgres connection failed: {e}")
        return self._pg_conn

    @property
    def daytona_client(self):
        if self._daytona_client is None:
            if settings.DAYTONA_API_KEY:
                print("[Deps] Initializing Daytona Client...")
                config = DaytonaConfig(
                    api_key=settings.DAYTONA_API_KEY,
                    server_url=settings.DAYTONA_SERVER_URL
                )
                self._daytona_client = Daytona(config=config)
            else:
                print("[Deps] Daytona API Key not found. Sandbox features disabled.")
        return self._daytona_client

deps = Dependencies()
