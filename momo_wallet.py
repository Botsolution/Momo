"""
MoMo Wallet - Lab 3 (Python, Level 200)
Name: Nana Kwame Boateng | Index No: 2526405118
"""

import json
import math
import tkinter as tk
from datetime import datetime
from tkinter import messagebox

DATA_FILE = "momo_data.json"
MERCHANT_FEE_RATE = 0.01     # merchants pay 1% on money going out


# ═══════════════════════════════════════════════════════════════
# Part 1: Custom exception
# ═══════════════════════════════════════════════════════════════

class InsufficientFundsError(Exception):
    """Raised when an account does not have enough money."""
    pass


# ═══════════════════════════════════════════════════════════════
# Part 2: Model classes
# ═══════════════════════════════════════════════════════════════

class Transaction:
    """One line in an account's history."""

    def __init__(self, kind, amount, fee, balance_after, note="", time=None):
        self.kind = kind
        self.amount = amount
        self.fee = fee
        self.balance_after = balance_after
        self.note = note
        self.time = time or datetime.now().strftime("%d %b %H:%M")

    def to_dict(self):
        return {"kind": self.kind, "amount": self.amount, "fee": self.fee,
                "balance_after": self.balance_after, "note": self.note, "time": self.time}

    def __str__(self):
        return f"{self.time}  {self.kind:<8} GH₵{self.amount:>8.2f}  bal GH₵{self.balance_after:.2f}"


class Account:
    """A personal mobile money account."""

    def __init__(self, name, phone, balance=0.0):
        self.name = name
        self.phone = phone
        self.balance = balance
        self.history = []

    def fee_for(self, amount):
        """Personal accounts pay no fee."""
        return 0.0

    def account_type(self):
        return "Personal"

    def _check_amount(self, amount):
        if amount <= 0:
            raise ValueError("Amount must be more than zero")

    def deposit(self, amount, kind="Deposit", note=""):
        self._check_amount(amount)
        self.balance = round(self.balance + amount, 2)
        self.history.append(Transaction(kind, amount, 0.0, self.balance, note))

    def withdraw(self, amount, kind="Withdraw", note=""):
        self._check_amount(amount)
        fee = self.fee_for(amount)
        total = round(amount + fee, 2)
        if total > self.balance:
            raise InsufficientFundsError(
                f"You need GH₵{total:.2f} but your balance is GH₵{self.balance:.2f}")
        self.balance = round(self.balance - total, 2)
        self.history.append(Transaction(kind, amount, fee, self.balance, note))

    def transfer_to(self, other, amount):
        if other is self:
            raise ValueError("You cannot send money to yourself")
        self.withdraw(amount, kind="Sent", note=f"to {other.name}")
        other.deposit(amount, kind="Received", note=f"from {self.name}")

    def to_dict(self):
        return {"type": "personal", "name": self.name, "phone": self.phone,
                "balance": self.balance,
                "history": [t.to_dict() for t in self.history]}

    def __str__(self):
        return f"{self.name} ({self.phone}) - GH₵{self.balance:.2f}"


class MerchantAccount(Account):
    """A business account: same as Account, but pays a fee on money going out."""

    def __init__(self, name, phone, business, balance=0.0):
        super().__init__(name, phone, balance)
        self.business = business

    def fee_for(self, amount):
        return round(amount * MERCHANT_FEE_RATE, 2)

    def account_type(self):
        return "Merchant"

    def to_dict(self):
        data = super().to_dict()
        data["type"] = "merchant"
        data["business"] = self.business
        return data

    def __str__(self):
        return f"{self.business} [Merchant] ({self.phone}) - GH₵{self.balance:.2f}"


# ═══════════════════════════════════════════════════════════════
# Part 3: Saving and loading
# ═══════════════════════════════════════════════════════════════

def account_from_dict(data):
    """Build the right kind of account from saved data."""
    if data["type"] == "merchant":
        account = MerchantAccount(data["name"], data["phone"], data["business"], data["balance"])
    else:
        account = Account(data["name"], data["phone"], data["balance"])
    account.history = [Transaction(**t) for t in data["history"]]
    return account


def save_accounts(accounts):
    with open(DATA_FILE, "w") as file:
        json.dump([a.to_dict() for a in accounts.values()], file, indent=2)


def load_accounts():
    """Return a dictionary {phone: account}. Makes 3 demo accounts on the first run."""
    try:
        with open(DATA_FILE, "r") as file:
            data = json.load(file)
        accounts = [account_from_dict(d) for d in data]
    except (FileNotFoundError, json.JSONDecodeError):
        accounts = [
            Account("Ama Mensah", "0241112222", 500.0),
            Account("Kofi Boateng", "0553334444", 200.0),
            MerchantAccount("Akosua Darko", "0205556666", "Auntie Akos Chop Bar", 1000.0),
        ]
    return {a.phone: a for a in accounts}


# ═══════════════════════════════════════════════════════════════
# Part 4: Theme & Canvas drawing helpers
# ═══════════════════════════════════════════════════════════════

class C:
    BG         = "#0D0E14"    # deep obsidian background
    SURFACE    = "#161822"    # card & container surface
    SURFACE_HI = "#1E2130"    # hover / elevated surface
    BORDER     = "#26293B"    # subtle hairline border
    ACCENT     = "#FFCC00"    # MoMo gold
    ACCENT_HI  = "#FFD93D"    # lighter gold on hover
    GRAD_1     = "#FFD000"    # card gradient top-left
    GRAD_2     = "#FF8800"    # card gradient bottom-right
    GREEN      = "#22C55E"    # deposit / success
    GREEN_BG   = "#132A1E"    # soft green badge fill
    RED        = "#EF4444"    # withdraw / error
    RED_BG     = "#2C161B"    # soft red badge fill
    BLUE       = "#38BDF8"    # received
    BLUE_BG    = "#132433"    # soft blue badge fill
    PURPLE     = "#A855F7"    # sent
    PURPLE_BG  = "#231733"    # soft purple badge fill
    TEXT       = "#F3F4F6"    # primary text
    TEXT_MUTED = "#9CA3AF"    # secondary text
    TEXT_DIM   = "#6B7280"    # subtle labels
    INPUT_BG   = "#0F111A"    # input field background


WIN_W = 540
WIN_H = 770
PAD_X = 30
CONTENT_W = WIN_W - (PAD_X * 2)  # 480px unified grid


def rounded_rect_points(x1, y1, x2, y2, r):
    """Return polygon points for a crisp rounded rectangle."""
    return [
        x1 + r, y1,  x2 - r, y1,
        x2, y1,      x2, y1 + r,
        x2, y2 - r,  x2, y2,
        x2 - r, y2,  x1 + r, y2,
        x1, y2,      x1, y2 - r,
        x1, y1 + r,  x1, y1,
    ]


def draw_rounded_rect(canvas, x1, y1, x2, y2, radius=16, **kwargs):
    return canvas.create_polygon(
        rounded_rect_points(x1, y1, x2, y2, radius),
        smooth=True, **kwargs
    )


def draw_rounded_gradient(canvas, x1, y1, x2, y2, radius, color1, color2):
    """Draw a vertical gradient clipped cleanly to a rounded rectangle."""
    r1, g1, b1 = int(color1[1:3], 16), int(color1[3:5], 16), int(color1[5:7], 16)
    r2, g2, b2 = int(color2[1:3], 16), int(color2[3:5], 16), int(color2[5:7], 16)
    w = int(x2 - x1)
    h = int(y2 - y1)

    for dy in range(h):
        t = dy / max(h - 1, 1)
        r = int(r1 + (r2 - r1) * t)
        g = int(g1 + (g2 - g1) * t)
        b = int(b1 + (b2 - b1) * t)
        color = f"#{r:02x}{g:02x}{b:02x}"

        # Clip horizontal span at top and bottom corners
        inset = 0
        if dy < radius:
            cy = radius - dy
            inset = radius - math.sqrt(max(0.0, radius * radius - cy * cy))
        elif dy > h - 1 - radius:
            cy = dy - (h - 1 - radius)
            inset = radius - math.sqrt(max(0.0, radius * radius - cy * cy))

        lx = x1 + inset
        rx = x2 - inset
        if rx > lx:
            canvas.create_line(lx, y1 + dy, rx, y1 + dy, fill=color)


# ═══════════════════════════════════════════════════════════════
# Part 5: Custom UI widgets
# ═══════════════════════════════════════════════════════════════

class PillButton(tk.Canvas):
    """Clean, flat rounded button with hover and press feedback."""

    def __init__(self, parent, text="", command=None, width=140, height=40,
                 bg_color=C.ACCENT, fg_color="#000000", hover_color=C.ACCENT_HI,
                 border_color=None, parent_bg=C.SURFACE, font_size=10, radius=12):
        super().__init__(parent, width=width, height=height,
                         bg=parent_bg, bd=0, highlightthickness=0, cursor="hand2")
        self._text = text
        self._command = command
        self._btn_w, self._btn_h = width, height
        self._bg = bg_color
        self._fg = fg_color
        self._hover = hover_color
        self._border = border_color or ""
        self._radius = radius
        self._font = ("Segoe UI Semibold", font_size)
        self._current_bg = bg_color
        self._pressed = False
        self._draw()

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)

    def _draw(self):
        self.delete("all")
        draw_rounded_rect(
            self, 1, 1, self._btn_w - 1, self._btn_h - 1,
            radius=self._radius,
            fill=self._current_bg,
            outline=self._border,
            width=1 if self._border else 0
        )
        self.create_text(
            self._btn_w // 2, self._btn_h // 2,
            text=self._text, fill=self._fg, font=self._font
        )

    def _on_enter(self, _):
        self._current_bg = self._hover
        self._draw()

    def _on_leave(self, _):
        self._current_bg = self._bg
        self._draw()

    def _on_press(self, _):
        self._pressed = True

    def _on_release(self, _):
        if self._pressed and self._command:
            self._command()
        self._pressed = False


class CleanEntry(tk.Frame):
    """Minimal dark input field with subtle focus border and placeholder."""

    def __init__(self, parent, label="", placeholder="", width=18):
        super().__init__(parent, bg=C.SURFACE)
        self._placeholder = placeholder

        if label:
            tk.Label(self, text=label, bg=C.SURFACE, fg=C.TEXT_MUTED,
                     font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 4))

        self._border = tk.Frame(self, bg=C.BORDER, padx=1, pady=1)
        self._border.pack(fill="x")

        inner = tk.Frame(self._border, bg=C.INPUT_BG, padx=10, pady=7)
        inner.pack(fill="x")

        self.entry = tk.Entry(
            inner, width=width,
            bg=C.INPUT_BG, fg=C.TEXT_DIM,
            insertbackground=C.ACCENT,
            font=("Segoe UI", 11),
            bd=0, relief="flat"
        )
        self.entry.pack(fill="x")
        self.entry.insert(0, placeholder)

        self.entry.bind("<FocusIn>", self._focus_in)
        self.entry.bind("<FocusOut>", self._focus_out)

    def _focus_in(self, _):
        self._border.config(bg=C.ACCENT)
        if self.entry.get() == self._placeholder:
            self.entry.delete(0, "end")
            self.entry.config(fg=C.TEXT)

    def _focus_out(self, _):
        self._border.config(bg=C.BORDER)
        if not self.entry.get():
            self.entry.insert(0, self._placeholder)
            self.entry.config(fg=C.TEXT_DIM)

    def get(self):
        val = self.entry.get()
        return "" if val == self._placeholder else val

    def set(self, value):
        self.entry.delete(0, "end")
        self.entry.insert(0, value)
        self.entry.config(fg=C.TEXT)

    def clear(self):
        self.entry.delete(0, "end")
        self.entry.insert(0, self._placeholder)
        self.entry.config(fg=C.TEXT_DIM)


class TransactionRow(tk.Canvas):
    """Clean, evenly spaced transaction row."""

    STYLE = {
        "Deposit":  ("↓", C.GREEN,  C.GREEN_BG),
        "Withdraw": ("↑", C.RED,    C.RED_BG),
        "Sent":     ("→", C.PURPLE, C.PURPLE_BG),
        "Received": ("←", C.BLUE,   C.BLUE_BG),
    }

    def __init__(self, parent, txn, width=462):
        h = 58
        super().__init__(parent, width=width, height=h,
                         bg=C.SURFACE, bd=0, highlightthickness=0)
        icon, fg, badge_bg = self.STYLE.get(txn.kind, ("•", C.TEXT, C.SURFACE_HI))

        # Soft-tinted icon circle
        cx, cy = 28, h // 2
        self.create_oval(cx - 16, cy - 16, cx + 16, cy + 16, fill=badge_bg, outline="")
        self.create_text(cx, cy, text=icon, fill=fg, font=("Segoe UI Bold", 12))

        # Left text: kind + note
        self.create_text(56, 11, anchor="nw", text=txn.kind,
                         fill=C.TEXT, font=("Segoe UI Semibold", 10))
        note_text = txn.note if txn.note else "Cash transaction"
        self.create_text(56, 32, anchor="nw", text=note_text,
                         fill=C.TEXT_DIM, font=("Segoe UI", 9))

        # Right text: signed amount + time/balance
        sign = "+" if txn.kind in ("Deposit", "Received") else "−"
        amt_text = f"{sign} GH₵{txn.amount:,.2f}"
        self.create_text(width - 14, 11, anchor="ne", text=amt_text,
                         fill=fg, font=("Segoe UI Semibold", 11))

        meta = f"{txn.time}  ·  bal GH₵{txn.balance_after:,.2f}"
        if txn.fee > 0:
            meta = f"fee GH₵{txn.fee:.2f}  ·  {meta}"
        self.create_text(width - 14, 33, anchor="ne", text=meta,
                         fill=C.TEXT_DIM, font=("Segoe UI", 8))

        # Bottom hairline separator
        self.create_line(56, h - 1, width - 14, h - 1, fill=C.BORDER)

        self.bind("<Enter>", lambda _: self.config(bg=C.SURFACE_HI))
        self.bind("<Leave>", lambda _: self.config(bg=C.SURFACE))


class AccountDropdown(tk.Frame):
    """Sleek dark custom dropdown menu for switching accounts."""

    def __init__(self, parent, accounts, phones, on_select, width=CONTENT_W):
        super().__init__(parent, bg=C.BORDER, padx=1, pady=1, width=width, height=44)
        self.pack_propagate(False)
        self._accounts = accounts
        self._phones = phones
        self._on_select = on_select
        self._width = width
        self._selected_idx = 0
        self._popup = None

        self._trigger = tk.Frame(self, bg=C.SURFACE, padx=14, cursor="hand2")
        self._trigger.pack(fill="both", expand=True)

        self._dot = tk.Label(self._trigger, text="●", bg=C.SURFACE, fg=C.ACCENT,
                             font=("Segoe UI", 9), cursor="hand2")
        self._dot.pack(side="left", padx=(0, 8))

        self._label = tk.Label(self._trigger, text="", bg=C.SURFACE, fg=C.TEXT,
                               font=("Segoe UI Semibold", 10), cursor="hand2")
        self._label.pack(side="left")

        self._chevron = tk.Label(self._trigger, text="▾", bg=C.SURFACE, fg=C.TEXT_MUTED,
                                 font=("Segoe UI", 11), cursor="hand2")
        self._chevron.pack(side="right")

        self._type_lbl = tk.Label(self._trigger, text="", bg=C.SURFACE, fg=C.TEXT_DIM,
                                  font=("Segoe UI", 9), cursor="hand2")
        self._type_lbl.pack(side="right", padx=(0, 10))

        for widget in (self._trigger, self._dot, self._label, self._type_lbl, self._chevron):
            widget.bind("<Button-1>", lambda _: self.toggle())
            widget.bind("<Enter>", lambda _: self._set_hover(True))
            widget.bind("<Leave>", lambda _: self._set_hover(False))

        self.refresh_label()

    def _set_hover(self, hovering):
        if self._popup is not None:
            return
        bg = C.SURFACE_HI if hovering else C.SURFACE
        self.config(bg=C.ACCENT if hovering else C.BORDER)
        for w in (self._trigger, self._dot, self._label, self._type_lbl, self._chevron):
            w.config(bg=bg)

    def set_selected(self, idx):
        self._selected_idx = idx
        self.refresh_label()

    def refresh_label(self):
        acc = self._accounts[self._phones[self._selected_idx]]
        title = acc.business if isinstance(acc, MerchantAccount) else acc.name
        self._label.config(text=f"{title}  ·  {acc.phone}")
        self._type_lbl.config(text=acc.account_type())

    def toggle(self):
        if self._popup is not None:
            self.close()
        else:
            self.open()

    def open(self):
        if self._popup is not None:
            return
        self.config(bg=C.ACCENT)
        self._chevron.config(text="▴", fg=C.ACCENT)

        popup = tk.Toplevel(self)
        popup.overrideredirect(True)
        popup.configure(bg=C.ACCENT, padx=1, pady=1)
        x = self.winfo_rootx()
        y = self.winfo_rooty() + self.winfo_height() + 4
        popup.geometry(f"{self._width}x{len(self._phones) * 42 + 2}+{x}+{y}")

        box = tk.Frame(popup, bg=C.SURFACE)
        box.pack(fill="both", expand=True)

        for i, phone in enumerate(self._phones):
            acc = self._accounts[phone]
            is_active = (i == self._selected_idx)
            row_bg = C.SURFACE_HI if is_active else C.SURFACE

            row = tk.Frame(box, bg=row_bg, height=42, padx=14, cursor="hand2")
            row.pack(fill="x")
            row.pack_propagate(False)

            mark = tk.Label(row, text="✓" if is_active else " ", bg=row_bg,
                            fg=C.ACCENT, font=("Segoe UI Bold", 10), width=2, cursor="hand2")
            mark.pack(side="left")

            name = acc.business if isinstance(acc, MerchantAccount) else acc.name
            lbl = tk.Label(row, text=f"{name}  ({acc.phone})", bg=row_bg,
                           fg=C.TEXT if is_active else C.TEXT_MUTED,
                           font=("Segoe UI Semibold" if is_active else "Segoe UI", 10),
                           cursor="hand2")
            lbl.pack(side="left", padx=(4, 0))

            bal = tk.Label(row, text=f"GH₵{acc.balance:,.2f}", bg=row_bg,
                           fg=C.ACCENT if is_active else C.TEXT_DIM,
                           font=("Segoe UI Semibold", 9), cursor="hand2")
            bal.pack(side="right")

            def on_enter(_, r=row, ws=(mark, lbl, bal)):
                r.config(bg=C.SURFACE_HI)
                for w in ws:
                    w.config(bg=C.SURFACE_HI)

            def on_leave(_, r=row, ws=(mark, lbl, bal), bg=row_bg):
                r.config(bg=bg)
                for w in ws:
                    w.config(bg=bg)

            for w in (row, mark, lbl, bal):
                w.bind("<Button-1>", lambda _, idx=i: self._choose(idx))
                w.bind("<Enter>", on_enter)
                w.bind("<Leave>", on_leave)

        popup.bind("<FocusOut>", lambda _: self.after(50, self.close))
        popup.bind("<Escape>", lambda _: self.close())
        popup.focus_force()
        self._popup = popup

    def _choose(self, idx):
        self.close()
        self._on_select(idx)

    def close(self):
        if self._popup is not None:
            self._popup.destroy()
            self._popup = None
        self._chevron.config(text="▾", fg=C.TEXT_MUTED)
        self._set_hover(False)


# ═══════════════════════════════════════════════════════════════
# Part 6: The app (GUI)
# ═══════════════════════════════════════════════════════════════

class MoMoApp:
    """Clean, grid-aligned MoMo Wallet GUI."""

    def __init__(self, root):
        self.root = root
        self.accounts = load_accounts()
        self.current = None
        self.phones = list(self.accounts.keys())
        self._toast_job = None

        # ── 1. Top Header (480px aligned) ──
        header = tk.Canvas(root, width=CONTENT_W, height=44, bg=C.BG,
                           bd=0, highlightthickness=0)
        header.pack(padx=PAD_X, pady=(18, 12))

        # Logo badge + title (single clean line, no overlap)
        draw_rounded_rect(header, 0, 6, 32, 38, radius=9, fill=C.ACCENT, outline="")
        header.create_text(16, 22, text="M", fill="#000000", font=("Segoe UI Black", 13))
        header.create_text(44, 22, anchor="w", text="MoMo Wallet",
                           fill=C.TEXT, font=("Segoe UI Bold", 15))

        # Live time + status pill on right
        self._clock_id = header.create_text(
            CONTENT_W, 22, anchor="e", text="",
            fill=C.TEXT_DIM, font=("Segoe UI", 9)
        )
        self._header = header

        # ── 2. Account Switcher Dropdown (480px) ──
        self.account_dropdown = AccountDropdown(
            root, self.accounts, self.phones, self._select_account, width=CONTENT_W
        )
        self.account_dropdown.pack(padx=PAD_X, pady=(0, 14))

        # ── 3. Balance Card (480x158) ──
        self.card = tk.Canvas(root, width=CONTENT_W, height=158,
                              bg=C.BG, bd=0, highlightthickness=0)
        self.card.pack(padx=PAD_X, pady=(0, 14))

        # ── 4. Action Panel (480px unified surface) ──
        action_outer = tk.Frame(root, bg=C.BORDER, padx=1, pady=1)
        action_outer.pack(padx=PAD_X, pady=(0, 16), fill="x")

        action_box = tk.Frame(action_outer, bg=C.SURFACE, padx=16, pady=14)
        action_box.pack(fill="x")

        # Input row: Amount & Recipient side-by-side (equal width)
        inputs = tk.Frame(action_box, bg=C.SURFACE)
        inputs.pack(fill="x")
        inputs.columnconfigure(0, weight=1, uniform="col")
        inputs.columnconfigure(1, weight=1, uniform="col")

        self.amount_entry = CleanEntry(inputs, label="Amount (GH₵)", placeholder="0.00")
        self.amount_entry.grid(row=0, column=0, sticky="ew", padx=(0, 6))

        self.phone_entry = CleanEntry(inputs, label="Recipient Phone", placeholder="024XXXXXXX")
        self.phone_entry.grid(row=0, column=1, sticky="ew", padx=(6, 0))

        # Quick-fill contact chips (other accounts)
        self._contacts_row = tk.Frame(action_box, bg=C.SURFACE)
        self._contacts_row.pack(fill="x", pady=(8, 12))

        # Action buttons row (446px internal width -> 3 * 140 + 2 * 13 = 446px)
        btn_row = tk.Frame(action_box, bg=C.SURFACE)
        btn_row.pack(fill="x")

        PillButton(
            btn_row, text="↓  Deposit", command=self.on_deposit,
            width=140, height=40,
            bg_color=C.GREEN_BG, fg_color=C.GREEN,
            hover_color="#1A3A28", border_color=C.GREEN,
            parent_bg=C.SURFACE
        ).pack(side="left", padx=(0, 13))

        PillButton(
            btn_row, text="↑  Withdraw", command=self.on_withdraw,
            width=140, height=40,
            bg_color=C.RED_BG, fg_color=C.RED,
            hover_color="#3E1D24", border_color=C.RED,
            parent_bg=C.SURFACE
        ).pack(side="left", padx=(0, 13))

        PillButton(
            btn_row, text="→  Send", command=self.on_send,
            width=140, height=40,
            bg_color=C.ACCENT, fg_color="#000000",
            hover_color=C.ACCENT_HI,
            parent_bg=C.SURFACE
        ).pack(side="left")

        # ── 5. Transaction History Header ──
        hist_top = tk.Frame(root, bg=C.BG)
        hist_top.pack(fill="x", padx=PAD_X, pady=(0, 8))

        tk.Label(hist_top, text="Recent Activity", bg=C.BG, fg=C.TEXT,
                 font=("Segoe UI Semibold", 11)).pack(side="left")
        self._status_toast = tk.Label(hist_top, text="", bg=C.BG, fg=C.GREEN,
                                      font=("Segoe UI Semibold", 9))
        self._status_toast.pack(side="left", padx=(12, 0))
        self._txn_count_label = tk.Label(hist_top, text="", bg=C.BG,
                                         fg=C.TEXT_DIM, font=("Segoe UI", 9))
        self._txn_count_label.pack(side="right")

        # ── 6. Scrollable Transaction List ──
        list_border = tk.Frame(root, bg=C.BORDER, padx=1, pady=1)
        list_border.pack(fill="both", expand=True, padx=PAD_X, pady=(0, 20))

        list_container = tk.Frame(list_border, bg=C.SURFACE)
        list_container.pack(fill="both", expand=True)

        self._txn_canvas = tk.Canvas(list_container, bg=C.SURFACE,
                                     bd=0, highlightthickness=0)
        self._txn_scrollbar = tk.Scrollbar(
            list_container, orient="vertical",
            command=self._txn_canvas.yview,
            troughcolor=C.SURFACE, bg=C.BORDER,
            activebackground=C.ACCENT, width=6, bd=0
        )
        self._txn_inner = tk.Frame(self._txn_canvas, bg=C.SURFACE)
        self._txn_inner.bind(
            "<Configure>",
            lambda _: self._txn_canvas.configure(scrollregion=self._txn_canvas.bbox("all"))
        )
        self._txn_canvas.create_window((0, 0), window=self._txn_inner, anchor="nw")
        self._txn_canvas.configure(yscrollcommand=self._txn_scrollbar.set)

        self._txn_scrollbar.pack(side="right", fill="y")
        self._txn_canvas.pack(side="left", fill="both", expand=True)

        self._txn_canvas.bind(
            "<Enter>",
            lambda _: self._txn_canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        )
        self._txn_canvas.bind(
            "<Leave>",
            lambda _: self._txn_canvas.unbind_all("<MouseWheel>")
        )

        # ── Initialize ──
        self._select_account(0)
        self._tick_clock()

    # ──────────────────────────────────────────────────────────
    # Account selection & quick contacts
    # ──────────────────────────────────────────────────────────

    def _select_account(self, idx):
        self.current = self.accounts[self.phones[idx]]
        self.account_dropdown.set_selected(idx)
        self._rebuild_contact_chips()
        self.refresh()

    def _rebuild_contact_chips(self):
        for w in self._contacts_row.winfo_children():
            w.destroy()

        tk.Label(self._contacts_row, text="Quick fill:", bg=C.SURFACE,
                 fg=C.TEXT_DIM, font=("Segoe UI", 8)).pack(side="left", padx=(0, 6))

        for phone, acc in self.accounts.items():
            if acc is self.current:
                continue
            short = acc.name.split()[0]
            chip = tk.Label(
                self._contacts_row,
                text=f"{short} · {phone}",
                bg=C.INPUT_BG, fg=C.TEXT_MUTED,
                font=("Segoe UI", 8),
                padx=8, pady=2, cursor="hand2"
            )
            chip.pack(side="left", padx=(0, 6))
            chip.bind("<Button-1>", lambda _, p=phone: self.phone_entry.set(p))
            chip.bind("<Enter>", lambda _, c=chip: c.config(fg=C.ACCENT, bg=C.SURFACE_HI))
            chip.bind("<Leave>", lambda _, c=chip: c.config(fg=C.TEXT_MUTED, bg=C.INPUT_BG))

    # ──────────────────────────────────────────────────────────
    # Balance card
    # ──────────────────────────────────────────────────────────

    def _draw_card(self):
        c = self.card
        c.delete("all")
        w, h, r = CONTENT_W, 158, 18

        # True clipped rounded gradient
        draw_rounded_gradient(c, 0, 0, w, h, r, C.GRAD_1, C.GRAD_2)

        # Subtle geometric arcs inside card
        c.create_oval(w - 130, -40, w + 40, 130, fill="", outline="#FFE066", width=1)
        c.create_oval(w - 75, 50, w + 75, 200, fill="", outline="#FFE066", width=1)

        acc = self.current
        # Top row: account type pill + formatted phone
        atype = acc.account_type().upper()
        if isinstance(acc, MerchantAccount):
            atype += " · 1% FEE"

        pill_w = 135 if isinstance(acc, MerchantAccount) else 88
        draw_rounded_rect(c, 22, 18, 22 + pill_w, 40, radius=10, fill="#161822", outline="")
        c.create_text(22 + pill_w // 2, 29, text=atype,
                      fill=C.ACCENT, font=("Segoe UI Bold", 8))

        formatted_phone = f"{acc.phone[:3]} {acc.phone[3:6]} {acc.phone[6:]}"
        c.create_text(w - 22, 29, anchor="e", text=formatted_phone,
                      fill="#1F1F1F", font=("Segoe UI Semibold", 10))

        # Middle: holder name (and business if merchant)
        title_name = acc.business if isinstance(acc, MerchantAccount) else acc.name
        c.create_text(22, 66, anchor="w", text=title_name,
                      fill="#0D0E14", font=("Segoe UI Bold", 14))
        if isinstance(acc, MerchantAccount):
            c.create_text(22, 86, anchor="w", text=f"Owner: {acc.name}",
                          fill="#2B2B2B", font=("Segoe UI", 9))

        # Bottom: balance + label
        c.create_text(22, 126, anchor="w", text=f"GH₵ {acc.balance:,.2f}",
                      fill="#0D0E14", font=("Segoe UI Black", 25))
        c.create_text(w - 22, 134, anchor="se", text="Available Balance",
                      fill="#2B2B2B", font=("Segoe UI Semibold", 9))

    # ──────────────────────────────────────────────────────────
    # Transaction list
    # ──────────────────────────────────────────────────────────

    def _draw_transactions(self):
        for w in self._txn_inner.winfo_children():
            w.destroy()

        history = list(reversed(self.current.history))
        self._txn_count_label.config(text=f"{len(history)} total")

        if not history:
            tk.Label(self._txn_inner, text="No transactions yet",
                     bg=C.SURFACE, fg=C.TEXT_DIM,
                     font=("Segoe UI", 10)).pack(pady=48, padx=160)
            return

        for txn in history:
            TransactionRow(self._txn_inner, txn, width=CONTENT_W - 10).pack(fill="x")

        self._txn_canvas.yview_moveto(0)

    # ──────────────────────────────────────────────────────────
    # Helpers
    # ──────────────────────────────────────────────────────────

    def read_amount(self):
        text = self.amount_entry.get().strip()
        try:
            return float(text)
        except ValueError:
            raise ValueError(f"'{text}' is not a valid amount")

    def refresh(self):
        self.account_dropdown.refresh_label()
        self._draw_card()
        self._draw_transactions()
        self.amount_entry.clear()
        self.phone_entry.clear()
        save_accounts(self.accounts)

    def _show_toast(self, msg, color=C.GREEN):
        if self._toast_job:
            self.root.after_cancel(self._toast_job)
        self._status_toast.config(text=msg, fg=color)
        self._toast_job = self.root.after(
            3500, lambda: self._status_toast.config(text="")
        )

    def _on_mousewheel(self, event):
        self._txn_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _tick_clock(self):
        now = datetime.now().strftime("%d %b %Y  ·  %H:%M:%S")
        self._header.itemconfig(self._clock_id, text=now)
        self.root.after(1000, self._tick_clock)

    # ──────────────────────────────────────────────────────────
    # Event handlers
    # ──────────────────────────────────────────────────────────

    def run_safely(self, action, success_msg="Done"):
        try:
            action()
            self.refresh()
            self._show_toast(f"✓ {success_msg}", C.GREEN)
        except InsufficientFundsError as error:
            messagebox.showerror("Insufficient Funds", str(error))
            self._show_toast("✗ Insufficient funds", C.RED)
        except ValueError as error:
            messagebox.showerror("Check Your Input", str(error))
            self._show_toast("✗ Invalid input", C.RED)

    def on_deposit(self):
        self.run_safely(
            lambda: self.current.deposit(self.read_amount()),
            "Deposit complete"
        )

    def on_withdraw(self):
        self.run_safely(
            lambda: self.current.withdraw(self.read_amount()),
            "Withdrawal complete"
        )

    def on_send(self):
        def send():
            phone = self.phone_entry.get().strip()
            if phone not in self.accounts:
                raise ValueError(f"No MoMo account with number {phone}")
            self.current.transfer_to(self.accounts[phone], self.read_amount())
        self.run_safely(send, "Transfer sent")


# ═══════════════════════════════════════════════════════════════
# Part 7: Splash screen & launch
# ═══════════════════════════════════════════════════════════════

def show_splash(root, callback):
    """Show a 2-second animated splash screen, then run callback."""
    splash = tk.Canvas(root, width=WIN_W, height=WIN_H, bg=C.BG,
                       bd=0, highlightthickness=0)
    splash.pack(fill="both", expand=True)

    cx, cy = WIN_W // 2, WIN_H // 2 - 40
    ring_items = []

    def draw_ring(frame):
        for item in ring_items:
            splash.delete(item)
        ring_items.clear()

        for i in range(12):
            angle = math.radians(i * 30 + frame * 6)
            x = cx + 60 * math.cos(angle)
            y = cy + 60 * math.sin(angle)
            size = 4 + 3 * math.sin(math.radians(frame * 10 + i * 30))
            brightness = int(180 + 75 * math.sin(math.radians(frame * 8 + i * 30)))
            color = f"#{brightness:02x}{int(brightness * 0.76):02x}00"
            item = splash.create_oval(x - size, y - size, x + size, y + size,
                                      fill=color, outline="")
            ring_items.append(item)

    splash.create_oval(cx - 40, cy - 40, cx + 40, cy + 40,
                       fill=C.ACCENT, outline="")
    splash.create_text(cx, cy, text="M", fill="#000000",
                       font=("Segoe UI Black", 32))

    splash.create_text(cx, cy + 84, text="MoMo Wallet",
                       fill=C.TEXT, font=("Segoe UI Black", 24))

    loading_text = splash.create_text(cx, cy + 124, text="Loading",
                                      fill=C.TEXT_DIM, font=("Segoe UI", 10))

    frame_count = [0]

    def animate():
        frame_count[0] += 1
        draw_ring(frame_count[0])
        dots = "." * ((frame_count[0] // 5) % 4)
        splash.itemconfig(loading_text, text=f"Loading{dots}")

        if frame_count[0] < 60:
            root.after(33, animate)
        else:
            splash.destroy()
            callback()

    animate()


def main():
    root = tk.Tk()
    root.title("MoMo Wallet")
    root.configure(bg=C.BG)
    root.geometry(f"{WIN_W}x{WIN_H}")
    root.resizable(False, False)

    root.update_idletasks()
    x = (root.winfo_screenwidth() - WIN_W) // 2
    y = (root.winfo_screenheight() - WIN_H) // 2
    root.geometry(f"{WIN_W}x{WIN_H}+{x}+{y}")

    show_splash(root, lambda: MoMoApp(root))
    root.mainloop()


if __name__ == "__main__":
    main()
