import os
import sys

def rename_sprites(directory):
    # The ordered tuple of target filenames (without extensions)
    # Corrected list: 'uh' is used for the third entry, avoiding the duplicate 'eu'.
    target_names = (
        "a", "ay", "uh", "b", "ch", "d", "dh", "e", "ee", "er", 
        "f", "g", "h", "i", "iy", "j", "k", "l", "m", "n", 
        "ng", "o", "ow", "p", "r", "s", "sh", "t", "th", "u", 
        "yu", "oo", "eu", "v", "w", "y", "z", "zh", "0", "1", 
        "2", "3", "4", "5", "6", "7", "8", "9"
    )

    # 1. Validate the directory
    if not os.path.isdir(directory):
        print(f"Error: Directory '{directory}' not found.")
        return

    # 2. Get all PNG files and sort them alphanumerically
    # This ensures 'scan_01.png' is processed before 'scan_02.png'
    files = [f for f in os.listdir(directory) if f.lower().endswith('.png')]
    files.sort()

    # 3. Check exact count
    file_count = len(files)
    target_count = len(target_names)

    if file_count != target_count:
        print(f"Error: Count mismatch!")
        print(f"Found {file_count} PNG files in directory: {os.path.abspath(directory)}")
        print(f"Expected exactly {target_count} based on the name list.")
        print("Aborting to prevent mismatched renaming.")
        return

    print(f"Found {file_count} files in {os.path.abspath(directory)}. Ready to rename.")
    print(f"First file: {files[0]} -> {target_names[0]}.png")
    print(f"Last file:  {files[-1]} -> {target_names[-1]}.png")
    
    confirm = input("Proceed with renaming? (yes/no): ").strip().lower()
    if confirm != 'yes':
        print("Operation cancelled.")
        return

    # 4. Perform Renaming
    # We use a temporary prefix to avoid conflicts if the new names 
    # overlap with existing names in the same folder.
    
    # Step A: Rename to temporary names
    print("Renaming to temporary keys...")
    temp_map = []
    for i, filename in enumerate(files):
        old_path = os.path.join(directory, filename)
        temp_name = f"__temp_rename_{i}__.png"
        temp_path = os.path.join(directory, temp_name)
        
        os.rename(old_path, temp_path)
        temp_map.append((temp_path, target_names[i]))

    # Step B: Rename to final names
    print("Applying final names...")
    for temp_path, new_name in temp_map:
        final_path = os.path.join(directory, f"{new_name}.png")
        os.rename(temp_path, final_path)
        print(f"Saved: {new_name}.png")

    print("Success! All files renamed.")

if __name__ == "__main__":
    # If a path is provided, use it. Otherwise, default to current directory.
    if len(sys.argv) > 1:
        target_dir = sys.argv[1]
    else:
        target_dir = "."
        print(f"No path provided, checking current directory: {os.getcwd()}")
    
    rename_sprites(target_dir)