"""API integration tests.

TODO: 各テストを実装してください。
docker compose up した状態で `pytest tests/` を実行します。
"""

import httpx
import pytest


class TestHealth:
    def test_health_endpoint(self, client: httpx.Client):
        """GET /health が 200 を返すことを確認。"""
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"


class TestCO2Endpoints:
    def test_post_reading(self, client: httpx.Client):
        """POST /co2/ で測定値を登録できることを確認。

        TODO:
          1. client.post("/co2/", json={...}) でデータ送信
          2. status_code == 201 を確認
          3. レスポンスに id, timestamp, co2 が含まれることを確認
        """
        # --- ここから実装 ---
        resp = client.post("/co2/", json={"co2": 500.0, "temperature": 25.0, "humidity": 50.0})
        assert resp.status_code == 201
        data = resp.json()
        assert "id" in data
        assert data["co2"] == 500.0
        # --- ここまで ---

    def test_get_readings(self, client: httpx.Client):
        """GET /co2/ で測定値一覧を取得できることを確認。

        TODO:
          1. まずPOSTでデータを1件登録
          2. client.get("/co2/") でデータ取得
          3. status_code == 200 を確認
          4. レスポンスがリストであることを確認
        """
        # --- ここから実装 ---
        client.post("/co2/", json={"co2": 400.0})
        resp = client.get("/co2/")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)
        assert len(resp.json()) >= 1
        # --- ここまで ---

    def test_get_readings_with_limit(self, client: httpx.Client):
        """GET /co2/?limit=5 で件数制限が効くことを確認。

        TODO:
          1. 複数件のデータを登録
          2. limit パラメータ付きで取得
          3. 返却件数が limit 以下であることを確認
        """
        # --- ここから実装 ---
        dummy_data = [
            {"co2": 450.0, "temperature": 23.5, "humidity": 55.0},
            {"co2": 550.0, "temperature": 24.0, "humidity": 52.5},
            {"co2": 650.0, "temperature": 24.5, "humidity": 50.0},
        ]
        for data in dummy_data:
            resp = client.post("/co2/", json=data)
            assert resp.status_code == 201

        # 2. client.get("/co2/", params={"limit": N})（N は登録件数より小さい値）でリクエストする
        limit_n = 2
        resp = client.get("/co2/", params={"limit": limit_n})

        # 3. status_code == 200 を確認する
        assert resp.status_code == 200

        # 4. レスポンス（リスト）の件数が N 以下であることを確認する
        data_list = resp.json()
        assert isinstance(data_list, list)
        assert len(data_list) <= limit_n
        # --- ここまで ---

    def test_get_stats(self, client: httpx.Client):
        """GET /co2/stats で統計情報を取得できることを確認。

        TODO:
          1. 数件のデータを登録
          2. client.get("/co2/stats") でstats取得
          3. count, mean, min, max が正しいことを確認
        """
        # --- ここから実装 ---
        dummy_data = [
            {"co2": 400.0, "temperature": 21.0, "humidity": 45.0},
            {"co2": 800.0, "temperature": 25.0, "humidity": 45.0},
        ]
        for data in dummy_data:
            resp = client.post("/co2/", json=data)
            assert resp.status_code == 201

        # 2. client.get("/co2/stats") でリクエストする
        resp = client.get("/co2/stats")

        # 3. status_code == 200 を確認する
        assert resp.status_code == 200

        # 4. レンスポンスに count / mean / min / max が含まれることを確認する
        stats = resp.json()
        assert "count" in stats
        assert "mean" in stats
        assert "min" in stats
        assert "max" in stats

        # 5. count が登録件数以上であり、mean / min / max が登録した値の範囲として妥当であることを確認する
        assert stats["count"] >= 2
        assert stats["min"] <= 400.0
        assert stats["max"] >= 800.0
        assert stats["min"] <= stats["mean"] <= stats["max"]
        # --- ここまで ---
