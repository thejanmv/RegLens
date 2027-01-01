# Decisions

Where the build differs from the original plan, and why.

| Plan | Built | Why |
|---|---|---|
| Azure or AWS | Google Cloud Run (not deployed yet) | Free allowance; the owner does not want an Azure bill |
| Any hosted LLM | Groq, `openai/gpt-oss-120b` | Free plan, and it supports strict JSON schemas |
| Hosted embedding and rerank models | `bge-small-en-v1.5` and `ms-marco-MiniLM-L-6-v2`, run in the app | Groq's model list shows neither type; local models cost nothing per call |
| Microsoft Presidio | Patterns for email, phone, TFN, Medicare and card numbers | Much smaller app. **Limit: it does not catch names or addresses** |
| Streamed answers | Whole answer at once | Groq does not stream with structured output, and citations are checked before anything is shown |
| Streamlit page | One plain HTML page served by the API | Smaller app and one process; Streamlit holds a connection open, which uses up free hosting time |
| A role sent by the caller | A secret key checked by the server | A caller could simply claim a role |
| Deployment stays live | Deployed, documented, then removed | The owner's choice. Keep results, screenshots and the demo recording first |

## How a wrong answer is stopped

1. The access filter is in the SQL of both searches, so hidden text never reaches the model.
2. The model must quote each passage it cites.
3. Code checks that each quote appears word for word in a retrieved passage, and links to the
   passage it is really in. If any quote is not found, RegLens declines.

This proves the quote is real. It does not prove the sentence follows from it, which is what the
faithfulness eval is for.
