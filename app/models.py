from . import db
from datetime import datetime

class Customer(db.Model):
    __tablename__ = 'customer'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    industry = db.Column(db.String(100))
    risk_rating = db.Column(db.Float, index=True) # Optimized with index
    
    # Relationships
    facilities = db.relationship('Facility', backref='customer', lazy=True)
    documents = db.relationship('UnstructuredDocSource', backref='customer', lazy=True)

class Facility(db.Model):
    __tablename__ = 'facility'
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('customer.id'), nullable=False, index=True)
    amount = db.Column(db.Float, nullable=False)
    type = db.Column(db.String(50))
    
    # Relationships
    collaterals = db.relationship('Collateral', backref='facility', lazy='dynamic')
    instruments = db.relationship('Instrument', backref='facility', lazy='dynamic')

class Collateral(db.Model):
    __tablename__ = 'collateral'
    id = db.Column(db.Integer, primary_key=True)
    facility_id = db.Column(db.Integer, db.ForeignKey('facility.id'), nullable=False)
    type = db.Column(db.String(50))
    value = db.Column(db.Float)

class Instrument(db.Model):
    __tablename__ = 'instrument'
    id = db.Column(db.Integer, primary_key=True)
    facility_id = db.Column(db.Integer, db.ForeignKey('facility.id'), nullable=False)
    type = db.Column(db.String(50))
    amount = db.Column(db.Float)
    
    # Relationships
    transactions = db.relationship('Transaction', backref='instrument', lazy='dynamic')

class Transaction(db.Model):
    __tablename__ = 'transaction'
    id = db.Column(db.Integer, primary_key=True)
    instrument_id = db.Column(db.Integer, db.ForeignKey('instrument.id'), nullable=False)
    amount = db.Column(db.Float)
    date = db.Column(db.DateTime, default=datetime.utcnow)

class Employee(db.Model):
    __tablename__ = 'employee'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    role = db.Column(db.String(50))

class UnstructuredDocSource(db.Model):
    __tablename__ = 'unstructured_doc_source'
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('customer.id'), nullable=True) # Link doc to customer
    filename = db.Column(db.String(200))
    upload_date = db.Column(db.DateTime, default=datetime.utcnow)
    content = db.Column(db.Text) # Large text content
    
    # Relationships
    extracted_facts = db.relationship('ExtractedFact', backref='source_doc', lazy='dynamic')

class ExtractedFact(db.Model):
    __tablename__ = 'extracted_fact'
    id = db.Column(db.Integer, primary_key=True)
    doc_id = db.Column(db.Integer, db.ForeignKey('unstructured_doc_source.id'), nullable=False)
    fact_type = db.Column(db.String(100)) # e.g., "Revenue", "Litigation_Risk"
    fact_value = db.Column(db.String(200)) # e.g., "100000", "High"
