from difflib import SequenceMatcher

# Check similarity (for duplicate detection)
def is_duplicate(new_text, existing_texts, threshold=0.8):
    for text in existing_texts:
        similarity = SequenceMatcher(None, new_text, text).ratio()
        if similarity > threshold:
            return True
    return False

