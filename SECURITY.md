# Security policy

FailMatrix sends GitHub authorization only to the GitHub API. It redacts the active token and recognizable secrets in collected evidence and removes terminal control sequences. Review reports before sharing them, especially when analyzing private CI data. Redaction relies on recognized patterns and cannot identify every application-specific secret.

If the repository offers private vulnerability reporting, use **Security → Report a vulnerability**. Otherwise, contact a maintainer privately through an available contact channel.

Include the affected version, impact, and enough detail to reproduce the issue safely. Keep credentials, private CI logs, and vulnerability details out of public issues and pull requests.
