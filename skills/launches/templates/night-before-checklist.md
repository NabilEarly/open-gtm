# The night before: {{LAUNCH}} on {{DATE}}

Run this the evening before. If any line fails and cannot be fixed tonight, move to the fallback date: {{FALLBACK_DATE}}.

- [ ] Every tagged link opens the right page and keeps its tags (`check_links.py --register gtm/links.csv`)
- [ ] The tracking gate has passed for every channel on the calendar (`gate.py status`)
- [ ] Signup, or demo booking, works end to end with a test account, and the source lands on the account
- [ ] The first-minute path works without signing in, if the launch promises one
- [ ] The site loads fast on a phone; the pricing page matches facts.md
- [ ] Screenshots and video show the current product
- [ ] Scheduled posts and listings are scheduled for the right time zone
- [ ] Deploy freeze from {{FREEZE_START}} until the day after, except fixes for reported bugs
- [ ] The founder knows when to be online, and for how long
- [ ] Monitoring: uptime alert on, error alerts going to someone awake
