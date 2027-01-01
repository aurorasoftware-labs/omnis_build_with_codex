# Security

Please report suspected vulnerabilities privately to the repository owner through GitHub's private vulnerability reporting feature, if enabled, or another private contact channel listed on the owner's GitHub profile. Do not put exploit details, credentials, private repository content, or personal data in a public issue.

Include affected version or commit, reproduction steps, expected and observed behavior, and impact. Do not test against accounts or repositories you do not control.

OMNIS ingests untrusted repository text and can run captured source in a restricted, disposable runner. The API host must not execute ingested code. Keep provider, GitHub, Firebase, and runner credentials outside the frontend and source tree. See [ARCHITECTURE.md](ARCHITECTURE.md) and [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for the intended boundaries. No security certification or universal protection is claimed.
