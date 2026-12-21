# CYBERGUARD — Your Digital Safety Companion

Interactive mobile-first web prototype based on the supplied six-page mockup brief.

## Run locally

```bash
cd cyberguard
python3 -m http.server 8080 --bind 127.0.0.1
```

Open http://localhost:8080 in your browser. Choose เริ่มต้นใช้งาน to see the splash/onboarding/login flow or ทดลองใช้งานทันที to access the dashboard. No build, backend or installation required.

## Demo walkthrough

1. Open Scan; try the three built-in example URLs (low, suspicious, high).
2. Save a scan result to a new evidence case; add a description, date, optional simulated image or other evidence.
3. Open the case, view its timeline, export its summary, or use Smart Report Assistant to select evidence and generate a downloadable text summary.
4. Open the alert feed and filter/search the sample scam categories. Each of the six categories opens a matching prevention lesson (nine lessons in total).
5. Complete a lesson, answer three quiz questions, and try the scam simulator.
6. Open Package Tracking from the home shortcuts, desktop workspace menu, or Scan page. The tracking number THX-2026-012345 loads a clearly labelled sample shipment timeline; other numbers return a not-found message.
7. Change your mock profile and notification preferences.

## Scope and safeguards

This is a prototype, not a live cybersecurity service. The scanner uses local heuristic rules and reserved example-domain fixtures, does not visit URLs or query external reputation services, and cannot guarantee safety. All alert data are illustrative. Login/registration are simulated; plaintext passwords are not saved; demo registration stores a salted password digest. Activity is shared within the browser, not isolated by account. Evidence and preferences use unencrypted browser localStorage; use fictional information only. Share-to-app is a simulated flow (also supports incoming ?url= links); reporting and notification preferences do not send real reports or push notifications. Export produces a text summary; images are not embedded. Package tracking is a UI prototype with one fixed sample shipment; it does not call AfterShip or carrier APIs and must not be treated as live delivery information. Live tracking requires a provider API and server-side credentials. Future-development features are not implemented.

## Contextual navigation

Page-specific header shortcuts provide quick access to scan history, notification settings, evidence actions, learning progress and the report checklist. Mobile headers remain visible while scrolling.

## QA

```bash
node --check app.js
python3 qa_smoke.py
```

The browser smoke test uses Firefox and geckodriver (available on the development machine), launches a temporary local server, and checks onboarding, mock authentication, the three risk levels, share input, scan-to-evidence-to-report workflow, alert search, lesson/quiz/simulator, profile, persistence, mobile navigation and horizontal overflow at 320 and 390 CSS pixels. Screenshots in qa/ are generated from the actual browser rendering. They show fictional QA data.

## Files

- index.html — entry point
- styles.css — base responsive design system
- fintech.css — v2 consumer fintech layout, Navy header and light task surfaces
- compact.css — v3 compact Navy/Slate Blue refinement; 397 × 689 first-screen layout checked
- app.js — all routes, UI and local demo state
- qa_smoke.py — browser smoke test
- qa/ — browser screenshots

- identity.css / consumer.css — v4/v5 brand and responsive dashboard composition; independent swipeable education banner and custom SVG artwork.\n- tracking.css — responsive package-tracking page with accessible form controls, shipment timeline and mobile layout.

## Mock access (v8)
Login with demo@example.com / 123456 or use the example-fill button. Login validates the form; registration requires matching passwords and creates a browser-local mock account with salted SHA-256 digest. Guest mode remains optional. This is not real security or account isolation: all prototype activity is shared within the browser, and fictional inputs only should be used. Works over localhost or HTTPS; no real authentication service.
