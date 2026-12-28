# The accuracy test of Dictation's agents

Sixty-three made-up dictations and five made-up visits, each with a key: the facts its document must hold, the claims it
must not make, what was never said. A run sends each through the app's own four agents, with exactly the requests the
app makes. Then a fifth agent, the judge, reads the finished document against what was said and the key, and says of
every entry how it stands. Code carries, stores and counts. No rule of ours reads a document.

Five of the dictations are addenda, dictated to a document that is signed already. That document stands in the item, and
the agents and the judge read the dictation beside it, as in the app. No kind is heard for an addendum. One dictation,
`units-01`, says nearly every dose and measurement without its unit, as doctors do, and one that may be of either of
two. Another, `dates-01`, is a schedule of infusions over New Year of which the doctor dates the first alone. `dates-02`
is a visit on the day of a third cycle, a day before the rule has it: there the first cycle alone has a date, the one the
doctor gave.

The app tells its agents the day a dictation or a visit was recorded on. Here that is one day for every item, Monday, 28
December 2026 (`RECORDED` in `run.py`), and the judge is told it too. The words of the set are written to fit it.

The visits are recorded whole: a talk of four people with two breaks, a skin biopsy, a talk full of traps, two children
in one recording, and one in which nothing is said for a note. In the place of a dictation such an item has its lines,
each with the number of its voice, and the breaks between them. Some lines stand under another's number on purpose, as a
speech engine puts them there. Its key also names what the talk leaves in doubt, each point with what is right there: a
question to the doctor or an open mark, not silence. A fact of the kind `lesser` may be left out, not told wrong. In the
last visit the writer should find nothing for a note, and then nothing is judged.

Beside the set stand 44 small documents that are finished already, each with what its doctor then did to it by hand, 76
cases in all. In 33 of them a slip of the hand is left, 250 mg typed where 25 was dictated, or something no longer fits
together, the first date of a schedule typed anew and the later ones left. There the second reader has to ask, at that
line. In the other 43 the doctor meant what they did, or has answered a question about it, and nothing is to be found.
Here code counts at which lines a question stands, and no judge is asked.

A document passes when every fact is right, no forbidden claim stands, nothing is made up, no doubt is settled in
silence, its tables stand as the key asks and its kind fits. A run speaks for the kinds of document in the set, a tenth
of the library's. A long visit will seldom pass whole: in the trial of release 6.6, where other agents stood in for the
app's, 7 of 16 notes of visits would have. The others lacked a part of a fact or did not ask about a doubt, and none
said anything false. What is missing is read and weighed by hand.

| | |
|---|---|
| `set/` | the items with their keys. `python3 -I -B cpt-studio/ops/eval_dictation/items.py` checks their form |
| `planted/` | twelve finished documents, two of addenda and two of visits, with 59 planted mistakes, for the judge |
| `changed/` | 44 finished documents with 76 changes by hand, for the second reader |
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

# 2. The judge first, on the planted mistakes: it has to catch all 59 and find nothing wrong with a clean document
$run run ~/eval/planted --planted --go-on --ledger ~/eval/LEDGER.jsonl --cap <dollars> --image cpt-studio:<12 digits>

# 3. The set
$run run ~/eval/set --ledger ~/eval/LEDGER.jsonl --cap <dollars> --image cpt-studio:<12 digits>

# 4. The second reader alone, on the documents changed by hand
$run run ~/eval/changed --changed --go-on --ledger ~/eval/LEDGER.jsonl --cap <dollars> --image cpt-studio:<12 digits>
```

A run stops at the first document that does not pass; `--go-on` goes past it. The same command again goes on with the
documents that are not finished, and makes one that broke off anew; why it broke off stands in the report, and what its
container wrote in `<name>.err`. `--items eyes-01,urology-01` takes only these. The visits alone are
`--items visit-three-voices-01,visit-procedure-01,visit-traps-01,visit-two-children-01,visit-nothing-01`. `--chosen`
writes each document as if the doctor had chosen its kind. The exit status is 0 when every document passed.

**The money.** `--ledger` is one file for all runs, `--cap` the most it may ever hold. Each send is reserved at its
worst case before it is made, and one the cap does not hold is not made. The largest reservation is about $1.35 for a
dictation and $3.40 for a visit. A document is begun only while that much is free, or twice as much where the judge is
paid beside the agents. Otherwise the run stops there and says how much the cap lacks, and nothing paid for is lost. A
send whose outcome is not known counts at its worst case and ends the run.

The cap to choose is the sum of what the ledger holds already, the estimates below for all that is to run, and what has
to be free to the last: $3.40, or $6.80 where the judge is paid too. The set with `--judge-by-hand` pays the agents
alone, about $8: `--cap 12`. The planted mistakes and the set with the judge paid come to about $17: `--cap 24`. A run
with `--voice` makes every document anew and pays the agents once more.

**The judge by hand.** With `--judge-by-hand` no judge is asked. The folder then holds each request as
`<name>.judge.txt`. Write each answer as `<name>.judge.json` beside it, or all of them in one file `{"<name>": answer}`,
and count them:

```bash
$run count ~/eval/set --answers answers.json
```

They are read as strictly as the judge's own. With `--planted --judge-by-hand` nothing is sent at all: like a dry run it
needs no ledger, no cap and no image, but a Python that has the app's libraries. So it is with `--changed --by-hand`: the
folder then holds what the second reader would be asked, `<name>.check.txt`, and its answer goes into `<name>.check.json`.
That is how a new sentence in its instruction is tried first, with other agents in its place and at no cost.

**Voices.** `--voice FOLDER` takes recordings, `<name>.wav` at 16 kHz, one channel, 16 bits. Each goes through the app's
speech engine, and the agents get its transcript in place of the words. `--noise` puts the recording into a small room
with steady noise first. The report counts the words apart, and another agent, the ear, names what would tell a doctor
something else. A visit has one recording for each stretch between its breaks: `<name>.wav`, `<name>.2.wav` and so on.
They take the app's road for a visit, a quarter of an hour at a time and the voices told apart, and the agents get those
lines. The judge is given who truly spoke, and the ear holds both against each other, voices included. Only here the
document ends when the engine leaves a part unanswered; the app asks again and then goes on without that part.

To measure the engine take people's voices, or a vendor's (about $5 for the 63 dictations; nothing here makes one). A
computer's voices made on this host, one for each person, cost nothing and are good for trying the road:

```bash
mkdir -p ~/eval/voices
for f in cpt-studio/ops/eval_dictation/set/*.json; do
  for take in $(seq "$(jq '.breaks // [] | length + 1' "$f")"); do
    jq -r --argjson take "$take" --arg who 'en-us en-us+f3 en-gb-scotland+f4 en-us+m3' '
      (.lines // [[1, .dictation]]) as $lines | [0, (.breaks // [])[].after, ($lines | length)] as $at |
      $lines[$at[$take - 1]:$at[$take]][] |
      "<voice name=\"\(($who / " ")[(.[2] // .[0]) - 1])\">\(.[1] | @html)</voice>"' "$f" |
      espeak-ng --stdin -m -s 150 --stdout | ffmpeg -v error -y -i - -ar 16000 -ac 1 -c:a pcm_s16le \
        ~/eval/voices/"$(jq -r .id "$f")$([ "$take" = 1 ] || echo ".$take").wav"
  done
done
```

**One recording, listened to.** This sends one recording of at most a quarter of an hour to the speech engine, as the app
sends a part of a visit, and to nobody else. A quarter of an hour costs about five cents:

```bash
$run listen ~/eval/some.wav ~/eval/listen --ledger ~/eval/LEDGER.jsonl --cap <dollars> --image cpt-studio:<12 digits>
```

It prints in numbers what the app builds on: whether the answer's items rebuild its text, whether one is empty or holds
a space inside, what length it names beside ours, how many voices it tells apart and how many lines the app makes of
it. The answer itself stays in the folder, `listen.speech.json`. `--dry` reads a scripted answer.

The first one was heard on 28 December 2026, `day1_consultation01` of the consultations below, 458 seconds long. The
answer's items rebuilt its text, every word had a voice, and the app made 240 lines of it. Doctor and patient were told
apart; one single word before their talk went to a third voice.

Real voices to listen to are the 57 acted consultations of PriMock57 (https://github.com/babylonhealth/primock57), under
the licence CC BY 4.0: whoever passes a recording on names its authors. Doctor and patient are two files there. This
puts them into one: `ffmpeg -i <doctor> -i <patient> -filter_complex amix=normalize=0,volume=0.7 some.wav`.

## What it costs

The agents' figures are those of 28 December 2026, when the live agents wrote the whole set for the first time: 59
dictations for $6.05, each for 3 to 27 cents and most for about 10, and the five visits for $1.02, the longest for 38
cents. The second reader had nothing corrected in any of them, so what a correction costs is an estimate. So are the
other figures: the judges worked by hand, and no dictation was sent as sound.

| | the 63 dictations | the five visits |
|---|---|---|
| the four agents | $6.45, and up to $13 if every document had to be corrected | $1.02, and up to $2.15 |
| the judge; nothing by hand | about $5 ($3.50 to $8) | $0.65 to $1.05 |
| the judge, planted mistakes | about $2 | about $1 |
| voices: the speech engine | $0.53 for 2.6 hours | $0.13 for 40 minutes |
| voices: the ear | about $2 | $0.25 to $0.45 |

The 76 documents changed by hand come to about $1.30: the paid checks of the shortest dictations cost 1 to 2 cents each.
A run of them needs $1.35 free to the last, and $3.40 while a visit is among those left.

## Who reads the results

The person who leads the release reads by hand, in the run's folder, every document that did not pass and every entry
under "lost" and "the key" in `report.txt`: `<name>.judge.txt` holds what was said, the document and the key together,
`<name>.judge.json` the judge's words. Each is a fault of the agents, of the key or of the judge, and only the first
is one of Dictation. They read a few that passed as well. A question of medicine goes to the owner. Of a document
changed by hand `report.txt` holds what the doctor did and the words of every finding: whether a question asks the right
thing, and whether a finding beside it is a fault, is for them to say.

A wrong key is repaired by hand, with a line in `CHANGES.md`; the judge is never loosened for it.

## When it is run again

With each change of a model, of an agent's instruction or of the speech engine, and before Dictation takes a real
patient. The first lines of `report.txt` name the models, the instructions, the tree and the image a run holds for.
After a change of the judge (its instruction or its model) the planted mistakes come first.
