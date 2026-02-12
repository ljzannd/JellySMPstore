from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import uuid
from datetime import datetime
import json
import os

app = Flask(__name__)
app.secret_key = 'jellystore_secret_key'  # Change this in production

# Use absolute path for data.json to ensure it works on all hosting platforms
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "data.json")

def load_data():
    global pending_commands, purchase_history, promo_codes, media_users, store_users, owner_earnings
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r') as f:
                data = json.load(f)
                pending_commands = data.get("pending_commands", {})
                purchase_history = data.get("purchase_history", [])
                promo_codes = data.get("promo_codes", {
                    "JELLY10": 10,
                    "WELCOME": 5
                })
                media_users = data.get("media_users", {})
                store_users = data.get("store_users", {})
                owner_earnings = data.get("owner_earnings", 0.0)
        except Exception as e:
            print(f"Error loading data: {e}")

def save_data():
    data = {
        "pending_commands": pending_commands,
        "purchase_history": purchase_history,
        "promo_codes": promo_codes,
        "media_users": media_users,
        "store_users": store_users,
        "owner_earnings": owner_earnings
    }
    try:
        with open(DATA_FILE, 'w') as f:
            json.dump(data, f, indent=4)
    except Exception as e:
        print(f"Error saving data: {e}")

# In-memory storage (Loaded from file on start)
pending_commands = {}
purchase_history = []
promo_codes = {
    "JELLY10": 10,
    "WELCOME": 5
}
media_users = {}
store_users = {}
owner_earnings = 0.0

# Load data on startup
load_data()

ADMIN_USERNAME = "millkyboy"
ADMIN_PASSWORD = "2R34cv23e0gase324wer923312cE"
OWNER_PAYPAL = "lawtoncattaco@gmail.com"
owner_earnings = 0.0 # Tracks net profit after media cuts

@app.route('/')
def home():
    return render_template('index.html', logged_in=session.get('logged_in'), role=session.get('role'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        action = request.form.get('action') # 'login' or 'register'

        if action == 'register':
            if username in store_users or username in media_users or username == ADMIN_USERNAME:
                return render_template('login.html', error="Username already exists!")
            store_users[username] = {
                "password": password,
                "credit": 0.0
            }
            save_data()
            session['logged_in'] = True
            session['role'] = 'user'
            session['username'] = username
            return redirect(url_for('home'))

        # Login Logic
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['logged_in'] = True
            session['role'] = 'admin'
            return redirect(url_for('admin'))
        
        elif username in media_users and media_users[username]['password'] == password:
            session['logged_in'] = True
            session['role'] = 'media'
            session['username'] = username
            return redirect(url_for('media_dashboard'))
            
        elif username in store_users and store_users[username]['password'] == password:
            session['logged_in'] = True
            session['role'] = 'user'
            session['username'] = username
            return redirect(url_for('home'))
            
        else:
            return render_template('login.html', error="Invalid credentials")

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    session.pop('role', None)
    session.pop('username', None)
    return redirect(url_for('home'))

@app.route('/media', methods=['GET', 'POST'])
def media_dashboard():
    if not session.get('logged_in') or session.get('role') != 'media':
        return redirect(url_for('login'))
    
    username = session.get('username')
    user_data = media_users.get(username)
    
    if not user_data:
        return redirect(url_for('logout'))
        
    if request.method == 'POST':
        payout_type = request.form.get('payout_type')
        payout_details = request.form.get('payout_details')
        if payout_type and payout_details:
            user_data['payout_type'] = payout_type
            user_data['payout_details'] = payout_details
            save_data()
            
    # Filter history for this user's promo code
    my_sales = []
    total_sales_count = 0
    
    for sale in purchase_history:
        # We need to store promo code in purchase history to filter correctly
        if sale.get('promo_code') == user_data['promo_code']:
            my_sales.append(sale)
            total_sales_count += 1
            
    return render_template('media.html', user=user_data, sales=my_sales, count=total_sales_count)

@app.route('/admin', methods=['GET', 'POST'])
def admin():
    if not session.get('logged_in') or session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'add_promo':
            # Add new promo code
            code = request.form.get('code').upper()
            discount = request.form.get('discount')
            if code and discount:
                try:
                    promo_codes[code] = int(discount)
                    save_data()
                except ValueError:
                    pass 
        
        elif action == 'add_media':
            # Add new media user
            username = request.form.get('username')
            password = request.form.get('password')
            code = request.form.get('code').upper()
            
            if username and password and code:
                # Ensure promo code exists first
                if code not in promo_codes:
                    promo_codes[code] = 10 # Default 10% if not exists
                
                media_users[username] = {
                    "password": password,
                    "promo_code": code,
                    "earnings": 0.0,
                    "payout_type": "Not Set",
                    "payout_details": ""
                }
                save_data()

    return render_template('admin.html', pending=pending_commands, history=purchase_history, promos=promo_codes, media_users=media_users, store_users=store_users, owner_earnings=owner_earnings, owner_paypal=OWNER_PAYPAL)

@app.route('/admin/delete_media/<username>')
def delete_media(username):
    if not session.get('logged_in') or session.get('role') != 'admin':
        return redirect(url_for('login'))
    if username in media_users:
        del media_users[username]
        save_data()
    return redirect(url_for('admin'))


@app.route('/admin/delete_promo/<code>')
def delete_promo(code):
    if not session.get('logged_in') or session.get('role') != 'admin':
        return redirect(url_for('login'))
    if code in promo_codes:
        del promo_codes[code]
        save_data()
    return redirect(url_for('admin'))

@app.route('/api/check_promo', methods=['POST'])
def check_promo():
    data = request.json
    code = data.get('code', '').upper()
    if code in promo_codes:
        return jsonify({"valid": True, "discount": promo_codes[code]})
    else:
        return jsonify({"valid": False, "discount": 0})

@app.route('/checkout')
def checkout():
    if not session.get('logged_in') or session.get('role') != 'user':
        # Must be logged in as a user to checkout
        return redirect(url_for('login'))
        
    player = request.args.get('player')
    item = request.args.get('item')
    amount = request.args.get('amount')
    price = request.args.get('price')
    promo = request.args.get('promo', '')
    
    username = session.get('username')
    credit = store_users.get(username, {}).get('credit', 0.0)
    
    item_name = "VIP Rank" if item == "vip" else f"{amount} Cookie Points"
    
    return render_template('checkout.html', player=player, item=item, amount=amount, price=price, promo=promo, item_name=item_name, credit=credit)

@app.route('/success')
def success():
    player = request.args.get('player')
    item_name = request.args.get('item')
    return render_template('success.html', player=player, item_name=item_name)

@app.route('/api/buy', methods=['POST'])
def buy():
    data = request.json
    player_name = data.get('player') # Updated to match frontend key
    if not player_name: player_name = data.get('player_name') # Fallback

    item_type = data.get('item') # Updated to match frontend key
    if not item_type: item_type = data.get('item_type') # Fallback

    amount = data.get('amount', 1)
    promo_code = data.get('promo', '').upper() # Updated to match frontend key
    use_credit = data.get('use_credit', False) # New field
    
    if not player_name or not item_type:
        return jsonify({"success": False, "message": "Missing player name or item type"}), 400

    commands_to_add = []
    price_display = "0c"
    final_price_cents = 0
    
    # Calculate discount
    discount_percent = 0
    if promo_code in promo_codes:
        discount_percent = promo_codes[promo_code]

    if item_type == 'vip':
        # VIP Rank logic
        # User requested /setrank with slash
        commands_to_add.append(f"setrank {player_name} vip") 
        commands_to_add.append(f"broadcast &a{player_name} just bought VIP rank!")
        commands_to_add.append(f"msg {player_name} &aYou have received your VIP Rank! Thanks for supporting the server!")
        
        print(f"Processing VIP purchase for {player_name}")
        
        original_price = 4.99
        final_price = original_price * (1 - discount_percent / 100)
        final_price_cents = int(final_price * 100)
        price_display = f"${final_price:.2f}"
        if discount_percent > 0:
             price_display += f" (-{discount_percent}%)"
    
    elif item_type == 'cookie_points' or item_type == 'points':
        # Cookie Points logic
        try:
            points = int(amount)
            if points <= 0:
                 return jsonify({"success": False, "message": "Invalid amount"}), 400
            if points > 50000:
                 return jsonify({"success": False, "message": "Max 50,000 points"}), 400
            
            commands_to_add.append(f"cookieboss givepoints {player_name} {points}")
            commands_to_add.append(f"msg {player_name} &aYou received {points} Cookie Points!")
            
            cost_cents = int(points * 0.1)
            final_price_cents = int(cost_cents * (1 - discount_percent / 100))
            
            if final_price_cents >= 100:
                price_display = f"${final_price_cents/100:.2f}"
            else:
                price_display = f"{final_price_cents}c"
            
            if discount_percent > 0:
                 price_display += f" (-{discount_percent}%)"

        except ValueError:
            return jsonify({"success": False, "message": "Invalid amount format"}), 400

    else:
        return jsonify({"success": False, "message": "Unknown item type"}), 400

    # Store Credit Deduction Logic
    if use_credit:
        username = session.get('username')
        if not username or username not in store_users:
            return jsonify({"success": False, "message": "You must be logged in to use store credit."}), 403
            
        user_credit_cents = int(store_users[username]['credit'] * 100)
        
        if user_credit_cents < final_price_cents:
            return jsonify({"success": False, "message": "Insufficient store credit."}), 400
            
        # Deduct credit
        store_users[username]['credit'] -= (final_price_cents / 100.0)
        price_display += " (Paid with Credit)"

    # Add to pending commands
    if player_name not in pending_commands:
        pending_commands[player_name] = []
    
    pending_commands[player_name].extend(commands_to_add)

    # Log to history
    purchase_history.insert(0, {
        "player": player_name,
        "item": item_type,
        "amount": amount,
        "price": price_display,
        "actual_price_cents": final_price_cents,
        "promo_code": promo_code,
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })

    
    # Calculate Media Earnings (10% of final price)
    # Check if this promo code belongs to a media user
    global owner_earnings
    sale_amount_cents = final_price_cents
    media_cut_cents = 0
    
    for user, data in media_users.items():
        if data['promo_code'] == promo_code:
            # Found the media user
            # Calculate 10% of the sale
            media_cut_cents = int(sale_amount_cents * 0.10)
            data['earnings'] += media_cut_cents / 100.0
            break
            
    # Remainder goes to Owner
    owner_cut_cents = sale_amount_cents - media_cut_cents
    owner_earnings += owner_cut_cents / 100.0

    save_data()

    return jsonify({"success": True, "message": "Purchase successful! Commands queued."})

@app.route('/admin/add_credit', methods=['POST'])
def add_credit():
    if not session.get('logged_in') or session.get('role') != 'admin':
        return redirect(url_for('login'))
        
    username = request.form.get('username')
    amount = float(request.form.get('amount'))
    
    if username in store_users:
        store_users[username]['credit'] += amount
        save_data()
    
    return redirect(url_for('admin'))

@app.route('/api/pending', methods=['GET'])
def get_pending():
    global pending_commands
    current_commands = pending_commands
    pending_commands = {} # Clear the queue
    save_data()
    return jsonify(current_commands)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
