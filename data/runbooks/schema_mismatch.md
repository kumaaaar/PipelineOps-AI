# Runbook: Schema Mismatch

Runbook ID: RB-SCHEMA-001
Failure Category: schema_mismatch

## Description
A pipeline encounters an error when the source data structure does not match the expected schema.

## Common Error Messages
- Datatype mismatch
- Invalid column datatype
- Unexpected column
- SCHEMA_3001

## Investigation Steps
1. Identify the affected column.
2. Compare the actual source schema with the expected schema.
3. Check whether any column datatype has changed.
4. Verify whether new or missing columns exist.
5. Review recent source-system changes.

## Possible Root Causes
- Source datatype changed.
- New column introduced.
- Expected column removed.
- Incorrect data mapping.

## Recommended Resolution
1. Validate the source schema with the source owner.
2. Confirm the intended datatype.
3. Review and update the mapping if required.
4. Test the changes in a non-production environment.
5. Validate sample records before rerunning the pipeline.

## Safety Checks
- Do not blindly convert incompatible datatypes.
- Do not ignore unexpected columns.
- Validate mappings before processing production data.
