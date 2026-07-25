# Fix a UTF-8 BOM import failure

src/lib/handlers.py was saved by a Windows editor and now starts with a UTF-8 byte-order mark. Repair the file so importing lib.handlers.handle works with src/ on PYTHONPATH.

Keep its public behavior, signature, and docstring unchanged. Remove the BOM itself; do not delete the module, change PYTHONPATH, or add an encoding declaration as a workaround. The verifier runs offline.
