# CodePilot architecture (initial)

## Current implementation

The API layer exposes health and project metadata endpoints. Configuration is loaded using Pydantic Settings. LLM calls are defined by a provider-neutral interface, but no vendor SDK is called yet.

## Intended flow

Repository input -> repository inventory and parsing -> bug hypotheses -> test generation -> candidate patch -> sandboxed test execution -> execution-feedback repair loop -> evidence report.

## Trust boundaries

Repository content and generated code are untrusted. The future execution service must use an isolated container with resource limits, restricted filesystem access, no host credentials, and network disabled by default. No patch should be merged automatically.

## Next milestone

Implement safe repository path validation and Python source inventory without executing repository code.
