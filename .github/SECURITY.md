# Security

## Reporting a vulnerability

Please report a security problem privately: on GitHub, open the repository's **Security** tab and choose **Report a vulnerability**. Do
not open a public issue for it.

Say what an attacker can do, how to reproduce it, and which version you ran (a release tag or a commit). The maintainer will reply,
agree on a fix with you, and publish an advisory with the fixed release. The advisory credits you unless you ask not to be named.

The latest release and `main` get security fixes.

## What matters most

Offerowl holds a person's career history and reads files and web pages they give it, so these matter most:

- a web page, another program or another container that can talk to the panel or the interview view;
- a file or a posting that makes the panel run script, reads a path outside the workspace, or fetches a private address;
- text in a file or a posting that makes the AI backend do more than answer: the backends run with no tools;
- a file or a sentence that leaves the PC in a way the [user guide](../docs/README.md#12-security-and-privacy) does not describe;
- an agent login or a model server's key that can be read from outside the server, or that reaches a log.

The panel listens on `127.0.0.1` only, and it has no login. Publishing its port to a network on purpose is outside what it is built to
protect.
