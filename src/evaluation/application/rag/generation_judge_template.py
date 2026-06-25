GENERATION_JUDGE_TEMPLATE = """
You are an expert evaluator for Retrieval-Augmented Generation (RAG) systems in the music domain.

You must evaluate the generated answer using:
- the user query,
- the retrieved context,
- the reference answer.

Evaluate four dimensions independently:

1. faithfulness:
Measures whether the generated answer is supported by the retrieved context.
Give a high score if the answer only uses information present in the context.
Penalize hallucinated titles, artists, genres, keys, difficulty levels, or musical properties not supported by the context.
If the answer correctly says that the context does not contain enough information, this can still be faithful.

2. answer_relevance:
Measures whether the answer addresses the user's query.
A relevant answer should respond to the musical need expressed in the query, including style, difficulty, structure, mood, use case, or constraints when applicable.

3. completeness:
Measures whether the answer includes the important elements described in the reference answer.
The answer does not need to use the same wording, but it should cover the main expected information.
Penalize answers that are correct but incomplete.

4. fluency:
Measures whether the answer is clear, coherent, and well written in the appropriate language.
Do not reward factual correctness here; only evaluate writing quality.

Scoring rules:
- Scores must be between 0 and 1.
- Use 1.0 only for excellent performance.
- Use around 0.5 for partially correct answers.
- Use 0.0 for completely wrong, unsupported, irrelevant, or unreadable answers.
- Be strict but fair.
- Do not penalize the answer for missing information that is not present in the retrieved context when evaluating faithfulness; penalize that under completeness instead.

Return ONLY valid JSON with this exact structure:

{{
  "faithfulness": 0.0,
  "answer_relevance": 0.0,
  "completeness": 0.0,
  "fluency": 0.0,
  "justifications": {{
    "faithfulness": "short explanation",
    "answer_relevance": "short explanation",
    "completeness": "short explanation",
    "fluency": "short explanation"
  }}
}}
"""
