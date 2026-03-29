from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import stripe
import json
from datetime import datetime
import os

app = Flask(__name__)
CORS(app)

# Configure Stripe
stripe.api_key = os.environ.get('STRIPE_SECRET_KEY', 'your-stripe-secret-key-here')

# Database simulation (in production, use a real database)
orders = []

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/products', methods=['GET'])
def get_products():
    """Fetch all products"""
    products = [
        {'id': 1, 'name': 'Gaming Mug', 'category': 'Mugs', 'price': 12.99, 'description': 'Premium ceramic mug', 'emoji': '☕'},
        {'id': 2, 'name': 'Classic Baseball Cap', 'category': 'Hats', 'price': 19.99, 'description': 'Comfortable cap', 'emoji': '⚾'},
        {'id': 3, 'name': 'Pro Gaming Cap', 'category': 'Hats', 'price': 24.99, 'description': 'Gaming-themed hat', 'emoji': '🎮'},
        {'id': 4, 'name': 'Cozy Hoodie Sweatshirt', 'category': 'Sweatshirts', 'price': 49.99, 'description': 'Ultra-soft hoodie', 'emoji': '🧥'},
        {'id': 5, 'name': 'Premium Zip Hoodie', 'category': 'Sweatshirts', 'price': 59.99, 'description': 'Durable zip-up', 'emoji': '🧥'},
        {'id': 6, 'name': 'Classic T-Shirt', 'category': 'Shirts', 'price': 14.99, 'description': 'Everyday t-shirt', 'emoji': '👕'},
        {'id': 7, 'name': 'Gamer T-Shirt', 'category': 'Shirts', 'price': 16.99, 'description': 'Gamer pride', 'emoji': '👕'},
        {'id': 8, 'name': 'Polo Shirt', 'category': 'Shirts', 'price': 22.99, 'description': 'Elegant polo', 'emoji': '👕'}
    ]
    return jsonify(products)

@app.route('/api/process-payment', methods=['POST'])
def process_payment():
    """Process payment and create order"""
    try:
        data = request.get_json()
        
        # Validate input
        if not data or 'customer' not in data or 'items' not in data:
            return jsonify({'success': False, 'message': 'Invalid request data'}), 400
        
        customer = data.get('customer')
        payment = data.get('payment')
        items = data.get('items')
        total = float(data.get('total', 0))

        # Validate payment info
        if not payment or not all(k in payment for k in ['cardNumber', 'expiry', 'cvv']):
            return jsonify({'success': False, 'message': 'Invalid payment information'}), 400

        # Basic card validation (in production, use Stripe token)
        card_number = payment['cardNumber'].replace(' ', '')
        if not validate_card_number(card_number):
            return jsonify({'success': False, 'message': 'Invalid card number'}), 400

        # Process payment with Stripe (if configured)
        if os.environ.get('STRIPE_SECRET_KEY') and os.environ.get('STRIPE_SECRET_KEY') != 'your-stripe-secret-key-here':
            try:
                # Create a payment intent
                intent = stripe.PaymentIntent.create(
                    amount=int(total * 100),  # Convert to cents
                    currency='usd',
                    metadata={
                        'customer_email': customer['email'],
                        'customer_name': customer['name']
                    }
                )
                
                # In production, confirm the payment with the client secret
                payment_status = 'succeeded'
            except stripe.error.CardError:
                return jsonify({'success': False, 'message': 'Card declined'}), 400
            except Exception as e:
                return jsonify({'success': False, 'message': f'Payment error: {str(e)}'}), 400
        else:
            # Simulate payment success (for demo purposes)
            payment_status = 'succeeded'

        # Create order record
        order_id = f"ORDER-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        order = {
            'order_id': order_id,
            'timestamp': datetime.now().isoformat(),
            'customer': customer,
            'items': items,
            'total': total,
            'payment_status': payment_status,
            'last_4_digits': card_number[-4:]
        }
        
        orders.append(order)
        
        # Save order to file (in production, save to database)
        save_order_to_file(order)
        
        return jsonify({
            'success': True,
            'message': 'Payment processed successfully',
            'orderId': order_id
        })

    except Exception as e:
        return jsonify({'success': False, 'message': f'Server error: {str(e)}'}), 500

@app.route('/api/orders', methods=['GET'])
def get_orders():
    """Fetch all orders (admin only in production)"""
    return jsonify(orders)

@app.route('/api/orders/<order_id>', methods=['GET'])
def get_order(order_id):
    """Fetch specific order"""
    order = next((o for o in orders if o['order_id'] == order_id), None)
    if order:
        return jsonify(order)
    return jsonify({'success': False, 'message': 'Order not found'}), 404

def validate_card_number(card_number):
    """Basic Luhn algorithm validation"""
    if len(card_number) < 13 or len(card_number) > 19:
        return False
    
    digits = [int(d) for d in card_number]
    checksum = 0
    
    for i, digit in enumerate(reversed(digits)):
        if i % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9
        checksum += digit
    
    return checksum % 10 == 0

def save_order_to_file(order):
    """Save order to JSON file"""
    try:
        orders_file = 'orders.json'
        existing_orders = []
        
        if os.path.exists(orders_file):
            with open(orders_file, 'r') as f:
                existing_orders = json.load(f)
        
        existing_orders.append(order)
        
        with open(orders_file, 'w') as f:
            json.dump(existing_orders, f, indent=2)
    except Exception as e:
        print(f"Error saving order: {e}")

@app.errorhandler(404)
def not_found(error):
    return jsonify({'success': False, 'message': 'Endpoint not found'}), 404

@app.errorhandler(500)
def server_error(error):
    return jsonify({'success': False, 'message': 'Server error'}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)