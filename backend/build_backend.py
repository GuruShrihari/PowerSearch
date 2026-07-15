import PyInstaller.__main__
import sys

def build():
    PyInstaller.__main__.run([
        'powersearch/server.py',
        '--name=powersearch-server',
        '--onefile',
        '--noconsole',
        '--clean',
        '--collect-all=sentence_transformers',
        '--collect-all=torch',
        '--collect-all=transformers',
        '--collect-all=uvicorn',
        '--collect-all=fastapi',
        '--hidden-import=powersearch.core',
        '--hidden-import=powersearch.routers',
        '--hidden-import=powersearch.state',
    ])

if __name__ == "__main__":
    build()
