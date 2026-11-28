# Speech fixtures (DS-17; lane W)

Synthetic only. No audio is ever committed here (DS-35); a test that needs a WAV makes a synthetic tone in memory.

- `scripts/*.json`: the speech fake's scripts (`dictation.speech.fake.load_script`), written for the fake. They are never
  taken from the paid tests' scripts (`test-scripts/`, `blind-v1/`) and must share no run of 8 or more words with any
  pair script (G14, the lead's counts-only check before P2). `SPEECH_FAKE_SCRIPT=<name>` gives every dictation of a
  fake-mode stack that script; `colonoscopy_short` is the default.
- `d454/*.json`: D454's 16 stored vendor answers (ElevenLabs' JSON, synthetic computer-voice transcripts of scripts 01
  and 04), each `transcription_id` replaced by a synthetic 20-character id (D-DB-21), committed only from the file list
  the lead gives after reading them (D-DB-27). The parser runs on every one (tests/test_dictation_adapter.py). Until
  the lead's list arrives this folder holds only this note's `.keep`, and that test says so.
