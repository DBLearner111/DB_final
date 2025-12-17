from app import db
from app.models import UnstructuredDocSource, ExtractedFact, Customer
from .feature_extraction import extract_facts
from .model_engine import train_model, predict_risk

def run_full_pipeline(doc_id=None):
    """
    Orchestrates the flow:
    1. (Optional) Process specific document or all pending.
    2. Extract facts.
    3. Save facts to DB.
    4. Retrain model.
    """
    print("Running Pipeline...")
    
    # 1. Identify docs to process
    # If doc_id provided, just process that one. Else, process all (idempotency needed or check existence)
    # For now, let's process all docs that don't have extracted facts?
    # Or just re-process everything for simplicity of this prototype.
    
    docs = []
    if doc_id:
        docs = [UnstructuredDocSource.query.get(doc_id)]
    else:
        docs = UnstructuredDocSource.query.all()
        
    for doc in docs:
        if not doc or not doc.content:
            continue
            
        print(f"Processing doc {doc.filename}...")
        
        # 2. Extract
        facts = extract_facts(doc.content)
        
        # [LOGGING] Print extracted keywords
        print(f"--- Extracted Facts for {doc.filename} ---")
        for f in facts:
            print(f"  [{f['fact_type']}]: {f['fact_value']}")
        print("------------------------------------------")
        
        # 3. Save (Clear old facts for this doc first to avoid duplicates in re-run)
        ExtractedFact.query.filter_by(doc_id=doc.id).delete()
        
        for f in facts:
            new_fact = ExtractedFact(
                doc_id=doc.id,
                fact_type=f['fact_type'],
                fact_value=f['fact_value']
            )
            db.session.add(new_fact)
            
    db.session.commit()
    
    # 4. Retrain
    train_model()
    
    # 5. [Optimization] Denormalization Update
    # Update the cached 'risk_rating' on the Customer table so we don't calculate on read.
    print("\n=== Updating Customer Risk Ratings ===")
    customers = Customer.query.all()
    for c in customers:
        # Get features for this customer
        # For simplicity, re-query or calculate.
        # Ideally we have a helper 'get_customer_features(cid)'
        # We will do a quick lookup here similar to model_engine
        
        # We need to construct inputs for predict_risk: risk_word_count, has_revenue_data
        # This is a bit inefficient to loop, but fine for prototype
        risk_word_count = 0
        has_revenue = 0
        
        # Check their docs
        for doc in c.documents:
            for fact in doc.extracted_facts:
                if fact.fact_type == 'Risk Factors Found':
                    risk_word_count += fact.fact_value.count(',') + 1
                if fact.fact_type == 'Revenue':
                    has_revenue = 1
        
        old_rating = c.risk_rating
        new_rating = predict_risk(risk_word_count, has_revenue)
        c.risk_rating = new_rating
        
        if abs(old_rating - new_rating) > 0.01:
            print(f"Customer: {c.name:20} | Old: {old_rating:.2f} -> New: {new_rating:.2f} (Adjusted)")
        
    db.session.commit() # Save all new ratings
    print("=== Risk Ratings Update Complete ===\n")
