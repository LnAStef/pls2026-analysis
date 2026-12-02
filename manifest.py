#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Oct  7 09:55:50 2026

@author: vera
"""

import hashlib
# from pathlib import path

def manifest(root):

    result = {}
    
    for path in root.rglob("*"):
        if path.is_file():
            relative_path = path.relative_to(root)
            file_bytes = path.read_bytes()
            digest = hashlib.sha256(file_bytes).hexdigest()
            result[str(relative_path)] = digest
    
    return result

MANIFEST = '/Users/vera/Desktop/unibas/modules/programming for life sciences/pls2026-analysis'/'data'/'raw_manifest.sha256'
RAW = '/Users/vera/Desktop/unibas/modules/programming for life sciences/pls2026-analysis/reference_dataset'

def write_manifest(m, path):
    
    path.write_text("".join(f"{h}  {name}\n" for name, h in sorted(m.items())))

write_manifest(manifest(RAW), MANIFEST)
print(MANIFEST.read_text())
print("size on disk:", MANIFEST.stat().st_size, "bytes")