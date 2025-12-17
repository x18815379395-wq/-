## Problem
The application is failing to run with a `ModuleNotFoundError: No module named 'sqlalchemy'` error. This occurs because:
1. `sqlalchemy` is imported in `data_processor.py` but not listed in `requirements.txt`
2. Additionally, `PyPDF2` is used in the code but also missing from `requirements.txt`

## Solution
1. **Update `requirements.txt`** to add the missing dependencies:
   - Add `sqlalchemy>=2.0.0` for database connectivity
   - Add `PyPDF2>=3.0.0` for PDF text extraction

2. **Install the updated dependencies** using pip

3. **Verify the fix** by running the application

## Implementation Steps
1. Edit `requirements.txt` to include the missing packages
2. Run `pip install -r requirements.txt` to install all dependencies
3. Test the application by running `python web_app.py`

This will resolve the missing module errors and allow the application to run successfully.