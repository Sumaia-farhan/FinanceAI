"""Run the FinanceAI release smoke against a configured staging API.

Creates a disposable synthetic workspace using a confirmed staging account.
"""

import argparse
import json
import os
import struct
import time
import urllib.error
import urllib.request
import uuid
import zlib
from datetime import UTC, datetime


def _png() -> bytes:
    def chunk(kind, data):
        return struct.pack("!I", len(data)) + kind + data + struct.pack("!I", zlib.crc32(kind+data))

    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack("!2I5B", 1,1,8,2,0,0,0)) + (
        chunk(b"IDAT", zlib.compress(b"\x00\xff\xff\xff")) + chunk(b"IEND", b"")
    )


class Staging:
    def __init__(self, origin: str, token: str):
        self.origin = origin.rstrip("/")
        self.token = token

    def call(self, method, path, *, body=None, headers=None, raw=False):
        request_headers = {"Authorization": f"Bearer {self.token}", **(headers or {})}
        if isinstance(body, dict):
            body = json.dumps(body).encode()
            request_headers["Content-Type"] = "application/json"
        request = urllib.request.Request(self.origin+path, body, request_headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=70) as response:
                blob = response.read()
        except urllib.error.HTTPError as error:
            raise SystemExit(f"{method} {path} returned HTTP {error.code}") from None
        return blob if raw else json.loads(blob).get("data")


def require(condition, label):
    if not condition:
        raise SystemExit("Smoke assertion failed: " + label)


def run(client: Staging, include_ai: bool) -> None:
    today = datetime.now(UTC).date()
    day = today.isoformat()
    tag = uuid.uuid4().hex[:10]
    workspace = client.call("POST", "/organizations", body={
        "name": f"FinanceAI synthetic smoke {tag}", "timezone": "UTC", "currency": "USD",
        "opening_date": day, "opening_balance": "20.00",
    })
    org = f"/organizations/{workspace['id']}"
    print("Synthetic workspace:", workspace["id"], flush=True)
    expense = client.call("GET", org+"/categories?type=expense")[0]["id"]

    def tx(kind, amount, **extra):
        return client.call("POST", org+"/transactions", body={
            "type": kind, "amount": amount, "occurred_on": day, "description": "Synthetic smoke", **extra,
        })

    tx("income", "100.00")
    tx("expense", "8.00", category_id=expense)
    month = today.replace(day=1).isoformat()
    budget = client.call("POST", org+"/budgets", body={"month":month,"category_id":expense,"limit_amount":"10.00"})
    require(budget["threshold"] == "warning", "80% budget threshold")

    invoice = client.call("POST", org+"/invoices", body={
        "customer_name":"Synthetic customer","due_on":day,
        "items":[{"description":"Sample hours","quantity":"1","unit_price":"10.00"}],
    })
    invoice_path = f"{org}/invoices/{invoice['id']}"
    require(client.call("POST", invoice_path+"/issue")["status"]=="issued", "invoice issue")
    amounts = {"amount":"5.00","paid_on":day}
    key = {"Idempotency-Key": f"smoke-{tag}"}
    for _ in range(2):
        paid = client.call("POST", invoice_path+"/payments", body=amounts, headers=key)
        require(paid["paid"]=="5.00" and len(paid["payments"])==1, "idempotent partial payment")

    boundary = f"smoke-{tag}"
    prefix = f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="receipt.png"\r\nContent-Type: image/png\r\n\r\n'
    fields = prefix.encode()+_png()+f"\r\n--{boundary}--\r\n".encode()
    receipt = client.call("POST",org+"/receipts",body=fields,headers={"Content-Type":f"multipart/form-data; boundary={boundary}"})
    receipt_path = f"{org}/receipts/{receipt['id']}"
    require(client.call("GET",receipt_path+"/image",raw=True).startswith(b"\x89PNG"), "private receipt preview")
    for _ in range(15):
        row = next(r for r in client.call("GET",org+"/receipts") if r["id"]==receipt["id"])
        if row["status"]!="queued":
            break
        time.sleep(2)
    require(row["status"]=="review", "receipt worker preparation")
    confirmation = {"amount":"2.00","merchant":"Synthetic shop","occurred_on":day,"category_id":expense}
    first = client.call("POST",receipt_path+"/approve",body=confirmation)
    second = client.call("POST",receipt_path+"/approve",body=confirmation)
    require(first["transaction_id"]==second["transaction_id"], "idempotent receipt approval")

    report = client.call("POST",org+"/reports",body={"from":day,"to":day})
    summary = report["metrics"]["summary"]
    require((summary["income"],summary["expenses"],summary["net_cash"],summary["closing_cash"],
             summary["outstanding"])==("105.00","10.00","95.00","115.00","5.00"), "cash-basis summary")
    report_path = f"{org}/reports/{report['id']}/export"
    csv = client.call("GET",report_path,raw=True)
    require(b'"95.00"' in csv and csv==client.call("GET",report_path,raw=True), "deterministic report CSV")
    require(b'"100.00"' in client.call("GET",org+"/transactions/export",raw=True), "transactions CSV")
    require(client.call("GET",org+f"/budgets?month={month}")[0]["threshold"]=="reached", "100% budget threshold")
    if include_ai:
        client.call("PATCH",org,body={"ai_enabled":True,"ai_daily_limit":3})
        try:
            result = client.call("POST",org+"/ai/chat",body={"message":"What is net cash flow?","from":day,"to":day})
            require(any(item.get("net_cash")=="95.00" for item in result["evidence"]), "grounded AI evidence")
        finally:
            client.call("PATCH",org,body={"ai_enabled":False})
    print("FinanceAI staging smoke passed.", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--include-ai", action="store_true", help="Also submit the synthetic ledger to the approved AI provider.")
    parser.add_argument("--create-synthetic-workspace", action="store_true")
    args = parser.parse_args()
    base, token = os.getenv("FINANCEAI_SMOKE_API_URL"), os.getenv("FINANCEAI_SMOKE_TOKEN")
    if not args.create_synthetic_workspace or not base or not token:
        parser.error("Set the staging API URL/token and explicitly allow creation of a synthetic workspace.")
    run(Staging(base, token), args.include_ai)


if __name__ == "__main__":
    main()
