# Runbook: Database Connection Failure

Runbook ID: RB-DB-001
Failure Category: database_connection

## Description
A pipeline may fail when it cannot establish a connection to its source or target database.

## Common Error Messages
- Database connection timeout
- Connection refused
- Unable to establish database session
- DB_CONN_1001

## Investigation Steps
1. Check whether the database service is available.
2. Verify the configured database hostname and port.
3. Check network connectivity between the pipeline and database.
4. Review connection timeout and configuration settings.
5. Check whether the service account has the required access.

## Possible Root Causes
- Database service temporarily unavailable.
- Network connectivity issue.
- Incorrect connection configuration.
- Database connection limit reached.

## Recommended Resolution
1. Confirm the database service is healthy.
2. Coordinate with the database team if service availability is affected.
3. Validate connection configuration.
4. Confirm connectivity has been restored.
5. Retry the pipeline only after the underlying issue is resolved.

## Safety Checks
- Do not change database credentials automatically.
- Do not restart database services without authorization.
- Validate connectivity before retrying the pipeline.
