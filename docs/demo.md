# Demo script (3 minutes)

Goal: show that demand drives the schedule, that the solver reports what it could not cover, and that a worker's change on the phone changes the manager's result.

## Before (5 minutes ahead)

1. **Warm up the API.** Open `https://brigade-api.onrender.com/health` in a browser. Render's free plan sleeps after ~15 min idle and takes 30–60 s to wake. Wait for `ok`.
2. Open the web (`https://brigade.juanchojbarroso.com`) as the **manager** of _Mercado Lunch Bar_, on `/schedule`.
3. On the phone, open `https://mobile.brigade.juanchojbarroso.com` in the browser (or, natively, scan the update's QR code from the README with Expo Go) and pick the worker **Luis Gómez** (Mercado Lunch Bar). Check that his week loads. On the web, a reload signs out: pick him again.
4. Generate the schedule once so there is something to compare against, and note the **shortfall** and **satisfaction** numbers.

## The three minutes

1. **Different demand per restaurant (≈45 s).** In the user switcher choose the manager of _Noche Bistro_. Point at the demand heatmap and the staffing need: dinner-heavy, not lunch-heavy. Switch back to _Mercado Lunch Bar_. "Each restaurant is a tenant; the need comes from its own visitor events."
2. **Generate and read the result (≈60 s).** On `/schedule` click generate. Point at the **shortfall** (need not covered, always reported) and the **satisfaction** (how well preferences were met). "The solver decides; the UI only renders."
3. **Worker changes availability, manager regenerates (≈75 s).** On the phone, as Luis, mark a day he was working as **unavailable** and save. Back on the web, generate again. Show that Luis is no longer on that slot and that shortfall and/or satisfaction moved. "Same rules, new input, new schedule."

## If something goes wrong

- Web shows "may be waking up": wait and use the retry link; the API is waking.
- Expo Go can't load the update (for example, a different SDK version): use the web version, or `pnpm mobile -- --tunnel` (see `apps/mobile/README.md`).
- Data looks odd: demo data is fake and rebuilt from the seed on every API start (`DEMO_MODE`).
