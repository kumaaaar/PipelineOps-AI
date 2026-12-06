# Runbook: Upstream Dependency Not Met

Runbook ID: RB-DEP-001
Failure Category: upstream_dependency

## Description
A job could not start or timed out because a job or feed it depends on had not finished.

## Common Error Messages
- Upstream job not completed
- Dependency not met
- Waiting for dependency timed out
- Predecessor job still running
- DEP_8001

## Investigation Steps
1. Identify which upstream job or feed the message names.
2. Check that job's status and finish time in the scheduler.
3. Compare its finish time with the dependent job's start time or wait limit.
4. Check whether the upstream job failed, is slow, or is waiting itself.

## Possible Root Causes
- The upstream job ran longer than usual.
- The upstream job failed and nobody reran it.
- The schedule leaves too little time between the two jobs.
- A holiday or maintenance window moved the upstream job.

## Recommended Resolution
1. Wait for or fix the upstream job first.
2. Rerun the dependent job only after the upstream job has completed successfully.
3. If the delay repeats, adjust the schedule or add a proper dependency trigger.

## Safety Checks
- Never force the dependent job to run on incomplete upstream data.
- Confirm the upstream data is complete before the rerun.
