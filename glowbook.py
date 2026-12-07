"""GlowBook core logic — DAT 230 A7, Latesha Asare (solo).

Kept separate from app.py (the Streamlit UI) so the booking rules can be
tested and explained without running the UI. No real client data is in
this repo: data/bookings.csv is a synthetic SAMPLE dataset, clearly
labelled as such, for the class demo and dashboard.
"""
from __future__ import annotations

import json
import smtplib
from datetime import date, datetime, time, timedelta
from email.message import EmailMessage
from pathlib import Path

import pandas as pd

BASE = Path(__file__).parent
BOOKINGS_CSV = BASE / "data" / "bookings.csv"
PAGE_JSON = BASE / "data" / "booking_page.json"

# --- Services: Latesha's real Styled by Tesha menu first, then the
# general services GlowBook offers for all hairstylists ----------------
DEFAULT_SERVICES = [
    {"service": "Lace Front Install", "duration_min": 180, "price_usd": 120},
    {"service": "Lace Front Reinstall (previously done by me)", "duration_min": 150, "price_usd": 100},
    {"service": "Lace Front Reinstall (not previously done by me)", "duration_min": 180, "price_usd": 130},
    {"service": "Closure Install", "duration_min": 150, "price_usd": 110},
    {"service": "Lace Front Updo", "duration_min": 240, "price_usd": 145},
    {"service": "Lace Front Touch Ups", "duration_min": 45, "price_usd": 60},
    {"service": "Haircut + style", "duration_min": 60, "price_usd": 65},
    {"service": "Silk press", "duration_min": 90, "price_usd": 95},
    {"service": "Color / highlights", "duration_min": 150, "price_usd": 140},
    {"service": "Braids / protective style", "duration_min": 240, "price_usd": 180},
    {"service": "Wash + blowout", "duration_min": 60, "price_usd": 55},
]

# --- Editable booking-page templates -------------------------------------
# A stylist picks one in the Booking page editor — no Etsy template,
# no Canva round-trip. The template only changes the look of the
# client-facing booking page, never the booking rules.
TEMPLATES = {
    "bold-black": {
        "label": "Bold Black — like Styled by Tesha",
        "primary": "#111111", "accent": "#111111", "background": "#FFFFFF",
        "description": "Big bold black-and-white, like your current Canva page.",
    },
    "glam-gold": {
        "label": "Glam Gold — GlowBook luxury",
        "primary": "#2B6042", "accent": "#BD9F44", "background": "#FFF0E4",
        "description": "Deep green, gold and cream — glam, sparkly, luxury.",
    },
    "soft-blush": {
        "label": "Soft Blush",
        "primary": "#B76E79", "accent": "#D9A5A5", "background": "#FFF5F5",
        "description": "Soft blush pink and cream, calm and friendly.",
    },
    "elegant-brown": {
        "label": "Elegant Brown — like FacesByBolu",
        "primary": "#3E2723", "accent": "#6D4C41", "background": "#FDFBF7",
        "layout": "elegant",
        "description": "Warm cream and deep brown, elegant serif headings, "
                       "arched stylist photo and prep-for-your-appointment pills.",
    },
    "pretty-cream": {
        "label": "Pretty Cream — like House Of Pretty",
        "primary": "#111111", "accent": "#111111", "background": "#F5F2EE",
        "layout": "pretty",
        "description": "Soft warm-grey cream, black serif and script headings, "
                       "prep checklist pills and booking-policy cards.",
    },
    "icy-blue": {
        "label": "Icy Blue — like EssiXperience",
        "primary": "#111111", "accent": "#7FB8D9", "background": "#DCEFFA",
        "layout": "icy",
        "description": "Light icy blue, black serif headings, black service pill bar, "
                       "circular stylist photos and four icon policy columns.",
    },
}

DEFAULT_PAGE = {
    "studio_name": "Styled by Tesha",
    "tagline": "Hi, I'm Latesha — home-based hairstylist in Pickerington, Ohio",
    "stylist": "Latesha Asare",
    "welcome": "Book your hair appointment below — lace front installs, reinstalls, updos and touch-ups. "
               "You will get a confirmation text right away.",
    "about": "My name is Latesha, I am a home based hairstylist who loves and specializes in lace front installs! "
             "I'm also a full-time student. "
             "I love creating safe and comfortable environments for my clients, and making sure every client "
             "feels confident and beautiful. I can't wait to welcome you into my chair.",
    "location": "Pickerington, Ohio — appointment address provided after your booking is confirmed.",
    "hours": "Mon - Sat, Sundays closed",
    "contact_email": "bookswithtxsh@outlook.com",
    "instagram": "StyledByTesha",
    "deposit": "$20 non-refundable deposit to $OnlyTxsh on CashApp, applied to your total. "
               "Remaining balance due at the end of your appointment, CashApp or cash only.",
    "policies": "15-minute grace period, then a $15 late fee. Cancel or reschedule at least 24 hours ahead — "
                "late cancellations are 50% of the service price (excluding the deposit). No lace front drop-off — "
                "bring your lace front with you. Reinstalls not previously done by me must be clean, with clear "
                "photos/videos of the lace before booking. Arrive with hair freshly washed and fully "
                "blow-dried. No extra guests unless approved. DM for questions. "
                "Squeeze-ins are $30 extra and same-day bookings are $50 extra.",
    "template": "bold-black",
    "photo_file": "",
    "services": DEFAULT_SERVICES,
    # Book the Look — sample looks so the gallery is visible in the demo.
    # Each look books one real service. A stylist replaces these with her
    # own finished styles (and photos) in the Booking page editor.
    "looks": [
        {"name": "Silky Frontal", "service": "Lace Front Install", "photo_file": ""},
        {"name": "Sleek Updo", "service": "Lace Front Updo", "photo_file": ""},
        {"name": "Bouncy Closure", "service": "Closure Install", "photo_file": ""},
    ],
    # Shop & Watch — the stylist's Amazon storefront and product links,
    # plus prep and aftercare videos that play right on the booking page,
    # and her Instagram and TikTok. Clients buy the right products and
    # come prepared. The stylist fills these in herself in the Booking
    # page editor: storefront link, product links, and YouTube links for
    # the videos. Amazon does not offer a storefront embed, so the page
    # links out to the storefront and each product instead.
    "shop_storefront": "",
    "tiktok": "",
    "shop_products": [],
    "videos": [
        {"title": "Aftercare — keep your install looking fresh", "url": ""},
        {"title": "Curling tutorial", "url": ""},
    ],
}

DEFAULT_CONFIRMATION = (
    "Hi {client}! Your {service} with {stylist} is booked for "
    "{date} at {time}. See you then — reply to this text if you need to reschedule."
)
DEFAULT_REMINDER = (
    "Hi {client}! Reminder: your {service} with {stylist} is tomorrow, "
    "{date} at {time}. Please arrive with your hair washed. "
    "Reply C to confirm."
)


# --- Service groups: the Services section shows one collapsible section
# per family, so "Lace Front Install" holds the install + both reinstalls
# and a client taps to see all the options inside.
SERVICE_GROUPS = [
    ("Lace Front Install", [
        "Lace Front Install",
        "Lace Front Reinstall (previously done by me)",
        "Lace Front Reinstall (not previously done by me)",
    ]),
    ("Closure, Updos & Touch-Ups", [
        "Closure Install",
        "Lace Front Updo",
        "Lace Front Touch Ups",
    ]),
    ("More services", [
        "Haircut + style",
        "Silk press",
        "Color / highlights",
        "Braids / protective style",
        "Wash + blowout",
    ]),
]


def group_services(services: list[dict]) -> list[tuple[str, list[dict]]]:
    """Group services into the SERVICE_GROUPS families, in group order.
    A service not named in any group lands in 'More services', so editing
    a service name in the Booking page editor can never make it vanish."""
    by_name = {s["service"]: s for s in services}
    grouped: list[tuple[str, list[dict]]] = []
    used: set[str] = set()
    for name, members in SERVICE_GROUPS:
        got = [by_name[m] for m in members if m in by_name]
        used.update(m for m in members if m in by_name)
        if got:
            grouped.append((name, got))
    rest = [s for s in services if s["service"] not in used]
    if rest:
        for name, got in grouped:
            if name == "More services":
                got.extend(rest)
                break
        else:
            grouped.append(("More services", rest))
    return grouped


def load_bookings() -> pd.DataFrame:
    """Load the bookings dataset. Returns an empty frame with the right
    columns if the file is missing, so a fresh start still works."""
    if not BOOKINGS_CSV.exists():
        return pd.DataFrame(columns=[
            "booking_id", "client", "service", "date", "start_time",
            "duration_min", "price_usd", "status", "booked_on",
            "is_returning_client",
        ])
    df = pd.read_csv(BOOKINGS_CSV, dtype={"client": str})
    return df


def save_bookings(df: pd.DataFrame) -> None:
    BOOKINGS_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(BOOKINGS_CSV, index=False)


def load_page() -> dict:
    if PAGE_JSON.exists():
        try:
            page = json.loads(PAGE_JSON.read_text())
            page.setdefault("services", DEFAULT_SERVICES)
            for key, value in DEFAULT_PAGE.items():
                page.setdefault(key, value)
            return page
        except (json.JSONDecodeError, OSError):
            pass
    return json.loads(json.dumps(DEFAULT_PAGE))  # deep copy


def save_page(page: dict) -> None:
    PAGE_JSON.parent.mkdir(parents=True, exist_ok=True)
    PAGE_JSON.write_text(json.dumps(page, indent=2))


def escape_dollars(text: str) -> str:
    """Escape $ before a string is shown with st.write / st.markdown.

    Streamlit reads $...$ as LaTeX maths, so a deposit like
    "$20 non-refundable deposit to $OnlyTxsh" was rendered as italic
    maths with the spaces and $ signs eaten — "20non-refundabledeposito".
    Escaping each $ as \\$ makes it print as a plain dollar sign."""
    return str(text).replace("$", "\\$")


def save_client_photo(uploaded_file, booking_id: str) -> str:
    """Save a client's sample picture next to the booking. Returns the
    relative path saved ('' if nothing was uploaded). The file is named
    after the booking id, so the stylist can find it in data/client_photos/."""
    if uploaded_file is None:
        return ""
    photo_dir = BASE / "data" / "client_photos"
    photo_dir.mkdir(parents=True, exist_ok=True)
    ext = Path(uploaded_file.name).suffix.lower() or ".png"
    rel = f"data/client_photos/{booking_id}{ext}"
    (BASE / rel).write_bytes(uploaded_file.getbuffer())
    return rel


def fmt_time_12h(t: str) -> str:
    """'17:00' -> '5:00 PM'. Times in the dataset are 24-hour; the
    dashboard shows regular 12-hour times instead."""
    try:
        return datetime.strptime(str(t).strip(), "%H:%M").strftime("%I:%M %p").lstrip("0")
    except ValueError:
        return str(t)


def _send_email(cfg, *, to, subject, body):
    """Best-effort email. Returns True if it was sent. cfg is a dict
    with smtp_host, smtp_port, smtp_user, smtp_password — read from the
    app's Streamlit secrets, never from the code. An empty cfg (email
    not set up yet) or any failure means 'not sent': the app shows the
    confirmation on screen instead and never crashes the booking."""
    cfg = cfg or {}
    user = cfg.get("smtp_user", "")
    password = cfg.get("smtp_password", "")
    if not user or not password or not to:
        return False
    try:
        msg = EmailMessage()
        msg["From"] = user
        msg["To"] = to
        msg["Subject"] = subject
        msg.set_content(body)
        with smtplib.SMTP(cfg.get("smtp_host", "smtp.gmail.com"),
                          int(cfg.get("smtp_port", 587))) as server:
            server.starttls()
            server.login(user, password)
            server.send_message(msg)
        return True
    except Exception:
        return False


def send_booking_emails(cfg, *, studio_name, stylist_email, client_email,
                        client, service, appt_date, appt_time, total,
                        confirmation):
    """Confirmation email to the client + a booking notification to the
    stylist, so she gets the booking on her end the moment it is made.
    Returns {"client": bool, "stylist": bool}. With no email set up yet
    both are False and the app shows the confirmation on screen."""
    time12 = fmt_time_12h(appt_time)
    client_ok = _send_email(
        cfg, to=client_email,
        subject=f"Booking confirmed — {studio_name}",
        body=(f"Hi {client},\n\nThank you for booking!\n\n"
              f"{service} — {appt_date} at {time12}\nTotal: ${total}\n\n"
              f"{confirmation}\n\n— {studio_name}"))
    stylist_ok = _send_email(
        cfg, to=stylist_email,
        subject=f"New booking — {client}, {service}, {appt_date}",
        body=(f"New booking on {studio_name}:\n\n"
              f"Client: {client} ({client_email})\n"
              f"Service: {service}\nWhen: {appt_date} at {time12}\n"
              f"Total: ${total}\n\n{confirmation}"))
    return {"client": client_ok, "stylist": stylist_ok}


def send_chat_notification(cfg, *, stylist_email, studio_name, question):
    """Tell the stylist a client asked Glow Chat something it could not
    answer, so she can reply from her Dashboard. Best-effort: False
    when email is not set up yet or the send fails."""
    if not stylist_email:
        return False
    return _send_email(
        cfg, to=stylist_email,
        subject=f"Glow Chat — a client needs your reply ({studio_name})",
        body=(f"A client asked Glow Chat something it could not answer:\n\n"
              f'"{question}"\n\nReply from your Dashboard — '
              f"Glow Chat questions."))


def render_template(template: str, *, client: str, service: str,
                    stylist: str, appt_date: str, appt_time: str) -> str:
    """Fill a reminder/confirmation template. Unknown placeholders are
    left alone instead of crashing, so Latesha can see a typo."""
    out = template
    for key, value in {
        "{client}": client, "{service}": service, "{stylist}": stylist,
        "{date}": appt_date, "{time}": appt_time,
    }.items():
        out = out.replace(key, value)
    return out


def _slot_range(appt_date: str, start: str, duration_min: int):
    start_dt = datetime.combine(date.fromisoformat(appt_date),
                                time.fromisoformat(start))
    return start_dt, start_dt + timedelta(minutes=int(duration_min))


def find_conflict(df: pd.DataFrame, appt_date: str, start: str,
                  duration_min: int):
    """Return the conflicting booking row (as a dict) if the requested
    slot overlaps an active booking that day, else None. Back-to-back
    appointments are allowed: an overlap needs start < other_end AND
    end > other_start."""
    if df.empty:
        return None
    new_start, new_end = _slot_range(appt_date, start, duration_min)
    day = df[(df["date"].astype(str) == appt_date)
             & (df["status"].astype(str) != "cancelled")]
    for _, row in day.iterrows():
        other_start, other_end = _slot_range(
            str(row["date"]), str(row["start_time"]), int(row["duration_min"]))
        if new_start < other_end and new_end > other_start:
            return row.to_dict()
    return None


def no_show_risk(*, booked_on: str, appt_date: str,
                 is_returning_client: bool, start_time: str) -> tuple[str, list[str]]:
    """Rule-based no-show risk (a transparent heuristic for the class
    demo, labelled as such in the UI — not a trained model and not
    based on real client history).

    Returns (level, reasons). Level is Low / Medium / High.
    """
    reasons: list[str] = []
    score = 0
    try:
        lead_days = (date.fromisoformat(appt_date)
                     - date.fromisoformat(booked_on)).days
    except ValueError:
        lead_days = 0
    if lead_days >= 14:
        score += 2
        reasons.append(f"Booked {lead_days} days ahead — long lead times are easier to forget.")
    elif lead_days <= 1:
        score += 1
        reasons.append("Booked very close to the appointment.")
    if not is_returning_client:
        score += 1
        reasons.append("First-time client — no booking history with this stylist yet.")
    try:
        hour = int(str(start_time).split(":")[0])
        if hour >= 18:
            score += 1
            reasons.append("Evening appointment.")
    except (ValueError, IndexError):
        pass
    if score == 0:
        reasons.append("Returning client, booked a few days ahead — lowest-risk pattern in this sample.")
    level = "High" if score >= 3 else "Medium" if score == 2 else "Low"
    return level, reasons


def next_available_slot(df: pd.DataFrame, appt_date: str, duration_min: int,
                        open_hour: int = 10, close_hour: int = 19):
    """First free start time (on the half hour, 10:00 AM – 7:00 PM) on
    appt_date, or None. Start times are the booking hours; a long service
    may run past 7:00 PM, just as the booking form allows."""
    for start_min in range(open_hour * 60, close_hour * 60 + 1, 30):
        start = f"{start_min // 60:02d}:{start_min % 60:02d}"
        if find_conflict(df, appt_date, start, duration_min) is None:
            return start
    return None


# --- Smart Rebook: how long each style lasts ---------------------------
# Starter defaults in days — the stylist knows her own styles best, so
# these are starting numbers she can change. A client's rebook date is
# her last appointment for that service + how long that style lasts.
# Services not listed here fall back to DEFAULT_REBOOK_DAYS.
REBOOK_DAYS = {
    "Lace Front Install": 35,
    "Lace Front Install + styling": 35,
    "Lace Front styling / restyle": 28,
    "Lace Front wash + install": 28,
    "Closure / frontal touch-up": 14,
    "Lace Front Reinstall (previously done by me)": 28,
    "Lace Front Reinstall (not previously done by me)": 28,
    "Closure Install": 35,
    "Lace Front Updo": 14,
    "Lace Front Touch Ups": 14,
    "Haircut + style": 35,
    "Silk press": 21,
    "Color / highlights": 42,
    "Braids / protective style": 42,
    "Wash + blowout": 10,
}
DEFAULT_REBOOK_DAYS = 28


def rebook_due(df: pd.DataFrame, today: date | None = None) -> pd.DataFrame:
    """Smart Rebook: which clients are due to rebook, and when.

    Uses the latest completed or booked appointment per client + service.
    due_date = last appointment date + how long that style lasts.
    days_until_due is negative when the client is already overdue.
    Cancelled and no-show appointments do not count as a last visit.
    Returns one row per client + service, soonest due first.
    """
    if df.empty:
        return pd.DataFrame(columns=[
            "client", "service", "last_date", "due_date",
            "days_until_due", "lasts_days",
        ])
    today = today or date.today()
    kept = df[df["status"].astype(str).isin(["completed", "booked"])].copy()
    kept["date"] = pd.to_datetime(kept["date"]).dt.date
    latest = kept.sort_values("date").groupby(["client", "service"]).tail(1)
    rows = []
    for _, r in latest.iterrows():
        lasts = REBOOK_DAYS.get(str(r["service"]), DEFAULT_REBOOK_DAYS)
        due = r["date"] + timedelta(days=lasts)
        rows.append({
            "client": r["client"], "service": r["service"],
            "last_date": r["date"].isoformat(), "due_date": due.isoformat(),
            "days_until_due": (due - today).days, "lasts_days": lasts,
        })
    out = pd.DataFrame(rows)
    return out.sort_values(["due_date", "client"]).reset_index(drop=True)


# --- Glow Chat: answers from the stylist's own data, never guesses -----
# A rule-based chat for the booking page. It answers only from data the
# app actually has: the service menu and prices, hours, deposit and
# policies, and the bookings calendar for availability. When it is not
# sure, it says so and logs the question so the stylist can reply
# herself — it never guesses at her schedule. No real AI model and no
# real DM connection: this is the on-page chat starter.
CHAT_NOTIFICATIONS = BASE / "data" / "chat_notifications.json"


def answer_chat(page: dict, message: str) -> tuple[str, bool]:
    """Answer a client question from the booking page data.

    Returns (answer, confident). confident is False when the question is
    not about prices, services, hours, deposit or policies — the caller
    then tells the client the stylist will reply herself and logs it.
    """
    text = message.lower()
    services = page.get("services", [])

    def menu_lines() -> str:
        return "\n".join(
            f"- {s['service']}: ${s['price_usd']} ({s['duration_min']} min)"
            for s in services)

    for svc in services:
        name = str(svc["service"]).lower()
        short = name.split("(")[0].strip()
        if (short and short in text) or name in text:
            if any(w in text for w in ["price", "cost", "much", "charge"]):
                return (f"{svc['service']} is ${svc['price_usd']} and takes "
                        f"{svc['duration_min']} minutes.", True)
    if any(w in text for w in ["price", "cost", "how much", "much"]):
        return ("Here are the prices:\n" + menu_lines(), True)
    if any(w in text for w in ["service", "menu", "offer", "do you do"]):
        return ("Here is what I offer:\n" + menu_lines(), True)
    if any(w in text for w in ["open", "hours", "close", "sunday", "when"]):
        return (f"Bookings are open {page.get('hours', '')}. "
                f"{page.get('tagline', '')}", True)
    if "deposit" in text:
        return (str(page.get("deposit", "")), True)
    if any(w in text for w in ["cancel", "late", "polic"]):
        return (str(page.get("policies", "")), True)
    if "book" in text:
        return ("You can book right below — pick a service, a date and a time, "
                "and the form checks what's free.", True)
    return ("", False)


def free_slots(df: pd.DataFrame, appt_date: str, duration_min: int) -> list[str]:
    """Free start times (30-minute grid, 10:00 AM – 7:00 PM) for a service
    of duration_min on appt_date, checked against the bookings data."""
    slots: list[str] = []
    for start_min in range(10 * 60, 19 * 60 + 1, 30):
        start = f"{start_min // 60:02d}:{start_min % 60:02d}"
        if find_conflict(df, appt_date, start, duration_min) is None:
            slots.append(start)
    return slots


def load_chat_notifications() -> list[dict]:
    """Questions Glow Chat could not answer, waiting for the stylist."""
    if not CHAT_NOTIFICATIONS.exists():
        return []
    try:
        data = json.loads(CHAT_NOTIFICATIONS.read_text())
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def save_chat_notifications(items: list[dict]) -> None:
    CHAT_NOTIFICATIONS.parent.mkdir(parents=True, exist_ok=True)
    CHAT_NOTIFICATIONS.write_text(json.dumps(items, indent=2))


def log_chat_notification(question: str) -> None:
    items = load_chat_notifications()
    items.append({
        "question": question,
        "asked_on": datetime.now().isoformat(timespec="seconds"),
        "handled": False,
    })
    save_chat_notifications(items)


# --- Booking fees: same-day and squeeze-in ------------------------------
# Same-day (+$50) is automatic: the appointment is today, so the fee
# applies on its own, on both booking forms. Squeeze-in (+$30) is added
# by the stylist only — a client who DM'd for a slot the website showed
# as unavailable, and the stylist fits her in. No real payment is taken
# in the app, so the fees are shown in the price breakdown and saved on
# the booking; the money itself is still handled outside the app.
SQUEEZE_IN_FEE = 30
SAME_DAY_FEE = 50


def booking_fees(price_usd: int, appt_date: date,
                 is_squeeze_in: bool, today: date | None = None
                 ) -> tuple[int, list[str], int]:
    """Extra fees for a booking. Returns (fee_usd, parts, total_usd),
    where parts names each fee that applied, e.g. ["Same-day +$50"]."""
    today = today or date.today()
    parts: list[str] = []
    fee = 0
    if appt_date == today:
        fee += SAME_DAY_FEE
        parts.append(f"Same-day +${SAME_DAY_FEE}")
    if is_squeeze_in:
        fee += SQUEEZE_IN_FEE
        parts.append(f"Squeeze-in +${SQUEEZE_IN_FEE}")
    return fee, parts, price_usd + fee


def dashboard_summary(df: pd.DataFrame) -> dict:
    """Summary numbers for the dashboard. Revenue / counts here come
    from the SAMPLE dataset only."""
    if df.empty:
        return {"total": 0, "completed": 0, "no_show_rate": 0.0,
                "sample_revenue_usd": 0}
    active = df[df["status"].astype(str) != "cancelled"]
    completed = active[active["status"].astype(str) == "completed"]
    no_shows = active[active["status"].astype(str) == "no-show"]
    rate = (len(no_shows) / len(active) * 100) if len(active) else 0.0
    return {
        "total": len(active),
        "completed": len(completed),
        "no_show_rate": round(rate, 1),
        "sample_revenue_usd": int(completed["price_usd"].sum())
        if "price_usd" in completed else 0,
    }
