# Evidence

Everything below was read back from Studio and from the chain, not copied from a screenshot.

    contract     0xb9316AaD2c4C613bD4C3945e2C7354194Efc9C70
    explorer     https://explorer-studio.genlayer.com/address/0xb9316AaD2c4C613bD4C3945e2C7354194Efc9C70
    owner        0x74b60694EfBBCF6B5F78240Ed61139282b4C17A9
    site_label   treasury

## Transactions, in the order they happened

| # | what | tx hash | outcome |
| --- | --- | --- | --- |
| 1 | deploy, `treasury` | `0x0506bc7f5825eb268ea3ab1fc305e19a629c9aef14624d2f26f260225b7e499f` | FINALIZED, contract `0xb9316AaD2c4C613bD4C3945e2C7354194Efc9C70` |
| 2 | `check f1`, plain figures | `0x989e8167888b36196986cdecd2e5afe9fc5ec85568e0f225e5ab891e796fa8ab` | FINALIZED, `FLAT` |
| 3 | `check f2`, one qualified figure | `0xd8beb1378da115cbf3e672f616a450012676616212b9c2a073e79d5fdacfec57` | FINALIZED, `MIXED` |

Three transactions is the whole lifecycle. The contract takes no configuration at all: no
setup call, no roster, no cap, no stored list. `check(case_id, text)` is the only write method.

## State read back from 0xb9316AaD2c4C613bD4C3945e2C7354194Efc9C70

    config()      'treasury|2 cases'
    site_name()   'treasury'
    case_count()  2

| view | `f1` | `f2` |
| --- | --- | --- |
| `verdict_of` | `FLAT` | `MIXED` |
| `is_flat` | `True` | `False` |
| `flat_of` | `s1:1200\|s2:42` | `s1:1200` |
| `hedged_of` | `` | `s2:3000` |
| `marked_of` | `` | `s2=up to` |
| `counts_of` | `2,0` | `1,1` |

    marker_of("f1", 1)  -> ""
    marker_of("f2", 2)  -> "up to"
    unit_count_of("f1") -> 3
    unit_text("f1", 1)  -> "revenue for the quarter was 1,200 thousand"
    unit_text("f2", 2)  -> "losses of up to 3,000 were absorbed by the reserve"

`is_flat("never-seen")` returns `False` and `verdict_of("never-seen")` returns `""`, so a
consumer that asks about a case the contract does not hold gets a refusal, not a pass.

## The two documents

`f1`, plain statements:

    Revenue for the quarter was 1,200 thousand. Headcount closed the quarter at 42 people.
    The board met once in the quarter.

Sentence three states no figure and is not counted even though it is part of the document.
`counts_of` is `2,0`: two figures, both flat, `is_flat` true.

`f2`, one plain statement and one qualified statement:

    Revenue for the quarter was 1,200 thousand.
    Losses of up to 3,000 were absorbed by the reserve.

The second sentence is why the contract exists. `3,000` is a real figure, `up to` is a real
qualifier, and a reader who quotes the first and drops the second turns a ceiling into a
result. `MIXED`, `hedged_of` names `s2:3000`, `marked_of` names `up to`, `is_flat` false.

## The audit path for one marker

    unit_text("f2", 2)  -> "losses of up to 3,000 were absorbed by the reserve"
    marker_of("f2", 2)  -> "up to"

The sentence is readable on chain, the marker is stored beside it, and the rule that put it
there is a closed list printed in the README. A reader can re-run the rule by hand: `up` and
`to` are two whole words, they sit immediately before `3,000`, therefore the figure is
qualified.

## Source integrity

The code in transaction 1 was decoded from the deploy payload: 18102 bytes with `\r\n` line
endings, equal to `contracts/flat_figure.py` on `main` (17627 bytes) after normalising line
endings and dropping the final newline that Studio removes. It contains `def is_flat`, so the
fail-closed consumer surface is what is actually running.

Gates before that deploy: 35 direct-mode tests passed, `genvm-lint check` clean, 14 methods
(13 view, 1 write), `genvm-lint typecheck` clean, ASCII only, 0 non-ASCII bytes in contract and
tests.
