import PyInstaller.__main__
import sys

def build():
    PyInstaller.__main__.run([
        'powersearch/server.py',
        '--name=powersearch-server',
        '--onefile',
        '--clean',
        '--collect-all=sentence_transformers',
        '--collect-all=torch',
        '--collect-all=transformers',
        '--collect-all=uvicorn',
        '--collect-all=fastapi',
        '--hidden-import=powersearch.routes',
        '--hidden-import=powersearch.embeddings',
        '--hidden-import=powersearch.scanner',
        '--hidden-import=powersearch.extractor',
        '--hidden-import=powersearch.duplicates',
        '--hidden-import=powersearch.state',
    ])

if __name__ == "__main__":
    build()
