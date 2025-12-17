<!-- SYNC IMPACT REPORT
Version change: N/A → 1.0.0
Modified principles: N/A (new file)
Added sections: All sections
Removed sections: None
Templates requiring updates: 
- ✅ templates/plan-template.md
- ✅ templates/spec-template.md  
- ✅ templates/tasks-template.md
- ⚠ commands/*.md (to verify)
- ⚠ README.md (to verify)
Follow-up TODOs: None
-->

# Qwen Code Constitution

## Core Principles

### I. Spec-Driven Development (SDD)
Every feature begins as a specification document that defines requirements, interfaces, and acceptance criteria before any code is written. Specifications must be reviewed and approved before implementation begins. This ensures clear understanding of what needs to be built before we invest time in building it.

### II. Tool-First Approach
All capabilities should be accessible through CLI tools and APIs before UI considerations. This ensures automation, testing, and integration capabilities are built-in from the start. Text-based protocols (stdin/stdout) serve as the foundation for reliable communication between components.

### III. Test-First Development (NON-NEGOTIABLE)
Test-driven development is mandatory: specifications → tests → failing tests → implementation → passing tests → refactoring. All code must have corresponding tests that validate behavior against specifications before merging. Unit, integration, and end-to-end tests must cover acceptance criteria.

### IV. Atomic Commits and Changes
Focus on delivering small, focused changes that address specific problems. Each commit should represent a complete, testable unit of functionality or bug fix. Integration testing is required for library contract changes, inter-service communication, and shared schema modifications.

### V. Observability and Transparency
All systems must provide clear logging, metrics, and tracing to enable debugging and monitoring. Systems should be designed such that others can easily understand, audit, and verify behavior. Clear error messages and status reports are mandatory.

### VI. Convention over Configuration
Follow established patterns and conventions within the codebase. When conventions don't exist, establish minimal, clear conventions that others can follow. Reduce cognitive load by maintaining consistent patterns across all components.

## Development Standards

### Code Quality Requirements
- All code must pass linting and formatting checks
- Type safety is enforced where applicable
- Documentation is required for public interfaces
- Security considerations are evaluated for all features
- Performance implications are considered for all changes

### Review Process
- All code changes must pass automated tests
- Peer review is mandatory for all changes
- Changes must align with existing specifications
- Architectural decisions must be documented in ADRs when significant
- All feedback must be addressed before merge

## Governance
The constitution takes precedence over all other development practices. Amendments require explicit documentation with justification, approval from project maintainers, and a migration plan if needed. All pull requests and code reviews must verify compliance with these principles.

**Version**: 1.0.0 | **Ratified**: 2025-12-16 | **Last Amended**: 2025-12-16