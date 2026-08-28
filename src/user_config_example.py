# Copy this file to user_config.py and fill in your details

PROFILE = {
    # Basic Information
    "first_name": "John",
    "last_name": "Doe",
    "full_name": "John Doe",
    "email": "john.doe@email.com",
    "phone": "+1234567890",
    "city": "San Francisco",
    "linkedin": "linkedin.com/in/johndoe",
    "github": "github.com/johndoe",
    
    # Work Experience (in years)
    "experience": "2",
    "total experience": "2",
    "python": "2",
    "javascript": "1",
    "react": "1",
    "node": "1",
    
    # Compensation
    "current ctc": "10",  # in lakhs or thousands
    "expected ctc": "15",
    "notice period": "30",  # in days
    "notice": "30",
    
    # Education
    "university": "State University",
    "degree": "Bachelor of Engineering",
    "graduation year": "2022",
    "cgpa": "8.5",
}

# Answers to common Yes/No questions
ANSWERS = {
    "authorized to work": "Yes",
    "require sponsorship": "No",
    "willing to relocate": "Yes",
    "work remotely": "Yes",
    "remote": "Yes",
    "completed bachelor": "Yes",
    "bachelor": "Yes",
    "background check": "Yes",
    "drug test": "Yes",
    "available on call": "No",
    "us citizen": "No",
    "time zone": "No",
}

def validate_user_config():
    """Check if critical fields are filled."""
    required = ["email", "phone", "first_name", "last_name"]
    for field in required:
        if field not in PROFILE or not PROFILE[field] or PROFILE[field] == "john.doe@email.com":
            print(f"Error: Please update '{field}' in user_config.py")
            return False
    return True
