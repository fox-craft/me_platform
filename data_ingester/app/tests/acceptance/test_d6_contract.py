"""
Deliverable 6 acceptance, contract half — the document and the server describe
the same API.

test_d6_api.py holds the running service to the access reference over HTTP.
This holds the *contract* to the service's source: every route the Vapor app
registers is written down in `api/openapi-access-control.yaml`, and every
operation the document promises is registered. Drift between the two is the
failure this file exists to catch, because a client is written against the
document and a reviewer reads it as the specification of what was built.

Pure text: no YAML parser and no running API, so it runs in `make test`
alongside the rest. It reads the two things that can disagree — the `paths:`
keys of the document and the `application.get(...)` calls of the source — and
nothing else.
"""
import os
import re

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SPEC = os.path.join(ROOT, "api", "openapi-access-control.yaml")
SOURCES = os.path.join(ROOT, "api", "Sources", "App")

METHODS = ("get", "post", "put", "patch", "delete")

pytestmark = pytest.mark.skipif(
    not os.path.isdir(SOURCES), reason="the Vapor sources are not in this checkout"
)


def documented():
    """{(METHOD, path)} from the document's `paths:` block, by indentation."""
    operations, path, inside = set(), None, False
    for line in open(SPEC, encoding="utf-8"):
        if re.match(r"^\w", line):
            inside = line.startswith("paths:")
            path = None
            continue
        if not inside:
            continue
        key = re.match(r"^  (/\S*):\s*$", line)
        if key:
            path = key.group(1)
            continue
        verb = re.match(r"^    (\w+):\s*$", line)
        if verb and path and verb.group(1) in METHODS:
            operations.add((verb.group(1).upper(), path))
    return operations


def registered():
    """{(METHOD, path)} from the route registrations in the Vapor sources.

    `application.get("kpi", ":kpi_id", "compare")` is `GET /kpi/{kpi_id}/compare`.
    Two registrations are built from a Swift interpolation rather than a literal
    — the five export formats — and are normalised to the templated path the
    document carries, which is what they are.
    """
    operations = set()
    call = re.compile(r"application\.(%s)\(([^)]*?)(?:,\s*use:[^)]*)?\)" % "|".join(METHODS))
    for name in sorted(os.listdir(SOURCES)):
        if not name.endswith(".swift"):
            continue
        source = open(os.path.join(SOURCES, name), encoding="utf-8").read()
        for method, arguments in call.findall(source):
            segments, literal = [], True
            for argument in [a.strip() for a in arguments.split(",") if a.strip()]:
                if argument.startswith('"') and argument.endswith('"'):
                    segment = argument[1:-1]
                    segments.append("{%s}" % segment[1:] if segment.startswith(":") else segment)
                elif argument.startswith(".constant("):
                    segments.append(argument[len(".constant("):].strip('()"'))
                else:
                    literal = False
            if literal and segments:
                operations.add((method.upper(), normalise("/" + "/".join(segments))))
    return operations


def normalise(path):
    path = re.sub(r"^/export/(kpi|finance)\..*$", r"/export/\1.{format}", path)
    return path.replace("/export/contributions/{file}",
                        "/export/contributions/{contribution_id}.{format}")


def test_the_contract_documents_every_route_the_server_registers():
    """An endpoint that exists and is not in the document is an endpoint nobody
    reviewed the access rule of."""
    missing = registered() - documented()
    assert not missing, "registered but undocumented: %s" % sorted(missing)


def test_the_server_registers_every_route_the_contract_documents():
    """And the other way: a documented path with no route is a promise the
    service answers 404 to, which a client cannot tell from a scope answer."""
    missing = documented() - registered()
    assert not missing, "documented but not registered: %s" % sorted(missing)


def test_every_schema_the_contract_refers_to_is_defined():
    """A dangling $ref renders as an empty box in a generated client and as
    nothing at all in the rendered document."""
    text = open(SPEC, encoding="utf-8").read()
    for kind in ("schemas", "parameters", "responses"):
        defined = set(re.findall(r"^    (\w+):$", section(text, kind), re.M))
        used = set(re.findall(r"#/components/%s/(\w+)" % kind, text))
        assert not used - defined, "undefined %s: %s" % (kind, sorted(used - defined))


def section(text, name):
    """The body of one `components:` sub-block, up to the next one."""
    start = text.index("\n  %s:\n" % name)
    rest = text[start + 1:]
    end = re.search(r"^  \w+:$", rest[len("  %s:\n" % name):], re.M)
    return rest if end is None else rest[: end.start() + len("  %s:\n" % name)]
