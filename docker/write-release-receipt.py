"""Write GitHub build metadata, not a claim of container runtime validation."""
import json
import os
from pathlib import Path

receipt = {
    'status': 'published-pending-linux-runtime-tests',
    'image': os.environ['IMAGE_NAME'],
    'digest': os.environ['IMAGE_DIGEST'],
    'tags': os.environ['IMAGE_TAGS'].splitlines(),
    'source_commit': os.environ['GITHUB_SHA'],
    'source_ref': os.environ['GITHUB_REF'],
    'platform': 'linux/amd64,linux/arm64',
    'workflow_run': f"{os.environ['GITHUB_SERVER_URL']}/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{os.environ['GITHUB_RUN_ID']}",
    'runtime_tested': False,
    'anonymous_pull_verified': False,
}
Path('docker-image-release.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf8') as summary:
    summary.write('## 镜像已发布，待 Linux 环境测试\n\n')
    summary.write(f"- Image: `{receipt['image']}@{receipt['digest']}`\n")
    summary.write(f"- Commit: `{receipt['source_commit']}`\n")
    summary.write('- Download the docker-image-release artifact and follow docs/docker-linux-deployment.md.\n')
    summary.write('- GHCR package visibility must be public; verify anonymous pull separately.\n')
