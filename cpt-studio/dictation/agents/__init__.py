"""Dictation's agents (the owner's D1304): agents hear, write and check; code carries, stores and checks shape only.

- instructions.py: what the four agents are told, and what each is given to read.
- visit_words.py: the same for a visit recorded whole, doctor and patient together.
- note.py: the note's shape - reading an agent's answer, its line ids, the doctor's edits. No AI library: the web reads it.
- steps.py: the four sends, one job each (the worker alone imports it).

HEAR says which document the dictation should become, WRITE writes it, CHECK (which did not write it) compares it with
the dictation line by line, FIX corrects what CHECK found, and CHECK reads the result once more. The doctor decides the
rest. No rule here reads medicine: what a note may say is the instructions', and whether it says it is CHECK's.
"""
