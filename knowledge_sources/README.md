# Knowledge Sources Directory

This directory is the equivalent of **Copilot Studio → Knowledge → Uploaded Files**.

## How to add your knowledge files

1. Copy your `.txt` files from Copilot Studio into this folder:

   ```text
   knowledge_sources/
   ├── principal_legislation_taxation.txt
   ├── superannuation_legislative_instruments.txt
   ├── goods_and_services_tax.txt
   ├── trust_law_reference.txt
   ├── capital_gains_tax_guide.txt
   └── ... (any .txt file)
   ```

2. Restart the agent server (`python -m app.main`)

3. The system will automatically:
   - Read each `.txt` file
   - Split it into ~500-word chunks (with overlap for context)
   - Generate vector embeddings using HuggingFace `all-MiniLM-L6-v2`
   - Store them in ChromaDB with metadata tags
   - Mark them as `[Authoritative]` sources

4. The agent will then use these documents for RAG retrieval
   when answering user queries, exactly like Copilot Studio's
   Knowledge search.

## Naming convention (recommended)

Name your files descriptively — the system auto-detects topic from filename:

| Filename contains | Detected topic |
| --- | --- |
| `gst` or `goods_and_services` | Business Tax |
| `superannuation` or `super` | Personal Tax |
| `trust` | Trust |
| `cgt` or `capital_gain` | CGT |
| `legislation` or `principal` | Legislation |
| `planning` | Tax Planning |
| `fbt` or `fringe` | Business Tax |

## Important notes

- Only `.txt` files are supported (not PDF, DOCX, etc.)
- Files are re-ingested only if new chunks are detected (idempotent)
- The ChromaDB database is persisted in `chroma_db/` directory
- To force re-ingestion, delete the `chroma_db/` folder and restart
