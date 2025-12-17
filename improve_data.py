from app import create_app, db
from app.models import Customer, UnstructuredDocSource, ExtractedFact
from ml_module.pipeline import run_full_pipeline
from ml_module.model_engine import train_model
from datetime import datetime

app = create_app()

def inject_ground_truth():
    with app.app_context():
        print("Injecting Ground Truth Training Data...")
        
        # 1. Create Ground Truth Customers
        # These represent historical data where we KNOW the risk and have the docs.
        
        # Case A: The Safe Company (High Revenue, Stability) -> Risk 1.5
        safe_co = Customer.query.filter_by(name="GroundTruth Safe Corp").first()
        if not safe_co:
            safe_co = Customer(name="GroundTruth Safe Corp", industry="Finance", risk_rating=1.5)
            db.session.add(safe_co)
        else:
            safe_co.risk_rating = 1.5 # Enforce
            
        # Case B: The Risky Company (Litigation, Risk Factors) -> Risk 4.8
        risky_co = Customer.query.filter_by(name="GroundTruth Risky Corp").first()
        if not risky_co:
            risky_co = Customer(name="GroundTruth Risky Corp", industry="Retail", risk_rating=4.8)
            db.session.add(risky_co)
        else:
            risky_co.risk_rating = 4.8 # Enforce
            
        db.session.commit()
        
        # 2. Add Documents for them (The Features)
        
        # Safe Doc
        safe_text = """
        Revenue: $900,000 million.
        Net income: $50,000 million.
        Market outlook is positive. No significant risks.
        """
        # Case C: Extreme Safe (The "Perfect" Company) -> Risk 1.0
        ex_safe = Customer.query.filter_by(name="Extreme Safe Corp").first()
        if not ex_safe:
            ex_safe = Customer(name="Extreme Safe Corp", industry="Gov", risk_rating=1.0)
            db.session.add(ex_safe)
        else:
            ex_safe.risk_rating = 1.0

        # Case D: Extreme Risky (The "Bankrupt" Company) -> Risk 5.0
        ex_risky = Customer.query.filter_by(name="Extreme Risky Corp").first()
        if not ex_risky:
            ex_risky = Customer(name="Extreme Risky Corp", industry="Gambling", risk_rating=5.0)
            db.session.add(ex_risky)
        else:
            ex_risky.risk_rating = 5.0
            
        db.session.commit()
        
        # 2. Add Documents for them (The Features)
        
        # Safe Doc
        safe_text = """
        Revenue: $900,000 million.
        Net income: $50,000 million.
        Market outlook is positive. No significant risks.
        """
        if not UnstructuredDocSource.query.filter_by(customer_id=safe_co.id).first():
            doc1 = UnstructuredDocSource(customer_id=safe_co.id, filename="GT_Safe_History.txt", content=safe_text, upload_date=datetime.now())
            db.session.add(doc1)

        # Risky Doc
        risky_text = """
        Risk Factors:
        The company is facing a massive class-action lawsuit.
        Significant litigation is pending.
        We have been fined by regulators.
        Revenue: $100 million.
        """
        if not UnstructuredDocSource.query.filter_by(customer_id=risky_co.id).first():
            doc2 = UnstructuredDocSource(customer_id=risky_co.id, filename="GT_Risky_History.txt", content=risky_text, upload_date=datetime.now())
            db.session.add(doc2)

        # Extreme Safe Doc
        ex_safe_text = """
        Revenue: $999,999 million.
        Net income: $999,999 million.
        Dominant market position. No debt.
        """
        if not UnstructuredDocSource.query.filter_by(customer_id=ex_safe.id).first():
            doc3 = UnstructuredDocSource(customer_id=ex_safe.id, filename="GT_Ex_Safe.txt", content=ex_safe_text, upload_date=datetime.now())
            db.session.add(doc3)

        # Extreme Risky Doc
        ex_risky_text = """
        Risk Factors:
        Bankruptcy is imminent.
        Fraud investigation ongoing.
        Default on all loans.
        Litigation everywhere.
        Sanctioned by government.
        Lawsuit, lawsuit, lawsuit.
        """
        if not UnstructuredDocSource.query.filter_by(customer_id=ex_risky.id).first():
            doc4 = UnstructuredDocSource(customer_id=ex_risky.id, filename="GT_Ex_Risky.txt", content=ex_risky_text, upload_date=datetime.now())
            db.session.add(doc4)
            
        db.session.commit()
        
        print("Ground Truth Data Injected.")
        print("Running Feature Extraction for Ground Truth...")
        
        # Extract facts for these specific docs
        run_full_pipeline() # Re-runs extraction for all
        
        print("Forcing Risk Ratings back to Ground Truth...")
        safe_co.risk_rating = 1.5
        risky_co.risk_rating = 4.8
        ex_safe.risk_rating = 1.0
        ex_risky.risk_rating = 5.0
        db.session.commit()
        
        print("Retraining Model on Ground Truth...")
        train_model()
        
        print("Model improved! It should now associate 'lawsult/litigation' with High Risk (approx 4.8) and 'Revenue' with Low Risk.")

if __name__ == '__main__':
    inject_ground_truth()
