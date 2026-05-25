from __future__ import annotations

import base64
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from .schemas import GmailMessageHeader


SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def _extract_header(headers: list[dict], name: str) -> str:
    for h in headers:
        if (h.get("name") or "").lower() == name.lower():
            return h.get("value") or ""
    return ""


def _payload_to_text(payload: dict) -> str:
    # Walk MIME parts; prefer text/plain, fallback to text/html stripped.
    parts: list[dict] = []
    if payload.get("parts"):
        parts.extend(payload["parts"])
    else:
        parts.append(payload)

    texts: list[str] = []
    htmls: list[str] = []

    def walk(p: dict) -> None:
        if p.get("parts"):
            for x in p["parts"]:
                walk(x)
            return
        mime = (p.get("mimeType") or "").lower()
        body = p.get("body") or {}
        data = body.get("data")
        if not data:
            return
        raw = _b64url_decode(data).decode("utf-8", errors="ignore")
        if "text/plain" in mime:
            texts.append(raw)
        elif "text/html" in mime:
            htmls.append(raw)

    for p in parts:
        walk(p)

    if texts:
        return "\n".join(texts).strip()

    if htmls:
        html = "\n".join(htmls)
        html = re.sub(r"(?is)<(script|style).*?>.*?</\\1>", " ", html)
        html = re.sub(r"(?is)<br\\s*/?>", "\n", html)
        html = re.sub(r"(?is)</p>", "\n", html)
        html = re.sub(r"(?is)<.*?>", " ", html)
        html = re.sub(r"[ \\t\\r\\f\\v]+", " ", html)
        return html.strip()

    return ""


@dataclass(frozen=True)
class GmailClient:
    service: Any

    @classmethod
    def from_oauth_files(cls, credentials_json_path: str, token_path: str) -> "GmailClient":
        creds: Optional[Credentials] = None
        token_file = token_path
        try:
            creds = Credentials.from_authorized_user_file(token_file, SCOPES)
        except Exception:
            creds = None

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(credentials_json_path, SCOPES)
                creds = flow.run_local_server(port=0)
            Path(token_file).write_text(creds.to_json(), encoding="utf-8")  # type: ignore[name-defined]

        service = build("gmail", "v1", credentials=creds)
        return cls(service=service)

    def search(self, query: str, max_results: int = 20) -> List[GmailMessageHeader]:
        res = (
            self.service.users()
            .messages()
            .list(userId="me", q=query, maxResults=max_results)
            .execute()
        )
        msgs = res.get("messages") or []
        out: list[GmailMessageHeader] = []
        for m in msgs:
            mid = m["id"]
            meta = (
                self.service.users()
                .messages()
                .get(userId="me", id=mid, format="metadata", metadataHeaders=["Subject"])
                .execute()
            )
            subject = _extract_header(meta.get("payload", {}).get("headers", []), "Subject")
            snippet = meta.get("snippet") or ""
            out.append(GmailMessageHeader(id=mid, subject=subject, snippet=snippet))
        return out

    def get_message_body(self, message_id: str) -> str:
        msg = self.service.users().messages().get(userId="me", id=message_id, format="full").execute()
        payload = msg.get("payload") or {}
        return _payload_to_text(payload)

