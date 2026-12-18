# Mentalist

Python tools for public username checks and local profile research. A shared handle, name or avatar is a clue, never proof of identity.

## Setup on Windows

Use Python 3.11 and run these commands from the repository root in PowerShell.

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe -m unittest
```

## Online username search

```powershell
.\venv\Scripts\python.exe main.py --sites
.\venv\Scripts\python.exe main.py --username example_user
.\venv\Scripts\python.exe main.py
```

The last command starts FastAPI at http://localhost:3000/docs. GET /sites lists the bundled Sherlock catalog excluding entries marked NSFW. POST /search accepts `{"username":"example_user"}`. POST /check reports service availability. One search runs at a time per process. Matches include URLs. Checked sites returned a verdict. Errors and skipped handles remain separate. Online checks send the handle to external sites and can produce false positives. Keep the API local.

## Local research

```powershell
.\venv\Scripts\python.exe research.py --demo --name Примеров --graph
.\venv\Scripts\python.exe research.py --demo --username example_one
.\venv\Scripts\python.exe research.py --demo --source athletes --name Примеров
```

Remove --demo to read authorized exports from private/ instead of the fictional examples. Create the directory if needed. Supported files are profiles.csv, athletes.csv and olympiads.csv. Use comma-separated UTF-8 with required name and username headers. Values may be empty. Optional fields are url, description, html and avatar. See examples/ for samples. HTML and avatar paths are relative to the data folder, up to 10 MB each. Saved UTF-8 HTML supplies og:description or description if the CSV description is blank. Remote URLs are never fetched by this command.

Name search requires all query words in any order. Username search uses exact case-insensitive matching. Combined filters require both. Up to 200 records are returned. Edges show equal normalized names, handles, identical avatar files, equal decoded pixels, equal descriptions or explicit @mentions among the results. No facial recognition is performed. The graph flag replaces private/graph.html and private/graph.dot. Open the HTML locally and hover over edges for evidence.

## Optional local analysis

Start Ollama with an installed local model and replace MODEL with its name.

```powershell
.\venv\Scripts\python.exe research.py --demo --name Примеров --model MODEL --question "Which links need verification?"
```

The client sends up to 20 selected records and edges to 127.0.0.1:11434. Descriptions are truncated to 1,000 characters. Use a local model and verify its hypotheses against the source records. The repository includes neither model weights nor live registry connectors.

## Web interface

Run `venv\Scripts\python.exe main.py` and open http://localhost:3000/. The initial graph is a fictional example. Switch between username and name tabs. Username mode can combine Sherlock and local CSV results. Name mode reads local files only. The optional site column names a platform. Click a graph card to locate its source row. Solid lines indicate query matches and dashed lines indicate a hypothesis. Online descriptions are extracted from available HTML metadata and can be generic. Review and Ollama analysis use the selected records, including selected Sherlock results.

The frontend uses locally bundled Pixelify Sans under the SIL Open Font License in frontend/LICENSE. API access is same-origin by default.

## Reviewing results

Open the records panel to filter by source or text. The filter only narrows the list until you choose the visible rows. Checkboxes change the graph and report together. If your local records change, repeat the search. Export writes a UTF-8 text report to the browser download folder. This folder is separate from the ignored private/ directory.

The built-in report works without a model. It lists keywords, shared three-word phrases, duplicate descriptions, matching image references and caveats. Phrases use normalized tokens from the first 1,000 characters. Shared preview URLs can indicate a generic site logo. No remote images are fetched. Local static PNG, JPEG, GIF and WebP files up to 8 megapixels can also be compared by decoded pixels. Other attachments use byte equality only. No face identification or approximate matching is performed.

POST /records returns the local graph and its revision. POST /review accepts the search, revision, optional Sherlock matches and excluded IDs. GET /models lists Ollama model names from the loopback service and filters known cloud entries. POST /analysis accepts the review input plus model and question. Check your Ollama setup before submitting private data. Generated text may be wrong. The app does not automatically send results to a model.
