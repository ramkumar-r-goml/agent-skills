# Icons and licenses

This is a record for maintainers, not legal advice. Checked 2026-12-16.

## Sources

| Pack | Where it comes from | What it holds | License of the package | Notes |
|---|---|---|---|---|
| `aws` | The npm package [`aws-icons`](https://www.npmjs.com/package/aws-icons), built from the official AWS asset package (checked: version 3.3.0, AWS release 01/30/2026) | About 300 service tiles, 470 resource icons including the General set, 15 group icons, 26 category icons, all SVG | MIT for the package wrapper | The images are AWS Architecture Icons, governed by AWS's icon terms. The current flat-tile style that AWS blogs use. Replaces the older PNG pack from the `diagrams` package, whose icons were the dated rounded-gradient style |
| `lucide` | The npm package [`lucide-static`](https://www.npmjs.com/package/lucide-static), folder `icons` | Generic line icons as SVG | ISC | Not used for system components. The renderer still recolors them if a spec asks for one |
| `plantuml` | [awslabs/aws-icons-for-plantuml](https://github.com/awslabs/aws-icons-for-plantuml), folder `dist` | AWS icons, 64 px PNG | Icons CC BY-ND 2.0, code MIT | Fallback for a group icon (AWS Cloud, Region, VPC, account) that the `aws` pack lacks. Low resolution. If both are missing, containers are drawn without a group icon |

`fetch_icons.py setup` downloads packs into `~/.cache/aws-architecture-diagram/` (set `ARCH_ICON_CACHE` to change it). The aws pack is downloaded with `npm pack` and unpacked from the archive, so nothing is installed. The official download from AWS (aws.amazon.com/architecture/icons) is the source of truth, but its CDN may be blocked in a sandbox; the npm pack carries the same SVG files. Icons are never copied into this repo, because the AWS icons carry a no-derivatives term and this repo does not redistribute them.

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
python3 scripts/fetch_icons.py path aws:s3
```

- `aws:s3` and other short names are built in. Other names match the product name without "Amazon" or "AWS".
- `aws:service/AmazonSimpleStorageService` is the exact path and always wins. Folders: `service/`, `resource/` (General icons and resource icons), `group/`, `category/`.
- Old style refs such as `aws:compute/ec2` still resolve by their last part.
- If the service has no icon, use a module box and name the service in the label. Do not substitute a different AWS service's icon.

## Common services

| Service | Reference |
|---|---|
| EC2 | `aws:ec2` |
| Lambda | `aws:lambda` |
| S3 | `aws:s3` |
| Bedrock | `aws:bedrock` |
| OpenSearch Service | `aws:opensearch` |
| DocumentDB | `aws:documentdb` |
| CloudWatch | `aws:cloudwatch` |
| CodePipeline | `aws:codepipeline` |
| People and systems | `aws:user`, `aws:users`, `aws:authenticateduser`, `aws:client`, `aws:officebuilding`, `aws:document`, `aws:documents` |

Confirm each with `search` before use, since names can change between releases.
