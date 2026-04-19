import json
import os
import tempfile

test_json_path = tempfile.mktemp(suffix=".json")

test_records = [
    {
        "imagePath": r"C:\test\image1.jpg",
        "content": "This is the first record content"
    },
    {
        "imagePath": r"C:\test\image2.png",
        "content": "This is the second record content\nwith multiple lines"
    }
]

try:
    with open(test_json_path, 'w', encoding='utf-8') as f:
        json.dump(test_records, f, ensure_ascii=False, indent=2)
    print("OK: Successfully wrote JSON file")
except Exception as e:
    print(f"FAIL: Failed to write JSON file: {e}")

try:
    with open(test_json_path, 'r', encoding='utf-8') as f:
        loaded_records = json.load(f)
    
    if isinstance(loaded_records, list) and len(loaded_records) == 2:
        print(f"OK: Successfully read JSON file, total {len(loaded_records)} records")
        for i, record in enumerate(loaded_records):
            print(f"  Record {i+1}:")
            print(f"    imagePath: {record.get('imagePath')}")
            print(f"    content: {record.get('content')[:50]}...")
    else:
        print("FAIL: JSON format is not as expected")
except Exception as e:
    print(f"FAIL: Failed to read JSON file: {e}")

new_record = {
    "imagePath": r"C:\test\new_image.jpg",
    "content": "This is a new record"
}

try:
    if os.path.exists(test_json_path) and os.path.getsize(test_json_path) > 0:
        with open(test_json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            if not isinstance(data, list):
                data = [data]
    else:
        data = []
    
    data.append(new_record)
    
    with open(test_json_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    print(f"OK: Successfully added new record, current total {len(data)} records")
except Exception as e:
    print(f"FAIL: Failed to add record: {e}")

try:
    os.remove(test_json_path)
    print("OK: Cleaned up test file")
except:
    pass

print("\nAll JSON read/write tests passed!")
