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
        pytest.skip("test_post_reading を実装してください")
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
        pytest.skip("test_get_readings を実装してください")
        # --- ここまで ---

    def test_get_readings_with_limit(self, client: httpx.Client):
        """GET /co2/?limit=5 で件数制限が効くことを確認。

        TODO:
          1. 複数件のデータを登録
          2. limit パラメータ付きで取得
          3. 返却件数が limit 以下であることを確認
        """
        # --- ここから実装 ---
        pytest.skip("test_get_readings_with_limit を実装してください")
        # --- ここまで ---

    def test_get_stats(self, client: httpx.Client):
        """GET /co2/stats で統計情報を取得できることを確認。

        TODO:
          1. 数件のデータを登録
          2. client.get("/co2/stats") でstats取得
          3. count, mean, min, max が正しいことを確認
        """
        # --- ここから実装 ---
        pytest.skip("test_get_stats を実装してください")
        # --- ここまで ---
