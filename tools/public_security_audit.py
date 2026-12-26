#!/usr/bin/env python3
"""Fail-closed public development repository audit; never fetch private source or use secrets."""
import hashlib,json,os,re,subprocess,sys
from pathlib import Path
ALLOW={"tools/manual_geometry.py",".gitignore","README.md",".github/workflows/blender-development-smoke.yml","tools/public_security_audit.py","SECURITY.md"}
WORKFLOW=".github/workflows/blender-development-smoke.yml"
PATTERNS={
    "credential_value":rb"(?:github_pat_[A-Za-z0-9_]{25,}|gh[pousr]_[A-Za-z0-9]{30,}|AKIA[A-Z0-9]{16}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)",
    "private_project_path":rb"(?:MetaLife_" + rb"FIRST_REGION|training_" + rb"library/|training_" + rb"results/|work/metaasset" + rb"builder|recipe_v[0-9]+\.json)",
    "private_project_checkout":rb"github\.com/logical-ship-it/" + rb"MetaLife(?:\.git|/|\s|[\"'])",
}
def git(*args):return subprocess.check_output(["git",*args])
def main():
    issues=[];seen=set();counts={"commits":0,"unique_text_blobs":0,"paths":0,"credential_matches":0,"private_reference_matches":0}
    if os.environ.get("GITHUB_EVENT_NAME") not in ("push","workflow_dispatch"):
        issues.append("untrusted_trigger")
    if os.environ.get("GITHUB_REF")!="refs/heads/main":
        issues.append("untrusted_ref")
    if git("rev-parse","--is-shallow-repository").strip()!=b"false":
        issues.append("shallow_history")
    commits=git("rev-list","--all","HEAD").splitlines()
    counts["commits"]=len(commits)
    for commit in commits:
        for row in git("ls-tree","-rz",commit.decode()).split(b"\0"):
            if not row:continue
            info,path=row.split(b"\t",1)
            mode,kind,sha=info.decode().split()
            counts["paths"]+=1
            # Do not echo unexpected path names or suspect content to public logs.
            if path.decode(errors="replace") not in ALLOW:
                issues.append("unexpected_path:"+hashlib.sha256(path).hexdigest()[:16])
                continue
            if mode not in ("100644","100755") or kind!="blob":
                issues.append("nonregular_file");continue
            if sha in seen:continue
            seen.add(sha)
            raw=git("cat-file","blob",sha)
            counts["unique_text_blobs"]+=1
            if len(raw)>65536 or b"\0" in raw:
                issues.append("binary_or_oversized_blob");continue
            try:raw.decode("utf-8")
            except UnicodeDecodeError:issues.append("non_utf8_blob");continue
            # This scanner contains regex definitions, not matching credentials or private paths.
            for key,pattern in PATTERNS.items():
                matches=len(re.findall(pattern,raw,re.I))
                if matches:
                    counts["credential_matches" if key=="credential_value" else "private_reference_matches"]+=matches
                    issues.append(key+":"+sha[:12])
    wf=Path(WORKFLOW).read_text()
    required=("workflow_dispatch:","contents: read","environment: asset-publishing","persist-credentials: false","fetch-depth: 0","python3 tools/public_security_audit.py","https://api.github.com/repos/logical-ship-it/MetaLife-AssetLibrary")
    for i,fragment in enumerate(required):
        if fragment not in wf:issues.append("missing_policy_fragment:"+str(i))
    forbidden=("pull_request_target:","pull_request:","upload-artifact","secrets.GITHUB_TOKEN","contents: write","repository_dispatch:")
    for i,fragment in enumerate(forbidden):
        if fragment in wf:issues.append("forbidden_workflow_fragment:"+str(i))
    if wf.count("secrets.ASSET_LIBRARY_TOKEN")!=2:issues.append("unexpected_secret_reference_count")
    actions=re.findall(r"(?m)^[ \t]*(?:-[ \t]*)?uses:[ \t]*(\S+)",wf)
    if actions!=["actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683"]:issues.append("unexpected_action_dependency")
    # Scope of static check only; repository administration and external caches are not proven here.
    report={"schema":1,"status":"pass" if not issues else "fail","counts":counts,"issues":sorted(set(issues)),
            "source_commit":os.environ.get("GITHUB_SHA"),"scope":"reachable local Git history and checked-in workflow policy; heuristic content scan"}
    print("PUBLIC_SECURITY_AUDIT",json.dumps(report,sort_keys=True))
    out=Path(os.environ["RUNNER_TEMP"])/"public-security-report.json"
    out.write_text(json.dumps(report,indent=2))
    return bool(issues)
if __name__=="__main__":sys.exit(main())
