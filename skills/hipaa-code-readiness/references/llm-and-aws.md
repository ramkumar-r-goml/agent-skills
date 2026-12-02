# LLM, agent, and AWS checks

Use this file when the project calls a model, builds a RAG or agent pipeline, or runs on AWS. Many healthcare AI projects do all three.

## BAA and service coverage

PHI may only go to services covered by a Business Associate Agreement. A BAA is a contract, so the code cannot prove it. The code can show which services receive PHI, so list them.

- Build the list from the scanner's `aws_services` and from the imports, SDK calls, endpoints, and Terraform resources you read.
- For each service that touches PHI, mark: `On the AWS HIPAA Eligible Services Reference`, `Not on it`, or `Check`. Read the current list on the AWS site. Do not rely on memory, because the list changes.
- Third-party endpoints (a model vendor API, an OCR service, an email or SMS provider, an analytics SDK, an error tracker) are `Check` until a BAA is confirmed by the client or the team lead.
- Anything outside AWS that receives PHI is a High finding if no BAA is documented anywhere you can read.

## Model calls

| Check | Evidence to look for |
|---|---|
| What PHI reaches the model | The prompt-building code. Trace each field that goes in. Minimum necessary applies to prompts. |
| De-identification before the call | A redaction or tokenization step, and whether it covers names, dates, IDs, free text |
| Which model endpoint | Bedrock runtime in the client's account and region, or a public API. Note the region. |
| Prompt and response logging | Model invocation logging, app logs, tracing tools (LangSmith, Langfuse, OpenTelemetry), debug prints. These copy PHI into new stores. |
| Data retention at the provider | Provider settings for retention and training use. Code rarely shows it, so mark Not verifiable and name the owner. |
| Guardrails | Input and output filters, PII detection, refusal paths. Presence is a plus, absence is a Medium finding when free text flows in. |
| Output handling | Model output rendered as HTML, run as code, or used in queries without checks |

## Retrieval and memory

- Vector stores and embeddings of PHI are PHI. Check encryption, access control, and per-tenant or per-patient filters on retrieval.
- A shared index without a filter lets one user's query return another patient's text. This is a Critical finding if reachable.
- Conversation memory, caches, and agent scratchpads that hold PHI need retention limits and deletion paths.
- Document stores for uploads (S3, EFS) follow the encryption and public-access checks in `controls.md`.

## Agents and tools

- Each tool the agent can call gets the caller's identity and authorization, not a shared service identity with broad rights.
- Tool calls and their arguments go to the audit record without PHI values.
- Agents cannot send PHI to arbitrary URLs, email, or chat. Look for outbound tools and their allow lists.
- Prompt injection can turn retrieved or uploaded text into instructions. Check that untrusted text is delimited, and that high-impact tools need confirmation.

## AWS configuration worth reading

- S3: block public access, default encryption with KMS, access logging, versioning, lifecycle rules, bucket policies that require TLS.
- RDS and DynamoDB: encryption at rest, TLS connections, private subnets, backup retention, no public access.
- Lambda and ECS: IAM roles scoped to the resources they use, no wildcard actions on PHI stores, secrets from Secrets Manager or SSM.
- API Gateway and ALB: TLS policy, authorizers, WAF, access logs without PHI.
- CloudWatch and CloudTrail: log groups encrypted and retention set, CloudTrail on for data events on PHI buckets, no PHI in log messages.
- Cognito: MFA setting, password policy, token lifetimes.
- Bedrock: invocation logging destination encrypted and access-controlled, guardrails configured, VPC endpoints where used.
