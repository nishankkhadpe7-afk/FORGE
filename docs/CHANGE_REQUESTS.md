
## GitHub repository compatibility

Nishank requested support for any GitHub repository. Git clone covers acquisition, while the fixed Python/pytest stack covers validation for a subset of repositories. The current backend changes share Python import-root handling across the graph, runner, and symbol resolver, and allow a prepared Python test environment.

For broader support, approve runtime adapters for discovery, graph construction, test execution, patch checks, and mutation. Extend repo ingestion to select a runtime and report setup failures, and extend the package contract to capture the test environment and reproduction commands. Prioritize reproducible Python dependency setup, then add TypeScript/JavaScript as the next runtime. Keep acceptance gated on a runnable baseline and equivalent evidence for all 13 gates.

### P0 acceptance case — GitHub URL to a validated task on VEIL

The user clarified that the input is a GitHub URL and the expected output is a validated coding task. A file inventory is an intermediate result. Use `https://github.com/nishankkhadpe7-afk/Veil.git` as the first non-Python acceptance case. Its source snapshot contains 40 TypeScript files, including 11 Vitest test files. A native Vitest baseline is still unverified because this session could not reach the npm registry.

Contract changes needed from the Brain:

- **Repository readiness.** Keep the URL as the sole required input for common repo layouts. Return the pinned commit and detected runtime. Describe which setup step failed (clone, runtime selection, dependency installation, or baseline tests) so the dashboard can give a specific next action.
- **Task package and passport.** The v1 package explicitly requires Python test files and Python environment assets. Define how an additional runtime declares executable test files, runtime and test framework versions, lockfile, and commands that reproduce baseline and feature tests. Keep existing Python packages readable.
- **Validation.** Define equivalent evidence for Node/Vitest at each of the 13 gates. Preserve hidden-test separation and require the visible and hidden feature tests to pass on the reference, fail on the base for behavioral reasons, and pass all regression, mutation, stability and export checks before accepting a task.

Release proof: import a clean GitHub checkout of VEIL by URL, run its real Vitest baseline, generate one task against a deterministic source module, and reproduce all 13 checks from the exported package. Repeat the existing Python demo as the compatibility check. Repositories with unsupported runtimes or without a runnable baseline need actionable diagnostics.
