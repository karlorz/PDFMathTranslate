# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

PDFMathTranslate is a PDF scientific paper translation tool that preserves formulas, charts, table of contents, and annotations. The project is built using Python and leverages the BabelDOC backend for document processing.

## Development Commands

### Environment Setup
```bash
# Install using uv (recommended for development)
uv sync --dev

# Activate the virtual environment
source .venv/bin/activate  # On Unix/macOS
```

### Code Quality and Linting
```bash
# Run linter and formatter (enforced by pre-commit)
ruff check --fix .
ruff format .

# Pre-commit hooks (automatically runs ruff)
pre-commit install
pre-commit run --all-files
```

### Testing
```bash
# Run tests using pytest
pytest

# Run specific test file
pytest test/test_cache.py
pytest tests/config/test_model.py
```

### Build and Package
```bash
# Build the package
python -m build

# Version management
bumpver update --patch  # Update patch version
bumpver update --minor  # Update minor version
```

### Documentation
```bash
# Build documentation using MkDocs
mkdocs serve  # Development server
mkdocs build  # Build static docs

# The docs support multiple languages (en, zh, zh_TW, ja, ko, fr, de, es, ru, it, pt)
```

### Running the Application
```bash
# Command line interface
pdf2zh input.pdf --lang-out zh

# Export document layout analysis for comparison with other tools
pdf2zh input.pdf --dump-layout-analysis --layout-dump-dir ./analysis_output

# Web UI
pdf2zh --gui

# API server mode
python -m pdf2zh_next.http_api
```

## Architecture Overview

### Core Components

1. **Main Entry Points**
   - `pdf2zh_next/main.py`: CLI entry point with argument parsing
   - `pdf2zh_next/gui.py`: Gradio-based web interface
   - `pdf2zh_next/http_api.py`: FastAPI server for API access

2. **Translation Engine** (`pdf2zh_next/translator/`)
   - `base_translator.py`: Abstract base class for all translators
   - `translator_impl/`: Implementations for various translation services (OpenAI, Azure, Google, DeepL, etc.)
   - `cache.py`: Translation caching system
   - `rate_limiter/`: QPS rate limiting for API calls

3. **Configuration System** (`pdf2zh_next/config/`)
   - `model.py`: Pydantic models for all settings
   - `main.py`: Configuration parsing and CLI argument building
   - `cli_env_model.py`: Environment variable configuration
   - `translate_engine_model.py`: Translation engine metadata

4. **High-Level Processing**
   - `high_level.py`: Main translation orchestration with multiprocessing
   - Uses BabelDOC as the core PDF processing backend
   - Subprocess isolation for stability and cancellation support

### Key Design Patterns

- **Multiprocessing Architecture**: Translation runs in separate processes for isolation and cancellation
- **Async/Await**: Heavy use of asyncio for concurrent operations
- **Plugin Architecture**: Translator implementations follow a common interface
- **Configuration as Code**: Pydantic models for type-safe configuration
- **Rich Error Handling**: Structured exception hierarchy for different error types

### Translation Flow

1. Configuration parsing and validation
2. File discovery and preprocessing
3. BabelDOC backend initialization
4. Translation in subprocess with progress reporting
5. Error handling and cleanup
6. Output file generation (mono/dual language PDFs)

## Code Style Guidelines

The project uses Ruff for linting and formatting with these key rules:
- Line length: 88 characters (Ruff default)
- Import sorting: single-line imports preferred
- Code complexity: max 10 for functions
- Type hints: Google docstring convention

## Translation Services

The project supports multiple translation engines:
- OpenAI (GPT models)
- Azure OpenAI
- Google Translate
- DeepL
- Ollama (local models)
- SiliconFlow
- Xinference
- AnythingLLM
- And more...

Each translator implementation follows the `BaseTranslator` interface and includes rate limiting support.

## Development Notes

- The project uses `pyproject.toml` for configuration
- Version bumping is automated with `bumpver`
- Documentation is internationalized using MkDocs with i18n plugin
- Pre-commit hooks ensure code quality
- Test coverage includes unit tests for core components
- The GUI uses Gradio with PDF preview capabilities
- Docker support available for deployment

## Document Layout Analysis Export

The project includes a comprehensive layout analysis export feature for comparing DocLayout-YOLO results with other tools like MinerU:

### Features
- **JSON Export**: Page-by-page layout analysis in MinerU-compatible format
- **Workspace Integration**: Saves to `pdf2zh_files/{session}/layout_analysis/` directory
- **Comparison Tools**: Automatic generation of comparison reports between different tools
- **Rich Metadata**: Includes bounding boxes, confidence scores, and element types

### Usage
```bash
# CLI: Export layout analysis alongside translation
pdf2zh document.pdf --dump-layout-analysis

# CLI: Custom output directory
pdf2zh document.pdf --dump-layout-analysis --layout-dump-dir ./custom_analysis/

# GUI: Check "Export document layout analysis (JSON)" in Advanced Options
```

### Output Files
- `pageN_content_list.json`: Per-page layout elements (MinerU compatible)
- `document_layout.json`: Full document analysis metadata
- `comparison_*.json`: Side-by-side comparison reports

This enables direct comparison of layout detection accuracy between DocLayout-YOLO and other parsing tools.