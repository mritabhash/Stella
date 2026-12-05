# Licence texts kept for packages that ship without them

The build adds these to `THIRD_PARTY_NOTICES.txt` (scripts/third-party-notices.mjs) when the package folder has no licence file of its own.

| Folder | Copied from | Read on |
|---|---|---|
| palm-line-reader | `LICENSE` in github.com/samuelwbarber/palm-line-reader at commit bc48939f4deee6d8ff842bfde499396dab9c4830 | 2026-12-05 |

Not yet kept: onnxruntime-web 1.31.1 declares MIT in its package.json but its npm package has no licence file, and its upstream repository (github.com/microsoft/onnxruntime) answered 404 on 2026-12-05. Copy its LICENSE here from the official source before distributing a build that contains the palm reader.
