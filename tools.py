"""Read-only PostgreSQL health tools for the demo SRE agent."""
import os
import psycopg

# Runtime injects the connection URI into the env var named in the integration.
DATABASE_URL = os.environ.get("DATABASE_URL", "")


def _query(sql: str, params=None, limit: int = 20):
    with psycopg.connect(DATABASE_URL, connect_timeout=5) as conn:
        conn.read_only = True
        with conn.cursor() as cur:
            cur.execute(sql, params)
            cols = [d.name for d in cur.description]
            return [dict(zip(cols, r)) for r in cur.fetchmany(limit)]


def connection_summary():
    return _query(
        "SELECT state, count(*) AS n FROM pg_stat_activity "
        "WHERE datname = current_database() GROUP BY state ORDER BY n DESC"
    )


def long_running_queries(min_seconds: int = 5):
    return _query(
        "SELECT pid, now() - query_start AS runtime, state, left(query, 200) AS query "
        "FROM pg_stat_activity WHERE state <> 'idle' AND query_start IS NOT NULL "
        "AND now() - query_start > make_interval(secs => %s) "
        "ORDER BY runtime DESC",
        (min_seconds,),
    )


def biggest_tables(top: int = 5):
    return _query(
        "SELECT relname AS table, pg_size_pretty(pg_total_relation_size(relid)) AS size "
        "FROM pg_catalog.pg_statio_user_tables "
        "ORDER BY pg_total_relation_size(relid) DESC LIMIT %s",
        (top,),
    )


def cache_hit_ratio():
    return _query(
        "SELECT round(sum(blks_hit)*100.0/NULLIF(sum(blks_hit)+sum(blks_read),0),2) "
        "AS cache_hit_pct FROM pg_stat_database WHERE datname = current_database()"
    )


# OpenAI-style tool schemas
TOOLS = [
    {"type": "function", "function": {
        "name": "connection_summary",
        "description": "Count of database connections by state.",
        "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {
        "name": "long_running_queries",
        "description": "Queries running longer than N seconds.",
        "parameters": {"type": "object", "properties": {
            "min_seconds": {"type": "integer", "default": 5}}}}},
    {"type": "function", "function": {
        "name": "biggest_tables",
        "description": "Largest user tables by total size.",
        "parameters": {"type": "object", "properties": {
            "top": {"type": "integer", "default": 5}}}}},
    {"type": "function", "function": {
        "name": "cache_hit_ratio",
        "description": "Buffer cache hit percentage for the database.",
        "parameters": {"type": "object", "properties": {}}}},
]

REGISTRY = {
    "connection_summary": connection_summary,
    "long_running_queries": long_running_queries,
    "biggest_tables": biggest_tables,
    "cache_hit_ratio": cache_hit_ratio,
}
