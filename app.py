"""GlowBook — a smarter booking app for hairstylists.
DAT 230 A7 Grand Finale, Latesha Asare (solo).

Run:  streamlit run app.py
Major external library: Streamlit (not covered in class).
Dataset: data/bookings.csv — a synthetic SAMPLE dataset created for this
class demo. It is labelled SAMPLE throughout; it is not real client data.
Visualisation (core feature): Plotly dashboard on the Dashboard page.
"""
from datetime import date
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from glowbook import (
    DEFAULT_CONFIRMATION,
    DEFAULT_REMINDER,
    REBOOK_DAYS,
    TEMPLATES,
    answer_chat,
    booking_fees,
    escape_dollars,
    dashboard_summary,
    find_conflict,
    fmt_time_12h,
    save_client_photo,
    free_slots,
    group_services,
    load_bookings,
    load_chat_notifications,
    load_page,
    log_chat_notification,
    next_available_slot,
    no_show_risk,
    rebook_due,
    render_template,
    save_bookings,
    save_chat_notifications,
    save_page,
    send_booking_emails,
    send_chat_notification,
)

st.set_page_config(page_title="GlowBook", page_icon="✨", layout="wide")

page = load_page()
df = load_bookings()

def _pick_service(name):
    """Callback for a service's Book button. Runs BEFORE the script
    reruns, so the picked-service banner below shows on the very same
    rerun instead of one tap late (an inline assignment would run after
    the banner is already drawn)."""
    st.session_state["chosen_service"] = name


# Booking hours: 10:00 AM – 7:00 PM, every 30 minutes. Stored as 24-hour
# "HH:MM" strings (the conflict check needs those); shown to the client
# in regular 12-hour time via fmt_time_12h — no military time.
BOOKING_TIME_OPTIONS = [f"{m // 60:02d}:{m % 60:02d}"
                        for m in range(10 * 60, 19 * 60 + 1, 30)]


def _date_bounds():
    """Bookable dates: today through Dec 31 of the current year. No past
    dates, and nothing past the current year."""
    today = date.today()
    return today, date(today.year, 12, 31)


def _email_config():
    """Email sending settings from Streamlit secrets (Streamlit Cloud:
    app settings → Secrets). Empty dict = not set up yet; the app shows
    confirmations on screen instead. No password lives in the code or
    the zip — Latesha adds it in Streamlit's settings, never in a file."""
    try:
        cfg = st.secrets.get("email", {})
        return {"smtp_host": cfg.get("smtp_host", "smtp.gmail.com"),
                "smtp_port": cfg.get("smtp_port", 587),
                "smtp_user": cfg.get("smtp_user", ""),
                "smtp_password": cfg.get("smtp_password", "")}
    except Exception:
        return {}


def render_services_grouped(page):
    """Services as collapsible sections — one per family. A client taps a
    section (e.g. Lace Front Install) and sees all its options with time
    and price. Replaces the flat 3-column card grid in every template."""
    st.markdown("### Services")
    st.write("Tap **Book** on any service and the booking form below fills "
             "in that service — time and price already set.")
    picked = st.session_state.get("chosen_service", "")
    if picked:
        st.success(f"✓ Booking **{picked}** — scroll down to finish "
                   f"booking, it's already set to this service.")
    for name, svcs in group_services(page["services"]):
        label = f"{name} ({len(svcs)} option{'s' if len(svcs) != 1 else ''})"
        # Keep the section with the picked service open, so the tap
        # visibly did something instead of the section snapping shut.
        expanded = any(s["service"] == picked for s in svcs)
        with st.expander(label, expanded=expanded):
            for svc in svcs:
                c_text, c_btn = st.columns([5, 1])
                with c_text:
                    st.write(escape_dollars(
                        f"**{svc['service']}** — {svc['duration_min']} min • "
                        f"**${svc['price_usd']}**"))
                with c_btn:
                    st.button("Book", key=f"book_service_{svc['service']}",
                              on_click=_pick_service, args=(svc["service"],))


# The picked GlowBook logo (Gold Diamond, black + gold) sits next to the
# studio name. If the logo files are missing, the title shows on its own.
_logo = Path(__file__).parent / "assets" / "logo" / "concept-3-black-diamond.png"
if _logo.exists():
    _lc, _tc = st.columns([1, 6])
    with _lc:
        st.image(str(_logo), width=120)
    with _tc:
        st.title(f"✨ {page['studio_name']}")
else:
    st.title(f"✨ {page['studio_name']}")
st.caption(f"{page['tagline']}  •  Stylist: {page['stylist']}")
st.info("Demo data: every booking, client and dollar amount in this app comes from "
        "the synthetic SAMPLE dataset in `data/bookings.csv`. Replace it with your "
        "own bookings when you are ready — nothing here is presented as real business results.")

# ------------------------------------------------- Client-only link ------
# Two links, one app. The normal link shows all five pages — the stylist's
# full app (website, booking, Dashboard, editor, reminder texts). The
# client link ends in ?client=1 and shows ONLY the two pages a client
# needs — Home (the top of the website: stylist, hours, contact) and Book
# an appointment (services and everything under them, with the booking
# form) — so a classmate with that link can book but never even sees the
# stylist pages.
# Client link: https://bit.ly/styled-by-tesha
# (which forwards to https://glowbook-app.streamlit.app/?client=1)
# (Demo note, not security: anyone who deletes ?client=1 from the link
# gets the full app. For this class demo that is fine — it keeps the
# booking view clean without a password to manage.)
CLIENT_PAGES = ["Home", "Book an appointment"]
ALL_PAGES = ["View my website", "Book an appointment", "Dashboard",
             "Booking page editor", "Reminder texts"]
# st.query_params arrived in Streamlit 1.30; older versions (like the one
# on Latesha's Mac) only have st.experimental_get_query_params, which
# returns a dict of lists. Try the new one first, fall back to the old.
try:
    _client_mode = st.query_params.get("client", "") == "1"
except AttributeError:
    _client_mode = st.experimental_get_query_params().get("client", [""])[0] == "1"

def _editor_hint(html):
    """Stylist-facing hint: shown in the full app, hidden on the client link."""
    return html if not _client_mode else ""

nav = st.sidebar.radio("Go to", CLIENT_PAGES if _client_mode else ALL_PAGES)
if not _client_mode:
    st.sidebar.markdown("---")
    st.sidebar.markdown(
        "**Why GlowBook beats Acuity / Squire**\n"
        "- Edit your booking page right here — no Etsy template, no Canva round-trip.\n"
        "- Edit reminder texts on your phone and preview exactly what the client sees.\n"
        "- An automatic confirmation text goes out the second a client books."
    )

# ------------------------------------------------- Thank-you page ------
# After a booking, the client lands on a thank-you page of its own
# instead of seeing the form again with an inline message. The page
# shows what she booked, the total, and the confirmation (or that the
# confirmation email is on its way). Switching pages in the sidebar
# clears it, and "Book another appointment" clears it too.
if st.session_state.get("_last_nav") != nav:
    st.session_state.pop("show_thank_you", None)
    st.session_state["_last_nav"] = nav
if st.session_state.get("show_thank_you"):
    last = st.session_state.get("last_booking_msg", {})
    st.header("Thank you for booking! 🎉")
    st.write(f"**{last.get('client', '')}** — {last.get('service', '')}, "
             f"{last.get('date', '')} at {fmt_time_12h(last.get('time', ''))}.")
    if last.get("parts"):
        st.write(f"**Total:** {last['service']} ${last['price']} + "
                 f"{' + '.join(last['parts'])} = **${last['total']}**.")
    else:
        st.write(f"**Total:** {last['service']} ${last['price']}.")
    if last.get("email_sent"):
        st.success(f"A confirmation email is on its way to {last.get('email', '')}.")
    elif last.get("email"):
        st.info("Your confirmation is below — email is not set up yet, so "
                "keep this page or take a screenshot of it.")
    if last.get("photo"):
        st.write("📸 Your sample picture was saved with your booking — "
                 "your stylist will see it.")
    st.markdown("**📱 Your confirmation:**")
    st.code(last.get("confirmation", ""))
    if not _client_mode and last.get("risk_level"):
        st.markdown(f"**No-show risk: {last['risk_level']}**")
        for r in last.get("risk_reasons", []):
            st.write(f"- {r}")
    if st.button("Book another appointment"):
        st.session_state.pop("show_thank_you", None)
        st.session_state.pop("last_booking_msg", None)
        st.session_state.pop("chosen_service", None)
        st.rerun()
    st.stop()

# -------------------------------------------------- View my website ------
# This is the client-facing booking website a stylist makes in GlowBook:
# her template, her about, her services and prices, her hours and
# policies — and a client can book right here. No dashboard, no editor,
# no list of all bookings for the client to see.
def _website_intro(page, tmpl, layout):
    """The top of the booking website: banner, stylist photo/about,
    location, hours, contact and policies — the part the client sees
    on Home. Services and everything below live in _website_rest."""
    if layout == "elegant":
        # Elegant Brown — inspired by the FacesByBolu booking site Latesha
        # shared (cream + deep brown, serif headings, arched stylist photo,
        # "How to prep for your appointment" pills). Bolu's own logo, photos
        # and words are NOT copied — this is the same layout idea, filled
        # with Latesha's own studio, about and policies. Her own photo goes
        # in the arch once she uploads one in the Booking page editor.
        serif = "Georgia, 'Times New Roman', serif"
        st.markdown(
            f"<div style='text-align:center;background:{tmpl['background']};color:#3E2723;"
            f"padding:32px 16px 8px;'>"
            f"<p style='letter-spacing:5px;font-size:13px;color:#6D4C41;'>"
            f"WELCOME TO {page['studio_name'].upper()} BOOKING SITE!</p>"
            f"<h1 style=\"font-family:{serif};color:#3E2723;font-size:52px;"
            f"letter-spacing:8px;margin:8px 0;\">{page['studio_name'].upper()}</h1>"
            f"<p style=\"font-family:{serif};font-style:italic;font-size:20px;\">"
            f"{page['tagline']}</p></div>",
            unsafe_allow_html=True)
        col_photo, col_text = st.columns([1, 1.2])
        with col_photo:
            photo = page.get("photo_file", "")
            photo_path = Path(__file__).parent / photo if photo else None
            if photo_path and photo_path.exists():
                st.markdown("<style>[data-testid='stImage'] img"
                            "{border-radius:200px 200px 12px 12px;}</style>",
                            unsafe_allow_html=True)
                st.image(str(photo_path))
            else:
                initials = "".join(w[0] for w in page["stylist"].split() if w)
                col_photo.markdown(
                    f"<div style='background:#6D4C41;color:#FDFBF7;border-radius:200px 200px "
                    f"12px 12px;height:340px;display:flex;align-items:center;justify-content:center;"
                    f"font-family:{serif};font-size:64px;'>{initials}</div>"
                    + _editor_hint(f"<p style='text-align:center;color:#6D4C41;'>Add your photo in the "
                                   f"Booking page editor</p>"),
                    unsafe_allow_html=True)
        with col_text:
            st.markdown(
                f"<p style='letter-spacing:4px;color:#6D4C41;'>MEET YOUR</p>"
                f"<h2 style=\"font-family:{serif};font-size:44px;color:#3E2723;margin:0;\">"
                f"HAIR STYLIST</h2>"
                f"<p style=\"font-family:{serif};font-size:17px;color:#3E2723;\">"
                f"{page.get('about', '')}</p>"
                f"<p><b>📍 Location</b> — {page.get('location', '')}<br>"
                f"<b>🕐 Hours</b> — {page.get('hours', '')}<br>"
                f"<b>✉️ Get in touch</b> — {page.get('contact_email', '')}<br>"
                f"📸 Instagram: {page.get('instagram', '')}</p>",
                unsafe_allow_html=True)
        st.markdown(
            f"<h2 style=\"font-family:{serif};font-style:italic;text-align:center;"
            f"color:#3E2723;font-size:36px;margin-top:32px;\">"
            f"How to prep for your appointment</h2>",
            unsafe_allow_html=True)
        st.write(f"**Deposit:** {escape_dollars(page.get('deposit', ''))}")
        rules = [r.strip().rstrip(".") for r in str(page.get("policies", "")).split(". ")
                 if r.strip()]
        for rule in rules:
            st.markdown(
                f"<div style='border:1px solid #6D4C41;border-radius:999px;padding:10px 18px;"
                f"margin:6px 0;color:#3E2723;background:#FFFFFF;'>"
                f"✓ &nbsp;{rule.upper()}</div>",
                unsafe_allow_html=True)
    elif layout == "pretty":
        # Pretty Cream — inspired by the House Of Pretty booking site
        # Latesha shared (soft warm-grey cream, black serif + script
        # headings, prep checklist pills, booking-policy cards, business
        # hours / contact boxes). Hailey's own logo, photos and words are
        # NOT copied — same layout idea, filled with Latesha's own studio,
        # about and policies.
        serif = "Georgia, 'Times New Roman', serif"
        st.markdown(
            f"<div style='text-align:center;background:{tmpl['background']};color:#111111;"
            f"padding:32px 16px 8px;'>"
            f"<p style='letter-spacing:4px;font-size:14px;'>WELCOME TO OUR <b>BOOKING SITE</b></p>"
            f"<h1 style=\"font-family:{serif};color:#111111;font-size:52px;"
            f"letter-spacing:6px;margin:8px 0;\">{page['studio_name'].upper()}</h1>"
            f"<p style=\"font-family:{serif};font-style:italic;font-size:20px;\">"
            f"{page['tagline']}</p>"
            f"<p>📍 {page.get('location', '')}</p></div>",
            unsafe_allow_html=True)
        col_photo, col_text = st.columns([1, 1.4])
        with col_photo:
            photo = page.get("photo_file", "")
            photo_path = Path(__file__).parent / photo if photo else None
            if photo_path and photo_path.exists():
                st.markdown("<style>[data-testid='stImage'] img{border-radius:16px;}</style>",
                            unsafe_allow_html=True)
                st.image(str(photo_path))
            else:
                initials = "".join(w[0] for w in page["stylist"].split() if w)
                col_photo.markdown(
                    f"<div style='background:#E8E2DA;color:#111111;border-radius:16px;"
                    f"height:340px;display:flex;align-items:center;justify-content:center;"
                    f"font-family:{serif};font-size:64px;'>{initials}</div>"
                    + _editor_hint(f"<p style='text-align:center;color:#666666;'>Add your photo in the "
                                   f"Booking page editor</p>"),
                    unsafe_allow_html=True)
        with col_text:
            st.markdown(
                f"<h2 style=\"font-family:{serif};font-style:italic;font-size:48px;"
                f"color:#111111;margin:0;\">Your Stylist</h2>"
                f"<p style=\"font-family:{serif};font-size:17px;color:#111111;\">"
                f"{page.get('about', '')}</p>"
                f"<p><b>🕐 Hours</b> — {page.get('hours', '')}<br>"
                f"<b>✉️ Get in touch</b> — {page.get('contact_email', '')}<br>"
                f"📸 Instagram: {page.get('instagram', '')}</p>",
                unsafe_allow_html=True)
        st.markdown(
            f"<h2 style=\"font-family:{serif};font-style:italic;text-align:center;"
            f"color:#111111;font-size:36px;margin-top:32px;\">Important Preparation</h2>",
            unsafe_allow_html=True)
        rules = [r.strip().rstrip(".") for r in str(page.get("policies", "")).split(". ")
                 if r.strip()]
        for rule in rules:
            st.markdown(
                f"<div style='border:1px solid #111111;border-radius:999px;padding:10px 18px;"
                f"margin:6px 0;color:#111111;background:#FFFFFF;'>"
                f"✓ &nbsp;{rule}</div>",
                unsafe_allow_html=True)
        st.markdown(
            f"<h2 style=\"font-family:{serif};text-align:center;color:#111111;"
            f"font-size:36px;margin-top:32px;\">BOOKING "
            f"<span style='font-style:italic;'>policies</span></h2>",
            unsafe_allow_html=True)
        cancel_rules = [r for r in rules
                        if "cancel" in r.lower() or "reschedul" in r.lower()]
        late_rules = [r for r in rules if r not in cancel_rules
                      and ("late" in r.lower() or "grace" in r.lower())]
        other_rules = [r for r in rules if r not in cancel_rules and r not in late_rules]
        policy_cards = [
            ("CANCELLATION &\nRESCHEDULING", cancel_rules),
            ("DEPOSITS", [page.get("deposit", "")]),
            ("LATE POLICY", late_rules),
            ("GOOD TO KNOW", other_rules),
        ]
        card_cols = st.columns(4)
        for col, (title, items) in zip(card_cols, policy_cards):
            body = "<br>".join(f"• {item}" for item in items if item)
            col.markdown(
                f"<div style='border:1px solid #111111;border-radius:24px;padding:18px;"
                f"background:#FFFFFF;color:#111111;min-height:220px;'>"
                f"<p style=\"font-family:{serif};text-align:center;font-size:15px;"
                f"letter-spacing:1px;\"><b>{title}</b></p>"
                f"<p style='font-size:13px;'>{body}</p></div>",
                unsafe_allow_html=True)
        hours_col, contact_col = st.columns(2)
        hours_col.markdown(
            f"<div style='border:1px solid #111111;border-radius:12px;padding:18px;"
            f"background:#FFFFFF;color:#111111;'>"
            f"<h3 style=\"font-family:{serif};\">BUSINESS "
            f"<span style='font-style:italic;'>Hours</span></h3>"
            f"<p>{page.get('hours', '')}</p></div>",
            unsafe_allow_html=True)
        contact_col.markdown(
            f"<div style='border:1px solid #111111;border-radius:12px;padding:18px;"
            f"background:#FFFFFF;color:#111111;'>"
            f"<h3 style=\"font-family:{serif};\">BUSINESS "
            f"<span style='font-style:italic;'>Contact</span></h3>"
            f"<p>✉️ {page.get('contact_email', '')}<br>"
            f"📸 Instagram: {page.get('instagram', '')}</p></div>",
            unsafe_allow_html=True)
    elif layout == "icy":
        # Icy Blue — inspired by the EssiXperience booking site Latesha
        # shared (light icy blue, black serif, black service pill bar and
        # location bar, business-hours box, circular stylist photos, four
        # icon policy columns, hair-preparation checklist). Essi's own logo,
        # photos and words are NOT copied — same layout idea, filled with
        # Latesha's own studio, about and policies.
        serif = "Georgia, 'Times New Roman', serif"
        top_services = " &nbsp;|&nbsp; ".join(dict.fromkeys(
            s["service"].split("(")[0].strip().upper()
            for s in page["services"][:3]))
        short_location = str(page.get("location", "")).split(" — ")[0]
        st.markdown(
            f"<div style='text-align:center;background:{tmpl['background']};color:#111111;"
            f"padding:32px 16px 16px;'>"
            f"<p style='letter-spacing:5px;font-size:14px;'>WELCOME TO MY BOOKING WEBSITE</p>"
            f"<h1 style=\"font-family:{serif};color:#111111;font-size:52px;"
            f"letter-spacing:4px;margin:8px 0;\">{page['studio_name'].upper()}</h1>"
            f"<div style='background:#111111;color:#FFFFFF;border-radius:999px;"
            f"padding:12px 20px;display:inline-block;font-size:14px;letter-spacing:3px;'>"
            f"{top_services}</div></div>",
            unsafe_allow_html=True)
        st.markdown(
            f"<div style='background:#111111;color:#FFFFFF;text-align:center;"
            f"padding:10px;letter-spacing:4px;font-size:14px;'>"
            f"📍 LOCATED IN {short_location.upper()}</div>",
            unsafe_allow_html=True)
        st.markdown(
            f"<h2 style=\"font-family:{serif};text-align:center;color:#111111;"
            f"font-size:32px;margin-top:28px;\">BUSINESS HOURS</h2>",
            unsafe_allow_html=True)
        st.markdown(
            f"<div style='border:3px solid #111111;padding:16px;text-align:center;"
            f"background:#FFFFFF;color:#111111;max-width:520px;margin:0 auto 24px auto;'>"
            f"<p style='font-size:18px;'>{page.get('hours', '')}</p></div>",
            unsafe_allow_html=True)
        info_col, loc_col = st.columns(2)
        info_col.markdown(
            f"<div style='border:3px solid #111111;padding:16px;background:#FFFFFF;"
            f"color:#111111;'><h3 style=\"font-family:{serif};\">CONTACT INFO</h3>"
            f"<p>✉️ {page.get('contact_email', '')}<br>"
            f"📸 Instagram: {page.get('instagram', '')}</p></div>",
            unsafe_allow_html=True)
        loc_col.markdown(
            f"<div style='border:3px solid #111111;padding:16px;background:#FFFFFF;"
            f"color:#111111;'><h3 style=\"font-family:{serif};\">LOCATION</h3>"
            f"<p>{page.get('location', '')}</p></div>",
            unsafe_allow_html=True)
        col_photo, col_text = st.columns([1, 1.2])
        with col_photo:
            photo = page.get("photo_file", "")
            photo_path = Path(__file__).parent / photo if photo else None
            if photo_path and photo_path.exists():
                st.markdown("<style>[data-testid='stImage'] img{border-radius:50%;}</style>",
                            unsafe_allow_html=True)
                st.image(str(photo_path))
            else:
                initials = "".join(w[0] for w in page["stylist"].split() if w)
                col_photo.markdown(
                    f"<div style='background:#7FB8D9;color:#111111;border-radius:50%;"
                    f"width:220px;height:220px;display:flex;align-items:center;"
                    f"justify-content:center;font-family:{serif};font-size:48px;"
                    f"margin:0 auto;'>{initials}</div>"
                    + _editor_hint(f"<p style='text-align:center;color:#666666;'>Add your photo in the "
                                   f"Booking page editor</p>"),
                    unsafe_allow_html=True)
        with col_text:
            first_name = page["stylist"].split()[0]
            st.markdown(
                f"<h2 style=\"font-family:{serif};font-size:44px;color:#111111;margin:0;\">"
                f"{first_name}</h2>"
                f"<p style='letter-spacing:3px;color:#111111;'>THE HAIRSTYLIST</p>"
                f"<p style=\"font-family:{serif};font-size:17px;color:#111111;\">"
                f"{page.get('about', '')}</p>",
                unsafe_allow_html=True)
        st.markdown(
            f"<p style='text-align:center;font-size:18px;color:#111111;margin-top:28px;'>"
            f"PLEASE BE SURE TO READ <b><u>ALL</u></b> POLICIES AND GUIDELINES "
            f"BEFORE BOOKING A SERVICE</p>",
            unsafe_allow_html=True)
        rules = [r.strip().rstrip(".") for r in str(page.get("policies", "")).split(". ")
                 if r.strip()]
        cancel_rules = [r for r in rules
                        if "cancel" in r.lower() or "reschedul" in r.lower()]
        late_rules = [r for r in rules if r not in cancel_rules
                      and ("late" in r.lower() or "grace" in r.lower())]
        other_rules = [r for r in rules if r not in cancel_rules and r not in late_rules]
        policy_cols = [
            ("💳", "DEPOSITS", [page.get("deposit", "")]),
            ("🕐", "LATE ARRIVALS", late_rules),
            ("📅", "RESCHEDULE", cancel_rules),
            ("✕", "DON'TS", other_rules),
        ]
        cols = st.columns(4)
        for col, (icon, title, items) in zip(cols, policy_cols):
            body = "<br>".join(f"• {item}" for item in items if item)
            col.markdown(
                f"<div style='border-left:1px solid #111111;padding:8px 12px;"
                f"color:#111111;'><p style='font-size:32px;margin:0;'>{icon}</p>"
                f"<p style=\"font-family:{serif};font-size:16px;\"><b>{title}</b></p>"
                f"<p style='font-size:13px;'>{body}</p></div>",
                unsafe_allow_html=True)
        st.markdown(
            f"<h2 style=\"font-family:{serif};text-align:center;color:#111111;"
            f"font-size:32px;margin-top:28px;\">HAIR PREPARATION</h2>",
            unsafe_allow_html=True)
        for rule in rules:
            st.markdown(
                f"<p style='color:#111111;font-size:16px;'>✓ &nbsp;{rule}</p>",
                unsafe_allow_html=True)
    else:
        # No studio-name heading here — the app header at the top of the
        # page already says Styled by Tesha, so printing it again was the
        # second copy she flagged.
        st.markdown("### Meet your stylist")
        # The about paragraph lives here, under Meet your stylist. The
        # tagline ("Hi, I'm Latesha...") and the short intro used to sit
        # above and below it and say the same thing three times over.
        st.write(page.get('about', ''))
        c1, c2, c3 = st.columns(3)
        c1.markdown(f"**📍 Location**\n\n{page.get('location', '')}")
        c2.markdown(f"**🕐 Hours**\n\n{page.get('hours', '')}")
        c3.markdown(f"**✉️ Get in touch**\n\n{page.get('contact_email', '')}\n\n📸 Instagram: {page.get('instagram', '')}")

def _website_rest(page, tmpl, layout):
    """Services and everything under them: the service sections, the
    booking policies, Book the Look, Shop, Watch, Glow Chat and the
    booking form. This is what the client sees on Book an appointment."""
    render_services_grouped(page)
    if layout == "classic":
        with st.expander("Booking policies — tap to see"):
            st.write(f"**Deposit:** {escape_dollars(page.get('deposit', ''))}")
            st.write(escape_dollars(page.get("policies", "")))
    # Book the Look — a gallery of finished styles. A client taps a look
    # she loves and the booking form below fills in that exact service,
    # with its time and price already set. No DMs about specific hairstyles.
    # For now the stylist adds the looks herself in the Booking page editor;
    # connecting Instagram so it updates automatically is the next step.
    looks = page.get("looks", [])
    if looks:
        st.markdown("### 📸 Book the Look")
        st.write("See a style you love? Tap it and the booking form below fills in "
                 "that exact service — time and price already set. No DMs needed.")
        services_by_name = {s["service"]: s for s in page["services"]}
        look_cols = st.columns(3)
        for idx, look in enumerate(looks):
            svc = services_by_name.get(look.get("service", ""), {})
            with look_cols[idx % 3]:
                photo = look.get("photo_file", "")
                photo_path = Path(__file__).parent / photo if photo else None
                if photo_path and photo_path.exists():
                    st.image(str(photo_path))
                else:
                    st.markdown(
                        f"<div style='background:#E8E2DA;border-radius:12px;height:180px;"
                        f"display:flex;align-items:center;justify-content:center;color:#111111;"
                        f"font-size:18px;text-align:center;padding:12px;'>{look.get('name', '')}"
                        + _editor_hint(f"<br><span style='font-size:13px;color:#666666;'>photo goes here — "
                                       f"add yours in the Booking page editor</span>") + "</div>",
                        unsafe_allow_html=True)
                st.write(f"**{look.get('name', '')}**")
                if svc:
                    st.write(f"{look.get('service', '')} — {svc['duration_min']} min "
                             f"• ${svc['price_usd']}")
                if st.button("Book this look", key=f"book_look_{idx}"):
                    st.session_state["chosen_service"] = look.get("service", "")
                    st.success(f"Done — the booking form below is now set to "
                               f"{look.get('service', '')}. Just pick your date and time.")
    # Shop — the products the stylist recommends for each style, as Amazon
    # storefront / product links, plus prep and aftercare videos that play
    # right on the page, and links to her Instagram and TikTok. Amazon
    # does not offer a storefront embed, so the page links out to the
    # storefront and each product; videos play here when the stylist adds
    # a YouTube link in the Booking page editor.
    st.markdown("### 🛍️ Shop the products recommended for your style")
    st.write("These are the products I recommend for your style — tap one to "
             "shop it on Amazon.")
    # No storefront link — Latesha never made an Amazon storefront, and the
    # product links below are enough. If she ever adds one in the Booking
    # page editor, the button shows up here; until then nothing is promised.
    storefront = page.get("shop_storefront", "")
    if storefront:
        st.link_button("🛍️ Visit my Amazon storefront", storefront)
    products = page.get("shop_products", [])
    if products:
        prod_cols = st.columns(3)
        for idx, prod in enumerate(products):
            with prod_cols[idx % 3]:
                # A bordered card per product, like the service cards —
                # name + which service it is for, with the shop button
                # right underneath. The button stays a link_button (no
                # key=) so it works on older Streamlit, like her Mac's.
                card_html = (
                    "<div style='border:1px solid #111111;border-top:6px solid "
                    "#BD9F44;border-radius:12px;padding:16px;background:#FFFFFF;"
                    f"color:#111111;'><b style='font-size:17px;'>{prod.get('name', '')}</b>")
                if prod.get("service"):
                    card_html += f"<br>For: {prod.get('service')}"
                card_html += "</div>"
                st.markdown(card_html, unsafe_allow_html=True)
                if prod.get("link"):
                    if "tiktok.com" in prod["link"]:
                        shop_label = "View on TikTok"
                    elif "amazon" in prod["link"] or "a.co" in prod["link"]:
                        shop_label = "Shop on Amazon"
                    else:
                        shop_label = "Open link"
                    # No key= here on purpose: older Streamlit versions (like
                    # the one on Latesha's Mac) do not accept key on
                    # link_button, and the whole page crashed on it. The
                    # product name in the label keeps each button unique,
                    # which is all Streamlit needs.
                    st.link_button(f"{shop_label} — {prod.get('name', '')}",
                                   prod["link"])
                else:
                    st.write("Link coming soon.")
    else:
        st.write("Product picks coming soon — the stylist adds her Amazon links in "
                 "the Booking page editor." if not _client_mode else
                 "Product picks coming soon.")
    st.markdown("#### 🎬 Watch — prep & aftercare")
    videos = page.get("videos", [])
    vid_cols = st.columns(2)
    for idx, vid in enumerate(videos):
        with vid_cols[idx % 2]:
            st.write(f"**{vid.get('title', '')}**")
            if vid.get("url"):
                st.video(vid["url"])
            else:
                st.write("Video coming soon — add a YouTube link in the Booking "
                         "page editor." if not _client_mode else "Video coming soon.")
    # Glow Chat — answers clients' questions from the stylist's own data:
    # prices, services, when bookings open, deposit and policies, and it
    # checks the calendar for availability. When it is not sure, it says
    # so and lets the stylist know to reply herself — it never guesses at
    # her schedule. Rule-based, on this page only: no real DM connection.
    st.markdown("### 💬 Glow Chat — ask me anything")
    st.write("Questions about prices, services or when bookings open? Ask here — "
             "I answer from the stylist's real menu and calendar. If I'm not "
             "sure, I'll let her know to reply herself.")
    if "chat_history" not in st.session_state:
        st.session_state["chat_history"] = []
    for who, msg in st.session_state["chat_history"]:
        st.write(f"**{'You' if who == 'client' else 'Glow Chat'}:** {msg}")
    chat_q = st.text_input("Ask Glow Chat…",
                           placeholder="e.g. How much is a lace front install?")
    if st.button("Ask"):
        if chat_q.strip():
            st.session_state["chat_history"].append(("client", chat_q.strip()))
            answer, confident = answer_chat(page, chat_q.strip())
            if confident:
                st.session_state["chat_history"].append(("glow", answer))
            else:
                log_chat_notification(chat_q.strip())
                # She gets the question on her end too, so she can reply
                # from her Dashboard. Best-effort: nothing happens until
                # email is set up (see _email_config).
                send_chat_notification(
                    _email_config(), stylist_email=page.get("contact_email", ""),
                    studio_name=page["studio_name"], question=chat_q.strip())
                st.session_state["chat_history"].append(
                    ("glow", "I'm not sure about that one — I've let Latesha "
                             "know, and she'll reply herself."))
            st.rerun()
    st.write("Or check what's free on a date:")
    chat_service = st.selectbox("Service",
                                [s["service"] for s in page["services"]],
                                key="chat_service")
    chat_date = st.date_input("Date", value=date.today(), min_value=date.today(),
                              max_value=date(date.today().year, 12, 31),
                              key="chat_date")
    if st.button("Check what's free"):
        svc = next(s for s in page["services"] if s["service"] == chat_service)
        slots = free_slots(df, chat_date.isoformat(), svc["duration_min"])
        if slots:
            st.success(f"Free on {chat_date} for {chat_service} "
                       f"({svc['duration_min']} min): "
                       + ", ".join(fmt_time_12h(s) for s in slots))
        else:
            st.write(f"Nothing free on {chat_date} for {chat_service} — "
                     f"try another day.")
    st.markdown("### Ready to book?")
    st.write(page["welcome"])
    st.caption("Booking for today? A $50 same-day fee is added automatically. "
               "Squeeze-ins (+$30) are arranged by DM with the stylist.")
    services = {s["service"]: s for s in page["services"]}
    picked = st.session_state.get("chosen_service", "")
    if picked:
        st.info(f"Booking **{picked}** — picked from the page above. Change it "
                f"in the Service dropdown if you want another one.")
    # Services with a Book the Look photo already show the style; for the
    # rest, ask the client for a sample picture of what she'd like.
    look_services = {look.get("service", "") for look in page.get("looks", [])}
    today, last_day = _date_bounds()
    with st.form("website_booking_form"):
        client = st.text_input("Your name", placeholder="e.g. Amara")
        email = st.text_input("Email", placeholder="e.g. amara@email.com")
        chosen = st.session_state.get("chosen_service", "")
        default_idx = list(services).index(chosen) if chosen in services else 0
        service_name = st.selectbox("Service", list(services), index=default_idx)
        appt_date = st.date_input("Date", value=today, min_value=today,
                                  max_value=last_day)
        start = st.selectbox("Start time", BOOKING_TIME_OPTIONS,
                             format_func=fmt_time_12h)
        returning = st.checkbox("Returning client")
        photo = None
        if service_name not in look_services:
            st.write("No photo of this style on the page yet — show us what "
                     "you're picturing so your stylist can prep.")
            photo = st.file_uploader(
                "Upload a sample picture of the style you'd like (optional)",
                type=["png", "jpg", "jpeg"])
        submitted = st.form_submit_button("Book it")
    svc = services[service_name]
    if submitted:
        if not client.strip():
            st.error("Add your name first.")
        elif not email.strip() or "@" not in email:
            st.error("Add your email so we can send your confirmation.")
        elif appt_date < today or appt_date > last_day:
            st.error(f"Pick a date from today through Dec 31, {today.year}.")
        else:
            conflict = find_conflict(df, appt_date.isoformat(), start, svc["duration_min"])
            if conflict:
                st.error(f"That slot is already taken — {conflict['service']} "
                         f"at {fmt_time_12h(conflict['start_time'])} on {conflict['date']}. Pick another time.")
                alt = next_available_slot(df, appt_date.isoformat(), svc["duration_min"])
                if alt:
                    st.info(f"Next free slot that day for a {svc['duration_min']}-minute service: **{fmt_time_12h(alt)}**.")
            else:
                existing = [int(str(b).split("-")[-1]) for b in df["booking_id"]
                            if str(b).startswith("GB-") and str(b).split("-")[-1].isdigit()]
                new_id = f"GB-{max(existing, default=0) + 1:03d}"
                fee, parts, total = booking_fees(svc["price_usd"], appt_date, False)
                photo_path = save_client_photo(photo, new_id)
                row = {
                    "booking_id": new_id, "client": client.strip(),
                    "email": email.strip(), "service": service_name,
                    "date": appt_date.isoformat(), "start_time": start,
                    "duration_min": svc["duration_min"], "price_usd": svc["price_usd"],
                    "fee_usd": fee, "total_usd": total,
                    "status": "booked", "booked_on": date.today().isoformat(),
                    "is_returning_client": returning, "photo": photo_path,
                }
                save_bookings(pd.concat([df, pd.DataFrame([row])], ignore_index=True))
                confirmation = render_template(
                    page.get("confirmation_template", DEFAULT_CONFIRMATION),
                    client=client.strip(), service=service_name,
                    stylist=page["stylist"], appt_date=str(appt_date),
                    appt_time=fmt_time_12h(start))
                # Confirmation email to the client + a notification to the
                # stylist, so she gets the booking on her end. When email
                # is not set up yet both are False and the thank-you page
                # shows the confirmation instead.
                sent = send_booking_emails(
                    _email_config(), studio_name=page["studio_name"],
                    stylist_email=page.get("contact_email", ""),
                    client_email=email.strip(), client=client.strip(),
                    service=service_name, appt_date=str(appt_date),
                    appt_time=start, total=total, confirmation=confirmation)
                # The thank-you page (shown after the rerun below) carries
                # the price breakdown and the confirmation text.
                st.session_state["last_booking_msg"] = {
                    "client": client.strip(), "email": email.strip(),
                    "service": service_name, "date": str(appt_date),
                    "time": start, "price": svc["price_usd"],
                    "parts": parts, "total": total, "photo": photo_path,
                    "confirmation": confirmation, "email_sent": sent["client"],
                }
                st.session_state["show_thank_you"] = True
                st.rerun()

if nav == "View my website":
    tmpl = TEMPLATES.get(page.get("template", "bold-black"), TEMPLATES["bold-black"])
    layout = TEMPLATES.get(page.get("template", "bold-black"),
                           TEMPLATES["bold-black"]).get("layout", "classic")
    _website_intro(page, tmpl, layout)
    _website_rest(page, tmpl, layout)
elif nav == "Home":
    tmpl = TEMPLATES.get(page.get("template", "bold-black"), TEMPLATES["bold-black"])
    layout = TEMPLATES.get(page.get("template", "bold-black"),
                           TEMPLATES["bold-black"]).get("layout", "classic")
    _website_intro(page, tmpl, layout)
elif nav == "Book an appointment" and _client_mode:
    tmpl = TEMPLATES.get(page.get("template", "bold-black"), TEMPLATES["bold-black"])
    layout = TEMPLATES.get(page.get("template", "bold-black"),
                           TEMPLATES["bold-black"]).get("layout", "classic")
    _website_rest(page, tmpl, layout)
# ---------------------------------------------------------------- Book ---
elif nav == "Book an appointment":
    st.header("Book an appointment")
    st.write(page["welcome"])
    tmpl = TEMPLATES.get(page.get("template", "bold-black"), TEMPLATES["bold-black"])
    st.markdown(
        f"<div style='background:{tmpl['background']};color:#111111;border-left:6px solid {tmpl['accent']};"
        f"padding:12px;border-radius:8px;'><b>{page['studio_name']}</b><br>"
        f"{page.get('about', '')}</div>",
        unsafe_allow_html=True)
    st.write(f"📍 {page.get('location', '')}  •  🕐 {page.get('hours', '')}")
    st.write(f"✉️ {page.get('contact_email', '')}  •  📸 Instagram: {page.get('instagram', '')}")
    with st.expander("Booking policies — tap to see"):
        st.write(escape_dollars(page.get("deposit", "")))
        st.write(escape_dollars(page.get("policies", "")))
    services = {s["service"]: s for s in page["services"]}
    look_services = {look.get("service", "") for look in page.get("looks", [])}
    today, last_day = _date_bounds()
    with st.form("booking_form"):
        client = st.text_input("Client name", placeholder="e.g. Amara")
        email = st.text_input("Client email", placeholder="e.g. amara@email.com")
        chosen = st.session_state.get("chosen_service", "")
        default_idx = list(services).index(chosen) if chosen in services else 0
        service_name = st.selectbox("Service", list(services), index=default_idx)
        appt_date = st.date_input("Date", value=today, min_value=today,
                                  max_value=last_day)
        start = st.selectbox("Start time", BOOKING_TIME_OPTIONS,
                             format_func=fmt_time_12h)
        returning = st.checkbox("Returning client")
        squeeze_in = st.checkbox(
            "Squeeze-in — this client DM'd for a slot the website showed as "
            "unavailable (+$30)")
        photo = None
        if service_name not in look_services:
            st.write("No photo of this style on the page yet — attach the "
                     "sample picture the client sent you, if she did.")
            photo = st.file_uploader(
                "Sample picture of the style she'd like (optional)",
                type=["png", "jpg", "jpeg"])
        submitted = st.form_submit_button("Book it")

    svc = services[service_name]
    if submitted:
        if not client.strip():
            st.error("Add a client name first.")
        elif not email.strip() or "@" not in email:
            st.error("Add the client's email so we can send the confirmation.")
        elif appt_date < today or appt_date > last_day:
            st.error(f"Pick a date from today through Dec 31, {today.year}.")
        else:
            conflict = find_conflict(df, appt_date.isoformat(), start, svc["duration_min"])
            if conflict:
                st.error(f"That slot overlaps {conflict['client']}'s {conflict['service']} "
                         f"at {fmt_time_12h(conflict['start_time'])} on {conflict['date']}. Pick another time.")
                alt = next_available_slot(df, appt_date.isoformat(), svc["duration_min"])
                if alt:
                    st.info(f"Next free slot that day for a {svc['duration_min']}-minute service: **{fmt_time_12h(alt)}**.")
            else:
                existing = [int(str(b).split("-")[-1]) for b in df["booking_id"]
                            if str(b).startswith("GB-") and str(b).split("-")[-1].isdigit()]
                new_id = f"GB-{max(existing, default=0) + 1:03d}"
                fee, parts, total = booking_fees(svc["price_usd"], appt_date, squeeze_in)
                photo_path = save_client_photo(photo, new_id)
                row = {
                    "booking_id": new_id, "client": client.strip(),
                    "email": email.strip(), "service": service_name,
                    "date": appt_date.isoformat(), "start_time": start,
                    "duration_min": svc["duration_min"], "price_usd": svc["price_usd"],
                    "fee_usd": fee, "total_usd": total,
                    "status": "booked", "booked_on": date.today().isoformat(),
                    "is_returning_client": returning, "photo": photo_path,
                }
                save_bookings(pd.concat([df, pd.DataFrame([row])], ignore_index=True))
                level, reasons = no_show_risk(
                    booked_on=row["booked_on"], appt_date=row["date"],
                    is_returning_client=returning, start_time=start)
                confirmation = render_template(
                    page.get("confirmation_template", DEFAULT_CONFIRMATION),
                    client=client.strip(), service=service_name,
                    stylist=page["stylist"], appt_date=str(appt_date),
                    appt_time=fmt_time_12h(start))
                sent = send_booking_emails(
                    _email_config(), studio_name=page["studio_name"],
                    stylist_email=page.get("contact_email", ""),
                    client_email=email.strip(), client=client.strip(),
                    service=service_name, appt_date=str(appt_date),
                    appt_time=start, total=total, confirmation=confirmation)
                # The thank-you page (shown after the rerun below) carries
                # the price breakdown and the confirmation text.
                st.session_state["last_booking_msg"] = {
                    "client": client.strip(), "email": email.strip(),
                    "service": service_name, "date": str(appt_date),
                    "time": start, "price": svc["price_usd"],
                    "parts": parts, "total": total, "photo": photo_path,
                    "confirmation": confirmation, "email_sent": sent["client"],
                    "risk_level": level, "risk_reasons": reasons,
                }
                st.session_state["show_thank_you"] = True
                st.rerun()

    # Upcoming bookings list other clients by name — stylist-only. On the
    # client link this table is hidden; the Dashboard shows it instead.
    if not _client_mode:
        st.subheader("Upcoming bookings (sample + any you add)")
        upcoming = df[df["status"] == "booked"].sort_values(["date", "start_time"])
        st.dataframe(upcoming, use_container_width=True)

# ------------------------------------------------------------- Dashboard ---
elif nav == "Dashboard":
    st.header("Dashboard — visualisation is the core")
    summary = dashboard_summary(df)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Active bookings (sample)", summary["total"])
    c2.metric("Completed (sample)", summary["completed"])
    c3.metric("No-show rate (sample)", f"{summary['no_show_rate']}%")
    c4.metric("Sample revenue, completed", f"${summary['sample_revenue_usd']:,}")

    # Latest booking — the first thing she checks: who just booked, for
    # what and when. Bookings made on the live link land in this same
    # file on Streamlit Cloud, so they show up here (and by email, once
    # email is set up).
    booked = df[df["status"] == "booked"].copy()
    if not booked.empty:
        booked["booked_on_dt"] = pd.to_datetime(booked["booked_on"], errors="coerce")
        booked = booked.dropna(subset=["booked_on_dt"])
    if not booked.empty:
        latest = booked.sort_values("booked_on_dt", ascending=False).iloc[0]
        latest_email = latest.get("email", "")
        latest_email = "" if pd.isna(latest_email) else str(latest_email).strip()
        st.subheader("📥 Latest booking")
        # Sample bookings have no total_usd yet (that column is added
        # when a booking is made in the app), so fall back to the
        # service price instead of crashing.
        latest_total = latest.get("total_usd", None)
        if pd.isna(latest_total):
            latest_total = latest.get("price_usd", None)
        total_txt = f" (${int(latest_total)} total)" if not pd.isna(latest_total) else ""
        st.write(f"**{latest['client']}** — {latest['service']}, "
                 f"{latest['date']} at {fmt_time_12h(str(latest['start_time']))}"
                 f"{total_txt}"
                 + (f" • {latest_email}" if latest_email else ""))

    active = df[df["status"] != "cancelled"].copy()
    if not active.empty:
        active["date_dt"] = pd.to_datetime(active["date"])
        active["weekday"] = active["date_dt"].dt.day_name()
        order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        # Plain-English summary first: what the numbers actually mean.
        peak_counts = active.groupby("start_time").size()
        peak_time = fmt_time_12h(peak_counts.idxmax())
        peak_n = int(peak_counts.max())
        st.write(f"In this sample data set you had **{len(active)} bookings**, "
                 f"**{summary['completed']} finished**, and "
                 f"**${summary['sample_revenue_usd']:,} earned**. Your busiest "
                 f"start time is **{peak_time}** ({peak_n} bookings).")
        by_service = active.groupby("service").size().reset_index(name="bookings")
        st.plotly_chart(px.bar(by_service, x="service", y="bookings",
                               title="Bookings by service (sample dataset)"),
                        use_container_width=True)
        # Week or month? One chart, two views of the same data set.
        view = st.radio("Show bookings by:", ["Week", "Month"],
                        horizontal=True, key="dash_week_month")
        if view == "Week":
            active["week_start"] = (active["date_dt"]
                                    - pd.to_timedelta(active["date_dt"].dt.weekday, unit="D"))
            by_week = (active.groupby("week_start").size()
                       .reset_index(name="bookings"))
            by_week["label"] = by_week["week_start"].apply(
                lambda d: f"Week of {d.strftime('%b')} {d.day}")
            st.plotly_chart(px.bar(by_week, x="label", y="bookings",
                                   title="Bookings by week (sample)"),
                            use_container_width=True)
        else:
            months = active["date_dt"].dt.to_period("M")
            by_month = months.value_counts().sort_index().reset_index()
            by_month.columns = ["month", "bookings"]
            by_month["label"] = by_month["month"].dt.strftime("%B %Y")
            st.plotly_chart(px.bar(by_month, x="label", y="bookings",
                                   title="Bookings by month (sample)"),
                            use_container_width=True)
        # Average bookings per weekday: total on that weekday / how many
        # times that weekday happened in the data. Totals would lie —
        # Monday only happens once in this sample, Friday three times.
        day_counts = active.groupby("weekday").size()
        day_occurs = active.drop_duplicates("date").groupby("weekday").size()
        avg = (day_counts / day_occurs).fillna(0).reindex(order, fill_value=0).round(1)
        by_day = avg.reset_index()
        by_day.columns = ["weekday", "average"]
        st.plotly_chart(px.bar(by_day, x="weekday", y="average",
                               title="Bookings by weekday — average per day (sample)"),
                        use_container_width=True)
        st.caption("Average = bookings on that weekday ÷ how many times that "
                   "weekday happened in the data. Sundays show up because the "
                   "sample data has Sunday bookings; the studio is closed "
                   "Sundays in real life.")
        # Peak start times in regular 12-hour times, earliest first.
        peak = (active.groupby("start_time").size()
                .reset_index(name="bookings").sort_values("start_time"))
        peak["time"] = peak["start_time"].apply(fmt_time_12h)
        st.plotly_chart(px.bar(peak, x="time", y="bookings",
                               title="Peak start times (sample)"),
                        use_container_width=True)
    st.caption("Charts are built from the sample dataset with Pandas + Plotly. "
               "Swap in real bookings and the same dashboard updates.")
    # Smart Rebook — GlowBook knows how long a style lasts and texts the
    # client when it's time to rebook, before she forgets. The rebook date
    # is the client's last appointment for that service + how long the
    # style lasts. The text is shown here as a preview: no real text is
    # sent yet (Twilio is the plug-in point, like the reminder texts).
    st.subheader("🔁 Smart Rebook — text clients when it's time to rebook")
    st.write("GlowBook knows how long each style lasts. When a client's style "
             "is due — or nearly due — she gets a rebook text before she "
             "forgets, instead of the stylist chasing her in the DMs.")
    due = rebook_due(df)
    if due.empty:
        st.write("No past appointments yet — nothing to rebook.")
    else:
        due_now = due[due["days_until_due"] <= 0]
        due_soon = due[(due["days_until_due"] > 0) & (due["days_until_due"] <= 7)]
        c1, c2 = st.columns(2)
        c1.metric("Due to rebook now (sample)", len(due_now))
        c2.metric("Due in the next 7 days (sample)", len(due_soon))
        show = due[due["days_until_due"] <= 7].copy()
        if show.empty:
            st.write("Nobody is due in the next 7 days — the next rebook is "
                     f"{due.iloc[0]['due_date']} ({due.iloc[0]['client']}, "
                     f"{due.iloc[0]['service']}).")
        else:
            show["when"] = show["days_until_due"].apply(
                lambda d: "Due now" if d <= 0 else f"Due in {d} day(s)")
            st.dataframe(show[["client", "service", "last_date", "due_date", "when"]],
                         use_container_width=True)
            first = show.iloc[0]
            st.markdown("**📱 Rebook text — ready to send (preview, not sent yet):**")
            st.code(f"Hi {first['client']}! It's time for a fresh "
                    f"{first['service']} — your last one was {first['last_date']}. "
                    f"Book your next appointment before the books fill up. "
                    f"Reply to this text to rebook.")
    st.write("How long each style lasts — starter numbers, tell Muse if any "
             "are wrong and she will change them:")
    st.table(pd.DataFrame(
        [{"Service": s, "Lasts": f"{d} days"} for s, d in REBOOK_DAYS.items()]))
    # Glow Chat notifications — questions the chat could not answer, so the
    # stylist can reply herself. The chat never guesses at her schedule.
    st.subheader("💬 Glow Chat — questions needing your reply")
    notes = load_chat_notifications()
    waiting = [n for n in notes if not n.get("handled")]
    if not waiting:
        st.write("No questions waiting — Glow Chat answered everything so far.")
    else:
        st.write(f"{len(waiting)} question(s) Glow Chat couldn't answer — it "
                 f"told the client you'd reply yourself:")
        for n in waiting:
            st.write(f"- “{n.get('question', '')}” (asked {n.get('asked_on', '')})")
        if st.button("Mark all as handled"):
            for n in notes:
                n["handled"] = True
            save_chat_notifications(notes)
            st.rerun()

# ------------------------------------------------------- Booking page ------
elif nav == "Booking page editor":
    st.header("Booking page editor — built in, no Etsy / Canva round-trip")
    st.write("Change your booking page here and it changes for clients immediately. "
             "In Acuity this meant buying a template on Etsy, editing it in Canva, "
             "re-downloading it and re-uploading it to Acuity for every little change. "
             "Here you pick a template and edit the words — no other app needed.")
    uploaded = st.file_uploader(
        "Your photo — shows in the arched frame on the Elegant Brown template",
        type=["jpg", "jpeg", "png"])
    if uploaded is not None:
        photo_path = Path(__file__).parent / "data" / "stylist_photo.jpg"
        photo_path.parent.mkdir(parents=True, exist_ok=True)
        photo_path.write_bytes(uploaded.getvalue())
        save_page({**page, "photo_file": "data/stylist_photo.jpg"})
        st.success("Photo saved — it will show in the Elegant Brown template.")
        st.rerun()
    template_keys = list(TEMPLATES)
    template_labels = [TEMPLATES[k]["label"] for k in template_keys]
    current_template = page.get("template", "bold-black")
    current_idx = template_keys.index(current_template) if current_template in template_keys else 0
    with st.form("page_form"):
        st.subheader("Template — pick a look")
        template_choice = st.selectbox(
            "Template", template_labels, index=current_idx)
        st.write(TEMPLATES[template_keys[template_labels.index(template_choice)]]["description"])
        st.subheader("About your studio")
        studio = st.text_input("Studio name", value=page["studio_name"])
        tagline = st.text_input("Tagline", value=page["tagline"])
        welcome = st.text_area("Welcome message", value=page["welcome"])
        about = st.text_area("About me — shown under Meet your stylist", value=page.get("about", ""), height=100)
        location = st.text_input("Location", value=page.get("location", ""))
        hours = st.text_input("Hours", value=page.get("hours", ""))
        contact_email = st.text_input("Contact email", value=page.get("contact_email", ""))
        instagram = st.text_input("Instagram", value=page.get("instagram", ""))
        st.subheader("Deposit & policies")
        deposit = st.text_area("Deposit / payment", value=page.get("deposit", ""), height=80)
        policies = st.text_area("Booking policies", value=page.get("policies", ""), height=140)
        st.subheader("Services and prices — edit to your real menu")
        edited = []
        for i, s in enumerate(page["services"]):
            col1, col2, col3 = st.columns([3, 1, 1])
            name = col1.text_input(f"Service {i+1}", value=s["service"], key=f"name{i}")
            dur = col2.number_input("Minutes", value=int(s["duration_min"]), key=f"dur{i}")
            price = col3.number_input("Price ($)", value=int(s["price_usd"]), key=f"price{i}")
            edited.append({"service": name, "duration_min": int(dur), "price_usd": int(price)})
        if st.form_submit_button("Save booking page"):
            save_page({**page, "template": template_keys[template_labels.index(template_choice)],
                       "studio_name": studio, "tagline": tagline,
                       "welcome": welcome, "about": about, "location": location,
                       "hours": hours, "contact_email": contact_email,
                       "instagram": instagram, "deposit": deposit,
                       "policies": policies, "services": edited})
            st.success("Saved — your booking page and template are updated in the app.")
            st.rerun()
    st.subheader("📸 Book the Look gallery — your finished styles")
    st.write("Add a photo of a finished style and link it to the service it is. "
             "Clients tap the look on your booking page and that exact service is "
             "filled into the booking form — no DMs about specific hairstyles. "
             "For now you add the photos yourself here; connecting Instagram so it "
             "updates automatically is the next step.")
    looks = page.get("looks", [])
    for i, look in enumerate(looks):
        col1, col2 = st.columns([3, 1])
        col1.write(f"**{look.get('name', '')}** — {look.get('service', '')}"
                   + (" — photo added" if look.get("photo_file")
                      else " — no photo yet (placeholder shows)"))
        if col2.button("Remove", key=f"remove_look_{i}"):
            save_page({**page, "looks": [l for j, l in enumerate(looks) if j != i]})
            st.rerun()
    look_name = st.text_input("Look name", placeholder="e.g. Silky Frontal")
    look_service = st.selectbox("Service this look books",
                                [s["service"] for s in page["services"]])
    look_photo = st.file_uploader("Photo of the finished style",
                                  type=["jpg", "jpeg", "png"], key="look_photo")
    if st.button("Add this look"):
        if not look_name.strip():
            st.error("Give the look a name first.")
        else:
            photo_file = ""
            if look_photo is not None:
                slug = "".join(c if c.isalnum() else "-" for c in look_name.strip().lower()).strip("-") or "look"
                photo_path = (Path(__file__).parent / "data" / "looks"
                              / f"{slug}-{len(looks) + 1}.jpg")
                photo_path.parent.mkdir(parents=True, exist_ok=True)
                photo_path.write_bytes(look_photo.getvalue())
                photo_file = f"data/looks/{photo_path.name}"
            save_page({**page, "looks": looks + [{"name": look_name.strip(),
                                                  "service": look_service,
                                                  "photo_file": photo_file}]})
            st.success(f"Added {look_name.strip()} to your Book the Look gallery.")
            st.rerun()
    st.subheader("🛍️ Shop & Watch — storefront, products, videos & social")
    st.write("Your Amazon storefront and product links, your prep and aftercare "
             "videos, and your Instagram and TikTok — all on your booking page, "
             "so clients buy the right products and come prepared. Amazon does "
             "not offer a storefront embed, so the page links out to your "
             "storefront and each product. Videos play right on the page once "
             "you paste a YouTube link.")
    shop_storefront = st.text_input("Amazon storefront link",
                                    value=page.get("shop_storefront", ""),
                                    placeholder="https://www.amazon.com/shop/yourname")
    tiktok = st.text_input("TikTok handle (without the @)",
                           value=page.get("tiktok", ""),
                           placeholder="e.g. styledbytesha")
    if st.button("Save shop links"):
        save_page({**page, "shop_storefront": shop_storefront.strip(),
                   "tiktok": tiktok.strip()})
        st.success("Saved — your storefront link and TikTok are updated.")
        st.rerun()
    st.write("**Products — your Amazon picks**")
    products = page.get("shop_products", [])
    for i, prod in enumerate(products):
        col1, col2 = st.columns([3, 1])
        col1.write(f"**{prod.get('name', '')}** — {prod.get('service', '')}"
                   + (" — link added" if prod.get("link") else " — no link yet"))
        if col2.button("Remove", key=f"remove_product_{i}"):
            save_page({**page, "shop_products": [p for j, p in enumerate(products) if j != i]})
            st.rerun()
    prod_name = st.text_input("Product name", placeholder="e.g. Lace adhesive")
    prod_service = st.selectbox("For which service?",
                                [s["service"] for s in page["services"]])
    prod_link = st.text_input("Amazon product link",
                              placeholder="https://www.amazon.com/dp/…")
    if st.button("Add this product"):
        if not prod_name.strip():
            st.error("Give the product a name first.")
        else:
            save_page({**page, "shop_products": products + [{"name": prod_name.strip(),
                                                             "service": prod_service,
                                                             "link": prod_link.strip()}]})
            st.success(f"Added {prod_name.strip()} to your shop.")
            st.rerun()
    st.write("**Videos — prep & aftercare tutorials**")
    videos = page.get("videos", [])
    for i, vid in enumerate(videos):
        col1, col2 = st.columns([3, 1])
        col1.write(f"**{vid.get('title', '')}**"
                   + (" — video added" if vid.get("url") else " — no video link yet"))
        if col2.button("Remove", key=f"remove_video_{i}"):
            save_page({**page, "videos": [v for j, v in enumerate(videos) if j != i]})
            st.rerun()
    vid_title = st.text_input("Video title", placeholder="e.g. How to prep for your appointment")
    vid_url = st.text_input("YouTube link", placeholder="https://www.youtube.com/watch?v=…")
    if st.button("Add this video"):
        if not vid_title.strip():
            st.error("Give the video a title first.")
        else:
            save_page({**page, "videos": videos + [{"title": vid_title.strip(),
                                                    "url": vid_url.strip()}]})
            st.success(f"Added {vid_title.strip()} to your videos.")
            st.rerun()
    st.subheader("Live preview — what a client sees")
    tmpl = TEMPLATES.get(page.get("template", "bold-black"), TEMPLATES["bold-black"])
    st.markdown(
        f"<div style='background:{tmpl['background']};color:#111111;border-left:6px solid {tmpl['accent']};"
        f"padding:16px;border-radius:8px;'><h2 style='color:{tmpl['primary']};margin:0;'>"
        f"{page['studio_name']}</h2><p><i>{page['tagline']}</i></p>"
        f"<p>{page.get('about', '')}</p>"
        f"<p>📍 {page.get('location', '')} &nbsp;•&nbsp; 🕐 {page.get('hours', '')}</p>"
        f"<p>✉️ {page.get('contact_email', '')} &nbsp;•&nbsp; 📸 {page.get('instagram', '')}</p>"
        f"<p><b>Deposit:</b> {page.get('deposit', '')}</p>"
        f"<p><b>Policies:</b> {page.get('policies', '')}</p>"
        f"<p>{page['welcome']}</p></div>",
        unsafe_allow_html=True)
    st.write(f"Template: **{tmpl['label']}** — {tmpl['description']}")
    st.table(pd.DataFrame(page["services"]))

# ---------------------------------------------------------- Reminders ------
else:
    st.header("Reminder texts — edit them, preview them, send them automatically")
    st.write("In Acuity mobile you could not edit the reminder texts or even see what "
             "the client would receive, and no text went out right after booking. "
             "Here you edit the exact words and see the exact message.")
    confirmation_text = st.text_area(
        "Confirmation text (sent automatically, right after booking)",
        value=page.get("confirmation_template", DEFAULT_CONFIRMATION), height=100)
    reminder_text = st.text_area(
        "Reminder text (sent the day before)",
        value=page.get("reminder_template", DEFAULT_REMINDER), height=100)
    if st.button("Save text messages"):
        save_page({**page, "confirmation_template": confirmation_text,
                   "reminder_template": reminder_text})
        st.success("Saved — these are the texts clients will get from now on.")
        st.rerun()
    st.caption("Placeholders you can use: {client}  {service}  {date}  {time}  {stylist}")
    st.subheader("Live preview — exactly what the client receives")
    preview_client = st.text_input("Preview for client", value="Amara")
    preview = render_template(
        reminder_text, client=preview_client,
        service="Haircut + style", stylist=page["stylist"],
        appt_date="Tuesday, November 24, 2026", appt_time="11:00 AM")
    st.code(preview)
    st.caption("In this class demo the reminder text is shown in the app "
               "instead of being sent by SMS — a real SMS send would plug in "
               "here (for example, Twilio) once you add an account. The "
               "confirmation above is emailed to the client when email is "
               "set up (see the guide).")
