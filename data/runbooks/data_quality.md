# Runbook: Data Quality Validation Failure

Runbook ID: RB-DQ-001
Failure Category: data_quality

## Description
Records were rejected or the job stopped because the data broke a validation rule such as not-null, valid date or allowed range.

## Common Error Messages
- NULL value in NOT NULL column
- Invalid date format
- Validation failed
- Value out of range
- Rejected rows exceed threshold
- DQ_9001

## Investigation Steps
1. Identify the column and the rule that failed.
2. Count and sample the rejected records.
3. Check whether the problem is new (a recent source change) or old.
4. Check whether the rejects come from one source system or one time window.

## Possible Root Causes
- The source started sending empty values for a mandatory field.
- A date or number format changed upstream.
- A new value appeared that the rule does not allow yet.
- A manual data entry error.

## Recommended Resolution
1. Quarantine the rejected records in a reject table.
2. Ask the data owner to correct the data or confirm the rule change.
3. Reload only the corrected records.
4. Add or update the validation rule if the new values are valid.

## Safety Checks
- Never silently drop rejected records.
- Report the reject count to the data owner.
