import json
from unittest.mock import patch, MagicMock
import pytest

from gsp_providers import (
    get_gsp_provider,
    GSPError,
    DemoSandboxGSPProvider,
    SandboxGSPProvider,
    MastersIndiaGSPProvider,
)
from main import app, PORTAL_SESSION_CACHE


@pytest.fixture(autouse=True)
def reset_cache():
    PORTAL_SESSION_CACHE["auth_token"] = None
    PORTAL_SESSION_CACHE["expiry_time"] = None
    PORTAL_SESSION_CACHE["gstin"] = None
    PORTAL_SESSION_CACHE["provider"] = None
    yield


def test_list_gsp_providers_endpoint():
    client = app.test_client()
    res = client.get("/api/gsp/providers")
    assert res.status_code == 200
    data = res.get_json()
    assert data["status"] == "success"
    ids = [p["id"] for p in data["providers"]]
    assert set(ids) == {"demo_sandbox", "sandbox", "masters_india"}


def test_demo_sandbox_connection_and_full_otp_sync():
    client = app.test_client()

    # 1. Test connection
    res = client.post("/api/gsp/test", json={"provider": "demo_sandbox"})
    assert res.status_code == 200
    assert res.get_json()["status"] == "success"

    # 2. Request OTP
    res_otp = client.post("/api/master/sync", json={
        "provider": "demo_sandbox",
        "gstin": "33AABCU9603R1ZM",
        "username": "MuraliCA_Tax",
        "return_period": "102026",
    })
    assert res_otp.status_code == 200
    otp_data = res_otp.get_json()
    assert otp_data["status"] == "otp_required"
    assert otp_data["txn_id"].startswith("DEMO_TXN_")

    # 3. Verify OTP & Sync
    res_sync = client.post("/api/master/sync", json={
        "provider": "demo_sandbox",
        "gstin": "33AABCU9603R1ZM",
        "username": "MuraliCA_Tax",
        "return_period": "102026",
        "otp": "123456",
        "txn_id": otp_data["txn_id"],
    })
    assert res_sync.status_code == 200
    sync_data = res_sync.get_json()
    assert sync_data["status"] == "success"
    assert sync_data["sync_stats"]["gstr2b_count"] == 3
    assert sync_data["sync_stats"]["gstr1_count"] == 2
    assert sync_data["sync_stats"]["sales_recon_count"] > 0

    # 4. Verify recon endpoints reflect synced data
    purchase_res = client.get("/purchase-recon").get_json()
    assert len(purchase_res["records"]) == 3
    assert purchase_res["records"][0]["rule_applied"] == "GSP Live GSTR-2B Match"

    gstr3b_res = client.get("/gstr3b-summary-recon").get_json()
    assert len(gstr3b_res["records"]) == 3
    assert all(r["status"] == "Perfect Match" for r in gstr3b_res["records"])


def test_demo_sandbox_rejects_bad_otp_and_bad_gstin():
    client = app.test_client()
    bad_gstin = client.post("/api/master/sync", json={
        "provider": "demo_sandbox",
        "gstin": "INVALID",
        "username": "MuraliCA_Tax",
    })
    assert bad_gstin.status_code == 400

    bad_otp = client.post("/api/master/sync", json={
        "provider": "demo_sandbox",
        "gstin": "33AABCU9603R1ZM",
        "username": "MuraliCA_Tax",
        "otp": "12",
        "txn_id": "DEMO_TXN_123",
    })
    assert bad_otp.status_code == 400


def test_live_providers_require_keys():
    client = app.test_client()
    for pid in ("sandbox", "masters_india"):
        res = client.post("/api/gsp/test", json={"provider": pid, "api_key": "", "api_secret": ""})
        assert res.status_code == 400
        assert res.get_json()["status"] == "error"


def test_sandbox_gsp_provider_http_flow_mocked():
    mock_auth_resp = MagicMock(status_code=200)
    mock_auth_resp.json.return_value = {"access_token": "jwt_sandbox_abc123"}

    mock_otp_resp = MagicMock(status_code=200, content=b'{"transaction_id": "sbx_txn_99"}')
    mock_otp_resp.json.return_value = {"transaction_id": "sbx_txn_99", "message": "OTP Sent"}

    mock_verify_resp = MagicMock(status_code=200, content=b'{"status": "ok"}')
    mock_verify_resp.json.return_value = {"status": "ok"}

    with patch("gsp_providers.requests.post", side_effect=[mock_auth_resp, mock_otp_resp, mock_verify_resp]) as mock_post:
        provider = SandboxGSPProvider(api_key="key_live_1", api_secret="sec_live_1")
        test_res = provider.test_connection()
        assert test_res["status"] == "success"
        assert "jwt_sandbo" in test_res["message"]

        otp_res = provider.request_otp("33AABCU9603R1ZM", "MuraliCA_Tax")
        assert otp_res["txn_id"] == "sbx_txn_99"

        ver_res = provider.verify_otp("33AABCU9603R1ZM", "MuraliCA_Tax", "sbx_txn_99", "654321")
        assert ver_res["auth_token"] == "jwt_sandbox_abc123"
        assert mock_post.call_count == 3


def test_masters_india_gsp_provider_http_flow_mocked():
    mock_auth_resp = MagicMock(status_code=200)
    mock_auth_resp.json.return_value = {"access_token": "mi_oauth_xyz789"}

    mock_otp_resp = MagicMock(status_code=200, content=b'{"txn": "mi_txn_42"}')
    mock_otp_resp.json.return_value = {"txn": "mi_txn_42", "message": "OTP Sent"}

    with patch("gsp_providers.requests.post", side_effect=[mock_auth_resp, mock_otp_resp]):
        provider = MastersIndiaGSPProvider(api_key="mi_id", api_secret="mi_sec")
        test_res = provider.test_connection()
        assert test_res["status"] == "success"
        otp_res = provider.request_otp("33AABCU9603R1ZM", "MuraliCA_Tax")
        assert otp_res["txn_id"] == "mi_txn_42"
