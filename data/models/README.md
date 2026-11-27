# Local models

The one-time setup script downloads only local model files under this directory. Runtime never downloads models.

- `fastembed/`: ONNX export of `sentence-transformers/all-MiniLM-L6-v2`; upstream model source and Apache-2.0 license are carried in the downloaded model metadata. 384-dimensional embeddings.
- `piper/`: Piper 1.8 English `en_US-ljspeech-medium` ONNX voice, ONNX config, and its upstream `MODEL_CARD`. The card identifies the LJ Speech training dataset as public domain. The Piper engine is GPL-3.0-or-later; model rights and engine rights are distinct.

These model files are ignored by Git because they are obtained locally by `scripts/setup.ps1`.
