#!/usr/bin/env python3
"""Personal finance tracker — terminal UI, CSV persistence."""

from __future__ import annotations

import csv
import re
import sys
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Callable, Optional

# ── config ────────────────────────────────────────────────────────────────────
DATA_FILE = Path("transactions.csv")
DATE_FMT = "%Y-%m-%d"
CURRENCY = "$"

INCOME_CATEGORIES = ["Salary", "Freelance", "Investment", "Rental", "Gift", "Other"]
EXPENSE_CATEGORIES = [
    "Food", "Transport", "Housing", "Utilities", "Healthcare",
    "Entertainment", "Shopping", "Education", "Travel", "Other",
]


# ── ANSI colors ───────────────────────────────────────────────────────────────
def _c(code: str, text: str) -> str:
    return f"\033[{code}m{text}\033[0m"


def green(s: str) -> str:  return _c("32", s)
def red(s: str) -> str:    return _c("31", s)
def yellow(s: str) -> str: return _c("33", s)
def cyan(s: str) -> str:   return _c("36", s)
def bold(s: str) -> str:   return _c("1",  s)
def dim(s: str) -> str:    return _c("2",  s)


def visible_len(s: str) -> int:
    """String length ignoring ANSI escape codes."""
    return len(re.sub(r"\033\[[^m]*m", "", s))


# ── data model ────────────────────────────────────────────────────────────────
@dataclass
class Transaction:
    id: int
    kind: str        # "income" | "expense"
    amount: float
    category: str
    description: str
    date: date

    def to_row(self) -> list[str]:
        return [
            str(self.id), self.kind, f"{self.amount:.2f}",
            self.category, self.description, self.date.strftime(DATE_FMT),
        ]

    @classmethod
    def from_row(cls, row: dict[str, str]) -> Transaction:
        return cls(
            id=int(row["id"]),
            kind=row["kind"],
            amount=float(row["amount"]),
            category=row["category"],
            description=row["description"],
            date=datetime.strptime(row["date"], DATE_FMT).date(),
        )


# ── tracker ───────────────────────────────────────────────────────────────────
class FinanceTracker:
    def __init__(self, data_file: Path = DATA_FILE) -> None:
        self.data_file = data_file
        self.transactions: list[Transaction] = []
        self._next_id = 1
        self._load()

    def _load(self) -> None:
        if not self.data_file.exists():
            return
        with self.data_file.open(newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                t = Transaction.from_row(row)
                self.transactions.append(t)
                self._next_id = max(self._next_id, t.id + 1)

    def _save(self) -> None:
        with self.data_file.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["id", "kind", "amount", "category", "description", "date"])
            for t in self.transactions:
                w.writerow(t.to_row())

    def add(self, kind: str, amount: float, category: str,
            description: str, when: date) -> Transaction:
        t = Transaction(self._next_id, kind, amount, category, description, when)
        self.transactions.append(t)
        self._next_id += 1
        self._save()
        return t

    def all_sorted(self) -> list[Transaction]:
        return sorted(self.transactions, key=lambda t: t.date, reverse=True)

    def by_category(self, category: str) -> list[Transaction]:
        return sorted(
            [t for t in self.transactions if t.category.lower() == category.lower()],
            key=lambda t: t.date, reverse=True,
        )

    def by_date_range(self, start: date, end: date) -> list[Transaction]:
        return sorted(
            [t for t in self.transactions if start <= t.date <= end],
            key=lambda t: t.date, reverse=True,
        )

    def balance(self) -> float:
        return sum(
            t.amount if t.kind == "income" else -t.amount
            for t in self.transactions
        )

    def monthly_summary(self, year: int, month: int) -> dict:
        txns = [t for t in self.transactions
                if t.date.year == year and t.date.month == month]
        income   = sum(t.amount for t in txns if t.kind == "income")
        expenses = sum(t.amount for t in txns if t.kind == "expense")
        by_cat: dict[str, float] = {}
        for t in txns:
            by_cat[t.category] = by_cat.get(t.category, 0.0) + t.amount
        return {
            "income": income, "expenses": expenses,
            "net": income - expenses,
            "by_category": by_cat, "transactions": txns,
        }


# ── display helpers ───────────────────────────────────────────────────────────
def clear() -> None:
    sys.stdout.write("\033[2J\033[H")
    sys.stdout.flush()


def banner() -> None:
    print(bold(yellow("  ╔═════════════════════════════════════════╗")))
    print(bold(yellow("  ║       Personal Finance Tracker          ║")))
    print(bold(yellow("  ╚═════════════════════════════════════════╝")))
    print()


def pause() -> None:
    input(dim("\n  Press Enter to continue..."))


def prompt(msg: str) -> str:
    return input(cyan(f"  {msg}: ")).strip()


def ask_date(msg: str, default: Optional[date] = None) -> date:
    hint = f" [{default.strftime(DATE_FMT)}]" if default else " [YYYY-MM-DD]"
    while True:
        raw = prompt(f"{msg}{hint}")
        if not raw and default:
            return default
        try:
            return datetime.strptime(raw, DATE_FMT).date()
        except ValueError:
            print(red("  Invalid date — use YYYY-MM-DD."))


def ask_amount() -> float:
    while True:
        raw = prompt("Amount")
        try:
            val = float(raw.replace(",", ""))
            if val <= 0:
                print(red("  Amount must be positive."))
                continue
            return val
        except ValueError:
            print(red("  Enter a valid number (e.g. 125.50)."))


def ask_year_month() -> tuple[int, int]:
    today = date.today()
    raw_y = prompt(f"Year  [{today.year}]")
    raw_m = prompt(f"Month [{today.month}]")
    year  = int(raw_y) if raw_y.isdigit() else today.year
    month = int(raw_m) if raw_m.isdigit() else today.month
    return year, month


def pick_from_list(items: list[str], header: str) -> str:
    print()
    print(bold(f"  {header}:"))
    for i, item in enumerate(items, 1):
        print(f"  {dim(str(i) + '.')} {item}")
    print()
    while True:
        raw = prompt(f"Choose 1–{len(items)}")
        if raw.isdigit() and 1 <= int(raw) <= len(items):
            return items[int(raw) - 1]
        print(red(f"  Enter a number between 1 and {len(items)}."))


def print_table(headers: list[str], rows: list[list[str]]) -> None:
    if not rows:
        print(dim("  (no transactions found)"))
        return
    widths = [visible_len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            if i < len(widths):
                widths[i] = max(widths[i], visible_len(cell))

    sep = "  +" + "+".join("-" * (w + 2) for w in widths) + "+"

    def fmt_row(cells: list[str]) -> str:
        parts = []
        for i, cell in enumerate(cells):
            pad = widths[i] - visible_len(cell)
            parts.append(f" {cell}{' ' * pad} ")
        return "  |" + "|".join(parts) + "|"

    print(sep)
    print(fmt_row([bold(h) for h in headers]))
    print(sep)
    for row in rows:
        print(fmt_row(row))
    print(sep)


def txns_to_rows(txns: list[Transaction]) -> list[list[str]]:
    def fmt_kind(t: Transaction) -> str:
        return green("income") if t.kind == "income" else red("expense")

    def fmt_amt(t: Transaction) -> str:
        s = f"{CURRENCY}{t.amount:,.2f}"
        return green(s) if t.kind == "income" else red(s)

    return [
        [str(t.id), t.date.strftime(DATE_FMT), fmt_kind(t),
         fmt_amt(t), t.category, t.description]
        for t in txns
    ]


# ── actions ───────────────────────────────────────────────────────────────────
def _add_transaction(tracker: FinanceTracker, kind: str) -> None:
    clear()
    banner()
    print(bold(f"  Add {kind.capitalize()}\n"))
    cats = INCOME_CATEGORIES if kind == "income" else EXPENSE_CATEGORIES
    category    = pick_from_list(cats, "Category")
    print()
    amount      = ask_amount()
    description = prompt("Description (optional)") or "—"
    when        = ask_date("Date", default=date.today())

    tracker.add(kind, amount, category, description, when)

    color = green if kind == "income" else red
    print()
    print(color(f"  Saved: {CURRENCY}{amount:,.2f} {kind} / {category} on {when}"))
    pause()


def action_add_income(tracker: FinanceTracker) -> None:
    _add_transaction(tracker, "income")


def action_add_expense(tracker: FinanceTracker) -> None:
    _add_transaction(tracker, "expense")


def action_view_all(tracker: FinanceTracker) -> None:
    clear()
    banner()
    print(bold("  All Transactions\n"))
    txns = tracker.all_sorted()
    print_table(["#", "Date", "Type", "Amount", "Category", "Description"],
                txns_to_rows(txns))
    bal   = tracker.balance()
    sign  = "+" if bal >= 0 else ""
    color = green if bal >= 0 else red
    print(f"\n  Current Balance: {color(bold(f'{sign}{CURRENCY}{bal:,.2f}'))}")
    pause()


def action_filter_category(tracker: FinanceTracker) -> None:
    clear()
    banner()
    all_cats = sorted({t.category for t in tracker.transactions})
    if not all_cats:
        print(dim("  No transactions yet."))
        pause()
        return
    category = pick_from_list(all_cats, "Filter by category")
    txns     = tracker.by_category(category)

    clear()
    banner()
    print(bold(f"  Transactions — {category}\n"))
    print_table(["#", "Date", "Type", "Amount", "Category", "Description"],
                txns_to_rows(txns))

    total_in  = sum(t.amount for t in txns if t.kind == "income")
    total_out = sum(t.amount for t in txns if t.kind == "expense")
    print(f"\n  Income: {green(f'{CURRENCY}{total_in:,.2f}')}   "
          f"Expenses: {red(f'{CURRENCY}{total_out:,.2f}')}")
    pause()


def action_filter_date(tracker: FinanceTracker) -> None:
    clear()
    banner()
    print(bold("  Filter by Date Range\n"))
    today = date.today()
    start = ask_date("Start date", default=date(today.year, today.month, 1))
    end   = ask_date("End date",   default=today)

    if start > end:
        print(red("  Start date must be before end date."))
        pause()
        return

    txns = tracker.by_date_range(start, end)
    clear()
    banner()
    print(bold(f"  Transactions  {start}  →  {end}\n"))
    print_table(["#", "Date", "Type", "Amount", "Category", "Description"],
                txns_to_rows(txns))

    total_in  = sum(t.amount for t in txns if t.kind == "income")
    total_out = sum(t.amount for t in txns if t.kind == "expense")
    net   = total_in - total_out
    sign  = "+" if net >= 0 else ""
    color = green if net >= 0 else red
    print(f"\n  Income: {green(f'{CURRENCY}{total_in:,.2f}')}   "
          f"Expenses: {red(f'{CURRENCY}{total_out:,.2f}')}   "
          f"Net: {color(f'{sign}{CURRENCY}{net:,.2f}')}")
    pause()


def action_balance(tracker: FinanceTracker) -> None:
    clear()
    banner()
    total_income  = sum(t.amount for t in tracker.transactions if t.kind == "income")
    total_expense = sum(t.amount for t in tracker.transactions if t.kind == "expense")
    balance = total_income - total_expense
    sign    = "+" if balance >= 0 else ""
    color   = green if balance >= 0 else red

    print(bold("  Balance Overview\n"))
    print(f"  Total Income   : {green(f'{CURRENCY}{total_income:,.2f}')}")
    print(f"  Total Expenses : {red(f'{CURRENCY}{total_expense:,.2f}')}")
    print(f"  {'─' * 32}")
    print(f"  Net Balance    : {color(bold(f'{sign}{CURRENCY}{balance:,.2f}'))}")
    print()
    pause()


def action_monthly(tracker: FinanceTracker) -> None:
    clear()
    banner()
    print(bold("  Monthly Summary Report\n"))
    year, month = ask_year_month()

    if not (1 <= month <= 12):
        print(red("  Invalid month (must be 1–12)."))
        pause()
        return

    s          = tracker.monthly_summary(year, month)
    month_name = date(year, month, 1).strftime("%B %Y")

    clear()
    banner()
    print(bold(f"  {month_name}\n"))

    if not s["transactions"]:
        print(dim("  No transactions for this period."))
        pause()
        return

    net   = s["net"]
    sign  = "+" if net >= 0 else ""
    color = green if net >= 0 else red

    income_str   = green(f"{CURRENCY}{s['income']:,.2f}")
    expenses_str = red(f"{CURRENCY}{s['expenses']:,.2f}")
    net_str      = color(bold(f"{sign}{CURRENCY}{net:,.2f}"))
    print(f"  Income   : {income_str}")
    print(f"  Expenses : {expenses_str}")
    print(f"  {'─' * 30}")
    print(f"  Net      : {net_str}\n")

    print(bold("  Breakdown by Category:\n"))
    cat_rows = [
        [cat, f"{CURRENCY}{amt:,.2f}"]
        for cat, amt in sorted(s["by_category"].items(), key=lambda x: -x[1])
    ]
    print_table(["Category", "Amount"], cat_rows)

    print(bold("\n  Transactions:\n"))
    print_table(
        ["#", "Date", "Type", "Amount", "Category", "Description"],
        txns_to_rows(s["transactions"]),
    )
    pause()


# ── menu ──────────────────────────────────────────────────────────────────────
MenuItem = tuple[str, Callable[[FinanceTracker], None]]

MENU: list[MenuItem] = [
    ("Add income",              action_add_income),
    ("Add expense",             action_add_expense),
    ("View all transactions",   action_view_all),
    ("Filter by category",      action_filter_category),
    ("Filter by date range",    action_filter_date),
    ("Show balance",            action_balance),
    ("Monthly summary report",  action_monthly),
]


def main() -> None:
    tracker = FinanceTracker()

    while True:
        clear()
        banner()

        # quick balance in the header
        bal   = tracker.balance()
        sign  = "+" if bal >= 0 else ""
        color = green if bal >= 0 else red
        count = len(tracker.transactions)
        plural     = "s" if count != 1 else ""
        bal_str    = color(bold(f"{sign}{CURRENCY}{bal:,.2f}"))
        count_str  = dim(f"({count} transaction{plural})")
        print(f"  Balance: {bal_str}  {count_str}\n")

        for i, (label, _) in enumerate(MENU, 1):
            print(f"  {dim(str(i) + '.')} {label}")
        print(f"  {dim('q.')} Quit\n")

        choice = prompt("Select an option")

        if choice.lower() in ("q", "quit", "exit"):
            clear()
            print(bold(green("  Goodbye!")))
            print()
            break

        if choice.isdigit() and 1 <= int(choice) <= len(MENU):
            _, action = MENU[int(choice) - 1]
            action(tracker)
        else:
            print(red(f"  Invalid option — enter 1–{len(MENU)} or q."))
            pause()


if __name__ == "__main__":
    main()
