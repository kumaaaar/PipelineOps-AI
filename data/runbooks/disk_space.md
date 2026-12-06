# Runbook: Disk Space and Storage Quota

Runbook ID: RB-DISK-001
Failure Category: disk_space

## Description
A job fails because the server, staging area or database tablespace has no free storage left.

## Common Error Messages
- No space left on device
- Disk full
- Tablespace is full
- Quota exceeded
- DISK_7001

## Investigation Steps
1. Identify which volume or tablespace is full from the error message.
2. Check current free space and the growth trend over the last days.
3. List the largest folders or tables and check for old staging files and temporary data.
4. Check whether the job's data volume suddenly increased.

## Possible Root Causes
- Old staging or temp files were never cleaned up.
- Log files grew without rotation.
- A data volume spike in the source.
- The storage quota is too small for the workload.

## Recommended Resolution
1. Free space by removing files that are confirmed safe to delete, following the retention policy.
2. Ask the platform team to extend the volume or quota if the growth is genuine.
3. Check the job for partial output left behind by the failed run.
4. Rerun after enough free space is confirmed.

## Safety Checks
- Never delete files that are not confirmed as temporary.
- Check for partial output before rerunning.
