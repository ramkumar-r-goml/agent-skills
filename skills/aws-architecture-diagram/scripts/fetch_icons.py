#!/usr/bin/env python3
"""Download and look up icons for architecture diagrams. Standard library only.

Icon packs, all fetched on demand into a cache folder and never stored in this repo:
  aws     The official AWS Architecture Icons as SVG (current flat-tile style): about 300 service icons, 470 resource
          icons including the General set (User, Users, Document, Client ...), 15 group icons and 26 category icons.
          Taken from the npm package `aws-icons` (MIT wrapper, built from the AWS asset package). The images are
          AWS Architecture Icons, used under AWS's own terms.
  lucide  Generic line icons (user, monitor, search ...) from the ISC-licensed `lucide-static` npm package.
  plantuml  Fallback AWS pack: github.com/awslabs/aws-icons-for-plantuml, 64 px PNG, CC BY-ND 2.0. Used only when
          the aws pack is missing a group icon.

Usage:
  fetch_icons.py setup [aws|lucide|plantuml ...]   download packs (default: aws lucide plantuml)
  fetch_icons.py search QUERY                      list matching icon references
  fetch_icons.py path REF                          print the file for a reference such as aws:ec2
  fetch_icons.py where                             print the cache folder

A reference is `aws:lambda` (short name), `aws:service/AWSLambda` (exact), `aws:resource/Users` (General icon),
`aws:group/AWSCloud`, `lucide:search`, or `file:/path/to/icon.svg`. In the aws pack the folders are
service/, resource/, group/ and category/.
"""
import glob
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile

CACHE = os.environ.get("ARCH_ICON_CACHE") or os.path.join(os.path.expanduser("~"), ".cache", "aws-architecture-diagram")
PACKS = ("aws", "lucide", "plantuml")


def pack_dir(pack):
    return os.path.join(CACHE, pack)


def norm(text):
    return re.sub(r"[^a-z0-9]", "", text.lower())


def _run(cmd, cwd=None):
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if proc.returncode:
        raise RuntimeError("%s failed: %s" % (" ".join(cmd[:3]), (proc.stderr or proc.stdout).strip()[-400:]))


AWS_FOLDERS = {"architecture-service": "service", "resource": "resource", "architecture-group": "group", "category": "category"}


def setup_aws():
    with tempfile.TemporaryDirectory() as tmp:
        _run(["npm", "pack", "aws-icons@3", "--pack-destination", tmp])
        tgz = glob.glob(os.path.join(tmp, "aws-icons-*.tgz"))[0]
        dest = pack_dir("aws")
        shutil.rmtree(dest, ignore_errors=True)
        with tarfile.open(tgz) as t:
            for m in t.getmembers():
                parts = m.name.split("/")
                if m.isfile() and len(parts) == 4 and parts[1] == "icons" and parts[2] in AWS_FOLDERS and m.name.endswith(".svg"):
                    target = os.path.join(dest, AWS_FOLDERS[parts[2]], parts[3])
                    os.makedirs(os.path.dirname(target), exist_ok=True)
                    with t.extractfile(m) as src, open(target, "wb") as out:
                        shutil.copyfileobj(src, out)
    return dest


def setup_lucide():
    with tempfile.TemporaryDirectory() as tmp:
        _run(["npm", "pack", "lucide-static", "--pack-destination", tmp])
        tgz = glob.glob(os.path.join(tmp, "lucide-static-*.tgz"))[0]
        dest = pack_dir("lucide")
        shutil.rmtree(dest, ignore_errors=True)
        os.makedirs(dest)
        with tarfile.open(tgz) as t:
            for m in t.getmembers():
                if m.isfile() and m.name.startswith("package/icons/") and m.name.endswith(".svg"):
                    with t.extractfile(m) as src, open(os.path.join(dest, os.path.basename(m.name)), "wb") as out:
                        shutil.copyfileobj(src, out)
    return dest


def setup_plantuml():
    dest = pack_dir("plantuml")
    shutil.rmtree(dest, ignore_errors=True)
    with tempfile.TemporaryDirectory() as tmp:
        _run(["git", "clone", "--depth", "1", "https://github.com/awslabs/aws-icons-for-plantuml", os.path.join(tmp, "r")])
        shutil.copytree(os.path.join(tmp, "r", "dist"), dest, ignore=shutil.ignore_patterns("*.puml", "*.json"))
    return dest


def list_pack(pack):
    """Return (reference, file) pairs for a pack that is already downloaded."""
    root = pack_dir(pack)
    out = []
    for dp, _, files in os.walk(root):
        for f in files:
            if f.endswith((".png", ".svg")):
                rel = os.path.relpath(os.path.join(dp, f), root)
                ref = os.path.splitext(rel)[0].replace(os.sep, "/")
                out.append(("%s:%s" % (pack, ref), os.path.join(dp, f)))
    return sorted(out)


# Short names people use, mapped to the exact icon. Anything not listed is found by its product name.
ALIASES = {
    "s3": "service/AmazonSimpleStorageService", "glacier": "service/AmazonSimpleStorageServiceGlacier",
    "ec2": "service/AmazonEC2", "lambda": "service/AWSLambda", "fargate": "service/AWSFargate",
    "ecs": "service/AmazonElasticContainerService", "eks": "service/AmazonElasticKubernetesService",
    "ecr": "service/AmazonElasticContainerRegistry", "batch": "service/AWSBatch",
    "rds": "service/AmazonRDS", "aurora": "service/AmazonAurora", "dynamodb": "service/AmazonDynamoDB",
    "documentdb": "service/AmazonDocumentDB", "elasticache": "service/AmazonElastiCache",
    "redshift": "service/AmazonRedshift", "opensearch": "service/AmazonOpenSearchService",
    "athena": "service/AmazonAthena", "glue": "service/AWSGlue", "kinesis": "service/AmazonKinesis",
    "bedrock": "service/AmazonBedrock", "agentcore": "service/AmazonBedrockAgentCore",
    "sagemaker": "service/AmazonSageMakerAI", "textract": "service/AmazonTextract",
    "comprehend": "service/AmazonComprehend", "kendra": "service/AmazonKendra", "rekognition": "service/AmazonRekognition",
    "transcribe": "service/AmazonTranscribe", "translate": "service/AmazonTranslate", "a2i": "service/AmazonAugmentedAIA2I",
    "apigateway": "service/AmazonAPIGateway", "api-gateway": "service/AmazonAPIGateway",
    "cloudfront": "service/AmazonCloudFront", "route53": "service/AmazonRoute53", "vpc": "service/AmazonVirtualPrivateCloud",
    "alb": "service/ElasticLoadBalancing", "elb": "service/ElasticLoadBalancing", "waf": "service/AWSWAF",
    "sqs": "service/AmazonSimpleQueueService", "sns": "service/AmazonSimpleNotificationService",
    "ses": "service/AmazonSimpleEmailService", "eventbridge": "service/AmazonEventBridge",
    "stepfunctions": "service/AWSStepFunctions", "step-functions": "service/AWSStepFunctions",
    "cognito": "service/AmazonCognito", "iam": "service/AWSIdentityandAccessManagement",
    "kms": "service/AWSKeyManagementService", "secretsmanager": "service/AWSSecretsManager",
    "acm": "service/AWSCertificateManager", "guardduty": "service/AmazonGuardDuty", "shield": "service/AWSShield",
    "cloudwatch": "service/AmazonCloudWatch", "cloudtrail": "service/AWSCloudTrail", "xray": "service/AWSXRay",
    "budgets": "service/AWSBudgets", "config": "service/AWSConfig", "ssm": "service/AWSSystemsManager",
    "cloudformation": "service/AWSCloudFormation", "cdk": "service/AWSCloudDevelopmentKit",
    "codepipeline": "service/AWSCodePipeline", "codebuild": "service/AWSCodeBuild", "codecommit": "service/AWSCodeCommit",
    "codedeploy": "service/AWSCodeDeploy", "amplify": "service/AWSAmplify", "appsync": "service/AWSAppSync",
    "transfer": "service/AWSTransferFamily", "organizations": "service/AWSOrganizations",
    "cloud": "group/AWSCloudlogo", "aws-cloud": "group/AWSCloudlogo", "region": "group/Region",
    "vpc-group": "group/VirtualprivatecloudVPC", "account": "group/AWSAccount",
}
KINDS = ("service", "resource", "group", "category")


def _strip(stem):
    return re.sub(r"^(amazon|aws)", "", norm(stem))


def resolve(ref):
    """Return the file for an icon reference, or raise ValueError with suggestions."""
    if ref.startswith("file:"):
        path = os.path.expanduser(ref[5:])
        if not os.path.isfile(path):
            raise ValueError("icon file not found: %s" % path)
        return path
    if ":" not in ref:
        raise ValueError("icon reference %r needs a pack prefix: aws:, lucide:, file:" % ref)
    pack, name = ref.split(":", 1)
    if pack not in PACKS:
        raise ValueError("unknown icon pack %r in %r" % (pack, ref))
    if not os.path.isdir(pack_dir(pack)):
        raise ValueError("icon pack %r is not downloaded. Run: fetch_icons.py setup %s" % (pack, pack))
    entries = [(r.split(":", 1)[1], f) for r, f in list_pack(pack)]
    for key, f in entries:                       # exact path, e.g. service/AWSLambda
        if key.lower() == name.lower():
            return f
    if pack == "aws":
        alias = ALIASES.get(name.lower())
        if alias:
            for key, f in entries:
                if key == alias:
                    return f
        name = name.split("/")[-1]               # old style refs such as compute/ec2 still work by their last part
        alias = ALIASES.get(name.lower())
        if alias:
            for key, f in entries:
                if key == alias:
                    return f
    want = norm(name.split("/")[-1])
    order = {k: i for i, k in enumerate(KINDS)}
    exact = [(k, f) for k, f in entries if norm(k.split("/")[-1]) == want]
    if not exact and pack == "aws":
        exact = [(k, f) for k, f in entries if _strip(k.split("/")[-1]) == want]
    if exact:
        exact.sort(key=lambda kf: (order.get(kf[0].split("/")[0], 9), "rounded" in kf[0], len(kf[0])))
        return exact[0][1]
    near = sorted((k for k, _ in entries if want and want in norm(k)), key=len)[:8]
    raise ValueError("no icon %r in pack %s. Closest: %s" % (name, pack, ", ".join(near) or "none"))


def search(query):
    want = norm(query)
    hits = []
    for pack in PACKS:
        if os.path.isdir(pack_dir(pack)):
            hits += [r for r, _ in list_pack(pack) if want in norm(r)]
    if want in ALIASES:
        hits.insert(0, "aws:" + ALIASES[want] + "   (short name aws:%s)" % want)
    return hits


def main(argv):
    cmd = argv[0] if argv else ""
    if cmd == "setup":
        packs = argv[1:] or ["aws", "lucide", "plantuml"]
        fns = {"aws": setup_aws, "lucide": setup_lucide, "plantuml": setup_plantuml}
        failed = 0
        for p in packs:
            if p not in fns:
                print("unknown pack: %s" % p, file=sys.stderr)
                return 2
            try:
                print("%s: %s" % (p, fns[p]()))
            except (RuntimeError, OSError, IndexError) as e:
                failed += 1
                print("%s: FAILED: %s" % (p, e), file=sys.stderr)
        return 1 if failed else 0
    if cmd == "search" and len(argv) == 2:
        hits = search(argv[1])
        print("\n".join(hits) if hits else "no match (run setup first?)")
        return 0
    if cmd == "path" and len(argv) == 2:
        try:
            print(resolve(argv[1]))
        except ValueError as e:
            print(e, file=sys.stderr)
            return 1
        return 0
    if cmd == "where":
        print(CACHE)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
