import sys
from patterns import identify_document_type, extract_field, PROPERTY_PATTERNS, DATE_PATTERNS, LOAN_NUMBER_PATTERNS

sample_text = '''
--------------------------------------------------
                  INCOME STATEMENT
                  For the year ended December 31, 2023
--------------------------------------------------

Property Address: 456 Elm St, Springfield, IL 62704
Account Number: 9876543210

Here is some dummy text for the financial document.
'''

print('Doc Type:', identify_document_type(sample_text))
print('Property:', extract_field(sample_text, PROPERTY_PATTERNS, 'property_name'))
print('Date:', extract_field(sample_text, DATE_PATTERNS, 'doc_date'))
print('Loan:', extract_field(sample_text, LOAN_NUMBER_PATTERNS, 'loan_number'))
