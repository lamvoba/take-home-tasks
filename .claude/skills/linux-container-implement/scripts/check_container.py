#!/usr/bin/env python3
"""Check that a Linux image runs safely, reports its health truthfully and stops cleanly.

Usage:
  check_container.py IMAGE --port 8080 --health /healthz --env ConnectionStrings__Db=Server=demo \\
      --required ConnectionStrings__Db --break-env ASPNETCORE_HTTP_PORTS=9090 --forbid 'System\\.Drawing|winspool'

Every container it starts has a random name and is removed at the end. Exit code 0 means that no check failed.
Without --required, --break-env or --forbid the matching check is reported as NOT CHECKED.
"""
import argparse
import json
import re
import subprocess
import sys
import tarfile
import time
import urllib.error
import urllib.request
import uuid

HARDENED = ["--read-only", "--cap-drop", "ALL", "--security-opt", "no-new-privileges"]
results = []
containers = []


def docker(*args, check=True, timeout=120):
    p = subprocess.run(["docker", *args], capture_output=True, text=True, errors="replace", timeout=timeout)
    if check and p.returncode:
        raise RuntimeError(f"docker {args[0]} failed: {p.stderr.strip()[:400]}")
    return (p.stdout + p.stderr) if args[0] == "logs" else p.stdout.strip()


def record(name, passed, detail):
    results.append(passed)
    label = {True: "PASS", False: "FAIL", None: "NOT CHECKED"}[passed]
    print(f"{label:<12} {name}: {detail}", flush=True)


def start(image, env, options):
    name = f"check-{uuid.uuid4().hex[:10]}"
    containers.append(name)
    flags = [part for pair in env for part in ("-e", pair)]
    docker("run", "-d", "--name", name, *options, *flags, image)
    return name


def state(name):
    return json.loads(docker("inspect", "-f", "{{json .State}}", name))


def wait_health(name, wanted, seconds):
    began = time.monotonic()
    while True:
        now = state(name)
        health = (now.get("Health") or {}).get("Status", "none")
        waited = time.monotonic() - began
        if health == wanted or not now["Running"] or waited > seconds:
            return health if now["Running"] else f"exited with {now['ExitCode']}", waited
        time.sleep(0.5)


def fetch(url):
    try:
        with urllib.request.urlopen(url, timeout=5) as response:
            return response.status, response.read(200).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except OSError as e:
        return None, str(e)


def image_files(image):
    name = f"check-{uuid.uuid4().hex[:10]}"
    containers.append(name)
    docker("create", "--name", name, image)
    export = subprocess.Popen(["docker", "export", name], stdout=subprocess.PIPE)
    with tarfile.open(fileobj=export.stdout, mode="r|") as tar:
        names = [member.name for member in tar if member.isfile()]
    export.wait()
    return names


def check(args):
    config = json.loads(docker("image", "inspect", "-f", "{{json .Config}}", args.image))
    details = json.loads(docker("image", "inspect", args.image))[0]
    user = (config.get("User") or "").split(":")[0]
    record("non-root user", user not in ("", "0", "root"), f"image user is {user or 'not set, so root'}")
    has_health = bool(config.get("Healthcheck"))
    record("health check defined", has_health, "present" if has_health else "the image has no HEALTHCHECK")
    print(f"{'INFO':<12} image: {details['Os']}/{details['Architecture']}, {details['Size'] / 1e6:.0f} MB")

    secrets = [value for name, _, value in (pair.partition("=") for pair in args.env) if name in args.required and value]
    baked = json.dumps(config) + docker("history", "--no-trunc", "--format", "{{.CreatedBy}}", args.image)
    leaked = [v for v in secrets if v in baked]
    record("required settings not baked in", not leaked if secrets else None,
           f"{len(leaked)} of {len(secrets)} values found in the image configuration or history" if secrets else "pass --required together with --env")

    if args.forbid:
        workdir = (config.get("WorkingDir") or "/").strip("/")
        app = [f for f in image_files(args.image) if f.startswith(workdir)]
        found = [f for f in app if re.search(args.forbid, f)]
        record("no Windows files", not found, f"{len(app)} files under /{workdir}, matching: {', '.join(found[:5]) or 'none'}")
    else:
        record("no Windows files", None, "pass --forbid with a pattern")

    limits = [*HARDENED, "--memory", args.memory, "-p", f"127.0.0.1::{args.port}"]
    for folder in args.tmpfs:
        limits += ["--tmpfs", folder]
    name = start(args.image, args.env, limits)
    if has_health:
        health, waited = wait_health(name, "healthy", args.timeout)
        record("becomes healthy when restricted", health == "healthy", f"{health} after {waited:.0f} s, read-only, no capabilities, {args.memory}")
    else:
        time.sleep(5)
        record("becomes healthy when restricted", None, "no HEALTHCHECK to wait for")
    if state(name)["Running"]:
        address = docker("port", name, str(args.port)).splitlines()[0]
        status, body = fetch(f"http://{address}{args.health}")
        record("answers from outside", status == 200, f"GET {args.health} gives {status} {body[:80]}")
        began = time.monotonic()
        docker("stop", "-t", "10", name)
        took = time.monotonic() - began
        code = state(name)["ExitCode"]
        record("stops cleanly", code != 137 and took < 9, f"exit code {code} after {took:.1f} s")
    else:
        record("answers from outside", False, "the container is not running; its log ends with:\n" + docker("logs", "--tail", "15", name))
        record("stops cleanly", None, "the container is not running")

    if not args.required:
        record("missing setting is reported", None, "pass --required for each setting the app can't run without")
    for setting in args.required:
        rest = [pair for pair in args.env if pair.split("=", 1)[0] != setting]
        name = start(args.image, rest, HARDENED)
        deadline = time.monotonic() + 20
        while state(name)["Running"] and time.monotonic() < deadline:
            time.sleep(0.3)
        now = state(name)
        named = setting in docker("logs", name)
        record(f"missing {setting} is reported", not now["Running"] and now["ExitCode"] != 0 and named,
               f"{'still running' if now['Running'] else 'exit code ' + str(now['ExitCode'])}, setting {'named' if named else 'not named'} in the log")

    if args.break_env and has_health:
        overridden = {pair.split("=", 1)[0] for pair in args.break_env}
        env = [pair for pair in args.env if pair.split("=", 1)[0] not in overridden] + args.break_env
        quick = ["--health-interval", "1s", "--health-start-period", "1s", "--health-retries", "2"]
        name = start(args.image, env, [*HARDENED, *quick])
        health, waited = wait_health(name, "unhealthy", 30)
        record("health check can fail", health == "unhealthy", f"{health} after {waited:.0f} s with {', '.join(args.break_env)}")
    else:
        record("health check can fail", None, "pass --break-env with a setting that moves the app to another port" if has_health else "the image has no HEALTHCHECK")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("image")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--health", default="/healthz")
    parser.add_argument("--env", action="append", default=[], metavar="NAME=VALUE")
    parser.add_argument("--required", action="append", default=[], metavar="NAME")
    parser.add_argument("--break-env", action="append", default=[], metavar="NAME=VALUE")
    parser.add_argument("--forbid", metavar="REGEX")
    parser.add_argument("--tmpfs", action="append", default=[], metavar="FOLDER")
    parser.add_argument("--memory", default="256m")
    parser.add_argument("--timeout", type=int, default=90)
    args = parser.parse_args()
    try:
        check(args)
    except (RuntimeError, subprocess.TimeoutExpired) as e:
        record("run", False, str(e))
    finally:
        for name in containers:
            subprocess.run(["docker", "rm", "-f", name], capture_output=True)
    print(f"\n{results.count(True)} passed, {results.count(False)} failed, {results.count(None)} not checked")
    sys.exit(1 if False in results else 0)


if __name__ == "__main__":
    main()
