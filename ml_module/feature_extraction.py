import re

def extract_facts(text_content):
    """
    Simulated NLP parser to extract financial facts and risk indicators.
    Returns a list of dictionaries.
    """
    facts = []
    
    # 1. Regex for Financials (e.g., "Revenue: $100 million")
    # Simple pattern: Keyword followed by some connector and then a dollar amount
    revenue_pattern = re.search(r'(Net sales|Revenue)[:\s]+(\$[\d,]+\s?million)', text_content, re.IGNORECASE)
    if revenue_pattern:
        facts.append({
            'fact_type': 'Revenue',
            'fact_value': revenue_pattern.group(2)
        })

    income_pattern = re.search(r'(Net income)[:\s]+(\$[\d,]+\s?million)', text_content, re.IGNORECASE)
    if income_pattern:
        facts.append({
            'fact_type': 'Net Income',
            'fact_value': income_pattern.group(2)
        })

    # 2. Risk Keywords Analysis
    # We count occurrences or check presence
    risk_keywords = ['pandemic', 'adverse', 'competitor', 'litigation', 'lawsuit', 'fine', 'sanction', 'bankruptcy', 'fraud', 'default']
    found_risks = []
    for word in risk_keywords:
        if re.search(r'\b' + word + r'\b', text_content, re.IGNORECASE):
            found_risks.append(word)
    
    if found_risks:
        facts.append({
            'fact_type': 'Risk Factors Found',
            'fact_value': ", ".join(found_risks)
        })
        
    return facts
