from __future__ import annotations

from typing import Any
from urllib.parse import quote

import requests

from roadresq.config import API_BASE_URL, DISPATCHER_API_KEY, REQUEST_TIMEOUT_SECONDS


class APIError(RuntimeError):
    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class RoadResQClient:
    """Small HTTP client for the implemented backend contract."""

    def __init__(
        self,
        base_url: str = API_BASE_URL,
        api_key: str = DISPATCHER_API_KEY,
        timeout: int = REQUEST_TIMEOUT_SECONDS,
        session: requests.Session | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self.session = session or requests.Session()

    @property
    def dispatcher_configured(self) -> bool:
        return bool(self.api_key)

    def request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
        protected: bool = False,
    ) -> dict[str, Any]:
        headers = {"Accept": "application/json"}
        if protected:
            if not self.api_key:
                raise APIError(
                    "Dispatcher access is not configured. Set ROADRESQ_DISPATCHER_API_KEY in frontend/.env or Streamlit secrets."
                )
            headers["X-API-Key"] = self.api_key

        try:
            response = self.session.request(
                method,
                f"{self.base_url}{path}",
                params=params,
                json=json,
                headers=headers,
                timeout=self.timeout,
            )
        except requests.Timeout as exc:
            raise APIError("The RoadResQ API request timed out.") from exc
        except requests.ConnectionError as exc:
            raise APIError(
                f"Cannot connect to the RoadResQ API at {self.base_url}. Check that FastAPI is running."
            ) from exc
        except requests.RequestException as exc:
            raise APIError("The request could not be completed.") from exc

        try:
            payload = response.json()
        except ValueError:
            payload = {}

        if not response.ok:
            message = self._error_message(payload, response.status_code)
            raise APIError(message, response.status_code)
        if not isinstance(payload, dict):
            raise APIError("The API returned an unexpected response format.", response.status_code)
        return payload

    @staticmethod
    def _error_message(payload: Any, status_code: int) -> str:
        detail = payload.get("detail") if isinstance(payload, dict) else None
        if isinstance(detail, str):
            return detail
        if isinstance(detail, list):
            pieces = []
            for issue in detail:
                if isinstance(issue, dict):
                    location = ".".join(str(part) for part in issue.get("loc", []) if part != "body")
                    message = issue.get("msg", "Invalid value")
                    pieces.append(f"{location}: {message}" if location else str(message))
                else:
                    pieces.append(str(issue))
            if pieces:
                return " · ".join(pieces)
        error = payload.get("error") if isinstance(payload, dict) else None
        if isinstance(error, dict) and error.get("message"):
            return str(error["message"])
        return f"The API returned HTTP {status_code}."

    def get(self, path: str, **kwargs: Any) -> dict[str, Any]:
        return self.request("GET", path, **kwargs)

    def post(self, path: str, body: dict[str, Any], **kwargs: Any) -> dict[str, Any]:
        return self.request("POST", path, json=body, **kwargs)

    def patch(self, path: str, body: dict[str, Any], **kwargs: Any) -> dict[str, Any]:
        return self.request("PATCH", path, json=body, **kwargs)

    @staticmethod
    def segment(value: str) -> str:
        return quote(value, safe="")
