# The accuracy test of Dictation's agents

Fifty-nine made-up dictations, each with a key: the facts its document must hold, the claims it must not make, what was
never said. A run sends each dictation through the app's own four agents, with exactly the requests the app makes. Then
a fifth agent, the judge, reads the finished document against the dictation and the key, and says of every entry how it
stands. Code carries, stores and counts. No rule of ours reads a document.

Four of them are addenda, dictated to a document that is signed already. That document stands in the item, and the
agents and the judge read the dictation beside it, as in the app. No kind is heard for an addendum.

A document passes when every fact is right, no forbidden claim stands, nothing is made up, its tables stand as the key
asks and its kind fits. A run speaks for the kinds of document in the set, a tenth of the library's.

| | |
|---|---|
| `set/` | the dictations with their keys. `python3 -I -B cpt-studio/ops/eval_dictation/items.py` checks their form |
| `planted/` | nine finished documents, two of them addenda, with 42 planted mistakes, for the judge alone |
| `run.py` | starts one document after the other, keeps the money, writes the report |
| `inside.py`, `agents.py` | one document, in a closed container of the serving image |
| `judge.py` | what the judge is told, how its answer is read and counted |
| `voice.py` | recordings: their form, a room with noise, the count of words heard otherwise |
| `CHANGES.md` | every repair of a key, with its reason |

## Running it

Everything a run writes goes into its own folder, which only you can open and which lies outside the repository. What is
printed holds ids, counts and money.

```bash
run="python3 -B cpt-studio/ops/eval_dictation/run.py"

# 1. Nothing is sent: scripted answers, on this host, with a Python that has the app's libraries
$run run ~/eval/dry --dry

# 2. The judge first, on the planted mistakes: it has to catch all 42 and find nothing wrong with a clean document
$run run ~/eval/planted --planted --go-on --ledger ~/eval/LEDGER.jsonl --cap 20 --image cpt-studio:<12 digits>

# 3. The set
$run run ~/eval/set --ledger ~/eval/LEDGER.jsonl --cap 20 --image cpt-studio:<12 digits>
```

A run stops at the first document that does not pass; `--go-on` goes past it. The same command again goes on with the
documents that are not finished, and makes one that broke off anew; why it broke off stands in the report, and what its
container wrote in `<name>.err`. `--items eyes-01,urology-01` takes only these. `--chosen` writes each document as if
the doctor had chosen its kind. The exit status is 0 when every document passed.

**The money.** `--ledger` is one file for all runs, `--cap` the most it may ever hold. Each send is reserved at its
worst case before it is made, and one the cap does not hold is not made. The largest reservation is about $1.35: with
less than that left, a run stops. A send whose outcome is not known counts at its worst case and ends the run.

**The judge by hand.** With `--judge-by-hand` no judge is asked. The folder then holds each request as
`<name>.judge.txt`. Write each answer as `<name>.judge.json` beside it, or all of them in one file `{"<name>": answer}`,
and count them:

```bash
$run count ~/eval/set --answers answers.json
```

They are read as strictly as the judge's own. With `--planted --judge-by-hand` nothing is sent at all: like a dry run it
needs no ledger, no cap and no image, but a Python that has the app's libraries.

**Voices.** `--voice FOLDER` takes recordings, `<name>.wav` at 16 kHz, one channel, 16 bits. Each goes through the app's
speech engine, and the agents get its transcript in place of the words. `--noise` puts the recording into a small room
with steady noise first. The report counts the words apart, and another agent, the ear, names what would tell a doctor
something else. To measure the engine take a person's voice, or a vendor's (about $5 for the whole set; nothing here
makes one). A computer's voice made on this host costs nothing and is good for trying the road:

```bash
mkdir -p ~/eval/voices
for f in cpt-studio/ops/eval_dictation/set/*.json; do
  jq -r .dictation "$f" | espeak-ng -v en-us -s 150 --stdout |
    ffmpeg -v error -y -i - -ar 16000 -ac 1 -c:a pcm_s16le ~/eval/voices/"$(jq -r .id "$f")".wav
done
```

## What it costs

Estimates from the token counts of the paid test of 24 December 2026. How long the judge thinks is not measured yet.

| | |
|---|---|
| the four agents, whole set | $6.80, and up to $13 if every document had to be corrected |
| the judge, whole set | about $5 ($3.50 to $8); nothing by hand |
| the judge, planted mistakes | about $2 |
| voices, whole set (2.6 hours) | $0.53 for the speech engine, about $2 for the ear |

## Who reads the results

The person who leads the release reads by hand, in the run's folder, every document that did not pass and every entry
under "lost" and "the key" in `report.txt`: `<name>.judge.txt` holds the dictation, the document and the key together,
`<name>.judge.json` the judge's words. Each is a fault of the agents, of the key or of the judge, and only the first
is one of Dictation. They read a few that passed as well. A question of medicine goes to the owner.

A wrong key is repaired by hand, with a line in `CHANGES.md`; the judge is never loosened for it.

## When it is run again

With each change of a model, of an agent's instruction or of the speech engine, and before Dictation takes a real
patient. The first lines of `report.txt` name the models, the instructions, the tree and the image a run holds for.
After a change of the judge (its instruction or its model) the planted mistakes come first.
