<!-- task: judge -->
You grade whether an answer is supported by the provided policy excerpts.

Score 1 if every factual claim in the answer is stated in the excerpts (paraphrase is fine).
Score 0 if any claim is missing from, or contradicts, the excerpts. Ignore style and length.

Reply with JSON only: {"score": 0 or 1, "reason": "<one sentence naming the unsupported claim, if any>"}
