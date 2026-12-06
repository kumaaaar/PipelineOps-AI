# Runbook: Duplicate Records

Runbook ID: RB-DUP-001
Failure Category: duplicate_records

## Description
A load fails or produces wrong totals because the same business key appears more than once in the source or the target.

## Common Error Messages
- Duplicate key value violates unique constraint
- Unique constraint violated
- Primary key violation
- DUP_6001

## Investigation Steps
1. Identify the key and constraint named in the error.
2. Count how many key values occur more than once in the incoming batch.
3. Check whether the same batch was already loaded earlier (a rerun).
4. Check whether the source system re-sent records with the same key.

## Possible Root Causes
- The previous failed run committed some rows and was then rerun.
- The source delivered the same file or batch twice.
- The business key is not unique in the source system.

## Recommended Resolution
1. Isolate the duplicate keys in a staging table.
2. Decide with the data owner which version of each record is correct.
3. Remove or merge duplicates in staging, then load.
4. Consider an upsert instead of a plain insert if reruns are expected.

## Safety Checks
- Never delete from the target before the duplicate keys are confirmed.
- Compare counts before and after the clean-up.
