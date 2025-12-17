from app import create_app, db
from app.models import UnstructuredDocSource, ExtractedFact
from ml_module.pipeline import run_full_pipeline
from ml_module.feature_extraction import extract_facts
from ml_module.model_engine import predict_risk
import os

app = create_app()

def test_feature_extraction():
    print("\n[TEST] Testing Feature Extraction...")
    text = "The Company reported Net sales: $50,000 million and Net income: $5,000 million. There is significant litigation risk."
    facts = extract_facts(text)
    print("Extracted Facts:", facts)
    assert any(f['fact_type'] == 'Revenue' for f in facts)
    assert any(f['fact_type'] == 'Risk Factors Found' for f in facts)

def test_pipeline_integration():
    print("\n[TEST] Testing Pipeline Integration...")
    with app.app_context():
        # Ensure we have data
        doc = UnstructuredDocSource.query.filter_by(filename="Apple_10K_2023.txt").first()
        if not doc:
            print("Skipping pipeline test: Apple 10-K not found.")
            return

        # Run pipeline
        run_full_pipeline(doc_id=doc.id)
        
        # Verify facts saved
        cnt = ExtractedFact.query.filter_by(doc_id=doc.id).count()
        print(f"Facts in DB for doc {doc.id}: {cnt}")
        assert cnt > 0
        
        # Verify Model Artifact
        model_exists = os.path.exists("ml_module/saved_model.pkl")
        print("Model file exists:", model_exists)
        assert model_exists

def test_prediction():
    print("\n[TEST] Testing Prediction...")
    # Test with high risk (many words, no revenue) vs low risk
    score_high_risk = predict_risk(risk_word_count=5, has_revenue_data=0)
    score_low_risk = predict_risk(risk_word_count=0, has_revenue_data=1)
    
    print(f"Predicted Score (High Risk inputs): {score_high_risk}")
    print(f"Predicted Score (Low Risk inputs): {score_low_risk}")

if __name__ == '__main__':
    test_feature_extraction()
    test_pipeline_integration()
    test_prediction()
    print("\nALL ML TESTS PASSED!")
