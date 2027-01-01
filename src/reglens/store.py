"""Postgres access. The access-level filter lives here, in SQL, on every read."""

from collections.abc import Sequence
from pathlib import Path

from pgvector import Vector
from pgvector.psycopg import register_vector
from psycopg import Connection
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from reglens.models import AccessLevel, Chunk

SCHEMA = Path(__file__).resolve().parents[2] / "sql" / "schema.sql"
_COLUMNS = (
    "id, doc_id, doc_title, version, source_url, clause, heading, page, access_level, content"
)


class Store:
    def __init__(self, url: str) -> None:
        self._pool: ConnectionPool[Connection] = ConnectionPool(
            url, min_size=0, max_size=4, configure=register_vector, open=True
        )

    def close(self) -> None:
        self._pool.close()

    def ping(self) -> None:
        with self._pool.connection(timeout=5) as conn:
            conn.execute("SELECT 1")

    def replace_document(
        self, doc_id: str, chunks: Sequence[Chunk], vectors: Sequence[Sequence[float]]
    ) -> None:
        """Swap a document's chunks in one transaction, so readers never see half of it."""
        rows = [
            (*c.model_dump().values(), Vector(list(v)))
            for c, v in zip(chunks, vectors, strict=True)
        ]
        with self._pool.connection() as conn, conn.cursor() as cur:
            cur.execute("DELETE FROM chunks WHERE doc_id = %s", (doc_id,))
            cur.executemany(
                f"INSERT INTO chunks ({_COLUMNS}, embedding) "  # noqa: S608 - constant columns
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                rows,
            )

    def search_vector(
        self, vector: Sequence[float], access: Sequence[AccessLevel], limit: int
    ) -> list[Chunk]:
        sql = (
            f"SELECT {_COLUMNS} FROM chunks WHERE access_level = ANY(%s) "  # noqa: S608
            "ORDER BY embedding <=> %s, id LIMIT %s"
        )
        return self._fetch(sql, (list(access), Vector(list(vector)), limit))

    def search_text(self, query: str, access: Sequence[AccessLevel], limit: int) -> list[Chunk]:
        # plainto_tsquery needs every word to match; a natural question needs any of them.
        sql = (
            f"SELECT {_COLUMNS} FROM chunks, "  # noqa: S608 - constant columns
            "(SELECT replace(plainto_tsquery('english', %s)::text, '&', '|')::tsquery AS query) q "
            "WHERE access_level = ANY(%s) AND tsv @@ q.query "
            "ORDER BY ts_rank_cd(tsv, q.query, 1) DESC, id LIMIT %s"
        )
        return self._fetch(sql, (query, list(access), limit))

    def _fetch(self, sql: str, params: tuple[object, ...]) -> list[Chunk]:
        with self._pool.connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            cur.execute(sql.encode(), params)
            return [Chunk.model_validate(row) for row in cur.fetchall()]


def create_schema(url: str) -> None:
    """Run before opening a Store: the vector type must exist to be registered."""
    with Connection.connect(url) as conn:
        conn.execute(SCHEMA.read_bytes())
