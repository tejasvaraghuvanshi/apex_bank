"""Banking engine for Apex Bank. Pure Python: no Streamlit imports, so it is easy to test."""
from __future__ import annotations

import copy
import hashlib
import hmac
import json
import os
import random
import re
import secrets
import threading
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path

BANK_NAME = "Apex Bank"
DB_FILE = Path(os.environ.get("BANK_DB", Path(__file__).with_name("data.json")))
MAX_PER_TXN = Decimal("50000")
MIN_BAL = {"Savings": Decimal("500"), "Current": Decimal("0")}
TIME_FMT = "%d-%m-%Y %H:%M:%S"
_LOCK = threading.RLock()


class BankError(Exception):
    """A user-facing problem (bad PIN, insufficient funds, ...)."""


# ───────────── helpers ─────────────
def money(x) -> Decimal:
    try:
        return Decimal(str(x)).quantize(Decimal("0.01"))
    except InvalidOperation:
        raise BankError("Enter a valid amount.")


def inr(x) -> str:
    return f"₹{Decimal(str(x)):,.2f}"


def mask(no: str) -> str:
    return "••••" + no[-4:] if len(no) > 4 else no


def _hash(secret: str, salt: bytes) -> str:
    return hashlib.pbkdf2_hmac("sha256", secret.encode(), salt, 200_000).hex()


def _make_secret(secret: str, p: str = "pin") -> dict:
    salt = secrets.token_bytes(16)
    return {f"{p}_salt": salt.hex(), f"{p}_hash": _hash(secret, salt)}


def _verify(rec: dict, secret: str, p: str = "pin") -> bool:
    return hmac.compare_digest(_hash(secret, bytes.fromhex(rec[f"{p}_salt"])), rec[f"{p}_hash"])


# ───────────── storage ─────────────
def _migrate(a: dict) -> dict:
    if "accountNo." in a:
        a["account_no"] = a.pop("accountNo.")
    if "pin" in a:
        a.update(_make_secret(str(a.pop("pin")).zfill(4)))
    a["contact"] = str(a.get("contact", ""))
    a["balance"] = str(money(a.get("balance", 0)))
    for k, v in (("type", "Savings"), ("status", "Active"), ("opened", "N/A"), ("dob", "N/A"), ("history", [])):
        a.setdefault(k, v)
    return a


def _read() -> dict:
    db = {"admin": None, "accounts": []}
    if DB_FILE.exists():
        try:
            raw = json.loads(DB_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            raise BankError("The database file is unreadable.")
        db = raw if isinstance(raw, dict) else {"admin": None, "accounts": raw}
    db.setdefault("admin", None)
    db["accounts"] = [_migrate(a) for a in db.get("accounts", [])]
    return db


def _write(db: dict) -> None:
    tmp = DB_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(db, indent=2), encoding="utf-8")
    os.replace(tmp, DB_FILE)


@contextmanager
def _db(write: bool = False):
    with _LOCK:
        db = _read()
        yield db
        if write:
            _write(db)


def _find(db: dict, no: str) -> dict | None:
    no = re.sub(r"[\s-]", "", no or "").upper()      # accept "1234 5678 9012" and "1234-5678-9012"
    return next((a for a in db["accounts"] if a["account_no"].upper() == no), None)


def _need(db: dict, no: str) -> dict:
    acc = _find(db, no)
    if not acc:
        raise BankError("Account not found.")
    return acc


# ───────────── staff auth ─────────────
def staff_configured() -> bool:
    with _db() as db:
        return bool(db["admin"])


def set_staff_password(pw: str) -> None:
    if len(pw) < 6:
        raise BankError("Password must be at least 6 characters.")
    with _db(True) as db:
        db["admin"] = _make_secret(pw, "pw")


def verify_staff(pw: str) -> bool:
    with _db() as db:
        return bool(db["admin"]) and _verify(db["admin"], pw, "pw")


# ───────────── customer auth & reads ─────────────
def authenticate(no: str, pin: str) -> str:
    with _db() as db:
        acc = _find(db, no)
        if not acc or not _verify(acc, pin):
            raise BankError("Invalid account number or PIN.")
        return acc["account_no"]


def get_account(no: str) -> dict | None:
    with _db() as db:
        acc = _find(db, no)
        return copy.deepcopy(acc) if acc else None


def beneficiary_name(no: str) -> str | None:
    with _db() as db:
        acc = _find(db, no)
        return acc["name"] if acc and acc["status"] == "Active" else None


# ───────────── transactions ─────────────
def _post(acc: dict, kind: str, amount: Decimal, sign: int, note: str = "") -> dict:
    acc["balance"] = str(Decimal(acc["balance"]) + sign * amount)
    txn = {"id": "TXN" + secrets.token_hex(4).upper(), "time": datetime.now().strftime(TIME_FMT),
           "type": kind, "sign": sign, "amount": str(amount), "balance_after": acc["balance"], "note": note}
    acc["history"].append(txn)
    return txn


def _check_amount(amt: Decimal) -> None:
    if amt <= 0:
        raise BankError("Amount must be greater than zero.")
    if amt > MAX_PER_TXN:
        raise BankError(f"Maximum per transaction is {inr(MAX_PER_TXN)}.")


def _check_pin(acc: dict, pin: str) -> None:
    if not _verify(acc, pin or ""):
        raise BankError("Incorrect PIN.")


def _check_can_debit(acc: dict, amt: Decimal) -> None:
    if acc["status"] != "Active":
        raise BankError("This account is frozen. Please contact the branch.")
    floor = MIN_BAL[acc["type"]]
    if Decimal(acc["balance"]) - amt < floor:
        avail = max(Decimal(acc["balance"]) - floor, Decimal(0))
        raise BankError(f"Insufficient funds. You can withdraw up to {inr(avail)} "
                        f"(minimum balance {inr(floor)}).")


def deposit(no: str, amount, pin: str) -> dict:
    amt = money(amount)
    _check_amount(amt)
    with _db(True) as db:
        acc = _need(db, no)
        _check_pin(acc, pin)
        if acc["status"] != "Active":
            raise BankError("This account is frozen. Please contact the branch.")
        return _post(acc, "Cash Deposit", amt, +1)


def withdraw(no: str, amount, pin: str) -> dict:
    amt = money(amount)
    _check_amount(amt)
    with _db(True) as db:
        acc = _need(db, no)
        _check_pin(acc, pin)
        _check_can_debit(acc, amt)
        return _post(acc, "Cash Withdrawal", amt, -1)


def transfer(no: str, to_no: str, amount, pin: str, remark: str = "") -> dict:
    amt = money(amount)
    _check_amount(amt)
    with _db(True) as db:
        src = _need(db, no)
        dst = _find(db, to_no)
        _check_pin(src, pin)
        if not dst or dst is src:
            raise BankError("Beneficiary not found, or same as your own account.")
        if dst["status"] != "Active":
            raise BankError("The beneficiary account cannot receive funds right now.")
        _check_can_debit(src, amt)
        remark = remark.strip()[:40]
        txn = _post(src, "Transfer Out", amt, -1, f"To {dst['name']} {remark}".strip())
        _post(dst, "Transfer In", amt, +1, f"From {src['name']} {remark}".strip())
        return txn


# ───────────── profile ─────────────
def update_contact(no: str, phone: str, email: str) -> None:
    if phone and not re.fullmatch(r"\d{10}", phone):
        raise BankError("Mobile number must be 10 digits.")
    if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise BankError("Invalid email address.")
    if not (phone or email):
        raise BankError("Nothing to update.")
    with _db(True) as db:
        acc = _need(db, no)
        acc["contact"] = phone or acc["contact"]
        acc["email"] = email or acc["email"]


def change_pin(no: str, old: str, new: str, confirm: str) -> None:
    if not re.fullmatch(r"\d{4}", new or ""):
        raise BankError("New PIN must be exactly 4 digits.")
    if new != confirm:
        raise BankError("New PINs do not match.")
    with _db(True) as db:
        acc = _need(db, no)
        _check_pin(acc, old)
        acc.update(_make_secret(new))


# ───────────── staff operations ─────────────
def open_account(name: str, dob: date, phone: str, email: str, acc_type: str,
                 opening, pin: str, confirm: str) -> dict:
    name = " ".join(name.split()).title()
    if len(name) < 2:
        raise BankError("Please enter the customer's full name.")
    today = date.today()
    age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
    if age < 18:
        raise BankError("The applicant must be at least 18 years old.")
    if not re.fullmatch(r"\d{10}", phone):
        raise BankError("Mobile number must be 10 digits.")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise BankError("Invalid email address.")
    if not re.fullmatch(r"\d{4}", pin or ""):
        raise BankError("PIN must be exactly 4 digits.")
    if pin != confirm:
        raise BankError("PINs do not match.")
    opening = money(opening)
    if acc_type not in MIN_BAL:
        raise BankError("Unknown account type.")
    if opening < MIN_BAL[acc_type]:
        raise BankError(f"{acc_type} accounts need an opening deposit of at least {inr(MIN_BAL[acc_type])}.")
    if opening > MAX_PER_TXN:
        raise BankError(f"Opening deposit cannot exceed {inr(MAX_PER_TXN)}.")
    with _db(True) as db:
        while True:
            no = "".join(random.choices("0123456789", k=12))
            if not _find(db, no):
                break
        acc = {"account_no": no, "name": name, "dob": dob.strftime("%d-%m-%Y"), "contact": phone,
               "email": email, "type": acc_type, "status": "Active", "opened": today.strftime("%d-%m-%Y"),
               "balance": "0.00", "history": [], **_make_secret(pin)}
        if opening > 0:
            _post(acc, "Opening Deposit", opening, +1)
        db["accounts"].append(acc)
        return copy.deepcopy(acc)


def list_accounts(query: str = "") -> list[dict]:
    q = query.strip().lower()
    with _db() as db:
        return [copy.deepcopy(a) for a in db["accounts"]
                if not q or q in a["account_no"].lower() or q in a["name"].lower()]


def set_status(no: str, status: str) -> None:
    if status not in ("Active", "Frozen"):
        raise BankError("Invalid status.")
    with _db(True) as db:
        _need(db, no)["status"] = status


def close_account(no: str) -> None:
    with _db(True) as db:
        db["accounts"].remove(_need(db, no))


_KIND = {"Cash Deposit": "Deposits", "Opening Deposit": "Deposits",
         "Cash Withdrawal": "Withdrawals", "Transfer Out": "Transfers"}


def summary() -> dict:
    with _db() as db:
        accs = db["accounts"]
        today = date.today().strftime("%d-%m-%Y")
        flows, today_count = {}, 0
        for a in accs:
            for t in a["history"]:
                if t["time"].startswith(today):
                    today_count += 1
                kind = _KIND.get(t["type"])
                if kind:
                    day = datetime.strptime(t["time"], TIME_FMT).date()
                    flows[(day, kind)] = flows.get((day, kind), Decimal(0)) + Decimal(t["amount"])
        return {
            "accounts": len(accs),
            "savings": sum(a["type"] == "Savings" for a in accs),
            "current": sum(a["type"] == "Current" for a in accs),
            "frozen": sum(a["status"] != "Active" for a in accs),
            "deposits": sum((Decimal(a["balance"]) for a in accs), Decimal(0)),
            "today": today_count,
            "flows": [{"date": d, "kind": k, "amount": float(v)} for (d, k), v in sorted(flows.items())],
        }


def seed_demo() -> None:
    """Three demo customers (PIN 1234) with a couple of weeks of history. Only runs on an empty bank."""
    if list_accounts():
        raise BankError("Demo data can only be loaded into an empty bank.")
    people = [("Aarav Mehta", "Savings", "9810000001", "aarav@example.com", 25000),
              ("Diya Sharma", "Current", "9810000002", "diya@example.com", 12000),
              ("Kabir Singh", "Savings", "9810000003", "kabir@example.com", 8000)]
    nos = [open_account(n, date(1998, 5, 12), p, e, t, o, "1234", "1234")["account_no"]
           for n, t, p, e, o in people]
    steps = [("d", 0, 4000), ("w", 1, 1500), ("t", (0, 1), 2500), ("d", 2, 3000), ("w", 0, 2000),
             ("t", (1, 2), 1800), ("d", 1, 5000), ("t", (2, 0), 1200), ("w", 2, 700), ("d", 0, 2500)]
    for kind, who, amt in steps:
        if kind == "d":
            deposit(nos[who], amt, "1234")
        elif kind == "w":
            withdraw(nos[who], amt, "1234")
        else:
            transfer(nos[who[0]], nos[who[1]], amt, "1234", "Demo")
    with _db(True) as db:                       # spread history over the last 14 days
        now = datetime.now()
        for a in db["accounts"]:
            n = len(a["history"])
            for i, t in enumerate(a["history"]):
                t["time"] = (now - timedelta(days=14 * (n - i) / (n + 1))).strftime(TIME_FMT)
