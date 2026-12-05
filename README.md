# FlatFigure

A hedged number is not a fact. One question, asked about one document and nothing else:

        which figures in this text are stated flatly, and which arrive qualified?

    document  ->  contract numbers the sentences
              ->  model names the sentences that state a figure
              ->  code runs a closed marker list over each sentence
              ->  FLAT | HEDGED | MIXED | NO_FIGURES | UNUSABLE

## Why that matters

Estimates become commitments one sentence at a time. "Revenue was approximately 1,200
thousand." "Headcount is expected to reach 47." "Losses of up to 3 million." Six weeks later a
payout contract, a treasury report or a diligence memo reads the number and drops the word in
front of it. The figure was never a fact; it was a range with a marker on it, and the marker is
the first thing a reader discards.

This contract refuses to discard it. It stores the marker next to the figure it qualified, so
the reason a number was called qualified is on chain and readable:

    verdict_of("f2")   ->  MIXED
    flat_of("f2")      ->  s1:1200
    hedged_of("f2")    ->  s2:3000
    marked_of("f2")    ->  s2=up to
    is_flat("f2")      ->  false

## Live on Studio

    contract       0xb9316AaD2c4C613bD4C3945e2C7354194Efc9C70
    explorer       https://explorer-studio.genlayer.com/address/0xb9316AaD2c4C613bD4C3945e2C7354194Efc9C70
    deploy tx      0x0506bc7f5825eb268ea3ab1fc305e19a629c9aef14624d2f26f260225b7e499f
    owner          0x74b60694EfBBCF6B5F78240Ed61139282b4C17A9
    site_label     treasury

Two cases were checked, one with plain figures and one with a qualified figure:

| case | what the document states | verdict | flat | qualified | markers | counts | is_flat |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `f1` | revenue 1,200 and headcount 42, both plainly | `FLAT` | `s1:1200\|s2:42` | `` | `` | `2,0` | `true` |
| `f2` | revenue 1,200 plainly, losses of up to 3,000 | `MIXED` | `s1:1200` | `s2:3000` | `s2=up to` | `1,1` | `false` |

`is_flat` also returns `false` for a case id that was never registered.

## What the classification actually is

The model answers one narrow question: *which numbered sentences state a figure?* It never
sees the words FLAT, HEDGED or MIXED, never sees the marker list, and never classifies
anything. Everything after the agreed reading is contract code:

1. `_units` splits the text into numbered sentences and folds it to lower case. A document the
   contract cannot number in full is refused, never trimmed.
2. `_figures` reads the numbers out of the sentence and canonicalises `1,200` to `1200`. A
   sentence the model named that holds no figure never counts, so naming is not enough.
3. `_marker` walks the closed marker list over the sentence **as whole-word sequences**, so
   `up to` fires only on those two words and `update` is not a marker.
4. A marker qualifies a figure only when it sits next to it: within three words before the
   figure, or within two words after it. "A report about the quarter states revenue of 1,200"
   is `FLAT`, because `about` never reaches the figure.
5. The verdict, both lists and the boolean are computed from the agreed sentence numbers.

The compared value between validators is the contract's own print of the reading, `s1+s2`,
never free text, so a re-worded or re-punctuated sentence cannot split a vote.

## The four verdicts

    FLAT         every figure in the document is stated plainly; nothing qualified it
    HEDGED       every figure in the document is qualified by a marker
    MIXED        some figures are flat and some are qualified; both lists are named
    NO_FIGURES   the document states no figure at all, so nothing was certified
    UNUSABLE     the reading could not be turned into sentence numbers

`NO_FIGURES` is the designed neutral branch. A document that states no figure has not been
certified as honest, it has simply said nothing to certify, and `is_flat` stays false. That is
why `counts_of` prints `0,0` instead of an empty pass.

## Usage

    check(case_id, text)

    text  "Revenue for the quarter was 1,200 thousand. Losses of up to 3,000 were absorbed."

Views, all read-only: `config`, `site_name`, `case_count`, `verdict_of`, `is_flat`, `flat_of`,
`hedged_of`, `marked_of`, `marker_of`, `counts_of`, `unit_count_of`, `unit_text`, `text_of`.

A consumer reads one boolean: `is_flat(case_id)`. A settlement or valuation contract that
quotes a figure from a report reads it first, and refuses to settle on a number that arrived
with a marker in front of it.

## The marker list, in full

    approximately, approx, about, around, roughly, nearly, almost, circa,
    estimated, estimate, preliminary, provisional, indicative, unaudited,
    projected, expected, anticipated, forecast, guidance, planned, target,
    up to, at most, no more than, not more than

This list is the whole rule, and it is closed on purpose. A document that hedges with a word
outside it is reported `FLAT`: the verdict is a claim about the list, not about English. The
list is printed here so a reader can disagree with the contract by reading it, rather than by
guessing what its prompt said.

## Refusals

    BAD_SITE_LABEL     3-64 characters at deploy
    BAD_CASE_ID        letters, digits, dash, underscore, dot, 1-32 characters
    CASE_EXISTS        a case id is checked once and never overwritten
    BAD_TEXT           under 20 or over 4000 characters
    NO_UNITS           the text holds no words to split
    TOO_MANY_UNITS     more than 60 sentences

A sentence number outside the document, a number given as text, or a boolean in place of a
number is a broken reading and makes the case `UNUSABLE` rather than quietly passing.

## Tests

35 direct-mode tests, no network: the GenVM runs in memory, the model is mocked.

    python3 -m venv .venv
    .venv/bin/pip install -r requirements-dev.txt
    .venv/bin/python scripts/prepare_test_sdk.py
    .venv/bin/pytest tests/direct -q

## Licence

MIT. One contract per week, category 52.
