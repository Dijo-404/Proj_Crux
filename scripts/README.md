# Repository scripts

Reserved for small, portable helpers used by multiple workstreams or CI, such as
contract validation and affected-component checks. Component-specific scripts
stay with their component.

Every script must fail on errors, provide `--help` or usage text, avoid printing
secrets, and be callable through a documented stable command. Do not add a wrapper
that only hides a single obvious tool invocation.
