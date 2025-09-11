#!/usr/bin/env python
"""
Copy media files from local to production
This ensures all images and media files are available
"""

import os
import shutil
from pathlib import Path

def copy_media_files():
    """Copy all media files to ensure they're available"""
    print("📁 Copying media files...")
    
    # Source and destination paths
    source_media = Path("media")
    dest_media = Path("staticfiles/media")
    
    if source_media.exists():
        # Create destination directory
        dest_media.mkdir(parents=True, exist_ok=True)
        
        # Copy all media files
        for root, dirs, files in os.walk(source_media):
            for file in files:
                src_path = Path(root) / file
                rel_path = src_path.relative_to(source_media)
                dst_path = dest_media / rel_path
                
                # Create destination directory
                dst_path.parent.mkdir(parents=True, exist_ok=True)
                
                # Copy file
                shutil.copy2(src_path, dst_path)
                print(f"✅ Copied: {rel_path}")
        
        print("✅ Media files copied successfully!")
    else:
        print("⚠️ No media directory found")

if __name__ == '__main__':
    copy_media_files()
