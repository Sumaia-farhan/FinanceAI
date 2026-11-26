"""Prove concurrent payment attempts serialize on the same invoice in disposable CI PostgreSQL."""

import subprocess

COMMAND = ["psql", "-qAtX", "-v", "ON_ERROR_STOP=1", "--dbname", "financeai_concurrency"]
ORG = "10000000-0000-4000-8000-00000000000a"
USER = "00000000-0000-4000-8000-00000000000a"
INVOICE = "30000000-0000-4000-8000-00000000000a"


def sql(statement: str, *, check: bool = True):
    return subprocess.run(COMMAND, input=statement, text=True, capture_output=True, timeout=10, check=check)


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def main() -> None:
    sql(f"""
        INSERT INTO auth.users(id) VALUES ('{USER}');
        INSERT INTO finance.organizations(id,name,currency,timezone,opening_balance,opening_date)
        VALUES ('{ORG}','Concurrency fixture','USD','UTC',0,(now() AT TIME ZONE 'UTC')::date);
        SET ROLE financeai_app;
        INSERT INTO finance.invoices (id,org_id,invoice_no,customer_name,due_on,currency,total,created_by)
        VALUES ('{INVOICE}','{ORG}','INV-000001','Fixture',(now() AT TIME ZONE 'UTC')::date,'USD',10,'{USER}');
        INSERT INTO finance.invoice_items(org_id,invoice_id,position,description,quantity,unit_price)
        VALUES ('{ORG}','{INVOICE}',1,'Fixture',1,10);
        UPDATE finance.invoices SET status='issued',issued_on=(now() AT TIME ZONE 'UTC')::date WHERE id='{INVOICE}';
    """)
    payment = f"SELECT finance.record_invoice_payment('{ORG}','{INVOICE}','{USER}',(now() AT TIME ZONE 'UTC')::date,6,NULL,"
    with subprocess.Popen(["stdbuf","-oL",*COMMAND], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as first:
        try:
            first.stdin.write("BEGIN; SET LOCAL ROLE financeai_app; " + payment + "'first');\n")
            first.stdin.flush()
            require(bool(first.stdout.readline().strip()), "First payment did not acquire the invoice lock")
            blocked = sql("SET ROLE financeai_app; SET lock_timeout='300ms'; " + payment + "'second');", check=False)
            require(blocked.returncode != 0 and "lock timeout" in blocked.stderr,
                    "Second payment did not wait on the uncommitted first payment")
            first.stdin.write("COMMIT;\n")
            first.stdin.close()
            require(first.wait(timeout=10) == 0, "First payment could not commit")
        finally:
            if first.poll() is None:
                first.kill()

    retry = sql("SET ROLE financeai_app; " + payment + "'second');", check=False)
    require(retry.returncode != 0 and "exceeds the outstanding balance" in retry.stderr,
            "Second payment did not see the committed balance")
    posted = sql(f"SELECT count(*),sum(amount) FROM finance.transactions WHERE org_id='{ORG}';").stdout.strip()
    require(posted == "1|6.00", "Exactly one income transaction must be posted")
    print("Concurrent invoice payment serialization passed.")


if __name__ == "__main__":
    main()
