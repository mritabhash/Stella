# Phase 1 handover

The local saved-profile Dasha acceptance consultation passes in Chromium. Start the chat and model with scripts/start_ai_services.ps1 and the frontend and calculation service with npm run dev:all. Once both services are listening, run npm test, npm run test:engine, npm run build and node scripts/profile-chat-check.cjs. Run scripts/evaluate_phase1.py from the Python environment to collect a separate live language sample.

The next open evaluation is blinded native-speaker review of Kolkata Bengali, Bangladeshi Bengali and Banglish. See evaluation/REVIEW.md and phase1_verified.json. Keep these regression prompts out of training. Use fresh review cases before promoting changes on the strength of this suite.

Chart comparison produces separately calculated values for authorised profiles. Authoritative compatibility and Muhurta interpretation still require sourced rules, reference fixtures and methodological validation. Worldwide birthplace search applies to saved profiles. Direct free-text date and city parsing has a smaller supported vocabulary. Current place-to-zone assignments cannot establish historical boundary changes. Freeform output screening covers known patterns and does not establish general factual verification.
