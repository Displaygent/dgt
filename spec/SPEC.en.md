# DGT code, version dgt/0.8-candidate (specification)

Status: candidate. This is one project's own vocabulary. It is not an official, external or established standard and makes no equivalence claim to any other classification.

A DGT code is a short, stable classification claim made by a publisher about something offered: its market domain, the way it is engaged with, the kind of thing and, optionally, a few slow-changing selection criteria. It is not a product identifier, not evidence that the claim is true, and not a description of current conditions.

## 1. Version routing

Apply in this order. Never trim, lowercase or otherwise normalize input.

1. Reject input that is not a string, is not ASCII, or is longer than 96 characters.
2. If it starts with `8c:`, decode it as 0.8-candidate. If that fails, do not remove the mark and retry.
3. Otherwise accept only one of the 55 plain codes in `versions/0.7-draft2/registry.json`, with the draft2 meaning. All facets are unstated.
4. Reject everything else, including unknown version marks and several codes joined together.

Plain codes keep their bytes and meaning. Nothing is migrated automatically. Eight subtypes added in 0.8 (`gx-??-dgam`, `cx-??-dvid`, `cx-??-eprf`, `px-??-dwtn`, `px-??-dwnv`, `ax-??-pclo`, `ed-??-sskl`, `bx-??-sprs`) exist only with the `8c:` mark. The draft2 decoder rejects every marked code.

## 2. Syntax

`8c:dd-tt-ssss;key=state[;key=state...]` (ABNF: `versions/0.8-candidate/grammar.abnf`)

`dd` is the domain, `tt` the engagement and `ssss` the subtype. One meaning has one spelling:

- Keys are in ascending ASCII order and appear once. List values are in ascending order without repeats.
- A list key always ends with a completeness marker, even with one value. A single-value key never has one.
- No trailing `;`, empty value or space.
- A decoder rejects non-canonical input; it does not repair it. Only an encoder sorts.

The subtype must allow the engagement, the subtype must have a facet set, and every key and value must be listed in that set. A facet set with status `HOLD` is not decodable.

## 3. Value states

| Spelling | Meaning | Where allowed |
|---|---|---|
| `k=v`, `k=a.b!` | asserted by the publisher | any key |
| `k=?` | unknown, or not expressible in this vocabulary | required keys |
| `k=~` | not applicable | keys that allow it |
| key omitted | unstated, therefore unknown | optional keys only |
| `k=n` | asserted no | yes/no keys only |

Absence never means "no". Required keys must be present in every marked code.

## 4. Several values

There is no primary genre or primary value. All asserted values are listed.

- `!`: these are all that apply, within this vocabulary.
- `+`: these apply; there may be others. Use it whenever something that applies is not in the vocabulary.

If two values of a single-value key both apply, do not pick one: write `?` (required key) or omit the key.

Only a `!` list supports the inference that an unlisted value does not apply. For filtering: a listed value matches; an unlisted value with `!` does not match; an unlisted value with `+`, `?` or an omitted key is unknown and should be shown separately rather than silently excluded; `~` is reported as not applicable. A filter value that is not in the key's vocabulary is unknown, never a mismatch. Filtering on a key looks at that key only: a plain code states no facets, so `gx-??-dpuz` without a mark yields "unknown" for the genre key although its subtype already says puzzle.

## 5. Constraints

- **C1** A marked code on a subtype that also has a plain form must add information: at least one asserted value or `~`. On `dpuz`, `g=puz+` alone adds nothing.
- **C2** `gx dpuz`: `g` is a list containing `puz`.
- **C3** `gx dgam`: `g` does not contain `puz`.
- **C4** `px pbok`, `px dbok`: when `f` is `essay`, `nonf`, `poem` or `refr`, `g` is omitted or `~`.
- **C5** Same subtypes: `g=~` only when `f` is `essay`, `nonf`, `poem` or `refr`.
- **C6** `cx dvid`, `cx eflm`: `g=~` only when `st` includes `doc`.
- **C7** `ex pssd`: interfaces must suit the medium: `ssd` allows `nvme`, `sata`, `usb`; `hdd` allows `sata`, `usb`; `card` allows `sd`; `udrv` allows `usb`. With `md=?` there is no restriction.

## 6. What a code never says

Price, discount or free status; stock or bookable slots; opening hours or schedules; release status; purchasability; platform or regional availability; ratings, popularity or recommendation; efficacy, medical or safety claims (including allergens, diet and certification). Put these in a detail record with its own source and date. An engagement such as `sa` (sale) or `rs` (reservation request) describes the kind of offer, not that anything can be bought or booked now.

## 7. Versioning

Store the registry revision or hash together with each code: the meaning of `!` is fixed against the vocabulary at the time of publication. A later revision may add values but does not reuse or redefine them. The `revision` in a decoded result is the registry used to interpret the code, not the one it was published under: pass the stored revision when filtering, so that values added later are unknown rather than excluded. An older decoder rejects a code that uses a newer value.

## 8. Limits of the evidence

`tested-candidate` means the set is exercised by invented fixtures and a deterministic decoder. It does not mean the vocabulary has been validated against real catalogs, real search demand, people or language models.
