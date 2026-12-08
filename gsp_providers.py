"""
gsp_providers.py
CA GST Suite Pro - GSP (GST Suvidha Provider) Live & Sandbox Connectors

Supports:
1. DemoSandboxGSPProvider: Built-in local GSP simulator for end-to-end 2FA & return fetch testing.
2. SandboxGSPProvider: Sandbox.co.in GST Compliance APIs (JWT auth -> OTP -> Verify -> Returns).
3. MastersIndiaGSPProvider: Masters India GSP APIs (OAuth -> OTP -> Verify -> Returns).
"""

import os
import time
import uuid
import requests
from typing import Dict, Any, Optional


class GSPError(Exception):
    """Raised when a GSP API call fails or returns an error response."""
    pass


class BaseGSPProvider:
    provider_id: str = "base"
    display_name: str = "Base GSP"

    def test_connection(self) -> Dict[str, Any]:
        raise NotImplementedError

    def request_otp(self, gstin: str, username: str) -> Dict[str, Any]:
        raise NotImplementedError

    def verify_otp(self, gstin: str, username: str, txn_id: str, otp: str) -> Dict[str, Any]:
        raise NotImplementedError

    def fetch_gstr2b(self, auth_token: str, gstin: str, return_period: str) -> Dict[str, Any]:
        raise NotImplementedError

    def fetch_gstr1(self, auth_token: str, gstin: str, return_period: str) -> Dict[str, Any]:
        raise NotImplementedError

    def fetch_gstr3b(self, auth_token: str, gstin: str, return_period: str) -> Dict[str, Any]:
        raise NotImplementedError


class DemoSandboxGSPProvider(BaseGSPProvider):
    """
    Local GSP Simulator that mirrors real GSTN 2FA OTP + Return JSON schemas.
    Allows full end-to-end testing of OTP flow, JSON parsing, and reconciliation
    without requiring paid GSP credentials.
    """
    provider_id = "demo_sandbox"
    display_name = "Demo GSP Simulator (Local Test)"

    def test_connection(self) -> Dict[str, Any]:
        return {
            "status": "success",
            "provider": self.provider_id,
            "display_name": self.display_name,
            "mode": "sandbox_simulator",
            "message": "Demo GSP Simulator is online and ready for 2FA OTP & Return Sync testing."
        }

    def request_otp(self, gstin: str, username: str) -> Dict[str, Any]:
        if not gstin or len(gstin.strip()) != 15:
            raise GSPError("Invalid 15-digit GSTIN format.")
        if not username or not username.strip():
            raise GSPError("GST Portal username is required.")
        txn_id = f"DEMO_TXN_{uuid.uuid4().hex[:10].upper()}"
        return {
            "status": "otp_required",
            "txn_id": txn_id,
            "message": f"Simulated OTP sent to registered mobile for {gstin.upper()} (use any 6-digit OTP e.g. 123456)."
        }

    def verify_otp(self, gstin: str, username: str, txn_id: str, otp: str) -> Dict[str, Any]:
        if not otp or len(otp.strip()) != 6 or not otp.strip().isdigit():
            raise GSPError("Invalid OTP. Please enter a 6-digit numeric OTP.")
        token = f"demo_gstn_tok_{int(time.time())}_{uuid.uuid4().hex[:8]}"
        return {
            "status": "success",
            "auth_token": token,
            "txn_id": txn_id,
            "expires_in": 21600,
            "message": "2FA OTP verified via Demo GSP Simulator."
        }

    def fetch_gstr2b(self, auth_token: str, gstin: str, return_period: str) -> Dict[str, Any]:
        return {
            "data": {
                "gstin": gstin.upper(),
                "rtnprd": return_period,
                "docdata": {
                    "b2b": [
                        {
                            "ctin": "33AABCT1332L1ZS",
                            "trdnm": "Titanium Freight Cargo",
                            "inv": [
                                {
                                    "inum": "TF/26/991",
                                    "idt": "12-10-2026",
                                    "val": 53100.0,
                                    "itms": [{"itm_det": {"txval": 45000.0, "iamt": 0.0, "camt": 4050.0, "samt": 4050.0}}]
                                }
                            ]
                        },
                        {
                            "ctin": "33AADCS1234F1Z5",
                            "trdnm": "Apex Logistics India",
                            "inv": [
                                {
                                    "inum": "AL-889",
                                    "idt": "11-10-2026",
                                    "val": 23100.0,
                                    "itms": [{"itm_det": {"txval": 20000.0, "iamt": 3100.0, "camt": 0.0, "samt": 0.0}}]
                                }
                            ]
                        },
                        {
                            "ctin": "33AAHCM4455N1Z8",
                            "trdnm": "Deccan Industrial Tools",
                            "inv": [
                                {
                                    "inum": "DIT/2026/55",
                                    "idt": "24-10-2026",
                                    "val": 47200.0,
                                    "itms": [{"itm_det": {"txval": 40000.0, "iamt": 0.0, "camt": 3600.0, "samt": 3600.0}}]
                                }
                            ]
                        }
                    ]
                }
            }
        }

    def fetch_gstr1(self, auth_token: str, gstin: str, return_period: str) -> Dict[str, Any]:
        return {
            "gstin": gstin.upper(),
            "fp": return_period,
            "b2b": [
                {
                    "ctin": "33AADCS124F1Z5",
                    "trdnm": "Apex Logistics India",
                    "inv": [
                        {
                            "inum": "AL-889",
                            "idt": "11-10-2026",
                            "itms": [{"itm_det": {"txval": 20000.0, "iamt": 3100.0, "camt": 0.0, "samt": 0.0}}]
                        }
                    ]
                },
                {
                    "ctin": "33AAHCM4455N1Z8",
                    "trdnm": "Deccan Industrial Tools",
                    "inv": [
                        {
                            "inum": "DIT/2026/55",
                            "idt": "24-10-2026",
                            "itms": [{"itm_det": {"txval": 40000.0, "iamt": 0.0, "camt": 3600.0, "samt": 3600.0}}]
                        }
                    ]
                }
            ]
        }

    def fetch_gstr3b(self, auth_token: str, gstin: str, return_period: str) -> Dict[str, Any]:
        return {
            "gstin": gstin.upper(),
            "ret_period": return_period,
            "itc_elg": {
                "itc_avl": [
                    {"ty": "IMPG", "iamt": 0.0, "camt": 0.0, "samt": 0.0},
                    {"ty": "OTH", "iamt": 3100.0, "camt": 7650.0, "samt": 7650.0}
                ]
            }
        }


class SandboxGSPProvider(BaseGSPProvider):
    """
    Sandbox.co.in GST Compliance API Connector.
    Docs: https://developer.sandbox.co.in/
    Flow:
      1. POST /authenticate (x-api-key, x-api-secret) -> JWT access_token
      2. POST /gst/compliance/tax-payer/otp -> transaction_id
      3. POST /gst/compliance/tax-payer/otp/verify -> GSTN session active
      4. GET  /gst/compliance/tax-payer/returns/gstr-2b|gstr-1|gstr-3b
    """
    provider_id = "sandbox"
    display_name = "Sandbox.co.in (Live GSP)"
    BASE_URL = "https://api.sandbox.co.in"

    def __init__(self, api_key: Optional[str] = None, api_secret: Optional[str] = None):
        self.api_key = (api_key or os.getenv("SANDBOX_API_KEY", "")).strip()
        self.api_secret = (api_secret or os.getenv("SANDBOX_API_SECRET", "")).strip()
        self._jwt_token: Optional[str] = None

    def _authenticate(self) -> str:
        if not self.api_key or not self.api_secret:
            raise GSPError("Sandbox.co.in requires API Key and API Secret.")
        if self._jwt_token:
            return self._jwt_token

        url = f"{self.BASE_URL}/authenticate"
        headers = {
            "x-api-key": self.api_key,
            "x-api-secret": self.api_secret,
            "x-api-version": "1.0",
        }
        resp = requests.post(url, headers=headers, timeout=15)
        if resp.status_code != 200:
            raise GSPError(f"Sandbox auth failed ({resp.status_code}): {resp.text[:200]}")
        data = resp.json()
        token = data.get("access_token") or data.get("data", {}).get("access_token")
        if not token:
            raise GSPError("Sandbox auth succeeded but no access_token returned.")
        self._jwt_token = token
        return token

    def _headers(self, jwt_token: str) -> Dict[str, str]:
        return {
            "Authorization": jwt_token,
            "x-api-key": self.api_key,
            "x-api-version": "1.0",
            "Content-Type": "application/json",
        }

    def test_connection(self) -> Dict[str, Any]:
        token = self._authenticate()
        return {
            "status": "success",
            "provider": self.provider_id,
            "display_name": self.display_name,
            "mode": "live",
            "message": f"Authenticated with Sandbox.co.in GSP API (token prefix: {token[:10]}...)."
        }

    def request_otp(self, gstin: str, username: str) -> Dict[str, Any]:
        jwt_token = self._authenticate()
        url = f"{self.BASE_URL}/gst/compliance/tax-payer/otp"
        payload = {"@entity": "in.co.sandbox.gst.taxpayer.otp", "gstin": gstin.upper(), "username": username}
        resp = requests.post(url, json=payload, headers=self._headers(jwt_token), timeout=15)
        data = resp.json() if resp.content else {}
        if resp.status_code not in (200, 201):
            raise GSPError(data.get("message") or f"OTP request failed ({resp.status_code})")
        txn_id = data.get("transaction_id") or data.get("data", {}).get("transaction_id", "")
        return {
            "status": "otp_required",
            "txn_id": txn_id,
            "message": data.get("message", f"OTP sent to registered mobile/email for {gstin.upper()}.")
        }

    def verify_otp(self, gstin: str, username: str, txn_id: str, otp: str) -> Dict[str, Any]:
        jwt_token = self._authenticate()
        url = f"{self.BASE_URL}/gst/compliance/tax-payer/otp/verify"
        payload = {
            "@entity": "in.co.sandbox.gst.taxpayer.otp.verify",
            "gstin": gstin.upper(),
            "username": username,
            "otp": otp,
        }
        if txn_id:
            payload["transaction_id"] = txn_id
        resp = requests.post(url, json=payload, headers=self._headers(jwt_token), timeout=15)
        data = resp.json() if resp.content else {}
        if resp.status_code != 200:
            raise GSPError(data.get("message") or f"OTP verification failed ({resp.status_code})")
        return {
            "status": "success",
            "auth_token": jwt_token,
            "txn_id": txn_id,
            "message": "GSTN 2FA session established via Sandbox.co.in."
        }

    def _fetch_return(self, auth_token: str, gstin: str, return_period: str, return_type: str) -> Dict[str, Any]:
        jwt_token = auth_token or self._authenticate()
        url = f"{self.BASE_URL}/gst/compliance/tax-payer/returns/{return_type}"
        params = {"gstin": gstin.upper(), "year": return_period[2:], "month": return_period[:2]}
        resp = requests.get(url, headers=self._headers(jwt_token), params=params, timeout=20)
        data = resp.json() if resp.content else {}
        if resp.status_code != 200:
            raise GSPError(data.get("message") or f"Failed to fetch {return_type.upper()} ({resp.status_code})")
        return data

    def fetch_gstr2b(self, auth_token: str, gstin: str, return_period: str) -> Dict[str, Any]:
        return self._fetch_return(auth_token, gstin, return_period, "gstr-2b")

    def fetch_gstr1(self, auth_token: str, gstin: str, return_period: str) -> Dict[str, Any]:
        return self._fetch_return(auth_token, gstin, return_period, "gstr-1")

    def fetch_gstr3b(self, auth_token: str, gstin: str, return_period: str) -> Dict[str, Any]:
        return self._fetch_return(auth_token, gstin, return_period, "gstr-3b")


class MastersIndiaGSPProvider(BaseGSPProvider):
    """
    Masters India Official GSP API Connector.
    Flow:
      1. POST /oauth/access_token -> access_token
      2. POST /gstn/otp -> transaction_id
      3. POST /gstn/auth -> auth_token
      4. GET  /gstn/gstr2b|gstr1|gstr3b
    """
    provider_id = "masters_india"
    display_name = "Masters India (Live GSP)"
    BASE_URL = "https://apis.mastersindia.co"

    def __init__(self, api_key: Optional[str] = None, api_secret: Optional[str] = None):
        self.client_id = (api_key or os.getenv("MASTERS_CLIENT_ID", "")).strip()
        self.client_secret = (api_secret or os.getenv("MASTERS_CLIENT_SECRET", "")).strip()
        self._access_token: Optional[str] = None

    def _authenticate(self) -> str:
        if not self.client_id or not self.client_secret:
            raise GSPError("Masters India requires Client ID (API Key) and Client Secret (API Secret).")
        if self._access_token:
            return self._access_token

        url = f"{self.BASE_URL}/oauth/access_token"
        payload = {
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "grant_type": "client_credentials",
        }
        resp = requests.post(url, json=payload, timeout=15)
        if resp.status_code != 200:
            raise GSPError(f"Masters India auth failed ({resp.status_code}): {resp.text[:200]}")
        data = resp.json()
        token = data.get("access_token")
        if not token:
            raise GSPError("Masters India auth succeeded but no access_token returned.")
        self._access_token = token
        return token

    def _headers(self, token: str) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {token}",
            "client_id": self.client_id,
            "Content-Type": "application/json",
        }

    def test_connection(self) -> Dict[str, Any]:
        token = self._authenticate()
        return {
            "status": "success",
            "provider": self.provider_id,
            "display_name": self.display_name,
            "mode": "live",
            "message": f"Authenticated with Masters India GSP API (token prefix: {token[:10]}...)."
        }

    def request_otp(self, gstin: str, username: str) -> Dict[str, Any]:
        token = self._authenticate()
        url = f"{self.BASE_URL}/gstn/otp"
        resp = requests.post(url, json={"gstin": gstin.upper(), "username": username}, headers=self._headers(token), timeout=15)
        data = resp.json() if resp.content else {}
        if resp.status_code != 200:
            raise GSPError(data.get("message") or f"Masters India OTP request failed ({resp.status_code})")
        return {
            "status": "otp_required",
            "txn_id": data.get("txn", ""),
            "message": data.get("message", f"OTP sent for {gstin.upper()}.")
        }

    def verify_otp(self, gstin: str, username: str, txn_id: str, otp: str) -> Dict[str, Any]:
        token = self._authenticate()
        url = f"{self.BASE_URL}/gstn/auth"
        payload = {"gstin": gstin.upper(), "username": username, "otp": otp, "txn": txn_id}
        resp = requests.post(url, json=payload, headers=self._headers(token), timeout=15)
        data = resp.json() if resp.content else {}
        if resp.status_code != 200:
            raise GSPError(data.get("message") or f"Masters India OTP verify failed ({resp.status_code})")
        return {
            "status": "success",
            "auth_token": data.get("auth_token") or token,
            "txn_id": txn_id,
            "message": "GSTN 2FA session established via Masters India."
        }

    def _fetch_return(self, auth_token: str, gstin: str, return_period: str, endpoint: str) -> Dict[str, Any]:
        token = auth_token or self._authenticate()
        url = f"{self.BASE_URL}/gstn/{endpoint}"
        params = {"gstin": gstin.upper(), "ret_period": return_period}
        resp = requests.get(url, headers=self._headers(token), params=params, timeout=20)
        data = resp.json() if resp.content else {}
        if resp.status_code != 200:
            raise GSPError(data.get("message") or f"Failed to fetch {endpoint.upper()} ({resp.status_code})")
        return data

    def fetch_gstr2b(self, auth_token: str, gstin: str, return_period: str) -> Dict[str, Any]:
        return self._fetch_return(auth_token, gstin, return_period, "gstr2b")

    def fetch_gstr1(self, auth_token: str, gstin: str, return_period: str) -> Dict[str, Any]:
        return self._fetch_return(auth_token, gstin, return_period, "gstr1")

    def fetch_gstr3b(self, auth_token: str, gstin: str, return_period: str) -> Dict[str, Any]:
        return self._fetch_return(auth_token, gstin, return_period, "gstr3b")


PROVIDERS = {
    "demo_sandbox": {
        "id": "demo_sandbox",
        "name": "Demo GSP Simulator (Local Test)",
        "requires_keys": False,
        "description": "Built-in simulator for testing 2FA OTP & live GSTR-1/2B/3B sync without paid keys."
    },
    "sandbox": {
        "id": "sandbox",
        "name": "Sandbox.co.in (Live GSP)",
        "requires_keys": True,
        "description": "Self-serve GST Compliance API (requires API Key & Secret from sandbox.co.in)."
    },
    "masters_india": {
        "id": "masters_india",
        "name": "Masters India (Live GSP)",
        "requires_keys": True,
        "description": "Official GST Suvidha Provider (requires Client ID & Client Secret)."
    }
}


def get_gsp_provider(provider_id: str, api_key: str = "", api_secret: str = "") -> BaseGSPProvider:
    pid = (provider_id or "demo_sandbox").strip().lower()
    if pid == "sandbox":
        return SandboxGSPProvider(api_key=api_key, api_secret=api_secret)
    if pid == "masters_india":
        return MastersIndiaGSPProvider(api_key=api_key, api_secret=api_secret)
    if pid == "demo_sandbox":
        return DemoSandboxGSPProvider()
    raise GSPError(f"Unsupported GSP provider: '{provider_id}'")
