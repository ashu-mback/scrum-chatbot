"""
Generate JSON metadata for CSV files
Columns with ID, Date, Description, Path CANNOT be filtered
"""
import pandas as pd
import json
import os
from pathlib import Path

# Directories
data_dir = Path("data")
metadata_dir = Path("metadata")

# Create metadata directory if it doesn't exist
metadata_dir.mkdir(exist_ok=True)

# CSV files to process
csv_files = ["hierarchy.csv", "stories.csv", "tasks.csv"]

# Keywords that indicate NON-filterable columns
non_filterable_keywords = ["id", "date", "description", "path"]


def is_non_filterable(column_name):
    """Check if column should NOT be filterable based on keywords"""
    column_lower = column_name.lower()
    return any(keyword in column_lower for keyword in non_filterable_keywords)


def get_top_unique_values(df, column_name, top_n=5):
    """Get top N unique values from a column"""
    try:
        # Get unique values, excluding NaN/N/A
        unique_vals = df[column_name].dropna().unique()
        # Filter out 'N/A' string if present
        unique_vals = [val for val in unique_vals if str(val) != 'N/A']
        # Return top N
        return [str(val) for val in unique_vals[:top_n]]
    except Exception as e:
        print(f"Error getting unique values for {column_name}: {e}")
        return []


def generate_metadata(csv_file):
    """Generate metadata JSON for a CSV file"""
    print(f"\nProcessing {csv_file}...")

    # Read CSV
    df = pd.read_csv(data_dir / csv_file)

    # Generate metadata
    metadata = {
        "file_name": csv_file,
        "total_rows": len(df),
        "columns": []
    }

    # Process each column
    for column in df.columns:
        # Determine if filterable (NOT containing id, date, description, path)
        is_filterable = not is_non_filterable(column)

        col_info = {
            "name": column,
            "filter": is_filterable
        }

        # If filterable, get top 5 unique values
        if is_filterable:
            unique_values = get_top_unique_values(df, column)
            col_info["unique_values"] = unique_values
            print(f"  {column}: {len(unique_values)} unique values (filterable)")
        else:
            print(f"  {column}: (not filterable - contains id/date/description/path)")

        metadata["columns"].append(col_info)

    # Write metadata to JSON
    json_file = metadata_dir / csv_file.replace(".csv", "_metadata.json")
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)

    print(f"✓ Created {json_file}")
    return metadata


# Process all CSV files
print("=" * 60)
print("Generating Metadata for CSV Files")
print("=" * 60)

for csv_file in csv_files:
    csv_path = data_dir / csv_file
    if csv_path.exists():
        generate_metadata(csv_file)
    else:
        print(f"⚠ {csv_file} not found, skipping...")

print("\n" + "=" * 60)
print("Metadata generation complete!")
print("=" * 60)
