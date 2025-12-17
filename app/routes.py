from flask import Blueprint, render_template, request, redirect, url_for, flash
from . import db
from .models import Customer, Facility, UnstructuredDocSource, Transaction
from ml_module.pipeline import run_full_pipeline
from datetime import datetime
from sqlalchemy.orm import joinedload

# Define Blueprint
main = Blueprint('main', __name__)

@main.route('/')
def dashboard():
    # Optimization: Joined Load to fetch facilities with customers
    # Explain: Without joinedload, accessing customer.facilities in a loop would cause N+1 queries.
    # Filter out technical "Ground Truth" or "Extreme" comparison anchors
    customers = Customer.query.filter(
        ~Customer.name.like('%GroundTruth%'), 
        ~Customer.name.like('%Extreme%')
    ).options(joinedload(Customer.facilities))\
    .order_by(Customer.risk_rating.desc()).all()
    
    # Recent transactions for awareness
    recent_transactions = Transaction.query.order_by(Transaction.date.desc()).limit(5).all()
    
    return render_template('dashboard.html', customers=customers, transactions=recent_transactions)

@main.route('/upload', methods=['GET', 'POST'])
def upload_document():
    customers = Customer.query.order_by(Customer.name).all()
    
    if request.method == 'POST':
        customer_id = request.form.get('customer_id')
        file = request.files.get('file')
        
        if customer_id and file:
            # Get Customer and Old Score
            customer = Customer.query.get(customer_id)
            old_score = customer.risk_rating or 2.5
            
            # Read content
            content = file.read().decode('utf-8', errors='ignore')
            filename = file.filename
            
            # Save to DB
            new_doc = UnstructuredDocSource(
                customer_id=customer_id,
                filename=filename,
                content=content,
                upload_date=datetime.now()
            )
            db.session.add(new_doc)
            db.session.commit()
            
            # Trigger ML Pipeline
            # "End-to-End": New Data -> Processing -> Retraining
            run_full_pipeline(doc_id=new_doc.id)
            
            # Refresh Customer to get New Score
            db.session.refresh(customer)
            new_score = customer.risk_rating
            
            # Fetch Extracted Facts
            extracted_facts = new_doc.extracted_facts.all()
            
            flash('Document analyzed successfully! Review the impact below.', 'success')
            
            return render_template(
                'upload.html', 
                customers=customers,
                success=True,
                customer_name=customer.name,
                old_score=old_score,
                new_score=new_score,
                extracted_facts=extracted_facts,
                filename=filename
            )
            
    return render_template('upload.html', customers=customers)

@main.route('/approve_facility', methods=['GET', 'POST'])
def approve_facility():
    customers = Customer.query.order_by(Customer.name).all()
    
    if request.method == 'POST':
        customer_id = request.form.get('customer_id')
        amount = float(request.form.get('amount'))
        f_type = request.form.get('type')
        
        customer = Customer.query.get(customer_id)
        
        # Decision Logic: The "Wisdom" of the DIKW
        # If Risk Rating is > 4.0 (High Risk) -> REJECT
        if customer.risk_rating > 4.0:
            flash(f'Facility REJECTED. Customer {customer.name} has High Risk Rating ({customer.risk_rating}).', 'danger')
        else:
            # Approve
            new_facility = Facility(
                customer_id=customer_id,
                amount=amount,
                type=f_type
            )
            db.session.add(new_facility)
            db.session.commit()
            flash(f'Facility APPROVED for {customer.name}. Amount: ${amount:,.2f}', 'success')
            
        return redirect(url_for('main.dashboard'))
        
    return render_template('facility_form.html', customers=customers)
