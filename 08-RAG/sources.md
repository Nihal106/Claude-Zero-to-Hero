# INC-042 Checkout incident

## release
At 10:02 UTC the checkout team deployed release v42.

## peak
At 10:05 UTC the checkout HTTP 5xx error rate rose from 1% to 8%.

## rollback
At 10:08 UTC the checkout team rolled back to v41. There was no error rate measurement at the rollback time.

## recovery
At 10:12 UTC the checkout HTTP 5xx error rate measured 1%.

## cause
The root cause of the checkout incident remains unconfirmed. Timing alone cannot establish causation.

# OPS-01 Incident handoff guide

## review
For a checkout handoff, report the observed error rates and timestamps. Separate confirmed observations from hypotheses.

## verification
Before closing an incident, compare service logs with deployment history and verify the recovery with the on-call engineer.

# INC-043 Search incident

## peak
At 10:05 UTC the search HTTP 5xx error rate rose to 3%. Search traffic was independent of checkout.

## recovery
At 10:12 UTC the search HTTP 5xx error rate measured 2%.
