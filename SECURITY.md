# Public development security boundary

This repository is limited to generic Blender development and synthetic regression fixtures. Do not commit or retrieve proprietary game software, private asset recipes, reference images, configuration databases, production assets or credentials here. No production backlog execution is authorized by the synthetic test.

The allowlisted public files and reachable Git history are scanned before Blender runs. The check fails closed on unexpected paths, binary files, recognizable secret values, private project paths and unapproved workflow features. Public logs contain counts and safe diagnostics only. No workflow artifacts are uploaded to the public repository.

The publishing token is scoped to the private destination and is referenced only in the final publishing step of the protected environment. GitHub Actions default permissions are read-only. Never enable untrusted pull-request execution with publishing credentials. Restrict the environment to main, restrict workflow edits and require trusted review of changes to the workflow and audit code. A branch restriction alone is not sufficient protection.

The static scanner is a heuristic, not a proof of confidentiality. It does not verify organization-level settings, every external cache, deleted references, third-party copies or all possible secret encodings. Any unexpected exposure requires stopping publishing, revoking affected credentials and reviewing GitHub history, logs and artifacts.

Only synthetic test objects are published by the development smoke test; they remain unapproved for production and Unity use.
