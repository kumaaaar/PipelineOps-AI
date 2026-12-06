# Runbook: Partial Data Load

Runbook ID: RB-LOAD-001
Failure Category: partial_data_load

## Description
A pipeline terminates before all expected source records have been successfully processed.

## Common Error Messages
- Partial data load
- Record count mismatch
- Pipeline terminated unexpectedly
- PARTIAL_5001

## Investigation Steps
1. Identify the expected source record count.
2. Identify the number of successfully loaded records.
3. Check the failed execution logs.
4. Identify the batch or processing stage where execution stopped.
5. Check whether the target contains partially committed records.

## Possible Root Causes
- Processing error.
- Pipeline interruption.
- Database write failure.
- Invalid records.
- Batch execution failure.

## Recommended Resolution
1. Compare source and target record counts.
2. Identify records that were not successfully loaded.
3. Validate whether previously loaded records were committed.
4. Check whether rerunning could introduce duplicates.
5. Execute a controlled recovery only after validating data consistency.

## Safety Checks
- Never blindly rerun a partial load.
- Check for duplicate records before recovery.
- Validate source and target record counts after completion.
