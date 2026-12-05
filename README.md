# Skill Factory

This repository contains the Skill Factory v2.0.0 source package.

## Source archive

The complete upstream package is stored in `source-archive/` as four Base64 parts because the GitHub file-writing integration accepts text content rather than binary file uploads. Reconstruct the original ZIP before extracting it:

```bash
cat source-archive/skill-factory-v2.0.0.zip.b64.part-* | base64 -d > skill-factory-v2.0.0.zip
unzip skill-factory-v2.0.0.zip
```

On PowerShell, concatenate the part files and decode the Base64 text with `[Convert]::FromBase64String(...)`.

The archive contains the full `skill-factory-v2.0/` package. The separate v2.1.0 Git-Native document is a design specification, not an implemented release; it is not represented as v2.1.0 source here.