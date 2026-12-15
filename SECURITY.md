# Security policy

## Reporting a vulnerability

Please report security issues by email to **security@coelevate.ai**.

Do not open a public issue or pull request: issues are disabled on this repository and external
pull requests are not accepted.

In your report, please include:

- the affected version and how you installed it: for the plugin or a skill, the `version` in
  `.claude-plugin/plugin.json`; for the command-line client, the output of `coelevate --version`,
- what you found and the steps to reproduce it,
- the impact you expect.

Never include credentials or customer data in a report. If reproducing the problem needs a secret,
say so and we will agree a safe way to handle it.

We will acknowledge your report and keep you informed until it is resolved.

## Scope

In scope, everything in this repository:

- the skills and the Claude Code plugin (with its session-start hook and the install bundle), including
  any instruction in them that could lead an agent to leak a credential, follow instructions found in
  retrieved content, or publish context without a human;
- the command-line client in `cli/`, meaning its source and the released wheel and sdist.

The Coelevate hosted service is not part of this repository. If you find a vulnerability in the
service itself, report it to the same address.

## Supported versions

Only the latest release receives fixes. The project is pre-1.0 and its interface may still change.
