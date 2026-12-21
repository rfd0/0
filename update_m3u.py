import re
import shutil

file_path = r"D:\APKs\Laptop APKs\M3U\11142026.txt"
backup_path = r"D:\APKs\Laptop APKs\M3U\11142026_backup.txt"

# Create a safety backup first
shutil.copyfile(file_path, backup_path)

with open(file_path, "r", encoding="utf-8") as f:
    lines = f.readlines()

updated_lines = []
count = 0

for line in lines:
    # Only modify #EXTINF metadata lines (leaves http:// URL lines untouched)
    if line.startswith("#EXTINF"):
        stripped = line.rstrip("\r\n")
        newline = line[len(stripped):] # Preserves original line ending (\n or \r\n)
        
        # Skip if it already has an S01E### tag
        if not re.search(r"\bS\d+E\d+\b", stripped, flags=re.IGNORECASE):
            # Case 1: Ends with yt<letters><numbers>.(mp4|flv|mkv)
            m1 = re.search(r",(yt[a-zA-Z]+)(\d+)\.(mp4|flv|mkv)$", stripped, flags=re.IGNORECASE)
            # Case 2: Ends with a space or hyphen followed by a number (e.g., "... - 19")
            m2 = re.search(r",.*?[\s\-]+(\d+)$", stripped)
            
            if m1:
                num = int(m1.group(2))
                stripped = f"{stripped} S01E{num:03d}"
                count += 1
            elif m2:
                num = int(m2.group(1))
                stripped = f"{stripped} S01E{num:03d}"
                count += 1
                
        updated_lines.append(stripped + newline)
    else:
        updated_lines.append(line)

with open(file_path, "w", encoding="utf-8") as f:
    f.writelines(updated_lines)

print(f"Done! Backup saved to {backup_path}")
print(f"Updated {count} entries in {file_path}")

