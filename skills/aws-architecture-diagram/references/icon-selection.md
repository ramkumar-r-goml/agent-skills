# Choosing the icon for each box

AWS publishes the icons and a diagram guide, and its own blog diagrams follow one pattern. This file records that pattern so every box gets its look by a rule, not by taste. Checked 2026-12-16 against the AWS Architecture Icons page (release of 2026-07-31) and AWS Machine Learning Blog diagrams.

## What AWS blog diagrams do

- AWS services are the coloured square tiles from the service icon set. They carry the colour in the diagram.
- A custom component that no AWS service implements (an Analyzer, a Validator, a Matcher) is a plain white rounded box with its name inside. It has no icon. AWS does not draw a glyph for it.
- People, devices and data use the small dark **General** icons: User, Users, Client, Mobile client, Office building, Document, Documents, Email, Internet, Generic application. There are few of them and they are used only for actors, outside systems and data.
- Steps are dark numbered circles on the arrow, not numbers typed into the arrow label.
- Groups are thin outlines with the official group icon at top-left: AWS Cloud (solid, dark), Region (dashed, teal), VPC (purple), account (pink), generic group (grey, dashed).
- Every icon is the same size. Colour is never changed by the author.

The black line icons in older versions of this skill came from the `lucide` set. It is not an AWS set and its thin glyphs look like sketches next to AWS tiles. Do not use it for anything in the system.

## Decision order for every node

Stop at the first rule that fits.

1. **The source names an AWS service.** Use its service tile: `aws:s3`, `aws:bedrock`. Use the name the source uses. Look it up with `fetch_icons.py search`.
2. **The source names a specific resource of a service** (a Lambda function, an S3 bucket, an API endpoint). Use the service tile unless the resource icon is clearer: `aws:resource/...`. Resource icons are the outline versions of the service colour.
3. **The node is a person, a team, a device, a building, a document or a file feed** outside the system. Use a General icon: `aws:users`, `aws:user`, `aws:authenticateduser`, `aws:client`, `aws:officebuilding`, `aws:document`, `aws:documents`, `aws:email`, `aws:internet`.
4. **The node is a component of the system that the source does not map to an AWS service** (a module, an API, an engine, a queue the source leaves open). Draw a module box: `"kind": "module"`, no icon. This is the normal case for the inside of a backend.
5. **The source names no service for the part.** Draw a module box. Never put a service icon on a part because a service would fit: a guess on the diagram is read as a decision. Use `"dashed": true` on a module for an optional or planned part.
6. **The node is an outside system that is not AWS** (a SaaS tool, a third-party API, GitHub). Use a module box named for it, or an official General icon if one fits (Internet, Client). Never use another company's logo unless the user supplies the file.

If a node needs a `lucide:` icon, one of the rules above was missed. The renderer warns.

## Things that make a diagram look unprofessional

- Mixing colour tiles with thin black glyphs for system components.
- An icon that does not match the component, picked only to fill a gap. A box with a name is better than a wrong icon.
- A service icon on a component the source never named as that service.
- Different icon sizes, or icons stretched, recoloured or cropped.
- Step numbers inside label text instead of badges.
- Labels that are long. Boxes keep 1 to 4 words, arrows 2 to 5 words.

## Finding names

```
python3 scripts/fetch_icons.py search textract
python3 scripts/fetch_icons.py search users
python3 scripts/fetch_icons.py path aws:iam
```

Short names (`s3`, `ec2`, `lambda`, `iam`, `kms`, `apigateway`, `sqs`) are built in. Anything else is matched by the product name with "Amazon" or "AWS" dropped. Folders: `service/` (tiles), `resource/` (General icons and resource icons), `group/`, `category/`. If a service has no icon, use a module box and name the service in the label.
