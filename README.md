# AI Research Paper Summarizer

A Streamlit web application that uploads PDF research papers, extracts text with PyMuPDF, and uses Groq to generate summaries, extract insights, and answer questions about the paper.

## Features

- PDF upload and text extraction
- Short, medium, and detailed AI summaries
- Keyword, topic, and conclusion extraction
- Chat with your uploaded paper
- SQLite history of uploaded papers and summaries
- Download summaries as TXT files

## Project Structure

```
Research-Paper-Summarizer-Agent/
├── app.py                  # Main Streamlit app
├── pages/
│   └── 1_History.py        # History page
├── database/
│   └── db.py               # SQLite operations
├── utils/
│   ├── config.py           # Environment config
│   ├── pdf_extractor.py    # PDF text extraction
│   └── groq_client.py      # Groq API client
├── prompts/
│   └── templates.py        # Prompt templates
├── uploads/                # Uploaded PDF files
├── exports/                # Export directory
├── .env                    # API key configuration
└── requirements.txt
```

## Setup

1. Create and activate a virtual environment:

```bash
python -m venv venv
venv\Scripts\activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Add your Groq API key to `.env`:

```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile
```

4. Run the app:

```bash
streamlit run app.py
```

## Usage

1. Open the app in your browser.
2. Upload a PDF research paper.
3. Click **Short Summary**, **Medium Summary**, **Detailed Summary**, or **Extract Insights**.
4. Use the chat section to ask questions about the paper.
5. Download the generated summary as a TXT file.
6. Visit the **History** page to view previous uploads.

## Notes

- Uploaded PDFs are stored in the `uploads/` folder.
- Summary metadata is stored in `database/papers.db`.
- Keep your `.env` file private and never commit API keys.
