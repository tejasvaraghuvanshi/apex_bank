"""Apex Bank: Streamlit front end.  Run:  streamlit run app.py"""
from __future__ import annotations

import hmac
import html as H
import time
from datetime import date, datetime
from decimal import Decimal

import altair as alt
import pandas as pd
import streamlit as st

import core
from core import BankError, inr

st.set_page_config(page_title=core.BANK_NAME, page_icon="🏦", layout="wide", initial_sidebar_state="collapsed")

# ───────────────────────── palette ─────────────────────────
INDIGO, CYAN, GREEN, ROSE, MUTED, GRID = "#6366F1", "#22D3EE", "#34D399", "#FB7185", "#8B95B0", "#1E2740"

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500&display=swap');
:root{--bg:#0A0E1A;--surface:#121829;--surface2:#1A2238;--line:rgba(255,255,255,.08);--text:#E6EAF5;
--muted:#8B95B0;--indigo:#6366F1;--cyan:#22D3EE;--green:#34D399;--rose:#FB7185;--amber:#FBBF24;
--grad:linear-gradient(135deg,#6366F1 0%,#22D3EE 100%);}
html,body,.stApp,[class*="css"]{font-family:'Inter',sans-serif;color:var(--text);}
.stApp{background:radial-gradient(1100px 600px at 90% -10%,rgba(99,102,241,.20),transparent 60%),
radial-gradient(900px 500px at -10% 105%,rgba(34,211,238,.12),transparent 60%),var(--bg);}
#MainMenu,footer,header[data-testid="stHeader"]{visibility:hidden;height:0;}
.block-container{padding-top:1.5rem;max-width:1180px;}
h1,h2,h3{letter-spacing:-.02em;}

.brand{display:flex;align-items:center;gap:.7rem;font-weight:800;font-size:1.25rem;letter-spacing:-.02em;}
.logo{width:38px;height:38px;border-radius:11px;background:var(--grad);display:grid;place-items:center;
box-shadow:0 8px 24px rgba(99,102,241,.45);font-size:1.15rem;}
.chip{display:inline-block;padding:.45rem .9rem;border-radius:999px;background:var(--surface2);
border:1px solid var(--line);color:var(--muted);font-size:.85rem;}
.chip b{color:var(--text);font-weight:600;}

.hero-title{font-size:3.3rem;line-height:1.05;font-weight:800;letter-spacing:-.04em;margin:2.2rem 0 1rem;}
.grad-text{background:var(--grad);-webkit-background-clip:text;background-clip:text;color:transparent;}
.hero-sub{color:var(--muted);font-size:1.08rem;max-width:30rem;line-height:1.6;}
.feat{display:flex;gap:.8rem;align-items:center;margin-top:1rem;color:var(--text);font-size:.97rem;}
.feat i{width:34px;height:34px;border-radius:10px;display:grid;place-items:center;font-style:normal;
background:rgba(99,102,241,.15);border:1px solid rgba(99,102,241,.35);}

.card{background:linear-gradient(180deg,rgba(255,255,255,.045),rgba(255,255,255,.015));
border:1px solid var(--line);border-radius:18px;padding:1.15rem 1.35rem;backdrop-filter:blur(10px);}
.kpi-l{color:var(--muted);font-size:.74rem;text-transform:uppercase;letter-spacing:.09em;font-weight:600;}
.kpi-v{font-size:1.85rem;font-weight:800;letter-spacing:-.03em;margin-top:.3rem;}
.kpi-s{color:var(--muted);font-size:.8rem;margin-top:.2rem;}
.up{color:var(--green);} .down{color:var(--rose);}

.bal{position:relative;overflow:hidden;border-radius:22px;padding:1.6rem 1.8rem;color:#fff;min-height:215px;
background:radial-gradient(500px 260px at 100% 0%,rgba(34,211,238,.55),transparent 60%),
radial-gradient(420px 260px at 0% 100%,rgba(168,85,247,.45),transparent 60%),
linear-gradient(135deg,#4338CA 0%,#312E81 100%);
box-shadow:0 24px 60px rgba(67,56,202,.40);border:1px solid rgba(255,255,255,.14);}
.bal-top{display:flex;justify-content:space-between;align-items:center;}
.sim{width:44px;height:32px;border-radius:7px;background:linear-gradient(135deg,#FDE68A,#F59E0B);opacity:.9;}
.tag{font-size:.75rem;font-weight:700;letter-spacing:.1em;text-transform:uppercase;padding:.3rem .7rem;
border-radius:999px;background:rgba(255,255,255,.16);}
.bal-l{margin-top:1.2rem;font-size:.8rem;opacity:.75;letter-spacing:.06em;text-transform:uppercase;}
.bal-a{font-size:2.8rem;font-weight:800;letter-spacing:-.04em;line-height:1.1;}
.bal-b{display:flex;justify-content:space-between;align-items:flex-end;margin-top:1.3rem;}
.mono{font-family:'JetBrains Mono',monospace;letter-spacing:.12em;font-size:1.02rem;}
.mini{font-size:.68rem;opacity:.7;text-transform:uppercase;letter-spacing:.08em;margin-bottom:.15rem;}

.pill{display:inline-block;padding:.2rem .65rem;border-radius:999px;font-size:.75rem;font-weight:600;}
.pill.ok{background:rgba(52,211,153,.15);color:var(--green);border:1px solid rgba(52,211,153,.35);}
.pill.bad{background:rgba(251,113,133,.15);color:var(--rose);border:1px solid rgba(251,113,133,.35);}

.txn{display:flex;align-items:center;gap:.9rem;padding:.8rem .2rem;border-bottom:1px solid var(--line);}
.txn:last-child{border-bottom:0;}
.ic{width:38px;height:38px;border-radius:11px;display:grid;place-items:center;font-weight:700;flex:none;}
.ic.up{background:rgba(52,211,153,.14);} .ic.down{background:rgba(251,113,133,.14);}
.meta{flex:1;min-width:0;} .meta .t{font-weight:600;font-size:.95rem;}
.meta .s{color:var(--muted);font-size:.78rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
.amt{font-weight:700;font-variant-numeric:tabular-nums;}

.receipt{border:1px solid rgba(52,211,153,.35);background:linear-gradient(180deg,rgba(52,211,153,.10),rgba(52,211,153,.02));
border-radius:18px;padding:1.1rem 1.4rem;margin-bottom:1.2rem;}
.receipt h4{margin:0 0 .6rem;color:var(--green);}
.rrow{display:flex;justify-content:space-between;padding:.28rem 0;font-size:.92rem;}
.rrow span:first-child{color:var(--muted);}
.empty{text-align:center;color:var(--muted);padding:2rem 0;}

/* Streamlit widgets */
[data-testid="stForm"]{background:var(--surface);border:1px solid var(--line);border-radius:18px;padding:1.4rem;}
.stTextInput input,.stNumberInput input,.stDateInput input,.stTextArea textarea,
.stSelectbox div[data-baseweb="select"]>div{background:var(--surface2)!important;border:1px solid var(--line)!important;
border-radius:12px!important;color:var(--text)!important;}
.stTextInput input:focus,.stNumberInput input:focus{border-color:var(--indigo)!important;box-shadow:0 0 0 3px rgba(99,102,241,.25)!important;}
button[kind="primary"],button[kind="primaryFormSubmit"]{background:var(--grad)!important;color:#fff!important;border:0!important;
border-radius:12px!important;font-weight:700!important;padding:.55rem 1.3rem!important;transition:transform .15s,box-shadow .15s;
box-shadow:0 8px 22px rgba(99,102,241,.35);}
button[kind="primary"]:hover,button[kind="primaryFormSubmit"]:hover{transform:translateY(-2px);box-shadow:0 12px 30px rgba(34,211,238,.35);}
button[kind="secondary"],button[kind="secondaryFormSubmit"]{background:var(--surface2)!important;border:1px solid var(--line)!important;
border-radius:12px!important;color:var(--text)!important;}
[data-baseweb="tab-list"]{gap:.4rem;border-bottom:1px solid var(--line);}
[data-baseweb="tab"]{background:transparent!important;color:var(--muted)!important;font-weight:600;padding:.7rem 1rem;}
[aria-selected="true"][data-baseweb="tab"]{color:var(--text)!important;}
[data-baseweb="tab-highlight"]{background:var(--grad)!important;height:3px!important;border-radius:3px;}
[data-baseweb="tab-border"]{display:none;}
[data-testid="stDataFrame"]{border:1px solid var(--line);border-radius:14px;overflow:hidden;}
.stAlert{border-radius:14px;}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


def ui(markup: str) -> None:
    st.markdown("\n".join(line.strip() for line in markup.splitlines()), unsafe_allow_html=True)


def fmt_no(no: str) -> str:
    return " ".join(no[i:i + 4] for i in range(0, len(no), 4))


def style(chart: alt.Chart) -> alt.Chart:
    return (chart.configure(background="transparent").configure_view(strokeWidth=0)
            .configure_axis(labelColor=MUTED, titleColor=MUTED, gridColor=GRID, domainColor=GRID, tickColor=GRID)
            .configure_legend(labelColor=MUTED, titleColor=MUTED, orient="top", title=None))


def kpi(label: str, value: str, sub: str = "", cls: str = "") -> str:
    return (f'<div class="card"><div class="kpi-l">{label}</div><div class="kpi-v {cls}">{value}</div>'
            f'<div class="kpi-s">{sub}</div></div>')


def brand() -> str:
    return f'<div class="brand"><div class="logo">🏦</div>{core.BANK_NAME}</div>'


def logout() -> None:
    for k in ("role", "acc_no", "receipt"):
        st.session_state.pop(k, None)
    st.rerun()


def topbar(label: str) -> None:
    c1, c2, c3 = st.columns([5, 3.2, 1.3], vertical_alignment="center")
    c1.markdown(brand(), unsafe_allow_html=True)
    c2.markdown(f'<div style="text-align:right"><span class="chip">{label}</span></div>', unsafe_allow_html=True)
    if c3.button("Log out", use_container_width=True):
        logout()
    st.write("")


# ───────────────────── login throttling (per browser session) ─────────────────────
def locked_for() -> int:
    return max(0, int(st.session_state.get("lock_until", 0) - time.time()))


def register_fail() -> int:
    st.session_state.fails = st.session_state.get("fails", 0) + 1
    left = 3 - st.session_state.fails
    if left <= 0:
        st.session_state.lock_until = time.time() + 30
        st.session_state.fails = 0
    return left


def staff_password_ok(pw: str) -> bool:
    try:                                   # optional override: STAFF_PASSWORD in Streamlit secrets
        secret = st.secrets.get("STAFF_PASSWORD")
    except Exception:
        secret = None
    return hmac.compare_digest(pw, str(secret)) if secret else core.verify_staff(pw)


def staff_ready() -> bool:
    try:
        if st.secrets.get("STAFF_PASSWORD"):
            return True
    except Exception:
        pass
    return core.staff_configured()


# ───────────────────────────── LOGIN ─────────────────────────────
def login_view() -> None:
    left, right = st.columns([1.15, 1], gap="large")
    with left:
        ui(f"""{brand()}
        <div class="hero-title">Banking that feels<br><span class="grad-text">effortlessly modern.</span></div>
        <div class="hero-sub">Manage accounts, move money and track every rupee, all in one clean dashboard.</div>
        <div class="feat"><i>⚡</i>Instant deposits, withdrawals and transfers</div>
        <div class="feat"><i>🔐</i>PIN-confirmed transactions, PINs stored as salted hashes</div>
        <div class="feat"><i>📈</i>Live statements, balance trends and branch reports</div>""")
    with right:
        st.write("")
        tab_c, tab_n, tab_s = st.tabs(["Sign in", "Create account", "Staff"])
        with tab_c:
            with st.form("cust_login"):
                st.markdown("#### Welcome back")
                no = st.text_input("Account number", placeholder="12-digit account number")
                pin = st.text_input("PIN", type="password", max_chars=4, placeholder="••••")
                go = st.form_submit_button("Sign in", type="primary", use_container_width=True)
            if go:
                if locked_for():
                    st.error(f"Too many attempts. Try again in {locked_for()}s.")
                else:
                    try:
                        st.session_state.acc_no = core.authenticate(no, pin)
                        st.session_state.role = "customer"
                        st.session_state.fails = 0
                        st.rerun()
                    except BankError as e:
                        left_ = register_fail()
                        st.error(f"{e} {left_} attempt(s) left." if left_ > 0 else "Too many attempts. Locked for 30s.")
        with tab_n:
            with st.form("signup"):
                st.markdown("#### Open your account")
                a, b = st.columns(2)
                name = a.text_input("Full name")
                dob = b.date_input("Date of birth", value=date(2000, 1, 1), min_value=date(1900, 1, 1), max_value=date.today())
                phone = a.text_input("Mobile (10 digits)", max_chars=10)
                email = b.text_input("Email")
                typ = a.radio("Account type", ["Savings", "Current"], horizontal=True)
                opening = b.number_input("Opening deposit (₹)", min_value=0.0, max_value=float(core.MAX_PER_TXN), step=500.0,
                                         value=500.0, format="%.2f", help=f"Savings needs at least {inr(core.MIN_BAL['Savings'])}")
                p1 = a.text_input("Create PIN (4 digits)", type="password", max_chars=4)
                p2 = b.text_input("Confirm PIN", type="password", max_chars=4)
                go = st.form_submit_button("Create my account", type="primary", use_container_width=True)
            if go:
                try:
                    acc = core.open_account(name, dob, phone.strip(), email.strip(), typ, opening, p1, p2)
                    st.session_state.acc_no = acc["account_no"]
                    st.session_state.role = "customer"
                    st.session_state.welcome = True
                    st.rerun()
                except BankError as e:
                    st.error(str(e))
        with tab_s:
            if not staff_ready():
                with st.form("staff_setup"):
                    st.markdown("#### First-time setup")
                    st.caption("Create the staff password for this bank.")
                    p1 = st.text_input("New password (min 6 characters)", type="password")
                    p2 = st.text_input("Confirm password", type="password")
                    go = st.form_submit_button("Create & continue", type="primary", use_container_width=True)
                if go:
                    try:
                        if p1 != p2:
                            raise BankError("Passwords do not match.")
                        core.set_staff_password(p1)
                        st.session_state.role = "staff"
                        st.rerun()
                    except BankError as e:
                        st.error(str(e))
            else:
                with st.form("staff_login"):
                    st.markdown("#### Staff access")
                    pw = st.text_input("Password", type="password")
                    go = st.form_submit_button("Enter dashboard", type="primary", use_container_width=True)
                if go:
                    if locked_for():
                        st.error(f"Too many attempts. Try again in {locked_for()}s.")
                    elif staff_password_ok(pw):
                        st.session_state.role = "staff"
                        st.session_state.fails = 0
                        st.rerun()
                    else:
                        left_ = register_fail()
                        st.error(f"Incorrect password. {left_} attempt(s) left." if left_ > 0
                                 else "Too many attempts. Locked for 30s.")


# ───────────────────────────── CUSTOMER ─────────────────────────────
def run_txn(fn) -> None:
    try:
        st.session_state.receipt = fn()
    except BankError as e:
        st.error(str(e))
        return
    st.rerun()


def show_receipt(txn: dict) -> None:
    rows = [("Transaction ID", txn["id"]), ("Date & time", txn["time"]), ("Type", H.escape(txn["type"])),
            ("Amount", inr(txn["amount"])), ("Remarks", H.escape(txn["note"] or "-")),
            ("Balance after", f"<b>{inr(txn['balance_after'])}</b>")]
    body = "".join(f'<div class="rrow"><span>{k}</span><span>{v}</span></div>' for k, v in rows)
    ui(f'<div class="receipt"><h4>✓ Transaction successful</h4>{body}</div>')


def txn_rows(history: list[dict], limit: int = 20) -> str:
    out = []
    for t in reversed(history[-limit:]):
        up = t.get("sign", 1) > 0
        cls, arrow, sign = ("up", "↓", "+") if up else ("down", "↑", "−")
        sub = f"{t['time'][:16]} · {t.get('id', '')}" + (f" · {H.escape(t['note'])}" if t.get("note") else "")
        out.append(f'<div class="txn"><div class="ic {cls}">{arrow}</div><div class="meta">'
                   f'<div class="t">{H.escape(t["type"])}</div><div class="s">{sub}</div></div>'
                   f'<div class="amt {cls}">{sign}{inr(t["amount"])}</div></div>')
    return "".join(out)


def history_df(history: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(history)
    if df.empty:
        return df
    df["time"] = pd.to_datetime(df["time"], format=core.TIME_FMT)
    df["balance_after"] = df["balance_after"].astype(float)
    df["amount"] = df["amount"].astype(float)
    return df


def customer_view() -> None:
    no = st.session_state.acc_no
    acc = core.get_account(no)
    if not acc:
        return logout()
    topbar(f"Signed in as <b>{H.escape(acc['name'])}</b>")

    if st.session_state.pop("welcome", False):
        ui(f"""<div class="receipt"><h4>🎉 Welcome to {core.BANK_NAME}, {H.escape(acc['name'].split()[0])}!</h4>
        <div class="rrow"><span>Your account number</span><span class="mono">{fmt_no(acc['account_no'])}</span></div>
        <div class="rrow"><span>Save it. You need it, plus your PIN, to sign in next time.</span><span></span></div></div>""")
        st.caption("Copy-friendly account number:")
        st.code(acc["account_no"], language=None)

    if "receipt" in st.session_state:
        show_receipt(st.session_state.pop("receipt"))

    df = history_df(acc["history"])
    cutoff = pd.Timestamp.now() - pd.Timedelta(days=30)
    recent = df[df["time"] >= cutoff] if not df.empty else df
    money_in = float(recent.loc[recent["sign"] > 0, "amount"].sum()) if not recent.empty else 0.0
    money_out = float(recent.loc[recent["sign"] < 0, "amount"].sum()) if not recent.empty else 0.0

    c1, c2 = st.columns([1.5, 1], gap="large")
    pill = '<span class="pill ok">Active</span>' if acc["status"] == "Active" else '<span class="pill bad">Frozen</span>'
    with c1:
        ui(f"""<div class="bal"><div class="bal-top"><div class="sim"></div><span class="tag">{acc['type']}</span></div>
        <div class="bal-l">Available balance</div><div class="bal-a">{inr(acc['balance'])}</div>
        <div class="bal-b"><div><div class="mini">Account number</div><div class="mono">{fmt_no(acc['account_no'])}</div></div>
        <div style="text-align:right"><div class="mini">Holder</div><div>{H.escape(acc['name'])}</div></div></div></div>""")
    with c2:
        ui(kpi("Money in · 30 days", f"+{inr(money_in)}", "Deposits & incoming transfers", "up"))
        st.write("")
        ui(kpi("Money out · 30 days", f"−{inr(money_out)}", "Withdrawals & outgoing transfers", "down"))
        st.write("")
        ui(f'<div class="card" style="padding:.8rem 1.35rem"><span class="kpi-l">Account status</span>&nbsp;&nbsp;{pill}</div>')
    st.write("")

    t_dep, t_wd, t_tr, t_st, t_pf = st.tabs(["Deposit", "Withdraw", "Transfer", "Statement", "Profile & security"])
    limit = f"Max {inr(core.MAX_PER_TXN)} per transaction"

    with t_dep:
        with st.form("dep", clear_on_submit=True):
            st.markdown("#### Deposit cash")
            amt = st.number_input("Amount (₹)", min_value=0.0, max_value=float(core.MAX_PER_TXN), step=100.0, format="%.2f", help=limit)
            pin = st.text_input("Confirm with your PIN", type="password", max_chars=4)
            go = st.form_submit_button("Confirm deposit", type="primary")
        if go:
            run_txn(lambda: core.deposit(no, amt, pin))

    with t_wd:
        with st.form("wd", clear_on_submit=True):
            st.markdown("#### Withdraw cash")
            floor = core.MIN_BAL[acc["type"]]
            amt = st.number_input("Amount (₹)", min_value=0.0, max_value=float(core.MAX_PER_TXN), step=100.0, format="%.2f",
                                  help=f"{limit}. Minimum balance to maintain: {inr(floor)}")
            pin = st.text_input("Confirm with your PIN", type="password", max_chars=4)
            go = st.form_submit_button("Confirm withdrawal", type="primary")
        if go:
            run_txn(lambda: core.withdraw(no, amt, pin))

    with t_tr:
        st.markdown("#### Send money")
        to = st.text_input("Beneficiary account number", key="to_no", placeholder="Enter 12-digit account number")
        name = core.beneficiary_name(to) if to.strip() and to.strip().upper() != no.upper() else None
        if to.strip():
            if name:
                ui(f'<span class="pill ok">✓ {H.escape(name)}</span>')
            else:
                st.caption("No active account found with that number.")
        with st.form("tr", clear_on_submit=True):
            amt = st.number_input("Amount (₹)", min_value=0.0, max_value=float(core.MAX_PER_TXN), step=100.0, format="%.2f")
            remark = st.text_input("Remarks (optional)", max_chars=40)
            pin = st.text_input("Confirm with your PIN", type="password", max_chars=4)
            go = st.form_submit_button("Send money", type="primary")
        if go:
            run_txn(lambda: core.transfer(no, to, amt, pin, remark))

    with t_st:
        if df.empty:
            ui('<div class="card empty">No transactions yet. Make your first deposit to get started.</div>')
        else:
            area = alt.Chart(df).mark_area(
                line={"color": CYAN, "strokeWidth": 2.5}, interpolate="monotone",
                color=alt.Gradient(gradient="linear", x1=1, x2=1, y1=1, y2=0,
                                   stops=[alt.GradientStop(color="rgba(99,102,241,0)", offset=0),
                                          alt.GradientStop(color="rgba(99,102,241,0.55)", offset=1)])
            ).encode(x=alt.X("time:T", title=None), y=alt.Y("balance_after:Q", title=None),
                     tooltip=[alt.Tooltip("time:T", title="When"), alt.Tooltip("balance_after:Q", title="Balance", format=",.2f")]
                     ).properties(height=220)
            st.markdown("#### Balance trend")
            st.altair_chart(style(area), use_container_width=True)
            st.markdown("#### Recent transactions")
            ui(f'<div class="card">{txn_rows(acc["history"])}</div>')
            export = df.assign(time=df["time"].dt.strftime("%Y-%m-%d %H:%M"))[["time", "id", "type", "amount", "balance_after", "note"]]
            st.download_button("Download full statement (CSV)", export.to_csv(index=False), f"statement_{no}.csv", "text/csv")

    with t_pf:
        a, b = st.columns(2, gap="large")
        with a:
            with st.form("contact"):
                st.markdown("#### Contact details")
                phone = st.text_input("Mobile", placeholder=acc["contact"], max_chars=10)
                email = st.text_input("Email", placeholder=acc["email"])
                go = st.form_submit_button("Save changes", type="primary")
            if go:
                try:
                    core.update_contact(no, phone.strip(), email.strip())
                    st.success("Contact details updated.")
                    time.sleep(0.8)
                    st.rerun()
                except BankError as e:
                    st.error(str(e))
        with b:
            with st.form("pinchg", clear_on_submit=True):
                st.markdown("#### Change PIN")
                old = st.text_input("Current PIN", type="password", max_chars=4)
                new = st.text_input("New PIN", type="password", max_chars=4)
                cnf = st.text_input("Confirm new PIN", type="password", max_chars=4)
                go = st.form_submit_button("Update PIN", type="primary")
            if go:
                try:
                    core.change_pin(no, old, new, cnf)
                    st.success("PIN updated successfully.")
                except BankError as e:
                    st.error(str(e))
        ui(f"""<div class="card"><div class="kpi-l">Account information</div>
        <div class="rrow"><span>Opened</span><span>{acc['opened']}</span></div>
        <div class="rrow"><span>Date of birth</span><span>{acc['dob']}</span></div>
        <div class="rrow"><span>Email</span><span>{H.escape(acc['email'])}</span></div>
        <div class="rrow"><span>Mobile</span><span>{H.escape(acc['contact'])}</span></div></div>""")


# ───────────────────────────── STAFF ─────────────────────────────
def staff_view() -> None:
    topbar("Staff · <b>Branch dashboard</b>")
    s = core.summary()
    k = st.columns(4)
    k[0].markdown(kpi("Total accounts", str(s["accounts"]), f"{s['savings']} savings · {s['current']} current"), unsafe_allow_html=True)
    k[1].markdown(kpi("Deposits held", inr(s["deposits"]), "Across all accounts"), unsafe_allow_html=True)
    k[2].markdown(kpi("Transactions today", str(s["today"]), "Posted since midnight"), unsafe_allow_html=True)
    k[3].markdown(kpi("Frozen accounts", str(s["frozen"]), "Need attention" if s["frozen"] else "All clear", "down" if s["frozen"] else "up"), unsafe_allow_html=True)
    st.write("")

    t_ov, t_acc, t_open, t_man = st.tabs(["Overview", "All accounts", "Open account", "Manage account"])

    with t_ov:
        if not s["accounts"]:
            ui('<div class="card empty">No accounts yet. Open one from the <b>Open account</b> tab, or load demo data to explore.</div>')
            if st.button("Load demo data", type="primary"):
                try:
                    core.seed_demo()
                    st.rerun()
                except BankError as e:
                    st.error(str(e))
            st.caption("Demo customers use PIN 1234.")
        else:
            c1, c2 = st.columns([1.7, 1], gap="large")
            with c1:
                st.markdown("#### Money flow by day")
                if s["flows"]:
                    fdf = pd.DataFrame(s["flows"])
                    fdf["day"] = pd.to_datetime(fdf["date"]).dt.strftime("%d %b")
                    order = list(dict.fromkeys(fdf["day"]))
                    bars = alt.Chart(fdf).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
                        x=alt.X("day:O", sort=order, title=None, axis=alt.Axis(labelAngle=0)),
                        y=alt.Y("amount:Q", title=None),
                        color=alt.Color("kind:N", scale=alt.Scale(domain=["Deposits", "Withdrawals", "Transfers"], range=[GREEN, ROSE, INDIGO])),
                        tooltip=["day", "kind", alt.Tooltip("amount:Q", format=",.2f")]).properties(height=280)
                    st.altair_chart(style(bars), use_container_width=True)
            with c2:
                st.markdown("#### Account mix")
                mix = pd.DataFrame({"type": ["Savings", "Current"], "count": [s["savings"], s["current"]]})
                donut = alt.Chart(mix).mark_arc(innerRadius=62, cornerRadius=6).encode(
                    theta="count:Q", color=alt.Color("type:N", scale=alt.Scale(domain=["Savings", "Current"], range=[INDIGO, CYAN])),
                    tooltip=["type", "count"]).properties(height=280)
                st.altair_chart(style(donut), use_container_width=True)

    with t_acc:
        q = st.text_input("Search by name or account number", placeholder="Type to filter…")
        accs = core.list_accounts(q)
        if accs:
            tbl = pd.DataFrame([{"Account no.": a["account_no"], "Name": a["name"], "Type": a["type"], "Status": a["status"],
                                 "Balance (₹)": float(a["balance"]), "Opened": a["opened"], "Mobile": a["contact"]} for a in accs])
            st.dataframe(tbl, hide_index=True, use_container_width=True,
                         column_config={"Balance (₹)": st.column_config.NumberColumn(format="₹%.2f")})
            st.download_button("Export accounts (CSV)", tbl.to_csv(index=False), "accounts.csv", "text/csv")
        else:
            ui('<div class="card empty">No accounts match.</div>')

    with t_open:
        with st.form("open_acc"):
            st.markdown("#### New customer account")
            a, b = st.columns(2)
            name = a.text_input("Full name")
            dob = b.date_input("Date of birth", value=date(2000, 1, 1), min_value=date(1900, 1, 1), max_value=date.today())
            phone = a.text_input("Mobile (10 digits)", max_chars=10)
            email = b.text_input("Email")
            typ = a.radio("Account type", ["Savings", "Current"], horizontal=True)
            opening = b.number_input("Opening deposit (₹)", min_value=0.0, max_value=float(core.MAX_PER_TXN), step=500.0, value=500.0, format="%.2f",
                                     help=f"Savings requires at least {inr(core.MIN_BAL['Savings'])}")
            p1 = a.text_input("Set PIN (4 digits)", type="password", max_chars=4)
            p2 = b.text_input("Confirm PIN", type="password", max_chars=4)
            go = st.form_submit_button("Open account", type="primary")
        if go:
            try:
                acc = core.open_account(name, dob, phone.strip(), email.strip(), typ, opening, p1, p2)
                ui(f"""<div class="receipt"><h4>✓ Account opened</h4>
                <div class="rrow"><span>Account holder</span><span>{H.escape(acc['name'])}</span></div>
                <div class="rrow"><span>Account number</span><span class="mono">{fmt_no(acc['account_no'])}</span></div>
                <div class="rrow"><span>Type</span><span>{acc['type']}</span></div>
                <div class="rrow"><span>Opening balance</span><span><b>{inr(acc['balance'])}</b></span></div></div>""")
            except BankError as e:
                st.error(str(e))

    with t_man:
        accs = core.list_accounts()
        if not accs:
            ui('<div class="card empty">No accounts to manage yet.</div>')
        else:
            labels = {f"{a['name']}  ·  {a['account_no']}": a["account_no"] for a in accs}
            pick = st.selectbox("Select account", list(labels))
            acc = core.get_account(labels[pick])
            pill = '<span class="pill ok">Active</span>' if acc["status"] == "Active" else '<span class="pill bad">Frozen</span>'
            ui(f"""<div class="card"><div style="display:flex;justify-content:space-between;align-items:center">
            <div><div style="font-size:1.2rem;font-weight:700">{H.escape(acc['name'])}</div>
            <div class="mono" style="color:var(--muted)">{fmt_no(acc['account_no'])}</div></div>{pill}</div>
            <div style="margin-top:1rem" class="rrow"><span>Type</span><span>{acc['type']}</span></div>
            <div class="rrow"><span>Balance</span><span><b>{inr(acc['balance'])}</b></span></div>
            <div class="rrow"><span>Mobile / Email</span><span>{H.escape(acc['contact'])} · {H.escape(acc['email'])}</span></div>
            <div class="rrow"><span>Opened</span><span>{acc['opened']}</span></div></div>""")
            st.write("")
            frozen = acc["status"] != "Active"
            if st.button("Unfreeze account" if frozen else "Freeze account", type="primary"):
                core.set_status(acc["account_no"], "Active" if frozen else "Frozen")
                st.rerun()
            with st.expander("Recent transactions"):
                if acc["history"]:
                    ui(txn_rows(acc["history"], 15))
                else:
                    st.caption("No transactions yet.")
            with st.expander("Danger zone · close account"):
                st.warning(f"Closing is permanent. Remaining balance to pay out: {inr(acc['balance'])}")
                typed = st.text_input("Type the account number to confirm", key=f"close_{acc['account_no']}")
                if st.button("Close account permanently"):
                    if typed.strip() == acc["account_no"]:
                        core.close_account(acc["account_no"])
                        st.rerun()
                    else:
                        st.error("Account number does not match.")


# ───────────────────────────── router ─────────────────────────────
role = st.session_state.get("role")
if role == "customer":
    customer_view()
elif role == "staff":
    staff_view()
else:
    login_view()
