# Icons and licenses

This is a record for maintainers, not legal advice. Checked 2026-12-02.

## Sources

| Pack | Where it comes from | What it holds | License of the package | Notes |
|---|---|---|---|---|
| `aws` | The PyPI wheel of [`diagrams`](https://pypi.org/project/diagrams/), folder `resources/aws` | About 500 AWS service icons, 300 px PNG, grouped by category | MIT for the package code | The images are AWS Architecture Icons. Their use is governed by AWS's icon terms, not by the package license |
| `lucide` | The npm package [`lucide-static`](https://www.npmjs.com/package/lucide-static), folder `icons` | Generic line icons as SVG, such as user, monitor, search | ISC | Recoloring is allowed. The renderer sets the stroke to the diagram's ink color |
| `plantuml` | [awslabs/aws-icons-for-plantuml](https://github.com/awslabs/aws-icons-for-plantuml), folder `dist` | AWS icons, 64 px PNG | Icons CC BY-ND 2.0, code MIT | Source of the official group icons (AWS Cloud, Region, VPC, account) in the top-left corner of containers, and fallback when `aws` cannot be downloaded. Low resolution. If the pack is missing, containers are drawn without a group icon |

`fetch_icons.py setup` downloads packs into `~/.cache/aws-architecture-diagram/` (set `ARCH_ICON_CACHE` to change it). The wheel is downloaded with `pip download` and unpacked from the archive, so nothing is installed into the Python environment. Icons are never copied into this repo, because the AWS icons carry a no-derivatives term and this repo does not redistribute them.

## What the AWS terms mean in practice

- Free to use in architecture diagrams, documents, and presentations about solutions that use AWS.
- Use the icons as they are. Do not recolor, crop, redraw, or add effects. Resizing in proportion is normal use.
- Do not use an icon in a way that suggests AWS sponsors or endorses the work. Do not use an AWS icon for something that is not that service.
- The renderer adds a small credit line to the footer. Keep it when the diagram is shared.
- The current terms and the official download are on the AWS Architecture Icons page. If a project needs official files or has strict brand review, download the package from AWS and point to a file with `file:/path/icon.png`.

If a legal review is needed, ask the owner. Do not treat this file as the answer.

## Looking up a name

```
python3 scripts/fetch_icons.py search opensearch
python3 scripts/fetch_icons.py path aws:ec2
```

- `aws:ec2` matches by file name. If a name matches nothing, the error lists the closest names.
- `aws:compute/ec2` is the exact path and always wins.
- Some services are filed under their full product name: `aws:analytics/amazon-opensearch-service`, `aws:database/documentdb-mongodb-compatibility`, `aws:ml/bedrock`.
- If the service has no icon in the pack, use a `lucide:` icon and name the service in the label. Do not substitute a different AWS service's icon.

## Common services

| Service | Reference |
|---|---|
| EC2 | `aws:compute/ec2` |
| Lambda | `aws:compute/lambda` |
| S3 | `aws:storage/simple-storage-service-s3` |
| Bedrock | `aws:ml/bedrock` |
| OpenSearch Service | `aws:analytics/amazon-opensearch-service` |
| DocumentDB | `aws:database/documentdb-mongodb-compatibility` |
| CloudWatch | `aws:management/cloudwatch` |
| CodePipeline | `aws:devtools/codepipeline` |

Confirm each with `search` before use, since names in the pack can change between releases.
