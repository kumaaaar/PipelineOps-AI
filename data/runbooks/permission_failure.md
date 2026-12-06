# Runbook: Permission Failure

Runbook ID: RB-PERM-001
Failure Category: permission_failure

## Description
A pipeline cannot read or write a resource because the configured service account lacks the required permissions.

## Common Error Messages
- Access denied
- Permission denied
- Unauthorized access
- PERM_4001

## Investigation Steps
1. Identify the resource that generated the error.
2. Identify the service account used by the pipeline.
3. Check the required access permissions.
4. Review recent permission or account changes.
5. Confirm whether the issue occurs during read or write operations.

## Possible Root Causes
- Missing read permission.
- Missing write permission.
- Service account configuration issue.
- Expired or revoked access.

## Recommended Resolution
1. Identify the minimum permissions required.
2. Submit an access request through the approved process.
3. Validate the granted permissions.
4. Test the pipeline after access is confirmed.

## Safety Checks
- Never expose passwords or access tokens.
- Do not bypass access controls.
- Follow the principle of least privilege.
