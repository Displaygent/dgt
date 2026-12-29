# dgt/0.7-candidate, revision domain-first-draft2 (preserved prior version)

`registry.json` is a byte-identical copy of the earlier registry. SHA-256:

```
5f592ce63a5ccd44e8bab4f558d54e5587232fa1a5f98a70f05bb7e021166ac0
```

It defines the 55 plain codes. Their spelling and meaning do not change in 0.8-candidate. It is a pilot candidate, not an official or external standard.

`grammar.abnf` is the earlier lexical grammar, unchanged. It also describes a `+`-joined multi-code tag and a three-column index row. The 0.8 version router accepts a single code only; handling of joined tags stays with draft2 consumers.
