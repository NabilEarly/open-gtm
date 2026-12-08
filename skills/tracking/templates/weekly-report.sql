-- Weekly signups by first-touch source. Adjust table and column names to yours.
-- :week_start is the Monday of the week, as a date.
select
  coalesce(nullif(a.ft_source, '') || ' / ' || a.ft_medium, '(no source)') as first_touch,
  count(*)                                                    as signups,
  count(*) filter (where a.activated_at is not null)          as activated,
  count(*) filter (where a.trial_started_at is not null)      as trials,
  count(*) filter (where a.demo_booked_at is not null)        as demos,
  count(*) filter (where a.paid_at is not null)               as paid
from accounts a
where a.created_at >= :week_start
  and a.created_at <  :week_start + interval '7 days'
  and not a.is_test
group by 1
order by signups desc;

-- The share with no source, the number to watch.
select round(100.0 * count(*) filter (where coalesce(ft_source, '') = '') / nullif(count(*), 0)) as pct_no_source
from accounts
where created_at >= :week_start and created_at < :week_start + interval '7 days' and not is_test;

-- Split the no-source signups by how they signed up: a high share in one method points at the leak.
select signup_method, count(*) as no_source
from accounts
where coalesce(ft_source, '') = '' and created_at >= :week_start and created_at < :week_start + interval '7 days' and not is_test
group by 1 order by 2 desc;

-- What people said ("How did you hear about us?").
select coalesce(nullif(self_reported_category, ''), '(no answer)') as said, count(*)
from accounts
where created_at >= :week_start and created_at < :week_start + interval '7 days' and not is_test
group by 1 order by 2 desc;
