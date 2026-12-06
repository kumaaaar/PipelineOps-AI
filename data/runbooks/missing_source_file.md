# Runbook: Missing Source File

Runbook ID: RB-FILE-001
Failure Category: missing_source_file

## Description
A pipeline fails because an expected input file is unavailable in the configured source directory.

## Common Error Messages
- File not found
- Input file does not exist
- Source file unavailable
- SRC_FILE_2001

## Investigation Steps
1. Identify the expected filename.
2. Check whether the file exists in the configured source directory.
3. Verify the directory path.
4. Check whether the upstream process completed successfully.
5. Review file delivery timestamps.

## Possible Root Causes
- Upstream pipeline has not completed.
- File delivery was delayed.
- Incorrect filename or directory path.
- File transfer failure.

## Recommended Resolution
1. Confirm whether the upstream process completed.
2. Coordinate with the upstream team if delivery is delayed.
3. Verify the expected filename and directory.
4. Confirm that the file is available before retrying ingestion.

## Safety Checks
- Do not create dummy source files.
- Do not process incomplete or unverified input files.
- Confirm file availability before rerunning the job.
