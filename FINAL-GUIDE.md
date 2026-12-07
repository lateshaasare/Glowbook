# GlowBook — Final Guide

**DAT 230 A7 Grand Finale — Latesha Asare (solo, junior Computer Science)**
**Due: Monday, December 7, 2026** (moved from December 2 after the in-class presentation)
**GitHub link: https://github.com/lateshaasare/Glowbook**
**Live app: https://glowbook-app.streamlit.app**
**Client booking link: https://bit.ly/styled-by-tesha**
**Proposal: submitted November 23, 2026 (6-slide deck on Google Slides, plus the wow slide)**

> This guide is the final documentation for the ZIP. It says what GlowBook is,
> how to run it, what is built and what is only planned, and how it helps
> hairstylists and their clients. Nothing in it is presented as real that is
> only a sample.

## Links — frontend, backend, and code (what to click)

| Label | Link | Who it is for | What it shows |
|---|---|---|---|
| **Frontend — client booking page** | https://bit.ly/styled-by-tesha | Clients — and the professor, to test booking as a client | Only Home + Book an appointment. A client never sees the Dashboard, Booking page editor, or Reminder texts. |
| **Backend — stylist app (full app)** | https://glowbook-app.streamlit.app | The stylist — and the professor, to grade the full app | All 5 pages: View my website, Book an appointment, Dashboard, Booking page editor, Reminder texts. The live app on Streamlit Cloud is also the backend: it holds the one bookings file, so a booking made on the client link shows up on the Dashboard here. |
| **GitHub — code + history** | https://github.com/lateshaasare/Glowbook | The professor, to read the code and see the commit history | All code, data, assets, and this guide. |

---

## 1. What GlowBook is

GlowBook is a booking app for hairstylists — any hairstylist, not only wig
stylists. A stylist picks a template, edits her studio name, about, services,
prices, hours and policies inside the app, and that becomes her own
client-facing booking website. No template to buy on Etsy, no editing in
Canva, no re-uploading to Acuity.

Styled by Tesha is Latesha's own booking website made with GlowBook — it is
the example inside the app, not the whole product. GlowBook is the platform,
like Acuity. Styled by Tesha is one stylist's page made with it.

### The problem it solves — three real frustrations with Acuity

1. **Website templates cannot be edited in Acuity.** A stylist buys a
   template on Etsy, edits it in Canva, then transfers it back to Acuity.
   Any change means going back to Canva, re-downloading and re-uploading.
2. **Reminder texts are hard to edit on the mobile app.** A stylist cannot
   change the reminder texts on her phone, or even see what the client
   will receive.
3. **No automatic text right after booking.** There is no automatic
   confirmation text sent to the client as soon as they book.

GlowBook builds all three fixes in: an editable booking-page editor with a
live preview, editable reminder texts with a preview of exactly what the
client gets, and a confirmation text shown immediately after booking.

---

## 2. How to run it

On a Mac, in Terminal:

```bash
cd glowbook-app
pip install -r requirements.txt
streamlit run app.py
```

Then open the address Streamlit prints — usually http://localhost:8501.

You only need to install the requirements once. If Terminal says
"Defaulting to user installation because normal site-packages is not
writeable", that is normal on a Mac, not an error.

**Verified:** the app was run on November 24–25, 2026 — Streamlit started,
answered HTTP 200, and test bookings worked, including the double-booking
block (a second 09:00 booking was refused and 11:00 was suggested instead).
On November 30, 2026 the new logic was re-checked directly: booking fees
(same-day +$50, squeeze-in +$30, $120 + $80 = $200 for both), Smart Rebook
(7 clients due to rebook now, 4 more due in the next 7 days on the sample
data), and Glow Chat (answers "Lace Front Install is $120 and takes
180 minutes" from the menu, and does not guess at squeeze-ins).
On December 2, 2026 the client pages were re-checked in a test copy with
real screenshots: the client link opens on Home (stylist, hours, contact
only — no services), Book an appointment shows the services and
everything under them, a test booking (Test Client, Lace Front Install,
Dec 2 at 10:00 AM, $120 + $50 same-day fee = $170) saved with the
client's email and landed on a thank-you page of its own, the time
dropdown shows 10:00 AM–7:00 PM in regular 12-hour times with no
military time, and the Dashboard's new Latest booking card showed that
same test booking. Email sending was checked with no credentials
configured: it fails soft (returns False) and the app shows the
confirmation on screen instead of crashing — real sending needs the
secrets in section 6.

### Requirements

- Python 3 (Streamlit, Pandas and Plotly are installed from
  `requirements.txt`: `streamlit>=1.30`, `pandas>=2.0`, `plotly>=5.0`)
- No account, no database and no payment setup are needed to run the demo.

---

## 3. What is inside the ZIP

| File | What it is |
|---|---|
| `app.py` (1,225 lines) | The Streamlit app. 5 pages in the full app: View my website, Book an appointment, Dashboard, Booking page editor, Reminder texts. The client link shows only Home and Book an appointment (see section 6). |
| `glowbook.py` (595 lines) | The booking rules, kept separate so they can be tested and explained: loading/saving bookings, conflict detection, next-free-slot finder, template rendering, booking fees, Smart Rebook, Glow Chat, a rule-based no-show risk score, and best-effort email sending (confirmation to the client, notification to the stylist). Section comments explain each part. |
| `data/bookings.csv` (38 rows) | The dataset — see section 4. |
| `data/booking_page.json` | The editable booking page: studio name, tagline, about, hours, location, contact, deposit and policies, template choice, the service menu, Book the Look gallery, shop products and videos, and TikTok handle. Edit it in the app, in Booking page editor. |
| `data/looks/` (3 photos) | Latesha's real finished styles for Book the Look — Chocolate Brown Waves, Jet Black Waves, Sleek Straight Frontal (all Lace Front Install). |
| `requirements.txt` | streamlit, pandas, plotly. |
| `README.md` | Shorter run-and-try guide for the app itself. |
| `FINAL-GUIDE.md` | This file — the final documentation for the submission. |
| `assets/logo/` | The chosen GlowBook logo (PNG + SVG) — Gold Diamond, black + gold, picked Dec 2. |
| Proposal deck | The 6-slide proposal on Google Slides (submitted Nov 23), plus the wow slide Latesha added. The deck itself is not re-uploaded here — see the rule in section 7. |

---

## 4. The dataset

`data/bookings.csv` has **38 synthetic SAMPLE bookings, November 3–21, 2026**,
across **10 services** (lace front install, lace front install + styling,
lace front styling / restyle, closure / frontal touch-up, lace front wash +
install, braids / protective style, haircut + style, silk press,
color / highlights, wash + blowout).

- 27 completed, 8 booked, 2 no-shows, 1 cancelled
- No-show rate: 2 of 38 = **5.3%**
- Sample revenue from completed bookings: **$3,070**
- Every client name is labelled "(sample)". This is **not real client data**
  and is not presented as real anywhere in the app.

The booking page itself uses Latesha's **real** Styled by Tesha menu first —
6 real services and prices (Lace Front Install 3h $120, Lace Front Reinstall
previously done by me 2h30 $100, Lace Front Reinstall not previously done by me
3h $130, Closure Install 2h30 $110, Lace Front Updo 4h $145, Lace Front Touch
Ups 45min $60) — followed by 5 general hairstylist services, for a total
of 11 services in the app. Real hours (Mon–Sat, Sundays closed),
Pickerington, Ohio location, deposit and policies are in the app too.

---

## 5. How it meets the marking (evaluation)

| Marking | Weight | How GlowBook meets it |
|---|---|---|
| Functionality & Implementation | 40% | Working Streamlit app: client-facing booking website (Home + Book an appointment on the client link), booking with conflict check and next-free-slot suggestion, date rules (today through Dec 31 of the current year only), 10:00 AM–7:00 PM start times in regular 12-hour time, email field on the booking form, a thank-you page of its own after booking, confirmation email to the client and a notification email to the stylist (sent when email is set up — see section 6), dashboard, editable booking-page templates, editable reminder texts. |
| Major External Library | 20% | **Streamlit** is the major external library, with **Pandas** for the booking dataset and **Plotly** for the charts. |
| Dataset Integration & Quality | 20% | 38-row dataset in `data/bookings.csv`, loaded with Pandas, used for booking, the dashboard and the no-show risk score. Dates, services, durations, prices and statuses are all real fields the app reads — not hard-coded numbers. |
| Visualization | 10% | Dashboard charts (Plotly): bookings by service, by week or by month (pick one), average bookings per weekday, and peak start times in regular 12-hour times, plus a plain-English summary, totals, completed count, no-show rate and sample revenue. |
| Documentation & Presentation | 10% | This guide, the README, comments in the code, and the submitted 6-slide proposal deck. |

### Booking rules the professor can test

- **No double-booking:** booking an overlapping slot is refused, the
  conflicting booking is named, and the next free slot that day is
  suggested. Back-to-back appointments are allowed.
- **Date rules:** the booking form only offers today through Dec 31 of
  the current year — no past dates, and nothing past the current year.
  The same check runs on the server side when the booking is saved, so
  a past date cannot slip through.
- **Booking hours:** start times run 10:00 AM–7:00 PM, every 30 minutes,
  shown in regular 12-hour time — no military time anywhere a client
  sees it (form, free-slot check, thank-you page, confirmation).
- **Confirmation:** the booking form asks for the client's email. After
  booking, the client lands on a thank-you page of its own (what she
  booked, the total, the confirmation, and whether the confirmation
  email is on its way). The stylist gets the booking on her end too:
  an email notification, and the Dashboard's Latest booking card.
- **No-show risk:** a transparent rule-based heuristic (long lead time,
  first-time client, evening slot), with its reasons shown. It is labelled
  a heuristic in the app — not a trained model, and not based on real
  client history.

---

## 6. What is built, and what is only planned (honest status)

**Built and working:** View my website, Book an appointment, Dashboard,
Booking page editor (6 templates — Bold Black, Glam Gold, Soft Blush,
Elegant Brown, Pretty Cream, Icy Blue), Reminder texts (editable and saved),
Book the Look (gallery of finished styles on the booking page — tap a look
and the booking form fills in that exact service with its time and price;
the stylist adds looks and photos herself in the Booking page editor, and
three of Latesha's real finished styles are included, all Lace Front
Install, with their photos in `data/looks/`). Every service is also
bookable on its own — tap Book on any service in the Services sections
and the booking form fills in that service. If the service has no Book
the Look photo, the booking form asks the client for a sample picture of
the style she'd like; it is saved as `data/client_photos/<booking-id>`
and the booking row records its path,
Shop — the products recommended for your style (the stylist's Amazon product links, plus
two video slots — Aftercare and Curling tutorial — that play on the page
once she pastes a YouTube link — all added by the stylist herself in the
Booking page editor. There is no Amazon storefront — she never made one,
and the product links are enough; Amazon does not offer a storefront embed
anyway, so the page links out to each product.
Six Body Wave Amazon products and one Deep Wave TikTok product are already
in, TikTok @0nlytxsh is linked, and the curling tutorial video already
plays on the page — the prep and aftercare video slots and the Amazon
storefront link are still empty),
Smart Rebook (on the Dashboard: how long each style lasts, which clients
are due to rebook now or in the next 7 days, and the rebook text ready to
send as a preview — no real text is sent yet, Twilio is the plug-in point.
The lifespans are starter defaults — Lace Front Install 35 days,
reinstalls 28 days, updos and touch-ups 14 days — Latesha has not
confirmed them yet),
Glow Chat (on the booking page: answers clients' questions about prices,
services, when bookings open, deposit and policies from the stylist's own
data, checks the calendar for what's free on a date, and when it is not
sure it says so and logs the question on the Dashboard so the stylist can
reply herself — it never guesses at her schedule; rule-based, on-page only,
no real DM connection and no AI model),
booking fees — same-day bookings (+$50) are charged automatically when the
appointment is today, and squeeze-ins (+$30) are added by the stylist only,
for a client who DM'd for a slot the website showed as unavailable; the
booking shows the price breakdown (service + fees = total) and the fee is
saved on the booking. No real payment is taken in the app — the money is
still handled outside it (CashApp / cash), as with the deposit,
conflict check, sample dataset and dashboard charts.
Client-only link: classmates book from https://bit.ly/styled-by-tesha
(which forwards to https://glowbook-app.streamlit.app/?client=1). That
link shows ONLY two pages — Home (the top of the website: stylist,
hours, contact) and Book an appointment (services and everything under
them — Book the Look, Shop, Watch, Glow Chat and the booking form) — so
a client never even sees the Dashboard, Booking page editor or Reminder
texts. The plain link (https://glowbook-app.streamlit.app) shows all five
pages — that is the stylist's full app, for the stylist herself and for
the professor grading it. It is a demo split, not security: anyone who
deletes `?client=1` from the link gets the full app, which is fine for a
class demo — it keeps the booking view clean without a password to manage.
Backend: the live app on Streamlit Cloud IS the backend — it runs 24/7
even when Latesha's Mac is closed, and it is the single copy of the
bookings file. A booking made on the client link is saved in that live
copy, so the stylist sees it on the live Dashboard (Latest booking card)
and, once email is set up, as an email notification. The copy on her Mac
is for editing and testing; it does not share bookings with the live
copy. A real database is the documented next step (section 7).
Confirmation email: the booking form asks for the client's email, and
after booking the app sends a confirmation email to the client and a
notification email to the stylist (bookswithtxsh@outlook.com). Sending
is best-effort and needs email set up once, in Streamlit Cloud: app
settings → Secrets, add:

```toml
[email]
smtp_host = "smtp.gmail.com"
smtp_port = 587
smtp_user = "your Gmail address"
smtp_password = "your Gmail app password"
```

The app password comes from Google Account → Security → 2-Step
Verification → App passwords (it is not the Gmail password, and it never
goes in the code or the ZIP). Until that is set up, both emails fail soft
and the thank-you page shows the confirmation on screen instead — the
booking still saves. A question Glow Chat cannot answer is also emailed
to the stylist the same way, and it is logged on the Dashboard either
way.

**Planned, not built yet:** a real DM connection for Glow Chat (so it can
answer clients inside Instagram DMs instead of only on the booking page),
and Try It On (see section 7 for why the full AI version is not
built yet). Connecting Instagram so the Book the Look gallery updates
automatically is also still future — for now the stylist adds the looks
herself.

**Not real yet:** no real SMS and no real payments. The confirmation is
shown on the thank-you page and emailed when email is set up; a real SMS
send (for example, Twilio) would plug in at that spot — the app says this
in plain words on the page. No real payment is taken in the app — the
money is still handled outside it (CashApp / cash), as with the deposit.

---

## 7. Future improvements

1. Real SMS for the confirmation, reminder and Smart Rebook texts
   (Twilio), so clients actually receive them as texts instead of an
   email / an on-screen confirmation — the rebook list and all the
   message previews are already built (see section 6); only the SMS
   sending is still future. The confirmation email is already built
   (see section 6); it only needs the secrets there to switch on.
2. Connect Instagram so the Book the Look gallery updates automatically —
   for now the stylist adds the looks herself.
3. A real DM connection for Glow Chat — the on-page chat is built (see
   section 6); what is still future is answering inside Instagram DMs,
   with the same rules: general questions and the open/closed calendar
   only, and a notification to the stylist otherwise.
4. Real payments and deposits in the app (currently CashApp / cash only,
   handled outside the app).
5. Separate accounts, so each hairstylist gets her own publishable booking
   link — right now the starter shows one stylist (Styled by Tesha).
6. Try It On — kept as a future idea on purpose. The idea: a client
   uploads a selfie and previews a style, length or colour on herself
   before she books, so there are no more "will this suit me?" DMs.
   Why the full version is not built yet: a real try-on needs a
   specialised AI model that can find a face in a photo, separate hair
   from the background, and redraw a new style, length and colour on the
   client's own photo — plus a service to run it, safe handling of
   clients' selfies, and the time and money to build and test it. None of
   that exists in this Streamlit class project, and faking it with a
   colour filter would look wrong and mislead the client, so it is not
   faked here. No starter version is built either — the idea stays as a
   future improvement for a real version of GlowBook, if it ever becomes
   a real app.
7. Shop is built as a starter (see section 6) — the full version
   would be a real Amazon storefront embedded on the page, which Amazon
   does not offer, so links are the real answer there too.
8. A real database (for example, SQLite on the server, or a hosted
   database) as the bookings store, so the copy on Latesha's Mac and the
   live copy share the same bookings instead of each keeping its own
   file. Right now the live app on Streamlit Cloud is the single source
   of truth (see section 6).

---

## 8. Impact toward the common good

Hairstylists — many of them small, home-based businesses like Touched by
Txsh in Pickerington, Ohio — lose time and money to tools they cannot
control: paid templates, reminder texts locked behind a higher plan, and
no automatic confirmation when a client books. Missed or double-booked
appointments cost them income, and confused clients miss prep instructions
and arrive unprepared.

GlowBook gives a stylist control of her own booking page, in plain words she
can edit herself, with clear policies, deposit and prep information clients
can actually see before they arrive. For clients, it means booking the exact
look they want, knowing the price and time up front, and getting a
confirmation right away instead of waiting on a DM reply. That helps small
beauty businesses keep more of what they earn, waste less time on admin,
and serve their clients better — without needing design software or a
more expensive plan to do it.

---

## 9. GitHub

1. GitHub account and repo are done — username `lateshaasare`, repo
   https://github.com/lateshaasare/Glowbook (created November 28, 2026,
   confirmed live and empty, ready for upload).
2. Upload to that repo — do not create a second one.
3. Upload this project in **several commits, in the order it was actually
   built** — do not backdate anything, and do not squash it into one
   last-minute upload:
   - Commit 1: starter app — booking, dashboard, dataset
   - Commit 2: real Styled by Tesha menu + editable templates
   - Commit 3: View my website page + readable-text fix
   - Commit 4: logo (Gold Diamond, black + gold) + this final guide
   - Commit 5: final ZIP-ready check before December 2
4. The repository link is now at the top of this guide —
   https://github.com/lateshaasare/Glowbook — include the same link in
   the final ZIP. The upload in step 3 is done — the repo now holds the
   full project (7 commits as of December 7, 2026).

If GitHub says "Too many requests / secondary rate limit": close the tab,
do not keep clicking or refreshing, wait at least 15 minutes (it can take
up to an hour), then go back **once** and click Sign up — not Sign in
with Google.

---

## 10. Final ZIP checklist (due December 7, 2026)

- [x] All project code (`app.py`, `glowbook.py`, `requirements.txt`)
- [x] All assets (dataset `data/bookings.csv`, booking page
      `data/booking_page.json`, chosen logo in `assets/logo/`)
- [x] This final guide (`FINAL-GUIDE.md`)
- [x] GitHub link (in this guide and in the ZIP)
- [x] Logo picked (Gold Diamond, black + gold) and in the app header + `assets/logo/`; template stays Bold Black (the agreed fallback) unless she picks another in the editor
- [x] Client-only link checked: https://bit.ly/styled-by-tesha shows only Home and Book an appointment; the plain link shows all five pages for the stylist and the professor

## Still to decide before the ZIP is built

- **Template:** Bold Black in `data/booking_page.json` — the agreed fallback,
  since no other template was picked. The other choices are Glam Gold,
  Soft Blush, Elegant Brown, Pretty Cream and Icy Blue — pick one in
  Booking page editor, save, and check it in View my website.
- **Logo:** picked Dec 2 — Gold Diamond in black + gold (the "box one").
  It is in the app header next to the studio name and saved under
  `assets/logo/` (PNG + SVG). Latesha did not like the green versions, so
  all 3 concepts were also rebuilt in black + gold.
- **Do not edit the Google Slides deck from here.** Latesha edits the deck
  directly in Google Slides. Re-uploading a new version replaces the whole
  deck and wipes her edits — give her exact wording in chat instead.

*Guide drafted November 27, 2026 from the actual files in `glowbook-app/`
— line counts, dataset figures and service prices were checked against
`app.py`, `glowbook.py`, `data/bookings.csv` and `data/booking_page.json`
on that date. GitHub link filled in November 29, 2026. Updated
November 30, 2026: line counts corrected (app.py 1,017, glowbook.py 467),
Book the Look / Shop & Watch / Smart Rebook descriptions corrected to
what is actually in the app, and the template list updated to all 6.
The logo is picked (Gold Diamond, black + gold); the template stays Bold Black unless she picks another. Updated
December 2, 2026: client pages split into Home + Book an appointment, date
rules (today–Dec 31), 10:00 AM–7:00 PM 12-hour times, email field +
confirmation email (send-if-configured, see section 6), thank-you page,
Dashboard Latest booking card, Glow Chat email notification, bit.ly client
link, deadline moved to December 7, 2026. Verified in a test copy with
real screenshots (see section 2). Updated December 7, 2026: Dashboard
crash fix (Latest booking falls back to the service price when a booking
has no total yet), double-booking test passed on the Mac copy, links
section added with frontend/backend labels, final checklist completed.*
