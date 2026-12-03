# Offline wheel cache

The default Docker build downloads PyTorch from the official CPU index. On Linux x86-64, the builder can reuse the official Python 3.12 CPU wheel in this directory after verifying its SHA-256. Optional dependency wheels in this directory are visible to pip during the build. The final image copies the virtual environment alone.
