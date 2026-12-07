# GlowBook — a smarter booking app for hairstylists

DAT 230 A7 Grand Finale, Latesha Asare (solo, junior CS).
Proposal deck: simple 6-slide GlowBook proposal (Google Slides), plus the wow slide — submitted 2026-11-23.

## What this is

A working starter for the app in the proposal — not a finished product,
and not a submission yet. It is ready to run, try, and change.

## How to run it (on your Mac)

```bash
cd glowbook-app
pip install -r requirements.txt
streamlit run app.py
```

Then open the address Streamlit prints (usually http://localhost:8501).

Verified 2026-11-23 in Muse's check: Streamlit 1.67.0 + Pandas + Plotly,
the app started and answered HTTP 200, and the booking rules below passed
their checks. You will need to install the requirements once on your own
computer before the first run.

## What is inside

- `app.py` — the Streamlit app (the major external library for A7).
  Five pages in the full app: View my website, Book an appointment,
  Dashboard, Booking page editor, Reminder texts. The client link
  (https://bit.ly/styled-by-tesha) shows only Home and Book an
  appointment.
- `glowbook.py` — the booking rules, kept separate so they can be tested
  and explained: conflict detection, next-free-slot finder, template
  rendering, and a rule-based no-show risk score.
- `data/bookings.csv` — the dataset: 38 synthetic SAMPLE bookings,
  Nov 3–21, 2026, across 10 services. Every client is labelled "(sample)".
  **This is not real client data and is not presented as real anywhere
  in the app.** Replace it with your own bookings when you are ready.
- `data/booking_page.json` — the editable booking page (studio name,
  tagline, welcome message, about, hours, location, contact, deposit
  and policies, template choice, services and prices). Edit it in the app.
  Now uses Latesha's real Styled by Tesha menu, about, hours and
  policies (2026-11-24), plus the general services for other hairstylists.
- `requirements.txt` — streamlit, pandas, plotly.

## The three Acuity frustrations, built in

1. **Website templates (Etsy → Canva → Acuity):** the Booking page editor
   lets you pick an editable template — Bold Black (like Styled by Tesha),
   Glam Gold, Soft Blush, Elegant Brown, Pretty Cream, or Icy Blue — and
   change your studio name, tagline, about,
   hours, location, contact, deposit, policies, services and prices right
   in the app, with a live preview of what a client sees. No template
   to buy, no Canva round-trip.
2. **Reminder texts you cannot edit or preview on mobile:** the Reminder
   texts page lets you edit the confirmation and reminder wording and
   shows a live preview of exactly what the client receives.
   Placeholders: `{client} {service} {date} {time} {stylist}`.
3. **No automatic text right after booking:** booking a client shows the
   confirmation text immediately, as if it had just been sent — on a
   thank-you page of its own, and emailed to the client when email is
   set up (Streamlit Cloud → app settings → Secrets, see FINAL-GUIDE.md
   section 6). In this class demo it is shown in the app rather than sent
   by SMS — a real SMS send (for example, Twilio) would plug in at that
   spot once you add an account. The app says this in plain words on
   the page.

## Booking rules (what the professor can test)

- **No double-booking:** booking an overlapping slot is refused, with
  the conflicting booking named, and the next free slot that day is
  suggested. Back-to-back appointments are allowed.
- **Dashboard (visualisation is the core):** bookings by service, by
  week or by month (pick one), average bookings per weekday, and peak
  start times in regular 12-hour times, all Plotly charts from the dataset,
  plus totals, completed count, no-show rate and sample revenue.
  Sample figures right now: 37 active bookings, 27 completed,
  2 no-shows (5.4%), $3,070 sample revenue from completed bookings.
- **No-show risk:** a transparent rule-based heuristic (long lead time,
  first-time client, evening slot), with its reasons shown. It is
  labelled a heuristic in the app — not a trained model, and not based
  on real client history.

## Catch-up plan — what is next

1. Run it and click through all five pages; try a template in the
   Booking page editor and change one service price, and watch the
   preview change.
2. Real service menu: done 2026-11-24 — your 6 real Styled by Tesha
   services/prices are now first in the menu, with the general
   hairstylist services after them.
3. Decide whether to keep the sample bookings or start the dataset
   from your real bookings (with client names you are comfortable
   using for class).
4. Built since: Book the Look (with your 3 real look photos), Smart
   Rebook, Shop, Glow Chat, and booking fees (same-day +$50
   automatic, squeeze-in +$30 stylist-only). Every service has its own
   Book button too, and booking a service with no look photo asks the
   client for a sample picture of the style she'd like (saved in
   `data/client_photos/`). Logo picked Dec 2 (Gold
   Diamond, black + gold) and in the app header. Next build step, when you
   are ready: add a real SMS send for the
   confirmation text.

## Honest status

Proposal presentation: done and submitted 2026-11-23 (simple 6-slide deck, plus the wow slide, with all three frustrations).
Working app: starter built and verified to run — the five pages above
work end to end on sample data. It is not yet connected to real clients,
real SMS, or real payments, and it does not claim to be.
