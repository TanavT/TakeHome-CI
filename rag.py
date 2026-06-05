from langchain_google_genai import ChatGoogleGenerativeAI


class FilingRAG:
    def __init__(self, indexer):
        self.indexer = indexer
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash-lite",
            temperature=0
        )

    def rewrite_query(self, question):
        prompt = f"""
Rewrite the user's question into ONE short search query for retrieving SEC filing text.

Rules:
- Output only the rewritten query.
- Do not explain.
- Do not give options.
- Do not use markdown.
- Keep company, year, filing type, and topic if mentioned.
- Maximum 20 words.

Question:
{question}

Rewritten query:
"""

        response = self.llm.invoke(prompt)
        rewritten = response.content.strip()

        rewritten = rewritten.replace("```", "").strip()
        rewritten = rewritten.split("\n")[0].strip()

        return rewritten

    def answer_question(self, question):
        rewritten = self.rewrite_query(question)
        results = self.indexer.search(rewritten, top_k=8)

        context = ""
        for i, r in enumerate(results, 1):
            context += f"""
SOURCE {i}
Citation: {r.get('citation')}
Company: {r['company']}
Filing: {r['filing_type']} {r['year']}
File: {r['filename']}
Page: {r['page']}
Text:
{r['text']}
"""

        prompt = f"""
You are a financial filing analyst.

Answer the user's question directly using ONLY the sources below.

Rules:
- If the sources contain the answer, answer it directly.
- Do not merely say where the answer is located.
- Use the retrieved text to summarize the actual content.
- Cite every factual claim using the source citation.
- If the sources only show a table of contents or heading, say the retrieved sources are insufficient.
- If the answer is not supported, say: "I do not have enough evidence from the retrieved filing text to answer that."
- Do not invent numbers or explanations.

Question:
{question}

Sources:
{context}

Direct answer:
"""

        answer = self.llm.invoke(prompt).content.strip()

        verification_prompt = f"""
Check whether the answer is fully supported by the provided sources.

Question:
{question}

Answer:
{answer}

Sources:
{context}

Rules:
- If the answer only states where information is located and does not answer the question, respond NOT SUPPORTED.
- If the answer uses facts not present in the sources, respond NOT SUPPORTED.
- If the answer is grounded in the sources, respond SUPPORTED.

Respond with only:
SUPPORTED
or
NOT SUPPORTED: brief reason
"""

        verification = self.llm.invoke(verification_prompt).content.strip()

        return {
            "question": question,
            "rewritten_query": rewritten,
            "answer": answer,
            "verification": verification,
            "sources": results
        }