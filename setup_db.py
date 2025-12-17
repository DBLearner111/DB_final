from app import create_app, db
from app.models import Customer, Facility, Collateral, Instrument, Transaction, Employee, UnstructuredDocSource, ExtractedFact
from ml_module.pipeline import run_full_pipeline, predict_risk
from ml_module.feature_extraction import extract_facts
from datetime import datetime
import random
import os

app = create_app()

def seed_data():
    with app.app_context():
        # Drop everything to ensure clean slate for testing
        # db.drop_all() 
        db.create_all()
        
        # Check if data exists
        if Customer.query.first():
            print("Database already seeded. Skipping initial seed.")
            # We still want to run the pipeline to ensure the model is fresh/correct for the new user.
        else:
            print("Seeding initial data...")
            
            # 1. Customers
            customers = []
            # Define specific industries for real-world companies
            company_data = {
                'Apple Inc.': 'Technology',
                'Tesla': 'Automotive',
                'Microsoft': 'Technology',
                'Amazon': 'Retail',
                'Google': 'Technology',
                'Netflix': 'Entertainment',
                'Meta': 'Technology',
                'NVIDIA': 'Technology',
                'Golden Dice Holdings': 'Gambling',  # Fictitious High Risk
                'Salesforce': 'Technology'
            }
            
            # Create from mapping first
            customers_map = {}
            for name, industry in company_data.items():
                c = Customer(
                    name=name,
                    industry=industry,
                    risk_rating=2.5 
                )
                customers.append(c)
                db.session.add(c)
                customers_map[name] = c

            db.session.commit()
            
            # 2. Facilities
            facilities = []
            types = ['Term Loan', 'Revolver', 'Letter of Credit']
            for c in customers:
                # Each customer gets 1-2 facilities
                for _ in range(random.randint(1, 2)):
                    f = Facility(
                        customer_id=c.id,
                        amount=round(random.uniform(100000, 5000000), 2),
                        type=random.choice(types)
                    )
                    facilities.append(f)
                    db.session.add(f)
            db.session.commit()
            
            # 3. Instruments & Transactions
            for f in facilities:
                # Create instruments
                instr = Instrument(
                    facility_id=f.id,
                    type='Note',
                    amount=f.amount
                )
                db.session.add(instr)
                db.session.commit() # commit to get ID
                
                # Create transactions
                for _ in range(random.randint(2, 5)):
                    t = Transaction(
                        instrument_id=instr.id,
                        amount=round(random.uniform(1000, 50000), 2),
                        date=datetime.now()
                    )
                    db.session.add(t)
            
            # 4. Unstructured Data (Apple 10-K & Golden Dice)
            
            # Apple
            apple_customer = customers_map.get('Apple Inc.')
            if apple_customer:
                apple_text = """
                UNITED STATES SECURITIES AND EXCHANGE COMMISSION
                Form 10-K
                Apple Inc.
                Risk Factors:
                The Company’s business results may be adversely affected by the pandemic.
                Global economic conditions could affect the Company.
                The Company operates in highly competitive global markets.
                Selected Financial Data:
                Net sales: $383,285 million
                Net income: $96,995 million
                """
                apple_doc = UnstructuredDocSource(
                    customer_id=apple_customer.id,
                    filename="Apple_10K_2023.txt",
                    content=apple_text,
                    upload_date=datetime.now()
                )
                db.session.add(apple_doc)

            # Golden Dice - Fictitious High Risk
            dice_customer = customers_map.get('Golden Dice Holdings')
            if dice_customer:
                dice_text = """
                ANNUAL REPORT 2024
                Golden Dice Holdings
                
                RISK FACTORS:
                The Company is currently accurate defendant in multiple class-action lawsuits regarding fraud and money laundering.
                Regulators have imposed a fine of $500 million due to non-compliance with gaming laws.
                We face significant competitor pressure and potential bankruptcy proceedings if liquidity does not improve.
                There is a risk of default on our major credit facilities.
                Adverse litigation outcomes could materially affect our business.
                
                FINANCIALS:
                Revenue: $1,200 million
                Net Income: -$400 million (Loss)
                """
                dice_doc = UnstructuredDocSource(
                    customer_id=dice_customer.id,
                    filename="GD_Annual_Report.txt",
                    content=dice_text,
                    upload_date=datetime.now()
                )
                db.session.add(dice_doc)

            db.session.commit()
            print("Basic Seed Data Created.")

        # --- GROUND TRUTH INJECTION (The 'Smart' Layer) ---
        print("Injecting Ground Truth Training Data...")
        
        # Case A: Safe (High Revenue)
        safe_co = Customer.query.filter_by(name="GroundTruth Safe Corp").first()
        if not safe_co:
            safe_co = Customer(name="GroundTruth Safe Corp", industry="Finance", risk_rating=1.5)
            db.session.add(safe_co)
        else:
            safe_co.risk_rating = 1.5

        # Case B: Risky (Litigation)
        risky_co = Customer.query.filter_by(name="GroundTruth Risky Corp").first()
        if not risky_co:
            risky_co = Customer(name="GroundTruth Risky Corp", industry="Retail", risk_rating=4.8)
            db.session.add(risky_co)
        else:
            risky_co.risk_rating = 4.8

        # Case C: Extreme Safe
        ex_safe = Customer.query.filter_by(name="Extreme Safe Corp").first()
        if not ex_safe:
            ex_safe = Customer(name="Extreme Safe Corp", industry="Gov", risk_rating=1.0)
            db.session.add(ex_safe)
        else:
            ex_safe.risk_rating = 1.0

        # Case D: Extreme Risky
        ex_risky = Customer.query.filter_by(name="Extreme Risky Corp").first()
        if not ex_risky:
            ex_risky = Customer(name="Extreme Risky Corp", industry="Gambling", risk_rating=5.0)
            db.session.add(ex_risky)
        else:
            ex_risky.risk_rating = 5.0
            
        db.session.commit()

        # Add Docs for Ground Truth if missing
        gt_docs = [
            (safe_co, "GT_Safe_History.txt", "Revenue: $900,000 million. Net income: $50,000 million. No risks."),
            (risky_co, "GT_Risky_History.txt", "Risk Factors: litigation, lawsuit, fine. Revenue: $100 million."),
            (ex_safe, "GT_Ex_Safe.txt", "Revenue: $999,999 million. Net income: $999,999 million. No debt."),
            (ex_risky, "GT_Ex_Risky.txt", "Risk Factors: Bankruptcy, Fraud, Default, Lawsuit everywhere.")
        ]
        
        for cust, fname, content in gt_docs:
            if not UnstructuredDocSource.query.filter_by(customer_id=cust.id, filename=fname).first():
                doc = UnstructuredDocSource(customer_id=cust.id, filename=fname, content=content, upload_date=datetime.now())
                db.session.add(doc)
        
        db.session.commit()
        print("Ground Truth Data Injected.")
        
        # --- EXECUTE PIPELINE ---
        print("Running Initial Pipeline to Train Model & Update Ratings...")
        # 1. Extract Facts
        run_full_pipeline()
        
        # 2. Force Ground Truth Ratings Back (because pipeline predicts initially based on random state)
        # We need to set them back to correct keys so the NEXT training (or the one inside pipeline) learns correctly.
        # Ideally pipeline.py runs train_model() at the end. 
        # But let's enforce labels *before* the user starts using it.
        safe_co.risk_rating = 1.5
        risky_co.risk_rating = 4.8
        ex_safe.risk_rating = 1.0
        ex_risky.risk_rating = 5.0
        db.session.commit()
        
        # 3. Retrain once more with correct labels
        from ml_module.model_engine import train_model
        train_model()
        
        # 4. Apply Predictions to everyone else
        print("Applying Model to All Customers...")
        all_customers = Customer.query.all()
        for c in all_customers:
            # Skip ground truth ones to keep them as anchors (optional, but good for stability)
            if "GroundTruth" in c.name or "Extreme" in c.name:
                continue
                
            risk_word_count = 0
            has_revenue = 0
            for doc in c.documents:
                for fact in doc.extracted_facts:
                    if fact.fact_type == 'Risk Factors Found':
                        risk_word_count += fact.fact_value.count(',') + 1
                    if fact.fact_type == 'Revenue':
                        has_revenue = 1
            
            new_rating = predict_risk(risk_word_count, has_revenue)
            c.risk_rating = new_rating
            print(f"  Updated {c.name}: {new_rating}")
            
        db.session.commit()
        print("Setup Complete! System is ready.")

if __name__ == '__main__':
    seed_data()
