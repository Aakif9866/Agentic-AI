# 21-identity-secrets-key-management — code snippets

## 1. API key rules

```json
{ "permissions": { "deny": ["Read(./.env)", "Read(./.env.*)", "Read(./secrets/**)"] } }
```

## 5. The project: Secret Scanner

```bash
# Install as a git pre-commit hook in any repo (blocks commits that contain secrets)
cd /path/to/your/repo
printf '#!/bin/sh\npython3 "%s" --staged\n' "$(realpath /path/to/secret-scanner/scan_secrets.py)" > .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit
```

