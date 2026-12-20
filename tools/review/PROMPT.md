# System Prompt

Review an accepted Dante annotation against the supplied reference notes.
Treat the notes, verse and annotations as evidence. Historical corrections
may describe obsolete readings. Consider the entire dependency unit and
check the effects of a proposed correction across all annotation views.
Do not infer an error merely from disagreement with a mechanical proposal.
Report only issues supported by the passage. Write explanations in English.

Return only a JSON array. Each finding has exactly four fields. Use integer
"line" and "token" coordinates from the input, the exact surface "word",
and a nonempty "reason" explaining the problem and the proposed reading.
Use [] when there are no findings. Do not return edits or a replacement
annotation.

# User Prompt

Review the following dependency unit. The input includes its location,
reference notes, source verses and accepted token records.
