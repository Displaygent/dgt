"""Offline conformance reference for shared meanings. No authority is granted."""

import hashlib
import json
import re
import sys
from pathlib import Path


MAX_INT = 2**53 - 1
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,47}")
URN = re.compile(r"urn:[a-z0-9][a-z0-9.-]{0,30}:[a-z0-9][a-z0-9.-]{0,46}")
HEX = re.compile(r"[0-9a-f]{64}")
FORBIDDEN = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]")
HEADER = {"issuer", "domain", "book", "version", "until"}


def _require(ok):
    if not ok:
        raise ValueError("invalid shared meanings input")


def _match(value, pattern=ID):
    _require(type(value) is str and pattern.fullmatch(value))


def _text(value, limit):
    _require(type(value) is str and 0 < len(value.encode("utf-8")) <= limit)
    _require(value == value.strip(" ") and not FORBIDDEN.search(value))


def _array(value, low=0, high=None):
    _require(type(value) is list and low <= len(value))
    _require(high is None or len(value) <= high)
    return value


def _cbor(value):
    # Validated books contain only arrays and UTF-8 text, with lengths <= 256.
    if type(value) is list:
        major, size, body = 0x80, len(value), b"".join(map(_cbor, value))
    else:
        body = value.encode("utf-8")
        major, size = 0x60, len(body)
    if size < 24:
        return bytes([major + size]) + body
    if size < 256:
        return bytes([major + 24, size]) + body
    return bytes([major + 25]) + size.to_bytes(2, "big") + body


def pin(book):
    """Validate a dictionary and return its SHA-256 pin in lowercase hex."""
    urn, revision, entries = _array(book, 3, 3)
    _match(urn, URN)
    _match(revision)
    codes, definitions = set(), set()
    for entry in _array(entries, 1, 16):
        code, definition, labels = _array(entry, 3, 3)
        _match(code)
        _text(definition, 256)
        _require(code not in codes and definition not in definitions)
        codes.add(code)
        definitions.add(definition)
        for label in _array(labels, 1, 12):
            _text(label, 64)
        _require(len(set(labels)) == len(labels))
    return hashlib.sha256(_cbor(book)).hexdigest()


def _object(pairs):
    obj = dict(pairs)
    _require(len(obj) == len(pairs))
    return obj


def _integer(token):
    _require(token != "-0")
    value = int(token)
    _require(abs(value) <= MAX_INT)
    return value


def _reject_number(token):
    raise ValueError("expected a safe integer")


def _parse(data):
    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=_object,
                          parse_int=_integer, parse_float=_reject_number,
                          parse_constant=_reject_number)
    except RecursionError as exc:
        raise ValueError("excessive nesting") from exc


def _validate_terms(terms, codes):
    pairs = set()
    for item in _array(terms, 1, 256):
        lang, literal, code, source, receipt = _array(item, 5, 5)
        _match(lang)
        _text(literal, 64)
        _match(code)
        _match(source)
        _match(receipt, HEX)
        _require(code in codes and (lang, literal) not in pairs)
        pairs.add((lang, literal))


def issue(book, issuer, domain, until, terms) -> bytes:
    """Encode a proposal without assuming any recipient trust or permissions."""
    _match(issuer)
    _match(domain)
    _require(type(until) is int and 0 < until <= MAX_INT)
    msg = {
        "issuer": issuer, "domain": domain, "book": pin(book), "version": book[1],
        "until": until, "authority": 0, "terms": terms,
    }
    _validate_terms(terms, {entry[0] for entry in book[2]})
    wire = json.dumps(msg, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    _require(1 <= len(wire) <= 65536)
    return wire


def check(wire: bytes, book, context):
    """Check exact wire bytes against local state and return ordered triples."""
    _require(type(wire) is bytes and 1 <= len(wire) <= 65536)
    msg = _parse(wire)
    _require(type(msg) is dict and msg.keys() == HEADER | {"authority", "terms"})
    _require(type(context) is dict and HEADER | {
        "owner", "at", "hash", "sources", "seen", "known"
    } <= context.keys())
    for key in ("issuer", "owner", "domain"):
        _match(context[key])
    _require(context["owner"] != context["issuer"])
    _require(context["book"] == pin(book) and context["version"] == book[1])
    _require(all(msg[key] == context[key] for key in HEADER))
    _require(type(msg["authority"]) is int and msg["authority"] == 0)
    at, until = context["at"], context["until"]
    _require(type(at) is int and type(until) is int and type(msg["until"]) is int)
    _require(0 <= at < until <= MAX_INT)
    digest = hashlib.sha256(wire).hexdigest()
    _require(context["hash"] == digest)
    for item in _array(context["seen"]):
        _match(item, HEX)
        _require(item != digest)

    sources = context["sources"]
    _require(type(sources) is dict)
    for source, languages in sources.items():
        _match(source)
        for language in _array(languages):
            _match(language)
    codes = {entry[0] for entry in book[2]}
    known = {}
    for item in _array(context["known"]):
        lang, literal, code = _array(item, 3, 3)
        _match(lang)
        _text(literal, 64)
        _match(code)
        _require(code in codes and (lang, literal) not in known)
        known[lang, literal] = code

    _validate_terms(msg["terms"], codes)
    result = []
    for lang, literal, code, source, _ in msg["terms"]:
        _require(lang in sources.get(source, ()))
        _require(known.get((lang, literal), code) == code)
        result.append([lang, literal, code])
    return result


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python -B shared_meanings.py FIXTURE.json")
    fixture = _parse(Path(sys.argv[1]).read_bytes())
    actual = check(fixture["wire"].encode("utf-8"), fixture["book"], fixture["context"])
    if actual != fixture["expected"]:
        raise AssertionError("triples differ from fixture")
    print(json.dumps(actual, separators=(",", ":")))
