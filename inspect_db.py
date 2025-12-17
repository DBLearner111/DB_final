from app import create_app, db
from app.models import Customer, UnstructuredDocSource, ExtractedFact

app = create_app()

def inspect():
    with app.app_context():
        customer_count = Customer.query.count()
        doc_count = UnstructuredDocSource.query.count()
        fact_count = ExtractedFact.query.count()
        
        print(f"=== Database Stats ===")
        print(f"Customers: {customer_count}")
        print(f"Documents: {doc_count}")
        print(f"Extracted Facts: {fact_count}")
        print("\n=== Customers & Risk Ratings ===")
        customers = Customer.query.order_by(Customer.risk_rating.desc()).all()
        for c in customers:
            doc_count_c = len(c.documents)
            doc_info = f"[{doc_count_c} docs]" if doc_count_c > 0 else ""
            print(f"ID: {c.id} | Name: {c.name:20} | Risk: {c.risk_rating} {doc_info}")

if __name__ == '__main__':
    inspect()
