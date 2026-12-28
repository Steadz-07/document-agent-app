Version: 1.2
Owner: Data Platform team

## Purpose
Runs the nightly loads that move data from source systems into the central data platform.

## Schedule
Jobs start at 02:00 UTC. Each job waits for its upstream dependencies, which are defined in a YAML file.

## Retries and alerts
Failed tasks are retried three times with exponential backoff. A failure after the last retry sends an email alert to the on-call data engineer.

## Logging
Job logs are written to the central logging store, retained for 30 days.

## Out of scope
Real-time streaming loads are handled by a separate service.
