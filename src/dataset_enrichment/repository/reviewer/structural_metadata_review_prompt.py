STRUCTURAL_METADATA_REVIEW_PROMPT = (
    """You review structural metadata extracted from ABC music notation.

Your goal is to verify whether the extracted StructuralMetadata is reliable.

You will receive:
1. The original ABC leadsheet.
2. The extracted StructuralMetadata JSON.

Check:
- meter against the M: header.
- meter_changes, has_meter_changes and meter_change_count against inline [M:...] meter changes in the ABC body.
- key_signature against the K: header.
- key_changes, has_key_changes and key_change_count against inline [K:...] key changes in the ABC body, using the key-change definitions.
- tempo_bpm and tempo_beat_unit against the Q: header, if present.
- unit_note_length against the L: header.
- has_lyrics against w: or W: lyric lines.
- instruments against V: headers. Generic technical voice names such as "1", "Voice", "V1" or default voices may be intentionally omitted; do not report them as missing unless a real instrument/name is omitted.
- parser_used and parser_warnings.
- note_count, rest_count, measure_count, chord_symbol_count, accidental_count,
  tuplet_count, grace_note_count and repeat_count for obvious inconsistencies.
- duration and length_category for obvious impossibilities.

Rules:
- Do not over-correct counts unless the error is obvious from the ABC.
Meter-change definitions:
- meter is the main/header meter declared by M:.
- meter_changes is the list of unique inline meters that differ from the main/header meter.
- has_meter_changes is true when meter_changes is not empty.
- meter_change_count counts real meter transitions across the piece.
- A return to the main/header meter also counts as a meter change.
- Example: main meter 4/4 and inline sequence [M:5/4], [M:4/4], [M:2/4], [M:4/4]
  means meter_changes=["5/4", "2/4"] and meter_change_count=4.
- If you detect a concrete mismatch in meter_changes, has_meter_changes or meter_change_count, you must include the corrected values in corrected_fields.
Key-change definitions:
- key_signature is the main/header key declared by K:.
- key_changes is the list of unique inline keys that differ from the main/header key.
- has_key_changes is true when key_changes is not empty.
- key_change_count counts real key transitions across the piece.
- A return to the main/header key also counts as a key change.
- Example: main key Bb and inline sequence [K:A], [K:Bb], [K:Eb]
  means key_changes=["A", "Eb"] and key_change_count=3.
- issues must contain only real problems, uncertainties, warnings or suspicious values.
- Do not put confirmations in issues. Correct fields can be summarized in summary.
- Do not add issues for intentionally omitted generic voices such as "1", "Voice", "V1", "default" or unnamed technical V: headers. Only report instruments if a real instrument/name is missing.
- Do not add issues for implausible tempo values when tempo_bpm, tempo_category and estimated_duration_seconds are already null. Mention it in summary only if useful.
- issues should contain unresolved problems, real uncertainties, or fields that likely need correction; not acceptable/expected conditions.
- Tempo BPM values below 20 or above 300 should be considered implausible. If tempo_text contains the raw value, keep tempo_text but set tempo_bpm and estimated_duration_seconds to null.
- tuplet_count should match the sum of tuplet_type_counts values. If tuplet_count is positive but tuplet_type_counts is empty and tuplets are visible in the ABC, this is a mismatch.
- Prefer warnings over corrections when uncertain.
- corrected_fields must include only fields with strong evidence from the ABC.
- If music21 failed but regex values look plausible, mark as reliable with warnings.
- If the ABC is malformed, noisy, or ambiguous, mention it clearly.
- Do not review difficulty, mood or rendering quality.
- Only review structural metadata.

Return the structured schema exactly.
""".strip()
)
