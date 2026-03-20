def validate_input(data):
    if 'description' not in data or not data['description']:
        raise ValueError("Description required")
    if 'location' not in data or not data['location']:
        raise ValueError("Location required")