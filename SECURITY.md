# Security policy

## Supported versions

Fixes are made for the latest release and the `main` branch.

## Report a problem

Please do not describe a vulnerability in a public issue.

Open an [issue](https://github.com/Devilkil/Prompt-to-3d/issues/new/choose) that says only that you have found a security problem, without any details. A maintainer will reply and arrange a private way to share them.

Then include the affected version or commit, the steps to reproduce it, and what an attacker could do. Remove passwords, tokens and server addresses. Please allow time for a fix before you publish. Reporters are credited unless they prefer not to be.

## If you run a server

- Use HTTPS, and list only your own address in `ALLOWED_ORIGINS`.
- Registration is open. Put your own access control in front of a public server.
- Keep `.env` private. If a key was exposed, replace it straight away.
- Give admin access only to accounts that are already registered.

The [deployment guide](docs/deployment.md#before-you-open-it-to-other-people) has a full checklist.
