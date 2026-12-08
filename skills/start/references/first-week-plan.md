# The first-week plan

Write it to `gtm/plan.md`. The order matters more than the dates.

## The order, and why

1. **Tracking first.** No channel runs until its tracking test passes. Without it, a launch, an email campaign or an ad spend cannot be judged, and the work cannot be repeated or stopped on evidence. The most common way go-to-market fails is not weak copy but blind measurement.
2. **AI answers and SEO fixes.** They compound, cost nothing but time, and fix the pages every other channel sends people to. Start with the fixes the audit ranks highest.
3. **Researched outbound.** Cold email once the email links are tagged. Open-source outreach only if the product touches public code.
4. **Launches.** After tracking, and after the site answers the questions launch visitors will ask. Free listings first.
5. **Paid ads last,** and only when the paid-ads readiness check passes. For most companies in their first months it does not, and the plan says what to do first instead.

## Skip what does not fit

| Skip | When |
|---|---|
| oss-outreach | The product does not touch public code (`Product touches public code: no`) |
| Show HN | People cannot try the product without talking to anyone, or there is no founder Hacker News account old enough |
| Product Hunt | The product is a service, a waitlist or not yet usable |
| Cold email | Off limits, or no sending account and none wanted |
| Integration marketplaces | No real integration with that platform |
| Review sites | Fewer than a handful of real customers who would review |
| Paid ads | The readiness check fails, or the ads budget is 0 |

Write each skip in the plan with its reason, so nobody wonders later why a channel was never tried.

## Shape of `gtm/plan.md`

```markdown
# First-week plan for <Company>

Written <date>. Read the profile: gtm/profile.md

## Baselines (<date>)
- Site: <one line: what quick_check found, the worst problem first>
- AI answers: <engine>, 5 buyer questions. Named in <n>, recommended in <n>. Recommended instead: <names>
- Tracking: <signup link keeps its tags | drops them at <hop>>

## Your steps (total <n> minutes)
- [ ] <step with exact link> (<n> min)

## Day 1: tracking
- Agent: ...
- You: ...
- Done when: the tracking test for <channels> has passed and the date is in the profile

## Day 2 and 3: AI answers and SEO
...

## Day 4: outbound
...

## Day 5: launches
...

## Paid ads
Readiness: <pass | not yet, and what to do first>

## Skipped
- <skill or channel>: <reason>
```

## Writing the founder's steps

- Each step is one action with its link and the minutes it takes: "Sign in at <link> and click Verify (1 min)". Never "set up Search Console".
- Put every founder step for the week in one list at the top, so they can be done in one sitting.
- Nothing the founder must do is scheduled before the earliest time in the profile.
- Nothing waits on an account the founder does not have. If a step needs one, give the free path, or move the step later and say why.
