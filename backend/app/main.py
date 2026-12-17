import os
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException
from psycopg_pool import ConnectionPool

# 数据库连接池在应用启动时初始化，避免每次 HTTP 请求都重新建立 TCP/认证连接
pool: ConnectionPool | None = None


def get_database_url() -> str:
    """从环境变量读取数据库连接串，严禁在代码中硬编码凭据。"""
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("环境变量 DATABASE_URL 未设置")
    return url


@asynccontextmanager
async def lifespan(_: FastAPI):
    """管理 FastAPI 生命周期：启动时创建连接池，关闭时释放全部数据库连接。"""
    global pool
    pool = ConnectionPool(conninfo=get_database_url(), min_size=1, max_size=10, open=True)
    try:
        yield
    finally:
        pool.close()


app = FastAPI(
    title="Geostu Spatial API",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/api/health")
def health_check() -> dict[str, str]:
    """健康检查：真实查询一次 PostGIS 版本，确认 API 与数据库内网链路畅通。"""
    if pool is None:
        raise HTTPException(status_code=503, detail="数据库连接池未就绪")

    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT PostGIS_Version();")
            row = cur.fetchone()
            postgis_version = row[0] if row else "unknown"

    return {
        "status": "ok",
        "database": "connected",
        "postgis_version": postgis_version,
    }


@app.get("/api/cities")
def list_cities() -> dict[str, Any]:
    """
    查询 sample_cities 表并返回标准 GeoJSON FeatureCollection。
    显式通过 ST_Transform(geom, 4326) 确保输出坐标系严格符合 RFC 7946 (EPSG:4326)。
    """
    if pool is None:
        raise HTTPException(status_code=503, detail="数据库连接池未就绪")

    sql = """
        SELECT
            ogc_fid,
            name,
            region,
            pop_wan,
            ST_AsGeoJSON(ST_Transform(geom, 4326))::json AS geometry
        FROM sample_cities
        WHERE geom IS NOT NULL
        ORDER BY ogc_fid;
    """

    features: list[dict[str, Any]] = []
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            for ogc_fid, name, region, pop_wan, geometry in cur.fetchall():
                features.append(
                    {
                        "type": "Feature",
                        "id": ogc_fid,
                        "geometry": geometry,
                        "properties": {
                            "name": name,
                            "region": region,
                            "pop_wan": pop_wan,
                        },
                    }
                )

    return {
        "type": "FeatureCollection",
        "features": features,
    }
