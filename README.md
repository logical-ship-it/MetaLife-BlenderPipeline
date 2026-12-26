# MetaLife-BlenderPipeline

Public generic Blender development and synthetic regression fixtures only. See SECURITY.md for the confidentiality boundary.

## Manual development (no runner)

1. Install Blender 4.5.3 from the official release, verify its published SHA-256 checksum and record the executable version.
2. In an authorized private workspace, reconcile source-sheet entries, split grouped variants, record source hashes and pixel crop coordinates, and classify output types. Do not copy private inputs here.
3. Prepare independent editable components, materials, rigs, clips and delivery metadata as applicable. Validate the complete batch manifest before construction.
4. For generic synthetic fixtures, invoke the local executable: `blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python build.py`. Save native masters and GLB exports, independently reopen native files and validate exported structure.
5. Preserve private production revisions, scanner evidence, visual review, corrections and hashes in the authorized private workspace. A source commit alone does not prove execution.
6. Keep production and Unity approval false until actual downstream verification.

This procedure does not authorize private input retrieval by the public workflow or change its security policy.
