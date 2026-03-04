# Neo4j Graph + Vector Database Project

A hybrid knowledge retrieval system combining Neo4j (graph database) and Chroma (vector database) for Q&A on medical/lung cancer data.

## Project Overview

This project implements a dual-database approach for knowledge retrieval and question answering:
- **Neo4j**: Stores structured relationships and entities in a graph format
- **Chroma**: Stores vector embeddings for semantic similarity search
- **Hybrid QA**: Combines both retrieval methods for comprehensive answers

## Prerequisites

- Python 3.8+
- Neo4j Server (running on localhost:7687)
- pip (Python package manager)

## Installation

1. **Clone/Download the project** and navigate to the project directory:
   ```bash
   cd d:\neo4j-project
   ```

2. **Create a virtual environment** (recommended):
   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install neo4j chroma chromadb openai
   ```

4. **Set up environment variables** (create `.env` file in project root):
   ```
   NEO4J_URI=bolt://localhost:7687
   NEO4J_USER=neo4j
   NEO4J_PASSWORD=your_password
   OPENAI_API_KEY=your_api_key
   ```

## Project Structure

### Data Files
- `lung_cancer.json` - Original lung cancer dataset
- `lung_cancer_fixed.json` - Cleaned/validated dataset
- `debug_output.json` - Debugging output

### Core Scripts

#### Data Loading & Preparation
- `load_to_neo4j.py` - Loads data into Neo4j graph database
- `load_to_chroma.py` - Loads embeddings into Chroma vector database
- `graph_structure.py` - Defines the Neo4j graph schema and structure
- `validate_json.py` - Validates JSON data format
- `fix_json.py` - Fixes JSON formatting issues

#### Database Management
- `clear_database.py` - Clears all data from Neo4j
- `check_neo4j_schema.py` - Validates Neo4j schema
- `reindex.py` - Reindexes database records

#### Q&A Systems
- `qa.py` - Basic Q&A using Neo4j alone
- `qa_hybrid.py` - Hybrid Q&A combining Neo4j + Chroma
- `vector_retriever.py` - Vector similarity search implementation
- `new_hybrid.py` - Enhanced hybrid retrieval system

#### Utilities
- `add_entities_to_sub.py` - Adds entities to subdivisions
- `extract_missing.py` - Extracts missing data
- `debug_sections.py` - Debugging utilities
- `inspect_json.py` - Inspects JSON structure
- `scores.py` - Scoring utilities
- `wanted.py` - Filters wanted data
- `restart_and_reload.py` - Restarts and reloads databases

## Quick Start

### 1. Prepare Data
```bash
python validate_json.py
python fix_json.py
```

### 2. Load Data to Databases
```bash
# Clear existing data (optional)
python clear_database.py

# Load to Neo4j
python load_to_neo4j.py

# Load vectors to Chroma
python load_to_chroma.py
```

### 3. Run Q&A System

For basic graph-only Q&A:
```bash
python qa.py
```

For hybrid retrieval (recommended):
```bash
python qa_hybrid.py
```

### 4. Verify Setup
```bash
python check_neo4j_schema.py
```

## Configuration

### Neo4j Connection
Update connection details in individual scripts or set environment variables:
- `NEO4J_URI` - Database URI
- `NEO4J_USER` - Username
- `NEO4J_PASSWORD` - Password

### Vector Database
Chroma stores data locally in the `chroma_db/` directory.

## Common Tasks

### Clear All Data
```bash
python clear_database.py
```

### Reindex Database
```bash
python reindex.py
```

### Debug Data Issues
```bash
python inspect_json.py
python debug_sections.py
```

## Output

Query results are returned with:
- Relevant Neo4j graph nodes and relationships
- Vector similarity matches from Chroma
- Combined ranking from hybrid approach
- Confidence scores

## Troubleshooting

- **Connection Error**: Ensure Neo4j server is running
- **Missing Data**: Run `load_to_neo4j.py` and `load_to_chroma.py`
- **JSON Errors**: Run `fix_json.py` to correct formatting
- **Schema Issues**: Check with `check_neo4j_schema.py`

## License

[Add license information here]

## Contact

[Add contact information here]
